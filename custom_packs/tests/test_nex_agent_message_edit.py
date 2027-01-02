"""PRD-035 T02 tests: user entry ids, truncation, atomic edit/regenerate API."""
from __future__ import annotations
import asyncio
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import context_projection  # noqa: E402
from custom_packs.nex.nex_agent import runtime as runtime_module  # noqa: E402
from custom_packs.nex.nex_agent import runtime_support  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    ProviderConfigError,
    load_providers_config,
    resolve_capabilities,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime, MAX_MESSAGE_CHARS  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
"""


def _settings_file(folder: Path) -> Path:
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    return path


class FakeFactory:
    def __init__(self, catalog):
        self.catalog = catalog
        self.vision_disabled = False
        self.invalid_model = False

    def resolve(self, *, provider=None, model=None):
        pid = provider or self.catalog.default
        spec = self.catalog.get(pid)
        mid = (model or "").strip() or spec.default_model or ""
        if not mid:
            raise ProviderConfigError("modèle vide")
        return pid, mid

    def effective_model(self, provider_id, model_id):
        return model_id

    def validate_model(self, provider_id, model_id):
        if self.invalid_model:
            raise ProviderConfigError(f"modèle {model_id!r} non éligible agent")
        return None

    def vision_capable(self, provider_id, model_id):
        return not self.vision_disabled

    def build_session(self, handle, *, provider=None, model=None, system_prompt=None,
                      max_history=20, thinking=None, max_tokens=None, **kwargs):
        pid, mid = self.resolve(provider=provider, model=model)
        spec = self.catalog.get(pid)
        return ChatSession(
            url=spec.chat_url, model=mid, system_prompt=system_prompt,
            max_history=max_history, thinking=thinking, max_tokens=max_tokens,
        )

    def ensure_ready(self, provider_ids, **kwargs):
        return None

    def stream_fn(self, provider_id):
        def run(session, message):
            return iter([])
        return run


class FakeAttachmentFactory:
    def adapt_all(self, descriptors, **kwargs):
        if descriptors is None:
            return []
        if not isinstance(descriptors, list):
            raise ValueError("attachments must be a list of image or text file objects.")
        if len(descriptors) > 4:
            raise ValueError("At most 4 attachments are allowed per message.")
        result = []
        for item in descriptors:
            if not isinstance(item, dict):
                raise ValueError("Each attachment must be an object.")
            if item.get("asset"):
                result.append(SimpleNamespace(
                    kind="image", metadata=dict(item), data_uri="data:image/png;base64,AA==",
                    image=SimpleNamespace(data_uri="data:image/png;base64,AA=="),
                    context_text="",
                ))
            elif item.get("store_key") or item.get("kind") == "text":
                label = str(item.get("label") or "")
                key = str(item.get("store_key") or "")
                if label.lower().endswith(".pdf") or key.lower().endswith(".pdf"):
                    raise ValueError("PDF attachments are not supported in v1.")
                result.append(SimpleNamespace(
                    kind="text", metadata=dict(item), data_uri=None,
                    context_text=f"[Attached text file: {item.get('label') or 'file'}]",
                ))
            else:
                raise ValueError(
                    "Unsupported attachment descriptor; expected an image {asset, label?} "
                    "or a text file {store_key, label}."
                )
        return result


def _call_route(method, path, body=None):
    path_only = path.split("?", 1)[0]
    found = routes_module.ROUTES.match(method, path_only)
    if found is None:
        raise AssertionError(f"route not found: {method} {path}")
    callback, info = found
    raw = json.dumps(body).encode("utf-8") if body is not None else b""
    request = Request(path, raw, info, headers={})
    result = callback(request)
    if asyncio.iscoroutine(result):
        result = asyncio.run(result)
    return result.status, json.loads(result.body.decode("utf-8"))


class MessageEditTests(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(runtime_support, "attachment_factory", return_value=FakeAttachmentFactory())
        patcher.start()
        self.addCleanup(patcher.stop)

    def _runtime(self, folder: Path, *, runner_mode: str = "ok") -> AgentRuntime:
        catalog = load_providers_config(_settings_file(folder))
        factory = FakeFactory(catalog)
        store = SessionStore(folder / "sessions")
        rt = AgentRuntime(store, env={}, settings_path_fn=lambda: folder / "settings.toml")
        rt.factory = lambda: factory
        rt.fake_factory = factory

        def runner(turn, fake_factory, provider_id, chat, record, message, cancel,
                   registry, filesystem, atelier_spec):
            if runner_mode == "raise":
                raise RuntimeError("start failed")
            if runner_mode == "error":
                turn["status"] = "error"
                turn["error"] = "generation failed"
                return
            store.append_message(record, "assistant", f"Réponse à {message}")
            turn["status"] = "completed"
            store.save(record)

        rt._turn_runner = runner
        return rt

    def _seed_session(self, rt: AgentRuntime, *, atelier: str = "chat"):
        record = rt.new_session(provider="ollama", model="qwen3:8b",
                                atelier=atelier, title="Titre conservé")
        u1 = rt.store.append_message(record, "user", "Question 1",
                                     attachments=[{"label": "note.txt", "store_key": "k1", "kind": "text"}])
        rt.store.append_message(record, "assistant", "Réponse 1")
        c_before = rt.store.append_compaction(
            record, summary="Résumé avant", first_kept_entry_id="x",
            tokens_before=100, tokens_after_est=40,
        )
        u2 = rt.store.append_message(record, "user", "Question 2")
        rt.store.append_message(record, "assistant", "Réponse 2")
        rt.store.append_compaction(
            record, summary="Résumé après", first_kept_entry_id="y",
            tokens_before=100, tokens_after_est=30,
        )
        rt.store.save(record)
        return record, {"u1": u1, "u2": u2, "compaction_before": c_before}

    def test_display_messages_expose_additive_entry_id_for_user(self):
        entries = [
            {"id": "u1", "type": "message", "role": "user", "content": "Q1"},
            {"id": "a1", "type": "message", "role": "assistant", "content": "R1"},
            {"id": "u2", "type": "message", "role": "user", "content": "Q2"},
        ]
        messages = context_projection.derive_display_messages(entries)
        self.assertEqual(messages[0]["entry_id"], "u1")
        self.assertEqual(messages[2]["entry_id"], "u2")
        self.assertNotIn("entry_id", messages[1])

    def test_truncate_from_entry_removes_target_and_following_entries(self):
        record = {"entries": [
            {"id": "u1", "type": "message", "role": "user", "content": "Q1"},
            {"id": "c1", "type": "compaction", "summary": "before"},
            {"id": "u2", "type": "message", "role": "user", "content": "Q2"},
            {"id": "a2", "type": "message", "role": "assistant", "content": "R2"},
            {"id": "c2", "type": "compaction", "summary": "after"},
        ]}
        target = copy.deepcopy(record)
        result = SessionStore.truncate_from_entry(target, "u2")
        self.assertEqual(result["removed"], 3)
        self.assertEqual([e["id"] for e in target["entries"]], ["u1", "c1"])
        target = copy.deepcopy(record)
        result = SessionStore.truncate_from_entry(target, "u1")
        self.assertEqual(result["removed"], 5)
        self.assertEqual(target["entries"], [])
        with self.assertRaises(ValueError):
            SessionStore.truncate_from_entry(copy.deepcopy(record), "a2")
        with self.assertRaises(ValueError):
            SessionStore.truncate_from_entry(copy.deepcopy(record), "missing")
        with self.assertRaises(ValueError):
            SessionStore.truncate_from_entry(copy.deepcopy(record), "")
        with self.assertRaises(ValueError):
            SessionStore.truncate_from_entry(copy.deepcopy(record), "c2")

    def test_edit_truncates_regenerates_preserves_title_attachments_and_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            target_attachments = copy.deepcopy(record["entries"][0]["attachments"])
            result = rt.edit_user_message(
                record["id"], ids["u1"], "Question 1 modifiée", atelier="chat",
            )
            self.assertIn("session", result)
            self.assertIn("turn", result)
            self.assertEqual(result["turn"]["status"], "completed")
            session = result["session"]
            self.assertEqual(session["title"], "Titre conservé")
            self.assertEqual([m["content"] for m in session["messages"]], ["Question 1 modifiée"])
            self.assertEqual(session["messages"][0]["attachments"], target_attachments)
            self.assertNotEqual(session["messages"][0]["entry_id"], ids["u1"])
            self.assertEqual(session["compactions"], [])
            disk = rt.get_session(record["id"], "chat")
            self.assertEqual([m["content"] for m in disk["messages"]],
                             ["Question 1 modifiée", "Réponse à Question 1 modifiée"])
            edit_audit = [item for item in disk["audit"] if item.get("kind") == "edit_message"]
            self.assertEqual(len(edit_audit), 1)
            self.assertEqual(edit_audit[0]["entry_id"], ids["u1"])
            self.assertEqual(edit_audit[0]["removed_entries"], 6)
            self.assertEqual(edit_audit[0]["atelier"], "chat")
            listed = {item["id"]: item for item in rt.list_sessions("chat")}
            self.assertEqual(listed[record["id"]]["message_count"], 2)

    def test_edit_middle_keeps_earlier_history_and_compactions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            result = rt.edit_user_message(record["id"], ids["u2"], "Question 2 modifiée", atelier="chat")
            contents = [m["content"] for m in result["session"]["messages"]]
            self.assertEqual(contents, ["Question 1", "Réponse 1", "Question 2 modifiée"])
            # Compaction before u2 is kept; compaction after u2 is removed.
            self.assertEqual([c["summary"] for c in result["session"]["compactions"]], ["Résumé avant"])

    def test_validation_errors_leave_session_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            before = copy.deepcopy(rt.store.require(record["id"], "chat"))
            assistant_id = next(e["id"] for e in before["entries"] if e.get("role") == "assistant")
            assistant_entry = next(e for e in before["entries"] if e["id"] == assistant_id)
            attachment_entry = copy.deepcopy(before["entries"][0])
            cases = [
                (ids["u1"], "", "Message is required."),
                (ids["u1"], "   ", "Message is required."),
                (ids["u1"], "x" * (MAX_MESSAGE_CHARS + 1), "limited"),
                ("missing", "ok", "not found"),
                (assistant_id, "ok", "Only user messages"),
                (next(e["id"] for e in before["entries"] if e.get("type") == "compaction"), "ok", "Only user messages"),
            ]
            for entry_id, message, fragment in cases:
                with self.subTest(entry_id=entry_id, message=str(message)[:12], fragment=fragment):
                    with self.assertRaises(ValueError) as ctx:
                        rt.edit_user_message(record["id"], entry_id, message, atelier="chat")
                    self.assertIn(fragment, str(ctx.exception))
                    current = rt.store.require(record["id"], "chat")
                    self.assertEqual(current["entries"], before["entries"])
            # Invalid provider/model/vision validations also leave history untouched.
            rt.fake_factory.invalid_model = True
            with self.assertRaises(ProviderConfigError):
                rt.edit_user_message(record["id"], ids["u1"], "ok", atelier="chat")
            rt.fake_factory.invalid_model = False
            rt.fake_factory.vision_disabled = True
            record_image = rt.new_session(provider="ollama", model="qwen3:8b", atelier="chat")
            image_user = rt.store.append_message(record_image, "user", "Image",
                                                 attachments=[{"asset": "a" * 64, "label": "img.png"}])
            rt.store.save(record_image)
            with self.assertRaises(ValueError) as ctx:
                rt.edit_user_message(record_image["id"], image_user, "Image modifiée", atelier="chat")
            self.assertIn("does not support vision", str(ctx.exception))
            self.assertEqual(rt.get_session(record_image["id"], "chat")["entries"][0]["content"], "Image")
            # Active turn guard.
            rt.fake_factory.vision_disabled = False
            rt._turns["t_active"] = {"session_id": record["id"], "atelier": "chat", "status": "running"}
            with self.assertRaises(ValueError) as ctx:
                rt.edit_user_message(record["id"], ids["u1"], "ok", atelier="chat")
            self.assertIn("turn is active", str(ctx.exception))
            rt._turns.pop("t_active")
            # Wrong atelier cannot edit.
            with self.assertRaises(ValueError):
                rt.edit_user_message(record["id"], ids["u1"], "ok", atelier="code")
            # Sanity: attachment seed helper used to build the vision fixture above.
            self.assertEqual(attachment_entry["role"], "user")
            self.assertEqual(ids["u1"], before["entries"][0]["id"])

    def test_start_failure_rolls_back_and_generation_error_keeps_edit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root, runner_mode="raise")
            record, ids = self._seed_session(rt)
            before = copy.deepcopy(rt.store.require(record["id"], "chat"))
            with self.assertRaises(RuntimeError):
                rt.edit_user_message(record["id"], ids["u1"], "Rollback", atelier="chat")
            after = rt.store.require(record["id"], "chat")
            self.assertEqual(after["entries"], before["entries"])
            self.assertEqual(after["title"], before["title"])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root, runner_mode="error")
            record, ids = self._seed_session(rt)
            result = rt.edit_user_message(record["id"], ids["u1"], "Échec génération", atelier="chat")
            self.assertEqual(result["turn"]["status"], "error")
            disk = rt.get_session(record["id"], "chat")
            self.assertEqual([m["content"] for m in disk["messages"]], ["Échec génération"])
            self.assertEqual(disk["messages"][0]["attachments"][0]["store_key"], "k1")

    def test_edit_attachments_add_mix_remove_and_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            provided = [
                {"asset": "a" * 64, "label": "new.png"},
                {"store_key": "k2", "label": "notes.md"},
            ]
            result = rt.edit_user_message(
                record["id"], ids["u1"], "Avec nouvelles pièces", atelier="chat",
                attachments=provided,
            )
            session = result["session"]
            self.assertEqual(session["title"], "Titre conservé")
            self.assertEqual(session["messages"][0]["attachments"], provided)
            disk = rt.get_session(record["id"], "chat")
            self.assertEqual(disk["entries"][0]["attachments"], provided)
            self.assertEqual(disk["entries"][1]["content"], "Réponse à Avec nouvelles pièces")
            self.assertEqual(
                [item for item in disk["audit"] if item.get("kind") == "edit_message"][0]["removed_entries"],
                6,
            )
            # Empty list removes every attachment from the edited user message.
            removed = rt.edit_user_message(
                record["id"], disk["entries"][0]["id"], "Sans pièces", atelier="chat",
                attachments=[],
            )
            self.assertNotIn("attachments", removed["session"]["messages"][0])

    def test_edit_attachments_validation_leaves_session_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            before = copy.deepcopy(rt.store.require(record["id"], "chat"))
            invalid_cases = [
                ("not-a-list", "attachments must be a list"),
                ([{"store_key": f"k{i}", "label": f"f{i}.txt"} for i in range(5)], "At most 4"),
                ([{"bad": True}], "Unsupported attachment descriptor"),
                ([{"store_key": "a" * 64 + ".pdf", "label": "doc.pdf"}], "PDF"),
            ]
            for value, fragment in invalid_cases:
                with self.subTest(fragment=fragment):
                    with self.assertRaises(ValueError) as ctx:
                        rt.edit_user_message(
                            record["id"], ids["u1"], "Invalide", atelier="chat",
                            attachments=value,
                        )
                    self.assertIn(fragment, str(ctx.exception))
                    current = rt.store.require(record["id"], "chat")
                    self.assertEqual(current["entries"], before["entries"])
            # Real attachment factory validation (max 4 / PDF / unsupported).
            from custom_packs.nex.nex_agent import attachments as attachments_module
            real_factory = attachments_module.attachment_factory()
            with mock.patch.object(runtime_support, "attachment_factory", return_value=real_factory):
                for value, fragment in (
                    ([{"store_key": "a" * 64 + ".pdf", "label": "doc.pdf"}], "PDF"),
                    ([{"bad": True}], "Unsupported attachment descriptor"),
                    ([{"store_key": f"{i:064x}.txt", "label": f"f{i}.txt"} for i in range(5)], "At most 4"),
                ):
                    with self.subTest(real_fragment=fragment):
                        with self.assertRaises(ValueError) as ctx:
                            rt.edit_user_message(
                                record["id"], ids["u1"], "Invalide", atelier="chat",
                                attachments=value,
                            )
                        self.assertIn(fragment, str(ctx.exception))
                        self.assertEqual(
                            rt.store.require(record["id"], "chat")["entries"],
                            before["entries"],
                        )

    def test_edit_attachments_vision_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            before = copy.deepcopy(rt.store.require(record["id"], "chat"))
            rt.fake_factory.vision_disabled = True
            with self.assertRaises(ValueError) as ctx:
                rt.edit_user_message(
                    record["id"], ids["u1"], "Image refusée", atelier="chat",
                    attachments=[{"asset": "b" * 64, "label": "new.png"}],
                )
            self.assertIn("does not support vision", str(ctx.exception))
            self.assertEqual(rt.store.require(record["id"], "chat")["entries"], before["entries"])
            # Text-only replacement or removal works without vision.
            result = rt.edit_user_message(
                record["id"], ids["u1"], "Texte sans vision", atelier="chat",
                attachments=[{"store_key": "k3", "label": "note.md"}],
            )
            self.assertEqual(
                result["session"]["messages"][0]["attachments"],
                [{"store_key": "k3", "label": "note.md"}],
            )
            result = rt.edit_user_message(
                record["id"], result["session"]["messages"][0]["entry_id"],
                "Sans image sans vision", atelier="chat", attachments=[],
            )
            self.assertNotIn("attachments", result["session"]["messages"][0])

    def test_edit_attachments_rollback_and_generation_error(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root, runner_mode="raise")
            record, ids = self._seed_session(rt)
            before = copy.deepcopy(rt.store.require(record["id"], "chat"))
            with self.assertRaises(RuntimeError):
                rt.edit_user_message(
                    record["id"], ids["u1"], "Rollback pièces", atelier="chat",
                    attachments=[{"store_key": "k9", "label": "new.txt"}],
                )
            after = rt.store.require(record["id"], "chat")
            self.assertEqual(after["entries"], before["entries"])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root, runner_mode="error")
            record, ids = self._seed_session(rt)
            provided = [{"asset": "c" * 64, "label": "kept.png"}]
            result = rt.edit_user_message(
                record["id"], ids["u1"], "Erreur avec pièces", atelier="chat",
                attachments=provided,
            )
            self.assertEqual(result["turn"]["status"], "error")
            disk = rt.get_session(record["id"], "chat")
            self.assertEqual(disk["messages"][0]["attachments"], provided)

    def test_edit_route_forwards_optional_attachments(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                provided = [{"store_key": "k5", "label": "via-route.md"}]
                status, payload = _call_route("POST", "/api/nex_agent/chat/session/edit", {
                    "session_id": record["id"], "entry_id": ids["u1"],
                    "message": "Route pièces", "attachments": provided,
                })
                self.assertEqual(status, 200, payload)
                self.assertEqual(payload["session"]["messages"][0]["attachments"], provided)
                # Omitted field preserves current attachments (PRD-035 compatibility).
                status, payload = _call_route("POST", "/api/nex_agent/chat/session/edit", {
                    "session_id": record["id"],
                    "entry_id": payload["session"]["messages"][0]["entry_id"],
                    "message": "Route conserve",
                })
                self.assertEqual(status, 200, payload)
                self.assertEqual(payload["session"]["messages"][0]["attachments"], provided)
                # Explicit empty list removes attachments.
                status, payload = _call_route("POST", "/api/nex_agent/chat/session/edit", {
                    "session_id": record["id"],
                    "entry_id": payload["session"]["messages"][0]["entry_id"],
                    "message": "Route vide", "attachments": [],
                })
                self.assertEqual(status, 200, payload)
                self.assertNotIn("attachments", payload["session"]["messages"][0])
                # Invalid attachments return 400 without mutating history.
                before = copy.deepcopy(rt.store.require(record["id"], "chat")["entries"])
                status, error = _call_route("POST", "/api/nex_agent/chat/session/edit", {
                    "session_id": record["id"],
                    "entry_id": payload["session"]["messages"][0]["entry_id"],
                    "message": "Route invalide", "attachments": [{"bad": True}],
                })
                self.assertEqual(status, 400)
                self.assertIn("Unsupported attachment descriptor", error["error"])
                self.assertEqual(rt.store.require(record["id"], "chat")["entries"], before)

    def test_edit_route_scoped_generic_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record, ids = self._seed_session(rt)
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, payload = _call_route("POST", "/api/nex_agent/chat/session/edit", {
                    "session_id": record["id"], "entry_id": ids["u1"], "message": "Via route",
                })
                self.assertEqual(status, 200)
                self.assertEqual(payload["session"]["messages"][0]["content"], "Via route")
                self.assertIn("turn_id", payload["turn"])
                status, error = _call_route("POST", "/api/nex_agent/chat/session/edit", {
                    "session_id": record["id"], "entry_id": "missing", "message": "x",
                })
                self.assertEqual(status, 400)
                self.assertIn("not found", error["error"])
                status, error = _call_route("POST", "/api/nex_agent/code/session/edit", {
                    "session_id": record["id"], "entry_id": ids["u1"], "message": "x",
                })
                self.assertEqual(status, 400)
                self.assertIn("not found", error["error"])


if __name__ == "__main__":
    unittest.main()
