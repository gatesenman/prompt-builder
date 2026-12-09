"""2.16 — prune obsolete job roles, retire examples, drop legacy-migrated builtins."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "upgrade_from_user_v215.json"
OLD_JOB_ROLES = {
    "role-backend", "role-frontend", "role-fullstack", "role-mobile", "role-devops",
    "role-qa", "role-architect", "role-security", "role-dataeng", "role-ml",
    "role-techlead", "role-pmtech", "role-reviewer", "role-techwriter",
    "role-agentflow", "role-design", "role-pm", "role-edu",
}
VENDOR_PREFIXES = (
    "vendor-prompts-chat", "vendor-mattpocock-skills", "vendor-obra-superpowers",
    "vendor-ponytail", "vendor-addyosmani-agent-skills", "vendor-gstack",
    "vendor-openspec", "vendor-bmad-method", "vendor-100x-engineer-skill",
    "vendor-anthropics-skills", "vendor-vercel-labs-agent-skills",
    "vendor-seb1n-awesome-ai-agent-skills",
)


class TestV216UpgradePrune(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)
        os.environ["PROMPTBUILDER_DATA_DIR"] = str(self.dir)
        os.environ.setdefault("PROMPTBUILDER_BUILTINS_LIMIT", "80")
        import sys
        sys.path.insert(0, str(ROOT / "src"))
        import settings_store
        settings_store._cache["mtime"] = settings_store._cache["data"] = None
        import library_model
        library_model._BUILTINS_CACHE = None

    def tearDown(self):
        self._td.cleanup()
        os.environ.pop("PROMPTBUILDER_DATA_DIR", None)

    def _write_fixture(self):
        raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
        # drop helper note
        raw.pop("_note", None)
        (self.dir / "prompts.json").write_text(
            json.dumps(raw, ensure_ascii=False), encoding="utf-8"
        )
        (self.dir / "settings.json").write_text(
            json.dumps({"examples_seeded": True, "builtins_seeded": True, "theme": "dark"}),
            encoding="utf-8",
        )
        return raw

    def test_upgrade_prunes_old_roles_examples_legacy_keeps_handoff(self):
        before = self._write_fixture()
        before_roles = {r["id"] for r in before["roles"]}
        self.assertTrue(OLD_JOB_ROLES.issubset(before_roles))
        self.assertTrue(any(p["id"] == "example-weekly" for p in before["prompts"]))
        self.assertTrue(any(p["id"] == "p-3ed725194a" for p in before["prompts"]))

        from prompts_store import PromptStore
        from library_model import DEFAULT_ROLE_ID, DEFAULT_CAT_ID

        s = PromptStore()
        role_ids = {r["id"] for r in s.roles()}
        for rid in OLD_JOB_ROLES:
            self.assertNotIn(rid, role_ids)
        self.assertIn(DEFAULT_ROLE_ID, role_ids)
        for vid in VENDOR_PREFIXES:
            self.assertIn(vid, role_ids, vid)

        ids = {p["id"] for p in s._prompts}
        self.assertNotIn("example-weekly", ids)
        self.assertNotIn("example-translate", ids)
        self.assertNotIn("p-ca16cd6805", ids)  # legacy.builtin blog
        self.assertNotIn("p-b9cb39c255", ids)  # legacy.builtin summary

        handoff = s.get("p-3ed725194a")
        self.assertIsNotNone(handoff)
        self.assertEqual(handoff["role_id"], DEFAULT_ROLE_ID)
        self.assertEqual(handoff["category_id"], DEFAULT_CAT_ID)
        self.assertIn("交接", handoff["name"])

        # mine prompts should not include retired examples / legacy
        mine = [p for p in s._prompts if p.get("role_id") == DEFAULT_ROLE_ID and not p.get("builtin")]
        mine_ids = {p["id"] for p in mine}
        self.assertEqual(mine_ids, {"p-3ed725194a"})

    def test_fresh_has_no_examples_or_job_roles(self):
        from prompts_store import PromptStore
        s = PromptStore()
        role_ids = {r["id"] for r in s.roles()}
        for rid in OLD_JOB_ROLES:
            self.assertNotIn(rid, role_ids)
        self.assertFalse(any(p["id"].startswith("example-") for p in s._prompts))


class TestV216Marketplace(unittest.TestCase):
    def test_marketplace_has_130_packs(self):
        import sys
        sys.path.insert(0, str(ROOT / "src"))
        from plugin_store import load_marketplace, list_plugins
        m = load_marketplace()
        self.assertGreaterEqual(len(m.get("plugins") or []), 130)
        # list_plugins should not raise even with empty data dir
        import tempfile, os
        with tempfile.TemporaryDirectory() as td:
            os.environ["PROMPTBUILDER_DATA_DIR"] = td
            try:
                r = list_plugins()
                self.assertTrue(r.get("ok"))
            finally:
                os.environ.pop("PROMPTBUILDER_DATA_DIR", None)


if __name__ == "__main__":
    unittest.main()
