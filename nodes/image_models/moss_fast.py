"""Opt-in CUDA inference for MOSS ConvRot blocks. No cached model changes."""
import torch
from torch.nn import functional as F

from diffusion.convrot import ConvRotLinear
from studio_log import log


def _compatible(block):
    layers = block.proj
    if not all(type(layer) is ConvRotLinear and layer.bias is None
               and layer.compute_dtype == torch.bfloat16 for layer in layers.values()):
        return False
    if len({layers[key].group_size for key in "qkv"}) != 1:
        return False
    # Fused operations bypass child calls. Never skip LoRA or offload hooks.
    return not any(m._forward_hooks or m._forward_pre_hooks or "forward" in vars(m)
                   or hasattr(m, "_spagh_lora") for m in block.modules() if m is not block)


def select(transformer, device):
    import comfy_kitchen as ck

    hooks = torch.nn.modules.module
    if (torch.device(device).type != "cuda" or torch.is_grad_enabled() or transformer.training
            or hooks._global_forward_hooks or hooks._global_forward_pre_hooks
            or not all(_compatible(block) for block in transformer.layers)
            or not callable(getattr(ck, "rms_rope_split_half", None))
            or not callable(getattr(ck, "int8_attention_is_available", None))
            or not ck.int8_attention_is_available(torch.device(device))):
        log.warning("MOSS Fast unavailable for this checkpoint, device or adapter. Using standard sampling.")
        return None
    log.info("MOSS Fast · CUDA ConvRot INT8 · fused QKV, RoPE and SiTU")
    return FastBlocks(ck)


class FastBlocks:
    def __init__(self, kitchen):
        self.ck = kitchen

    @staticmethod
    def rotary(rope):
        # The checkpoint pairs the first half of each head with the second.
        sin, cos = rope.chunk(2, -1)
        return torch.stack((cos, -sin, sin, cos), -1).unflatten(-1, (2, 2)).unsqueeze(1).float()

    def __call__(self, block, x, freqs, modulation):
        layers = block.proj
        shift_a, scale_a, gate_a, shift_f, scale_f, gate_f = modulation.unbind(1)

        def norm(values, layer, scale, shift):
            y = F.rms_norm(values, (values.shape[-1],), eps=1e-6)
            return y.mul_(layer.weight).mul_(1 + scale[:, None]).add_(shift[:, None])

        y = norm(x, block.norm1, scale_a, shift_a)
        # One rotation and activation quantization for Q, K and V. Bind only
        # the active block's weights so Dynamic VRAM can still evict it.
        qkv = self.ck.int8_linear(
            y[0], torch.cat([layers[c].weight for c in "qkv"]),
            torch.cat([layers[c].scale for c in "qkv"]), out_dtype=y.dtype,
            convrot=True, convrot_groupsize=layers["q"].group_size)
        q, k, v = qkv.view(1, x.shape[1], 3, block.heads, -1).unbind(2)
        q, k = self.ck.rms_rope_split_half(
            q.transpose(1, 2), k.transpose(1, 2), freqs,
            block.q_norm.weight, block.k_norm.weight, epsilon=1e-6)
        attn = self.ck.int8_attention(q, k, v.transpose(1, 2)).transpose(1, 2).flatten(2)
        x = x + layers["o"](attn) * gate_a[:, None]
        del y, qkv, q, k, v, attn

        y = norm(x, block.norm2, scale_f, shift_f)
        pair = layers["ffn_up_gate"](y)
        down = layers["ffn_down"]
        projected = self.ck.int8_linear(
            pair[0], down.weight, down.scale, out_dtype=y.dtype, convrot=True,
            convrot_groupsize=down.group_size, input_act="situ")
        return x + projected.unsqueeze(0) * gate_f[:, None]
