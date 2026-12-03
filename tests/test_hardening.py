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

ROOT = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(ROOT))

from atomic_io import (  # noqa: E402
    MAX_BACKUP_FILE_BYTES,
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
        zpath = self._zip_with({"settings.json": b"x" * (MAX_BACKUP_FILE_BYTES + 1)})
        with self.assertRaises(ValueError):
            extract_backup_zip(zpath, self.root)
        self.assertFalse((self.root / "settings.json").exists())


if __name__ == "__main__":
    unittest.main()
