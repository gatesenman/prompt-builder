import json
import os
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import evaluation_store
from api import Api
from atomic_io import create_backup_zip, extract_backup_zip
from history_store import HistoryStore
from prompts_store import FORMAT, VERSION, PromptStore
from revisions_store import RevisionsStore
from settings_store import load_settings, save_settings


class BackupRestoreTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "profile"
        self.root.mkdir()
        self.archive = self.root.parent / "backup.zip"
        profile = patch.dict(os.environ, {"PROMPTBUILDER_DATA_DIR": str(self.root),
                                         "PROMPTBUILDER_BUILTINS_LIMIT": "4"})
        profile.start()
        self.addCleanup(profile.stop)

    def write_zip(self, entries):
        with zipfile.ZipFile(self.archive, "w") as archive:
            for name, body in entries:
                archive.writestr(name, body)

    def test_roundtrip_through_desktop_api_and_preserves_recovery_copy(self):
        store, revisions, history = PromptStore(), RevisionsStore(), HistoryStore()
        api = Api(store, revisions=revisions, history=history)
        created = store.create("Recovery fixture", "Hello {{name}}")
        pid = created["id"]
        store.update(pid, {"favorite": True, "test_values": {"name": "Ada"},
                           "cases": [{"id": "first", "name": "Case", "values": {"name": "Ada"}}]})
        save_settings({"theme": "light"})
        revisions.add(pid, "Old title", "Old body")
        history.add(pid, created["name"], {"name": "Ada"}, "Hello Ada")
        evaluation_store.save({"id": "run-one", "at": "", "fixture": {"prompt_id": pid},
                               "summary": {}, "results": []})
        (self.root / ".ai_key").write_bytes(b"local key fixture")
        (self.root / "unknown.txt").write_text("leave me", encoding="utf-8")
        test_catalog = {"prompts": [{"id": "online-test", "name": "Online"}]}
        (self.root / "prompt_db.json").write_text(json.dumps(test_catalog), encoding="utf-8")

        with patch.object(api, "_save_dialog", return_value=str(self.archive)):
            result = api.backup_data()
        self.assertTrue(result["ok"], result)
        with zipfile.ZipFile(self.archive) as archive:
            self.assertNotIn(".ai_key", archive.namelist())
            self.assertNotIn("unknown.txt", archive.namelist())
            self.assertIn("prompt_db.json", archive.namelist())
        save_settings({"theme": "dark"})
        history.clear()
        (self.root / "prompt_db.json").unlink()
        (self.root / "evaluations.json").unlink()
        (self.root / "revisions.json").unlink()
        store.delete(pid)
        with patch.object(api, "_open_dialog", return_value=str(self.archive)):
            result = api.restore_data_backup()
        self.assertTrue(result["ok"], result)
        self.assertTrue(store.get(pid)["favorite"])
        self.assertEqual(store.get(pid)["test_values"], {"name": "Ada"})
        self.assertEqual(store.get(pid)["cases"][0]["id"], "first")
        self.assertEqual(load_settings()["theme"], "light")
        self.assertEqual(history.list(prompt_id=pid)[0]["result"], "Hello Ada")
        self.assertEqual(revisions.list(pid)[0]["body"], "Old body")
        self.assertIsNotNone(evaluation_store.get(pid, "run-one"))
        self.assertEqual(json.loads((self.root / "prompt_db.json").read_bytes()), test_catalog)
        self.assertEqual((self.root / "unknown.txt").read_text(encoding="utf-8"), "leave me")
        with zipfile.ZipFile(result["recovery_path"]) as archive:
            self.assertEqual(json.loads(archive.read("settings.json"))["theme"], "dark")

    def test_rejects_damaged_or_foreign_backup_before_changing_any_file(self):
        settings = self.root / "settings.json"
        settings.write_bytes(b'{"theme":"dark"}')
        for prompts in (b"{broken", b'{"prompts":[]}', None):
            with self.subTest(prompts=prompts):
                entries = [("settings.json", b'{"theme":"light"}')]
                if prompts is not None:
                    entries.append(("prompts.json", prompts))
                self.write_zip(entries)
                with self.assertRaises(ValueError):
                    extract_backup_zip(self.archive, self.root, require_library=True)
                self.assertEqual(settings.read_bytes(), b'{"theme":"dark"}')

    def test_rolls_back_if_replacement_fails_midway(self):
        prompts = self.root / "prompts.json"
        settings = self.root / "settings.json"
        old_settings = b'{"theme":"dark"}'
        settings.write_bytes(old_settings)
        recovery_zip = self.root / "recovery" / "before.zip"
        body = json.dumps({"format": FORMAT, "version": VERSION, "prompts": []})
        self.write_zip([("settings.json", b'{"theme":"light"}'), ("prompts.json", body)])
        replace = os.replace

        def locked_file(source, destination):
            if destination == prompts:
                raise PermissionError("file locked")
            return replace(source, destination)

        with patch("atomic_io.os.replace", side_effect=locked_file), self.assertRaises(PermissionError):
            extract_backup_zip(self.archive, self.root, require_library=True, recovery_zip=recovery_zip)
        self.assertEqual(settings.read_bytes(), old_settings)
        self.assertFalse(prompts.exists())
        with zipfile.ZipFile(recovery_zip) as recovery:
            self.assertEqual(recovery.read("settings.json"), old_settings)

    def test_rejects_unsafe_path_and_duplicate_before_overwriting(self):
        settings = self.root / "settings.json"
        settings.write_bytes(b'{"theme":"dark"}')
        body = json.dumps({"format": FORMAT, "version": VERSION, "prompts": []})
        for name in ("../settings.json", "C:/settings.json", "/settings.json", "settings.json"):
            with self.subTest(name=name), warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Duplicate name")
                self.write_zip([("settings.json", b'{"theme":"light"}'),
                                ("prompts.json", body), (name, "{}")])
                with self.assertRaises(ValueError):
                    extract_backup_zip(self.archive, self.root, require_library=True)
                self.assertEqual(settings.read_bytes(), b'{"theme":"dark"}')

    def test_export_and_restore_share_size_limit(self):
        filename = "prompts.json"
        content = " " * (8 * 1024 * 1024) + json.dumps({"format": FORMAT, "version": VERSION, "prompts": []})
        path = self.root / filename
        path.write_text(content, encoding="utf-8")
        create_backup_zip(self.archive, self.root)
        path.unlink()
        self.assertEqual(extract_backup_zip(self.archive, self.root, require_library=True), [filename])
        self.assertEqual(path.read_text(encoding="utf-8"), content)
        original = self.archive.read_bytes()
        with patch("atomic_io.MAX_BACKUP_FILE_BYTES", 10), self.assertRaises(ValueError):
            create_backup_zip(self.archive, self.root)
        self.assertEqual(self.archive.read_bytes(), original)
