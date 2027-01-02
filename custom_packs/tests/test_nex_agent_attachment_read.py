"""PRD-038 follow-up tests: read-only text attachment preview endpoint."""
from __future__ import annotations
import asyncio
import hashlib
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

import media_files  # noqa: E402
from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import attachments  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent.attachments import read_text_attachment  # noqa: E402


def _call_route(method, path):
    path_only = path.split("?", 1)[0]
    found = routes_module.ROUTES.match(method, path_only)
    if found is None:
        raise AssertionError(f"route not found: {method} {path}")
    callback, info = found
    request = Request(path, b"", info, headers={})
    result = callback(request)
    if asyncio.iscoroutine(result):
        result = asyncio.run(result)
    return result.status, json.loads(result.body.decode("utf-8"))


class AttachmentReadTests(unittest.TestCase):
    def test_read_text_attachment_and_route(self):
        with tempfile.TemporaryDirectory() as folder:
            uploads = Path(folder)
            content = "# Notes\nLigne 2 avec accents éàü.\n"
            raw = content.encode("utf-8")
            key = hashlib.sha256(raw).hexdigest() + ".md"
            (uploads / key).write_bytes(raw)
            with mock.patch.object(media_files, "UPLOADS", uploads):
                payload = read_text_attachment(key)
                self.assertEqual(payload["store_key"], key)
                self.assertEqual(payload["content"], content)
                self.assertEqual(payload["size"], len(raw))
                status, body = _call_route("GET", f"/api/nex_agent/attachment?store_key={key}")
                self.assertEqual(status, 200)
                self.assertEqual(body["content"], content)

    def test_invalid_keys_extensions_and_missing_files_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            uploads = Path(folder)
            with mock.patch.object(media_files, "UPLOADS", uploads):
                for key, fragment in (
                    ("", "Invalid file store key"),
                    ("../secret.txt", "Invalid file store key"),
                    ("a" * 64 + ".pdf", "PDF attachments are not supported"),
                    ("a" * 64 + ".exe", "Unsupported text attachment format"),
                    ("a" * 64 + ".txt", "could not be found"),
                ):
                    with self.subTest(key=key):
                        with self.assertRaises(ValueError) as ctx:
                            read_text_attachment(key)
                        self.assertIn(fragment, str(ctx.exception))
                status, body = _call_route("GET", "/api/nex_agent/attachment?store_key=missing.txt")
                self.assertEqual(status, 400)
                self.assertIn("Invalid file store key", body["error"])
                binary_key = "b" * 64 + ".txt"
                (uploads / binary_key).write_bytes(b"\x00binary")
                with self.assertRaises(ValueError) as ctx:
                    read_text_attachment(binary_key)
                self.assertIn("Binary file refused", str(ctx.exception))
                utf_key = "c" * 64 + ".txt"
                (uploads / utf_key).write_bytes(b"\xff\xfe\xfa")
                with self.assertRaises(ValueError) as ctx:
                    read_text_attachment(utf_key)
                self.assertIn("valid UTF-8", str(ctx.exception))

    def test_static_ui_contract_for_document_viewer_and_navigation(self):
        helper = (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "message-attachments.js").read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            "/api/nex_agent/attachment?store_key=",
            '${isImage ? "Image" : "Document"} preview: ${label}',
            "Previous attachment",
            "Next attachment",
            "chevron-left",
            "chevron-right",
            "ArrowLeft",
            "ArrowRight",
            "nxa-attachment-zoom-doc-page",
            "nxa-attachment-zoom-toggle, .nxa-attachment-zoom-close { box-sizing:border-box; width:24px;",
            "toggle.replaceChildren(iconSvg(zoomed ? \"fit\" : \"actual-size\"));",
            "nxa-msg-attachment-doc-placeholder[hidden] { display:none; }",
            "top:-3px; right:-4px;",
            "bar.append(nameEl, navPrev, countEl, navNext, toggle, closeBtn);",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, helper + "\n" + pack_css)
        for name in ("chevron-right.svg", "paperclip.svg", "actual-size.svg", "fit.svg"):
            self.assertTrue((ROOT / "custom_packs" / "nex" / "web" / "assets" / "icons" / name).is_file())
        css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "icons" / "icons.css").read_text(encoding="utf-8")
        self.assertIn(".nxi-chevron-right", css)
        self.assertIn(".nxi-actual-size", css)
        self.assertIn(".nxi-fit", css)
        self.assertIn("from .attachments import read_text_attachment", Path(routes_module.__file__).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
