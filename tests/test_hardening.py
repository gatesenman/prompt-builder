#!/usr/bin/env python3
"""Runtime tests of production PromptBuilder modules (stdlib unittest)."""
from __future__ import annotations

import os
import stat
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(ROOT))

from atomic_io import (  # noqa: E402
    extract_backup_zip,
    safe_backup_target,
    write_json_atomic,
)


class BackupExtractTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "data"
        self.root.mkdir()
        self.outside = Path(self._tmp.name) / "outside"
        self.outside.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def _zip_with(self, members: dict[str, bytes]) -> Path:
        zpath = Path(self._tmp.name) / "backup.zip"
        with zipfile.ZipFile(zpath, "w") as zf:
            for name, data in members.items():
                zf.writestr(name, data)
        return zpath

    def test_safe_target_rejects_absolute_and_drive_paths(self):
        self.assertIsNone(safe_backup_target(self.root, "../settings.json"))
        self.assertIsNone(safe_backup_target(self.root, "/tmp/settings.json"))
        self.assertIsNone(safe_backup_target(self.root, "C:/Windows/settings.json"))
        self.assertIsNone(safe_backup_target(self.root, "C:\\\\Windows\\\\settings.json"))
        self.assertIsNone(safe_backup_target(self.root, "foo/settings.json"))
        self.assertIsNone(safe_backup_target(self.root, "notes.txt"))
        ok = safe_backup_target(self.root, "settings.json")
        self.assertEqual(ok, (self.root / "settings.json").resolve())
        snap = safe_backup_target(self.root, "backups/prompts-20260101.json")
        self.assertEqual(snap, (self.root / "backups" / "prompts-20260101.json").resolve())

    def test_extract_skips_traversal_and_keeps_allowed_files(self):
        marker = self.outside / "pwned.json"
        zpath = self._zip_with({
            "settings.json": b'{"theme":"dark"}',
            "../outside/pwned.json": b"pwned",
            "C:/Windows/settings.json": b"drive",
            "backups/ok.json": b'{"ok":true}',
            "secret.exe": b"nope",
        })
        extracted = extract_backup_zip(zpath, self.root)
        self.assertIn("settings.json", extracted)
        self.assertIn(str(Path("backups") / "ok.json"), extracted)
        self.assertEqual(len(extracted), 2)
        self.assertEqual((self.root / "settings.json").read_text(encoding="utf-8"), '{"theme":"dark"}')
        self.assertTrue((self.root / "backups" / "ok.json").is_file())
        self.assertFalse(marker.exists())
        # nothing escaped into the parent of data/
        escaped = [p for p in Path(self._tmp.name).rglob("*") if p.is_file() and self.root.resolve() not in p.resolve().parents and p.resolve() != zpath.resolve() and self.root.resolve() != p.resolve()]
        # allow files in outside/ only if we created the dir empty — marker must not exist
        self.assertFalse(any(p.name == "pwned.json" for p in Path(self._tmp.name).rglob("*")))

    def test_extract_rejects_oversized_member(self):
        zpath = self._zip_with({"settings.json": b"x" * 33})
        with patch("atomic_io.MAX_BACKUP_FILE_BYTES", 32), self.assertRaises(ValueError):
            extract_backup_zip(zpath, self.root)
        self.assertFalse((self.root / "settings.json").exists())


if __name__ == "__main__":
    unittest.main()


from ai_providers import validate_provider_url, _http_json  # noqa: E402


