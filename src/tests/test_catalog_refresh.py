import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import library_model
from paths import prompt_db_path
from prompt_catalog import _build_from_csv_bytes, apply_remote_update
from prompts_store import PromptStore
from revisions_store import RevisionsStore


class CatalogRefreshTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for mock in (
            patch.dict(os.environ, {"PROMPTBUILDER_DATA_DIR": folder.name, "PROMPTBUILDER_BUILTINS_LIMIT": "0"}),
            patch.object(library_model, "_BUILTINS_CACHE", None),
        ):
            mock.start()
            self.addCleanup(mock.stop)
        self.groups = {
            "roles": [{"id": "role-example", "name": "Examples"}],
            "categories": [{"id": "cat-example", "role_id": "role-example", "name": "All"}],
        }

    def prompt(self, pid, title, body, **fields):
        return {"id": pid, "name": title, "name_en": title, "body": body, "body_en": body,
                "source": "prompts.chat", "role_id": "role-example", "category_id": "cat-example", **fields}

    def set_catalogs(self, bundled, overlay):
        mock = patch.object(library_model, "_read_bundled_catalog",
                            return_value={**self.groups, "prompts": bundled})
        mock.start()
        self.addCleanup(mock.stop)
        prompt_db_path().write_text(json.dumps({**self.groups, "prompts": overlay}), encoding="utf-8")

    def test_merge_keeps_bundle_identity_and_only_deduplicates_same_source_and_content(self):
        tagged = "[PromptBuilder managed · install-and-go]\nMetadata\n---\nHello ${name}\nAgain"
        original = self.prompt("bp-bundle", "Welcome", tagged, plugin_id="prompts-chat",
                               body_zh="你好 ${name}")
        self.set_catalogs([original, dict(original)], [
            self.prompt("bp-pc-duplicate", "welcome", "Hello ${name}\r\nAgain"),
            self.prompt("bp-pc-different", "Welcome", "A different prompt"),
            {**self.prompt("bp-other-provider", "Welcome", "Hello ${name}\nAgain"), "source": "Another vendor"},
        ])
        loaded = library_model.load_builtins()["prompts"]
        self.assertEqual(len(loaded), 3)
        prompts = {p["id"]: p for p in loaded}
        self.assertEqual(set(prompts), {"bp-bundle", "bp-pc-different", "bp-other-provider"})
        self.assertEqual(prompts["bp-bundle"]["body_zh"], "你好 {{name}}")

    def test_truncated_builtin_metadata_does_not_resave_on_every_load(self):
        self.set_catalogs([self.prompt(
            "bp-long-metadata", "a" * 119 + " tail", "Body",
            summary="b" * 119 + " tail", keywords=["c" * 31 + " tail"],
            tags=["d" * 47 + " tail"],
        )], [])
        self.assertEqual(PromptStore().get("bp-long-metadata")["name"], "a" * 119)
        with patch.object(PromptStore, "save") as save:
            reopened = PromptStore()
            self.assertEqual(reopened.get("bp-long-metadata")["keywords"], ["c" * 31])
            save.assert_not_called()

    def test_profiles_from_previous_release_keep_personalized_aliases_and_history_links(self):
        original = [self.prompt("bp-" + title, title, "Body " + title) for title in ("Plain", "Saved", "Revision")]
        remote = [self.prompt("bp-pc-" + title, title, "Body " + title) for title in ("Plain", "Saved", "Revision")]
        self.set_catalogs(original, remote)
        with patch.object(library_model, "_prompts_chat_identity", return_value=None):
            old = PromptStore()
            old.update("bp-pc-Saved", {"favorite": True, "cases": [{"id": "saved-case", "name": "Saved case"}]})
            RevisionsStore().add("bp-pc-Revision", "Revision", "A previous body")

        library_model._BUILTINS_CACHE = None
        new = PromptStore()
        self.assertIsNone(new.get("bp-pc-Plain"))
        self.assertIsNotNone(new.get("bp-Plain"))
        self.assertTrue(new.get("bp-pc-Saved")["favorite"])
        self.assertEqual(new.get("bp-pc-Saved")["cases"][0]["id"], "saved-case")
        self.assertIsNotNone(new.get("bp-pc-Revision"))
        self.assertEqual(RevisionsStore().list("bp-pc-Revision")[0]["body"], "A previous body")

    def test_bad_download_leaves_last_overlay_untouched(self):
        self.set_catalogs([], [self.prompt("bp-pc-saved", "Existing", "Body")])
        before = prompt_db_path().read_bytes()
        with patch("prompt_catalog._http_get", return_value=(b"invalid,csv\nfield,value\n", {})):
            self.assertFalse(apply_remote_update(include_zh=False)["ok"])
        with patch("prompt_catalog._http_get", side_effect=OSError("offline")):
            self.assertFalse(apply_remote_update(include_zh=False)["ok"])
        self.assertEqual(prompt_db_path().read_bytes(), before)

    def test_same_title_remote_rows_keep_distinct_stable_ids_and_their_own_translation(self):
        header = b"act,prompt\n"
        first, second = b"Welcome,First prompt\n", b"Welcome,Second prompt\n"
        translations = "行动,提示\n甲,第一篇\n乙,第二篇\n".encode()
        old = _build_from_csv_bytes(header + first + second, header + first + second, translations)
        original = {p["body_en"]: (p["id"], p["name_zh"]) for p in old["prompts"]}
        self.assertEqual(set(original), {"First prompt", "Second prompt"})
        self.assertNotEqual(original["First prompt"][0], original["Second prompt"][0])
        self.assertEqual([original[k][1] for k in ("First prompt", "Second prompt")], ["甲", "乙"])
        prompt_db_path().write_text(json.dumps(old), encoding="utf-8")
        updated = _build_from_csv_bytes(header + second + first, header + first + second, translations)
        self.assertEqual({p["body_en"]: (p["id"], p["name_zh"]) for p in updated["prompts"]}, original)
