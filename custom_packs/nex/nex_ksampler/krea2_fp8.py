"""Krea 2 transformer loader with ComfyUI FP8-scaled metadata support.

Some Comfy-Org Krea 2 FP8 checkpoints describe their quantized projections only
in the safetensors ``__metadata__._quantization_metadata`` JSON instead of
storing one ``<layer>.comfy_quant`` tensor per projection. The core loader only
recognizes the per-tensor keys, so it silently skips those projections. This
module synthesizes the missing descriptors for the duration of one call while
delegating every other checkpoint to the core loader untouched.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os

import torch
from safetensors import safe_open

from diffusion import krea2_weights, qwen_weights

SUPPORTED_FORMAT = "float8_e4m3fn"

_scaled_mm = getattr(torch, "_scaled_mm", None)
try:
    import comfy_kitchen as _kitchen
    _quantize_per_tensor_fp8 = getattr(_kitchen, "quantize_per_tensor_fp8", None)
except (ImportError, OSError):
    _quantize_per_tensor_fp8 = None


def _quantize_activation(values):
    """Quantize one activation matrix per tensor to float8_e4m3fn."""
    scale = (values.abs().amax().float() / 448.0).clamp_min(1e-12).reshape(())
    if _quantize_per_tensor_fp8 is not None:
        quantized = _quantize_per_tensor_fp8(values, scale, torch.float8_e4m3fn)
    else:
        quantized = torch.clamp(values.float() / scale, -448.0, 448.0).to(torch.float8_e4m3fn)
    return quantized, scale


class Fp8MatmulLinear(torch.nn.Module):
    """Per-tensor FP8 linear using native FP8 matmul on Blackwell, BF16 fallback."""

    def __init__(self, weight, scale, bias):
        super().__init__()
        if weight.ndim != 2 or scale.numel() != 1:
            raise ValueError("Expected a packed FP8 linear weight and a scalar scale.")
        self.out_features, self.in_features = weight.shape
        self.register_buffer("weight", weight)
        self.register_buffer("scale", scale.reshape(1))
        self.register_buffer("bias", bias)

    def _bf16_linear(self, values):
        scale = self.scale.reshape(())
        weight = self.weight.to(values.dtype)
        weight.mul_(scale.to(values.dtype))
        bias = self.bias.to(values.dtype) if self.bias is not None else None
        return torch.nn.functional.linear(values, weight, bias)

    def _native_available(self, values):
        return (_scaled_mm is not None and self.weight.is_cuda and values.is_cuda
                and values.dtype == torch.bfloat16
                and self.weight.dtype == torch.float8_e4m3fn)

    def forward(self, values):
        if not self._native_available(values) or values.ndim < 2:
            return self._bf16_linear(values)
        shape = values.shape
        flat = values.reshape(-1, self.in_features)
        try:
            quantized, scale = _quantize_activation(flat)
            output = _scaled_mm(quantized, self.weight.t(), scale, self.scale.reshape(()),
                                out_dtype=torch.bfloat16, use_fast_accum=False)
            if self.bias is not None:
                output.add_(self.bias.to(output.dtype))
            return output.reshape(*shape[:-1], self.out_features)
        except torch.cuda.OutOfMemoryError:
            raise
        except (RuntimeError, NotImplementedError, TypeError, ValueError, AttributeError):
            return self._bf16_linear(values)


def load_linear(checkpoint, name):
    """Load metadata-only FP8 projections into Fp8MatmulLinear, delegate otherwise."""
    config = krea2_weights.quantization_config(checkpoint, name)
    if (config.get("format") != SUPPORTED_FORMAT
            or os.environ.get("NEX_FP8_MATMUL", "1") == "0"):
        return krea2_weights.load_linear(checkpoint, name)
    weight = checkpoint.get_tensor(f"{name}.weight")
    scale = checkpoint.get_tensor(f"{name}.weight_scale")
    bias_name = f"{name}.bias"
    bias = checkpoint.get_tensor(bias_name) if bias_name in checkpoint.keys() else None
    if weight.dtype != torch.float8_e4m3fn or scale.numel() != 1:
        return krea2_weights.load_linear(checkpoint, name)
    return Fp8MatmulLinear(weight, scale, bias)


class _MetadataCheckpoint:
    """Expose synthesized .comfy_quant tensors next to a safetensors file."""

    def __init__(self, source, actual_keys, layers):
        self.source = source
        self.actual_keys = set(actual_keys)
        self.configs = {
            name: json.dumps(cfg, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            for name, cfg in layers.items()
        }
        self._keys = self.actual_keys | {f"{name}.comfy_quant" for name in self.configs}
        self._cache = {}

    def keys(self):
        return self._keys

    def get_tensor(self, name):
        if name.endswith(".comfy_quant") and name not in self.actual_keys:
            base = name[: -len(".comfy_quant")]
            raw = self.configs.get(base)
            if raw is None:
                raise KeyError(name)
            tensor = self._cache.get(name)
            if tensor is None:
                tensor = torch.tensor(list(raw), dtype=torch.uint8)
                self._cache[name] = tensor
            return tensor
        return self.source.get_tensor(name)


def _fp8_layers(source, keys):
    """Return quantized layer metadata for an FP8-scaled checkpoint, else None."""
    metadata = source.metadata() or {}
    raw = metadata.get("_quantization_metadata")
    if raw is None:
        return None
    # Native per-tensor descriptors are handled by the core loader.
    if any(key.endswith(".comfy_quant") for key in keys):
        return None
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid Krea 2 quantization metadata in checkpoint.") from exc
    layers = parsed.get("layers") if isinstance(parsed, dict) else None
    if not isinstance(layers, dict) or not layers:
        raise ValueError("Krea 2 quantization metadata has no layers mapping.")
    for name, config in layers.items():
        if not isinstance(name, str) or not name or not isinstance(config, dict):
            raise ValueError("Invalid Krea 2 quantization layer metadata.")
        if config.get("format") != SUPPORTED_FORMAT:
            raise ValueError(f"Unsupported Krea 2 FP8 scaled layer format for {name}: "
                             f"{config.get('format')!r}.")
        if f"{name}.weight" not in keys or f"{name}.weight_scale" not in keys:
            raise ValueError(f"Incomplete Krea 2 FP8 scaled metadata for {name}.")
    return layers


def _load_fp8_transformer(path, device, check, source, keys, layers):
    """Build Krea2Transformer2DModel like the core loader, with synthetic descriptors."""
    from diffusers import Krea2Transformer2DModel

    with torch.device("meta"):
        model = Krea2Transformer2DModel()
    checkpoint = _MetadataCheckpoint(source, keys, layers)
    mapping = krea2_weights.transformer_key_map(keys)
    model.lora_aliases = {
        original.removeprefix("model.diffusion_model.").removesuffix(".weight"): name.removesuffix(".weight")
        for name, original in mapping.items() if name.endswith(".weight")
    }

    def prepare(name, weight, target):
        if name.startswith("transformer_blocks.") and name.endswith(".scale_shift_table"):
            weight = weight.reshape(target.shape)
        return weight

    return qwen_weights.load_weights(
        model, checkpoint, checkpoint.keys(), mapping.get, device, check,
        linear_loader=load_linear, prepare=prepare, fp32_norm=True,
    )


def load_transformer(path, device, check):
    """Load a Krea 2 transformer, supporting metadata-only FP8 scaled checkpoints."""
    with safe_open(path, framework="pt", device="cpu") as source:
        keys = set(source.keys())
        layers = _fp8_layers(source, keys)
        if layers is not None:
            return _load_fp8_transformer(path, device, check, source, keys, layers)
    return krea2_weights.load_transformer(path, device, check)


@contextmanager
def patched_loader(model=None):
    """Temporarily install the metadata-aware loader for Krea 2 sampling only."""
    if model is not None and getattr(model, "family", None) != "krea2":
        yield False
        return
    original = krea2_weights.load_transformer
    krea2_weights.load_transformer = load_transformer
    try:
        yield True
    finally:
        krea2_weights.load_transformer = original
