"""HTTPS checks with no network or changes to the system trust store."""
import ssl
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import HTTPRedirectHandler, HTTPSHandler, OpenerDirector

from spaghui_app import https_client, model_manager, pack_installer, registry_browser, updates


class HttpsTests(unittest.TestCase):
    def test_verified_context(self):
        context = https_client.https_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        if sys.platform == "win32":
            import truststore
            self.assertIsInstance(context, truststore.SSLContext)

    def test_without_truststore_still_verifies_certificates(self):
        with patch.object(https_client, "sys", platform="win32"), patch.dict(sys.modules, truststore=None):
            context = https_client.https_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)

    def test_updates_pass_context_and_propagate_certificate_errors(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(updates, "https_context") as context, \
                patch.object(updates, "urlopen", side_effect=ssl.SSLCertVerificationError) as send:
            release = {"url": "https://github.com/test.zip"}
            cases = [(updates.repository_head, ()), (updates.release_listing, ()),
                     (updates.download_release, (release, Path(tmp) / "test.zip"))]
            for fn, args in cases:
                with self.subTest(fn=fn.__name__), self.assertRaises(ssl.SSLCertVerificationError):
                    fn(*args)
                self.assertIs(send.call_args.kwargs["context"], context.return_value)
            self.assertEqual(send.call_count, 3)

    def test_registry_and_download_handlers(self):
        context = https_client.https_context()
        cases = [
            (registry_browser.download_catalog, (), registry_browser, registry_browser.NoRedirect),
            (registry_browser.download_releases, ({"packs": []},), registry_browser, registry_browser.NoRedirect),
            (pack_installer.open_url, ("https://api.github.com/",), registry_browser, registry_browser.NoRedirect),
            (model_manager.open_download, ("https://github.com/", None), model_manager, model_manager.SafeRedirect),
        ]
        for fn, args, module, redirect in cases:
            with self.subTest(fn=fn.__name__), patch.object(module, "https_context", return_value=context), \
                    patch.object(OpenerDirector, "open", autospec=True, side_effect=ssl.SSLCertVerificationError) as send:
                with self.assertRaises(ssl.SSLCertVerificationError):
                    fn(*args)
                send.assert_called_once()
                handlers = send.call_args.args[0].handlers
                self.assertEqual([type(h) for h in handlers if isinstance(h, HTTPRedirectHandler)], [redirect])
                (tls,) = [h for h in handlers if isinstance(h, HTTPSHandler)]
                self.assertIs(tls._context, context)
                if module is model_manager:
                    self.assertIsInstance(tls, model_manager.PublicHTTPSHandler)
