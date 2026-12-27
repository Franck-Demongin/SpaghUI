"""Check opt-in MOSS sampling without downloading checkpoints or using CUDA."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import torch

import spaghui_app
from diffusion.convrot import ConvRotLinear
from diffusion.loader import loader
from diffusion.values import QwenCheckpoint
from nodes.image_models import moss_fast
from nodes.image_models.vendor.moss import _Block, _rotate


class MossTests(unittest.TestCase):
    def test_fast_setting_is_opt_in_and_does_not_change_checkpoint_identity(self):
        node = loader("Load", "diffusion_model", "Model", "")
        for kind in ("text_encoder", "vae"):
            self.assertNotIn("moss_fast", loader("Load", kind, kind, "").fields)
        item = QwenCheckpoint("diffusion_model", Path("moss.safetensors"), (1, 2), 0, 0)
        with patch.object(QwenCheckpoint, "from_path", return_value=item):
            self.assertFalse(node.process({}, None, None)["out"].moss_fast)
            fast = node.process({"moss_fast": True}, None, None)["out"]
            self.assertTrue(fast.moss_fast)
            self.assertEqual(fast.identity, item.identity)
            self.assertFalse(node.process({"moss_fast": False}, None, None)["out"].moss_fast)

    def test_split_half_rotation(self):
        rope = torch.randn(1, 7, 8)
        x = torch.randn(1, 7, 2, 8)
        freqs = moss_fast.FastBlocks.rotary(rope)
        pairs = x.transpose(1, 2).unflatten(-1, (2, 4)).transpose(-1, -2)
        rotated = (freqs @ pairs.unsqueeze(-1)).squeeze(-1)
        result = rotated.transpose(-1, -2).flatten(-2).transpose(1, 2)
        torch.testing.assert_close(result, _rotate(x, rope))

    @torch.inference_mode()
    def test_fallback_and_hook_safety(self):
        block = _Block(16, 16, 2).eval()
        model = SimpleNamespace(training=False, layers=[block])
        self.assertIsNone(moss_fast.select(model, "cpu"))
        self.assertFalse(moss_fast._compatible(block))
        for name, old in list(block.proj.items()):
            w = torch.zeros_like(old.weight, dtype=torch.int8)
            layer = ConvRotLinear(w, torch.ones(w.shape[0]), None, 16)
            layer.compute_dtype = torch.bfloat16
            block.proj[name] = layer.eval()
        self.assertTrue(moss_fast._compatible(block))
        handle = block.proj["q"].register_forward_hook(lambda *_: None)
        self.addCleanup(handle.remove)
        self.assertFalse(moss_fast._compatible(block))

    @torch.inference_mode()
    def test_fused_block_packing_matches_reference_with_float_kernels(self):
        # Validate layout, gating and residuals independently of CUDA rounding.
        from nodes.image_models.vendor.moss import _situ
        block = _Block(16, 32, 2).eval()
        for layer in block.proj.values():
            layer.scale = torch.ones(layer.out_features, 1)
            layer.group_size = 16

        def linear(x, weight, scale, *, input_act=None, **options):
            if input_act:
                self.assertEqual(input_act, "situ")
                x = _situ(*x.chunk(2, -1))
            return torch.nn.functional.linear(x, weight * scale)

        def normalize_rotate(q, k, freqs, q_weight, k_weight, epsilon):
            def apply(value, weight):
                x = value * torch.rsqrt(value.square().mean(-1, keepdim=True) + epsilon) * weight
                pairs = x.unflatten(-1, (2, 4)).transpose(-1, -2)
                rotated = (freqs @ pairs.unsqueeze(-1)).squeeze(-1)
                return rotated.transpose(-1, -2).flatten(-2)
            return apply(q, q_weight), apply(k, k_weight)

        fast = moss_fast.FastBlocks(SimpleNamespace(
            int8_linear=linear, rms_rope_split_half=normalize_rotate,
            int8_attention=torch.nn.functional.scaled_dot_product_attention))
        x, rope, mod = torch.randn(1, 7, 16), torch.randn(1, 7, 8), torch.randn(1, 6, 16)
        expected = block(x, rope, mod)
        result = block(x, fast.rotary(rope), mod, fast=fast)
        torch.testing.assert_close(result, expected, rtol=1e-4, atol=1e-5)

    @torch.inference_mode()
    def test_switching_back_preserves_standard_output(self):
        block = _Block(16, 16, 2).eval()
        x, rope, mod = torch.randn(1, 7, 16), torch.randn(1, 7, 8), torch.randn(1, 6, 16)
        baseline = block(x, rope, mod)
        result = block(x, rope, mod, fast=lambda layer, value, *_: value)
        self.assertIs(result, x)
        self.assertTrue(torch.equal(block(x, rope, mod), baseline))
