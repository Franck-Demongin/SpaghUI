"""Unit tests for nex_ksampler and its Krea 2 FP8 scaled loader wrapper."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import torch
from safetensors import safe_open
from safetensors.torch import save_file

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex import NODES, WEB_MODULES  # noqa: E402
from custom_packs.nex.nex_ksampler import NODE, NODE_ID, krea2_fp8, sample  # noqa: E402
from diffusion import krea2_weights  # noqa: E402
from nodes.ksampler import NODE as CORE_KSAMPLER  # noqa: E402


def _write_checkpoint(path, *, comfy=False, metadata=None, layers=None, scale=True):
    layers = layers if layers is not None else {"w": {"format": "float8_e4m3fn"}}
    tensors = {
        "w.weight": torch.zeros((2, 2), dtype=torch.float8_e4m3fn),
        "w.weight_scale": torch.tensor(1.0),
    }
    if not scale:
        del tensors["w.weight_scale"]
    if comfy:
        tensors["w.comfy_quant"] = torch.tensor(list(b'{"format":"float8_e4m3fn"}'), dtype=torch.uint8)
    meta = metadata if metadata is not None else {
        "_quantization_metadata": json.dumps({"layers": layers})
    }
    save_file(tensors, str(path), metadata=meta)
    return path


class Krea2MetadataTests(unittest.TestCase):
    def test_detects_metadata_only_fp8_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _write_checkpoint(Path(folder) / "fp8.safetensors")
            with safe_open(path, framework="pt", device="cpu") as source:
                keys = set(source.keys())
                layers = krea2_fp8._fp8_layers(source, keys)
                self.assertEqual(list(layers), ["w"])
                checkpoint = krea2_fp8._MetadataCheckpoint(source, keys, layers)
                self.assertIn("w.comfy_quant", checkpoint.keys())
                raw = bytes(checkpoint.get_tensor("w.comfy_quant").tolist())
                self.assertEqual(json.loads(raw)["format"], "float8_e4m3fn")
                self.assertEqual(checkpoint.get_tensor("w.weight").dtype, torch.float8_e4m3fn)

    def test_native_comfy_quant_uses_core_loader(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _write_checkpoint(Path(folder) / "int8.safetensors", comfy=True)
            with safe_open(path, framework="pt", device="cpu") as source:
                self.assertIsNone(krea2_fp8._fp8_layers(source, set(source.keys())))

    def test_missing_metadata_returns_none(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _write_checkpoint(Path(folder) / "plain.safetensors", metadata={})
            with safe_open(path, framework="pt", device="cpu") as source:
                self.assertIsNone(krea2_fp8._fp8_layers(source, set(source.keys())))

    def test_invalid_metadata_rejected(self):
        cases = [
            ({"_quantization_metadata": "not json"}, {"w": {"format": "float8_e4m3fn"}}, True),
            ({"_quantization_metadata": json.dumps({"layers": {}})}, None, True),
            ({"_quantization_metadata": json.dumps({"layers": {"w": {"format": "int8_tensorwise"}}})},
             {"w": {"format": "int8_tensorwise"}}, True),
        ]
        for index, (metadata, layers, scale) in enumerate(cases):
            with self.subTest(index=index), tempfile.TemporaryDirectory() as folder:
                path = _write_checkpoint(Path(folder) / "bad.safetensors", metadata=metadata,
                                         layers=layers, scale=scale)
                with safe_open(path, framework="pt", device="cpu") as source:
                    with self.assertRaises(ValueError):
                        krea2_fp8._fp8_layers(source, set(source.keys()))

    def test_missing_weight_scale_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _write_checkpoint(Path(folder) / "incomplete.safetensors", scale=False)
            with safe_open(path, framework="pt", device="cpu") as source:
                with self.assertRaisesRegex(ValueError, "Incomplete"):
                    krea2_fp8._fp8_layers(source, set(source.keys()))


class Krea2LoaderDispatchTests(unittest.TestCase):
    def test_fp8_checkpoint_uses_wrapper(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _write_checkpoint(Path(folder) / "fp8.safetensors")
            with mock.patch.object(krea2_fp8, "_load_fp8_transformer", return_value="wrapped") as wrapped, \
                    mock.patch.object(krea2_weights, "load_transformer", return_value="core") as core:
                result = krea2_fp8.load_transformer(path, "cpu", lambda: None)
        self.assertEqual(result, "wrapped")
        self.assertEqual(wrapped.call_count, 1)
        self.assertEqual(core.call_count, 0)

    def test_native_checkpoint_delegates_to_core(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _write_checkpoint(Path(folder) / "int8.safetensors", comfy=True)
            with mock.patch.object(krea2_weights, "load_transformer", return_value="core") as core:
                result = krea2_fp8.load_transformer(path, "cpu", lambda: None)
        self.assertEqual(result, "core")
        self.assertEqual(core.call_count, 1)

    def test_patch_restored_after_exception(self):
        original = krea2_weights.load_transformer
        with self.assertRaises(RuntimeError):
            with krea2_fp8.patched_loader(SimpleNamespace(family="krea2")):
                self.assertIs(krea2_weights.load_transformer, krea2_fp8.load_transformer)
                raise RuntimeError("boom")
        self.assertIs(krea2_weights.load_transformer, original)

    def test_non_krea2_model_not_patched(self):
        original = krea2_weights.load_transformer
        with krea2_fp8.patched_loader(SimpleNamespace(family="zimage")):
            self.assertIs(krea2_weights.load_transformer, original)


class NexKSamplerTests(unittest.TestCase):
    def test_pack_export_and_schema_match_core(self):
        self.assertIn(NODE_ID, NODES)
        self.assertNotIn(NODE_ID, WEB_MODULES)
        ours, core = NODE.describe(), CORE_KSAMPLER.describe()
        self.assertEqual(ours["ports"], core["ports"])
        self.assertEqual(ours["portTypes"], core["portTypes"])
        self.assertEqual(ours["fields"], core["fields"])
        self.assertEqual(ours["outputs"], core["outputs"])
        self.assertEqual(ours["outputTypes"], core["outputTypes"])
        self.assertEqual(ours["acceptedPortTypes"], core["acceptedPortTypes"])
        self.assertEqual(ours["optionalPorts"], core["optionalPorts"])
        self.assertEqual(NODE.lazy_ports, CORE_KSAMPLER.lazy_ports)
        self.assertTrue(NODE.uses_checkpoint)

    def test_zero_denoise_skips_sampling(self):
        checkpoint = mock.Mock()
        latent = object()
        result = sample(object(), "pos", None, latent, 1, 8, 1, "euler", "simple", 0, checkpoint=checkpoint)
        self.assertIs(result, latent)
        checkpoint.assert_called_once()

    def test_krea2_sampling_patches_then_restores(self):
        seen = {}
        original = krea2_weights.load_transformer

        class Runtime:
            def sample(self, model, positive, negative, latent, seed, cfg, checkpoint, **kwargs):
                seen["patched"] = krea2_weights.load_transformer is krea2_fp8.load_transformer
                seen["negative"] = negative
                seen["kwargs"] = kwargs
                return "latent-out"

        model = SimpleNamespace(family="krea2")
        with mock.patch("custom_packs.nex.nex_ksampler.qwen_runtime", return_value=Runtime()):
            result = sample(model, "pos", lambda: "neg", "lat", 7, 8, 2, "euler", "simple", 1,
                            checkpoint=lambda: None)
        self.assertEqual(result, "latent-out")
        self.assertTrue(seen["patched"])
        self.assertEqual(seen["negative"], "neg")
        self.assertEqual(seen["kwargs"]["steps"], 8)
        self.assertIs(krea2_weights.load_transformer, original)

    def test_non_krea2_sampling_not_patched(self):
        seen = {}
        original = krea2_weights.load_transformer

        class Runtime:
            def sample(self, model, positive, negative, latent, seed, cfg, checkpoint, **kwargs):
                seen["patched"] = krea2_weights.load_transformer is krea2_fp8.load_transformer
                seen["negative"] = negative
                return "out"

        called = []
        model = SimpleNamespace(family="zimage")
        with mock.patch("custom_packs.nex.nex_ksampler.qwen_runtime", return_value=Runtime()):
            sample(model, "pos", lambda: called.append(1), "lat", 7, 8, 1, "euler", "simple", 1,
                   checkpoint=lambda: None)
        self.assertFalse(seen["patched"])
        self.assertIsNone(seen["negative"])
        self.assertEqual(called, [])
        self.assertIs(krea2_weights.load_transformer, original)


if __name__ == "__main__":
    unittest.main()