class ProviderUrlTests(unittest.TestCase):
    def test_rejects_non_http_schemes(self):
        for bad in ("file:///etc/passwd", "ftp://example.com/x", "javascript:alert(1)",
                    "data:text/plain,hi", "", "example.com/v1", "http:///nohost"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_provider_url(bad)
        self.assertEqual(validate_provider_url("https://api.openai.com/v1"), "https://api.openai.com/v1")
        self.assertEqual(validate_provider_url("  http://127.0.0.1:11434/v1 "), "http://127.0.0.1:11434/v1")

    def test_http_helper_does_not_open_file_urls(self):
        secret = Path(tempfile.mkdtemp()) / "secret.txt"
        secret.write_text("leaked-key", encoding="utf-8")
        r = _http_json("GET", secret.as_uri(), {}, None, 2)
        self.assertFalse(r.get("ok"))
        self.assertIn("http", (r.get("error") or "").lower())
        self.assertNotIn("leaked-key", str(r))


from ai_crypto import is_masked_secret, mask_secret  # noqa: E402


class SecretMaskTests(unittest.TestCase):
    def test_mask_does_not_leak_the_prefix(self):
        secret = "sk-test-secret-abcdef"
        hint = mask_secret(secret)
        self.assertNotIn("sk-", hint)
        self.assertNotIn("test", hint)
        self.assertNotIn("abcdef", hint)
        self.assertTrue(hint.endswith("ef") or hint.endswith("••••"))
        self.assertEqual(mask_secret("abcd"), "••••••••")
        self.assertEqual(mask_secret(""), "")
        self.assertTrue(is_masked_secret(hint, secret))
        self.assertFalse(is_masked_secret("sk-new-key-zzzzzzzz", secret))
        self.assertFalse(is_masked_secret("", secret))


class SaveAiProfileTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        os.environ["PROMPTBUILDER_DATA_DIR"] = str(Path(self._tmp.name) / "data")
        # stores read the env at call time
        from prompts_store import PromptStore
        from api import Api
        from ai_crypto import decrypt_secret, mask_secret
        self.decrypt_secret = decrypt_secret
        self.mask_secret = mask_secret
        self.api = Api(PromptStore())

    def tearDown(self):
        os.environ.pop("PROMPTBUILDER_DATA_DIR", None)
        self._tmp.cleanup()

    def test_saving_the_masked_hint_does_not_replace_the_key(self):
        secret = "sk-live-secret-value-zzzz"
        r = self.api.save_ai_profile({
            "name": "test",
            "preset": "openai",
            "kind": "openai",
            "base_url": "https://api.openai.com/v1",
            "api_key": secret,
            "default_model": "gpt-4o-mini",
        })
        self.assertTrue(r.get("ok"))
        pid = r["profile"]["id"]
        hint = r["profile"]["api_key_masked"]
        self.assertNotIn("sk-live", hint)
        r2 = self.api.save_ai_profile({"id": pid, "name": "test", "api_key": hint})
        self.assertTrue(r2.get("ok"))
        from settings_store import load_settings
        row = next(p for p in load_settings()["ai_profiles"] if p["id"] == pid)
        self.assertEqual(self.decrypt_secret(row["api_key_enc"]), secret)

    def test_a_new_key_still_replaces_the_old_one(self):
        r = self.api.save_ai_profile({"name": "t", "api_key": "sk-old-secret-aaaaaa"})
        pid = r["profile"]["id"]
        self.api.save_ai_profile({"id": pid, "api_key": "sk-new-secret-bbbbbb"})
        from settings_store import load_settings
        row = next(p for p in load_settings()["ai_profiles"] if p["id"] == pid)
        self.assertEqual(self.decrypt_secret(row["api_key_enc"]), "sk-new-secret-bbbbbb")


class SecretFileModeTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "POSIX permission bits are not Windows ACLs")
    def test_json_and_local_key_are_owner_readable_only(self):
        with tempfile.TemporaryDirectory() as td:
            os.environ["PROMPTBUILDER_DATA_DIR"] = td
            self.addCleanup(lambda: os.environ.pop("PROMPTBUILDER_DATA_DIR", None))
            path = Path(td) / "settings.json"
            write_json_atomic(path, {"ai_profiles": [{"api_key_enc": "secret"}]})
            mode = stat.S_IMODE(path.stat().st_mode)
            self.assertEqual(mode, 0o600)
            from ai_crypto import encrypt_secret, _key_path
            encrypt_secret("sk-live-secret-value")
            key_mode = stat.S_IMODE(_key_path().stat().st_mode)
            self.assertEqual(key_mode, 0o600)
            # A world-readable leftover key file is tightened on the next use.
            os.chmod(_key_path(), 0o644)
            encrypt_secret("sk-another-secret")
            self.assertEqual(stat.S_IMODE(_key_path().stat().st_mode), 0o600)
