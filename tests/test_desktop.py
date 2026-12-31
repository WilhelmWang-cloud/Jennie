"""Offline regression checks for both desktop hosts."""

import json
import os
import stat
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

from backend import config, windows
from backend.native import Bridge, LocalKeyStore, SystemKeyStore, default_key_store, desktop_html


class MemoryStore:
    def __init__(self):
        self.secret = ""

    def read(self):
        return self.secret

    def write(self, secret):
        self.secret = secret


class TestProfile(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = MemoryStore()
        self.root = Path(directory.name) / "含 空格"
        for context in (patch.dict(os.environ, {}, clear=True), patch.multiple(
                config, DATA_DIR=config.DATA_DIR, CONFIG_PATH=config.CONFIG_PATH, _key_store=None)):
            context.start()
            self.addCleanup(context.stop)
        config.use_desktop(self.store, self.root)

    def test_private_key_and_rollback(self):
        config.save_config({"api_key": "first-fake-secret"})
        self.assertNotIn("api_key", config.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertNotIn("first-fake-secret", json.dumps(Bridge().request("GET", "/api/config", {})))
        with patch("backend.config.write_json", side_effect=OSError), self.assertRaises(config.SettingsError):
            config.save_config({"api_key": "second-fake-secret"})
        self.assertEqual(self.store.secret, "first-fake-secret")
        config.save_config({"clear_api_key": True})
        self.assertEqual(self.store.secret, "")

    def test_env_credentials_keep_their_destination(self):
        os.environ.update(AI_PROVIDER="openai", AI_API_KEY="env-only", OPENAI_BASE_URL="https://cloud.example/v1",
                          GEMINI_BASE_URL="https://gemini.example", GEMINI_API_KEY="gemini-only")
        cfg = config.load_config()
        self.assertEqual(cfg["base_url"], "https://cloud.example/v1")
        self.assertEqual(cfg["api_key"], "env-only")
        config.save_config({"provider": "ollama"})
        local = config.load_config()
        self.assertEqual(local["api_key"], "")
        self.assertEqual(local["base_url"], "http://127.0.0.1:11434/v1")
        self.assertTrue(config.config_is_ready(local))
        self.assertEqual(self.store.secret, "")
        self.assertNotIn("env-only", config.CONFIG_PATH.read_text(encoding="utf-8"))

    def test_custom_remote_needs_a_key(self):
        cfg = config.save_config({"provider": "custom", "base_url": "https://example.org/v1", "model": "a"})
        self.assertFalse(config.config_is_ready(cfg))
        self.assertTrue(config.public_config(cfg)["requires_api_key"])
        self.assertTrue(config.config_is_ready(config.save_config({"base_url": "http://[::1]:1234/v1"})))
        with self.assertRaises(config.SettingsError):
            config.save_config({"base_url": "http://example.org"})

    def test_provider_is_not_guessed_from_query_or_substring(self):
        self.assertEqual(config.infer_provider("https://api.openai.com.example/v1"), "custom")
        self.assertEqual(config.infer_provider("https://example.org/api.anthropic.com"), "custom")
        self.assertEqual(config.infer_provider("http://localhost:11434/v1"), "ollama")
        self.assertEqual(config.infer_provider("https://api.openai.com/v1"), "openai")

    def test_explicit_endpoint_does_not_inherit_vendor_environment_key(self):
        os.environ["ANTHROPIC_API_KEY"] = "provider-key"
        self.assertEqual(config.load_config()["api_key"], "provider-key")
        config.save_config({"base_url": "https://test.example/v1", "clear_api_key": True})
        self.assertEqual(config.load_config()["api_key"], "")

    def test_unknown_key_origin_and_provider_switch(self):
        self.store.secret = "orphaned"
        self.assertEqual(config.load_config()["api_key"], "")
        config.save_config({"provider": "ollama"})
        self.assertEqual(config.load_config()["api_key"], "")
        self.assertEqual(self.store.secret, "orphaned")
        config.save_config({"provider": "gemini"})
        cfg = config.save_config({"api_key": "assigned"})
        with self.assertRaises(config.SettingsError):
            config.updated_config(cfg, {"provider": "custom", "base_url": cfg["base_url"]})

    def test_older_jennie_profile_keeps_its_key(self):
        self.store.secret = "earlier-version"
        self.root.mkdir()
        config.CONFIG_PATH.write_text(json.dumps({
            "provider": "gemini", "base_url": config.DEFAULT_BASE_URL, "model": "earlier-model",
        }), encoding="utf-8")
        self.assertEqual(config.load_config()["api_key"], self.store.secret)
        config.save_config({"timeout_sec": 45})
        self.assertEqual(config.load_config()["api_key"], "earlier-version")

    def test_native_export_unicode_cancel_and_extension(self):
        window = MagicMock()
        bridge = Bridge()
        bridge._window = window
        destination = self.root / "中文 结果"
        with patch.dict(sys.modules, {"webview": MagicMock()}), patch.object(bridge, "_file_dialog") as dialog:
            dialog.return_value = (str(destination),)
            self.assertTrue(bridge.export_file("结果.md", "中文\n# Note")["ok"])
            self.assertEqual(destination.with_suffix(".md").read_text(encoding="utf-8"), "中文\n# Note")
            dialog.return_value = None
            self.assertTrue(bridge.export_file("结果.json", "{}")["cancelled"])
            self.assertFalse(bridge.export_file("../结果.json", "{}")["ok"])
            dialog.return_value = (str(destination.with_suffix(".exe")),)
            self.assertFalse(bridge.export_file("结果.json", "{}")["ok"])
            self.assertFalse(destination.with_suffix(".exe").exists())

    def test_vault_deletion_cannot_silently_fail(self):
        store = SystemKeyStore.__new__(SystemKeyStore)
        store._service = "Jennie-test"
        store._vault = MagicMock()
        store._vault.delete_password.side_effect = PermissionError
        with self.assertRaises(config.SettingsError):
            store.write("")
        store._vault.delete_password.assert_called_once_with("Jennie-test", "APIKey")

    def test_multi_provider_isolated_key_store_switching(self):
        class MultiMemoryStore:
            def __init__(self):
                self.secrets = {}

            def read(self):
                return self.secrets.get("APIKey", "")

            def write(self, secret):
                if secret:
                    self.secrets["APIKey"] = secret
                else:
                    self.secrets.pop("APIKey", None)

            def read_provider(self, provider):
                return self.secrets.get(f"APIKey:{provider}", "")

            def write_provider(self, provider, secret):
                if secret:
                    self.secrets[f"APIKey:{provider}"] = secret
                else:
                    self.secrets.pop(f"APIKey:{provider}", None)

        store = MultiMemoryStore()
        config.use_desktop(store, self.root)
        config.save_config({"provider": "deepseek", "api_key": "sk-deepseek-1111", "model": "deepseek-chat"})
        config.save_config({"provider": "gemini", "api_key": "AIza-gemini-2222", "model": "gemini-2.5-pro"})
        self.assertNotIn("api_key", config.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertNotIn("sk-deepseek-1111", config.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertNotIn("AIza-gemini-2222", config.CONFIG_PATH.read_text(encoding="utf-8"))

        switched = config.switch_profile("deepseek", "deepseek-reasoner")
        self.assertEqual(switched["provider"], "deepseek")
        self.assertEqual(switched["model"], "deepseek-reasoner")
        self.assertEqual(switched["api_key"], "sk-deepseek-1111")

        back = config.switch_profile("gemini")
        self.assertEqual(back["provider"], "gemini")
        self.assertEqual(back["model"], "gemini-2.5-pro")
        self.assertEqual(back["api_key"], "AIza-gemini-2222")

    def test_local_key_store_0600_multi_provider_and_zero_keychain(self):
        with patch.object(sys, "platform", "darwin"), \
                patch.dict(sys.modules, {"keyring": None, "keyring.backends": None, "keyring.backends.macOS": None}):
            store = default_key_store()
            self.assertIsInstance(store, LocalKeyStore)
            config.use_desktop(store, self.root)

            # Startup, save multiple providers, switch models/providers, and clear keys without touching Keychain.
            initial = config.public_config(config.load_config())
            self.assertEqual(initial["key_storage"], "local_private")

            config.save_config({"provider": "deepseek", "api_key": "sk-deepseek-local", "model": "deepseek-chat"})
            config.save_config({"provider": "openai", "api_key": "sk-openai-local", "model": "gpt-4.1"})

            secret_path = self.root / "secrets.json"
            self.assertTrue(secret_path.is_file())
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(secret_path.stat().st_mode), 0o600)
            config_text = config.CONFIG_PATH.read_text(encoding="utf-8")
            self.assertNotIn("sk-deepseek-local", config_text)
            self.assertNotIn("sk-openai-local", config_text)

            switched = config.switch_profile("deepseek", "deepseek-reasoner")
            self.assertEqual(switched["provider"], "deepseek")
            self.assertEqual(switched["model"], "deepseek-reasoner")
            self.assertEqual(switched["api_key"], "sk-deepseek-local")

            # Failed config.json write rolls back secrets.json cleanly.
            with patch("backend.config.write_json", side_effect=OSError), self.assertRaises(config.SettingsError):
                config.save_config({"api_key": "sk-deepseek-should-rollback"})
            self.assertEqual(config.load_config()["api_key"], "sk-deepseek-local")

            # Clearing all provider keys removes secrets.json cleanly.
            config.save_config({"clear_api_key": True})
            self.assertTrue(secret_path.is_file())
            config.switch_profile("openai")
            config.save_config({"clear_api_key": True})
            self.assertFalse(secret_path.exists())

    def test_appearance_and_windows_profile(self):
        bridge = Bridge()
        self.assertEqual(bridge.appearance()["glass_opacity"], 42)
        bridge.appearance({"theme": "dark", "opaque": True, "glass_opacity": 48})
        self.assertTrue(bridge.appearance()["opaque"])
        self.assertEqual(bridge.appearance()["theme"], "dark")
        self.assertEqual(bridge.appearance()["glass_opacity"], 48)
        bridge.appearance({"theme": "light", "opaque": False, "glass_opacity": 5})
        self.assertEqual(bridge.appearance()["glass_opacity"], 10)
        bridge.appearance({"theme": "system", "opaque": False, "glass_opacity": 120})
        self.assertEqual(bridge.appearance()["glass_opacity"], 95)

        # Verify chunked wallpaper streaming reassembles the exact original file losslessly.
        import base64
        chunks = []
        offset = 0
        while True:
            part = bridge.wallpaper_chunk(offset, 65536)
            self.assertTrue(part["ok"])
            chunks.append(base64.b64decode(part["data"]))
            if part["done"]:
                break
            offset = part["next_offset"]
        self.assertEqual(b"".join(chunks), (config.BASE_DIR / "web" / "assets" / "wallpaper.png").read_bytes())

        with patch.object(sys, "platform", "win32"), patch.dict(os.environ, LOCALAPPDATA=str(self.root)):
            self.assertEqual(config.desktop_directory(), self.root / "Jennie")
            html = desktop_html()
            self.assertIn('data-platform="win32"', html)
            self.assertIn("default-src 'none'", html)
            self.assertLess(len(html.encode("utf-16-le")), 2 * 1024 * 1024)


class TestWindows(unittest.TestCase):
    def test_runtime_per_user_per_machine_and_missing(self):
        registry = MagicMock()
        registry.KEY_READ = 1
        registry.KEY_WOW64_32KEY = 2
        with patch.dict(sys.modules, {"winreg": registry}):
            registry.QueryValueEx.side_effect = [("0.0.0.0", 1), ("142.0.1.3", 1)]
            self.assertEqual(windows.runtime_version(), "142.0.1.3")
            registry.OpenKey.assert_called_with(registry.HKEY_LOCAL_MACHINE, windows.RUNTIME_CLIENT, 0, 3)
            registry.QueryValueEx.side_effect = [("145.1.2.3", 1)]
            self.assertEqual(windows.runtime_version(), "145.1.2.3")
            registry.OpenKey.side_effect = FileNotFoundError
            self.assertEqual(windows.runtime_version(), "")

    @unittest.skipUnless(sys.platform == "win32", "Windows Credential Manager")
    def test_windows_native_credentials(self):
        store = SystemKeyStore("Jennie-test-" + uuid.uuid4().hex)
        self.assertFalse(store.read())
        try:
            store.write("first-test-value")
            self.assertEqual(store.read(), "first-test-value")
            store.write("second-test-value")
            self.assertEqual(store.read(), "second-test-value")
        finally:
            store.write("")
        self.assertFalse(store.read())


if __name__ == "__main__":
    unittest.main()
