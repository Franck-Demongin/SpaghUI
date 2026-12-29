"""Exercise Krea 2 FP8 loading and dispatch on CPU without model downloads."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch
from safetensors import safe_open
from safetensors.torch import save_file

import spaghui_app
from diffusion import krea2_runtime, krea2_weights as weights


class Krea2FP8Tests(unittest.TestCase):
    def setUp(self):
        self.weight = torch.eye(16).to(torch.float8_e4m3fn)
        self.x = torch.arange(16, dtype=torch.bfloat16).reshape(1, 1, 16)

    def load(self, scale=None, *, full_precision=None):
        tensors = {"proj.weight": self.weight}
        if scale is not None:
            tensors["proj.weight_scale"] = scale
        metadata = {}
        if full_precision is not None:
            spec = {"format": "float8_e4m3fn", "full_precision_matrix_mult": full_precision}
            metadata["_quantization_metadata"] = json.dumps({"layers": {"proj": spec}})
        model = torch.nn.Sequential(torch.nn.Linear(16, 16, bias=False, device="meta"))
        with TemporaryDirectory() as folder:
            path = Path(folder) / "tiny.safetensors"
            save_file(tensors, str(path), metadata=metadata)
            with safe_open(path, framework="pt", device="cpu") as source:
                weights._load_fp8(model, source, set(source.keys()), {"0.weight": "proj.weight"},
                                  "cpu", lambda: None)
            # Release the memory map before Windows removes the temporary file.
            model[0].weight = model[0].weight.clone()
            model[0].scale = model[0].scale.clone()
        return model[0]

    def test_packed_weights_and_bf16_scaling(self):
        rows = torch.linspace(0.125, 2, 16)
        for scale, full, accelerated in ((None, None, True), (torch.tensor(0.5), False, True),
                                         (torch.tensor(0.5), True, False), (rows, False, False)):
            with self.subTest(scale=scale, full=full):
                layer = self.load(scale, full_precision=full)
                self.assertEqual(layer.weight.dtype, torch.float8_e4m3fn)
                self.assertEqual(layer.fp8_mm, accelerated)
                expected = self.x if scale is None else (self.x.float() * scale).bfloat16()
                self.assertTrue(torch.equal(layer(self.x), expected))

    def test_missing_or_invalid_scale_is_rejected(self):
        for scale in (None, torch.tensor(float("nan")), torch.tensor(-1.0)):
            with self.subTest(scale=scale), self.assertRaisesRegex(ValueError, "FP8 scale"):
                self.load(scale, full_precision=False)

    def test_unavailable_kernel_falls_back_once_and_preserves_scale(self):
        for error in (ImportError("comfy_kitchen"), NotImplementedError(),
                      RuntimeError("FP8 not supported"), RuntimeError("CUBLAS_STATUS_NOT_SUPPORTED")):
            with self.subTest(error=error):
                layer = self.load(torch.tensor(0.5), full_precision=False)
                with patch.object(layer, "_can_kitchen", side_effect=lambda x: layer.fp8_mm), \
                     patch.object(layer, "_kitchen", side_effect=error) as kernel:
                    for _ in range(2):
                        self.assertTrue(torch.equal(layer(self.x), self.x * 0.5))
                    kernel.assert_called_once()
                    self.assertFalse(layer.fp8_mm)

    def test_kitchen_backend_errors_are_distinguished(self):
        from comfy_kitchen.exceptions import BackendError, NoCapableBackendError

        self.assertTrue(weights._fp8_unavailable(NoCapableBackendError("scaled_mm", {})))
        self.assertFalse(weights._fp8_unavailable(BackendError("kernel execution failed")))

    def test_unexpected_error_is_not_retried_or_cached(self):
        for error in (RuntimeError("unexpected internal error"), TypeError("invalid argument"),
                      RuntimeError("CUDA error: an illegal memory access was encountered"),
                      RuntimeError("CUDA error: unsupported PTX version"),
                      RuntimeError("internal failure\nFP8 not supported"),
                      torch.cuda.OutOfMemoryError("out of memory")):
            with self.subTest(error=error):
                layer = self.load()
                with patch.object(layer, "_can_kitchen", return_value=True), \
                     patch.object(layer, "_kitchen", side_effect=error), \
                     patch.object(weights.F, "linear") as fallback:
                    with self.assertRaises(type(error)) as raised:
                        layer(self.x)
                    self.assertIs(raised.exception, error)
                    self.assertTrue(layer.fp8_mm)
                    fallback.assert_not_called()

    def test_grouped_projections_only_retry_unavailable_kernels(self):
        layer = self.load()
        fusion = krea2_runtime._Fusions()
        for error in (RuntimeError("CUDA error: illegal memory access"), torch.cuda.OutOfMemoryError(),
                      RuntimeError("unexpected internal error"), TypeError("invalid argument")):
            with self.subTest(error=error), patch.object(layer, "_pack", side_effect=error):
                fusion.projections = weights._FP8Projections()
                with self.assertRaises(type(error)) as raised:
                    fusion.project(fusion.projections._project, (layer, layer), self.x)
                self.assertIs(raised.exception, error)
                self.assertIsNotNone(fusion.projections)
        with patch.object(layer, "_pack", side_effect=RuntimeError("FP8 not supported")):
            fusion.projections = weights._FP8Projections()
            self.assertIsNone(fusion.project(fusion.projections._project, (layer, layer), self.x))
            self.assertIsNone(fusion.projections)
