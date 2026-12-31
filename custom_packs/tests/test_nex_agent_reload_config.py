"""PRD-028 T02 tests: safe atomic settings reload, deferred while a turn is active."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.providers import ProviderConfigError  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "local-openai"

[providers."local-openai"]
kind = "openai-chat"
base_url = "http://127.0.0.1:19000/v1"
default_model = "model-a"
"""

BASALT_SETTINGS = """
[providers]
default = "basalt"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:18081/v1"
directory = "{folder}"
config = "configs/qwen.json"
default_model = "qwen4-stq4"
"""


def _runtime(folder: Path, settings_text=SETTINGS) -> AgentRuntime:
    path = folder / "settings.toml"
    path.write_text(settings_text, encoding="utf-8")
    return AgentRuntime(
        SessionStore(folder / "sessions"), env={},
        settings_path_fn=lambda: path,
        factory_kwargs={"fetch_json": lambda url, **kw: None},
    )


class ReloadConfigTests(unittest.TestCase):
    def test_idle_reload_replaces_factory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = _runtime(root)
            first = rt.factory()
            (root / "settings.toml").write_text(
                SETTINGS.replace("model-a", "model-b"), encoding="utf-8",
            )
            second = rt.factory()
            self.assertIsNot(second, first)
            self.assertEqual(second.catalog.get("local-openai").default_model, "model-b")
            self.assertFalse(rt.settings_reload_pending)

    def test_reload_is_deferred_while_turn_is_active(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = _runtime(root)
            first = rt.factory()
            first.stop = mock.Mock()
            rt._turns["t_active"] = {"status": "running", "provider": "local-openai"}
            (root / "settings.toml").write_text(
                SETTINGS.replace("model-a", "model-b"), encoding="utf-8",
            )
            deferred = rt.factory()
            self.assertIs(deferred, first)
            first.stop.assert_not_called()
            self.assertTrue(rt.settings_reload_pending)
            payload = rt.providers_payload()
            self.assertTrue(payload["settings_reload_pending"])
            first.stop.assert_not_called()
            rt._turns["t_active"]["status"] = "completed"
            reloaded = rt.factory()
            self.assertIsNot(reloaded, first)
            first.stop.assert_called_once()
            self.assertFalse(rt.settings_reload_pending)
            self.assertEqual(reloaded.catalog.get("local-openai").default_model, "model-b")

    def test_invalid_settings_keeps_old_factory_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = _runtime(root)
            first = rt.factory()
            first.stop = mock.Mock()
            (root / "settings.toml").write_text("[providers\nbroken", encoding="utf-8")
            with self.assertRaises(ProviderConfigError):
                rt.factory()
            self.assertIs(rt._factory, first)
            first.stop.assert_not_called()
            (root / "settings.toml").write_text(
                SETTINGS.replace("model-a", "model-c"), encoding="utf-8",
            )
            second = rt.factory()
            self.assertIsNot(second, first)
            self.assertEqual(second.catalog.get("local-openai").default_model, "model-c")

    def test_basalt_config_discovery_change_invalidates_factory_but_totals_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            configs = root / "configs"
            configs.mkdir()
            (configs / "qwen.json").write_text(json.dumps({
                "version": 2,
                "models": [{"model": "../models/qwen.basalt", "alias": "qwen4-stq4"}],
            }), encoding="utf-8")
            rt = _runtime(root, BASALT_SETTINGS.replace("{folder}", str(root)))
            first = rt.factory()
            self.assertIs(rt.factory(), first)
            # A totals file must not trigger a reload loop.
            (configs / "qwen.totals.json").write_text(json.dumps({"requests": 1}), encoding="utf-8")
            self.assertIs(rt.factory(), first)
            # Adding a real Basalt config invalidates the cached factory.
            (configs / "muse.json").write_text(json.dumps({
                "version": 2,
                "models": [{"model": "../models/muse.basalt", "alias": "muse-stq30"}],
            }), encoding="utf-8")
            second = rt.factory()
            self.assertIsNot(second, first)
            (configs / "qwen.totals.json").write_text(json.dumps({"requests": 2}), encoding="utf-8")
            self.assertIs(rt.factory(), second)

    def test_orphaned_session_is_readable_and_fails_explicitly_on_use(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = _runtime(root)
            record = rt.store.new_session(provider="removed-provider", model="m")
            loaded = rt.get_session(record["id"])
            self.assertEqual(loaded["provider"], "removed-provider")
            with self.assertRaises(ProviderConfigError):
                rt.start_turn(record["id"], "hello")
            # Not deleted automatically.
            self.assertEqual(rt.get_session(record["id"])["id"], record["id"])


if __name__ == "__main__":
    unittest.main()
