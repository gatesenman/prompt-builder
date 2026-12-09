"""2.13 — prompts.chat bilingual builtins, categories tree, prompt DB meta."""
from __future__ import annotations
import json
import os
import tempfile
import unittest
from pathlib import Path


class TestV213(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        os.environ["PROMPTBUILDER_DATA_DIR"] = self._td.name
        os.environ.setdefault("PROMPTBUILDER_BUILTINS_LIMIT", "80")
        # Ensure imports see src/
        root = Path(__file__).resolve().parents[2]
        import sys
        sys.path.insert(0, str(root / "src"))

    def tearDown(self):
        self._td.cleanup()
        os.environ.pop("PROMPTBUILDER_DATA_DIR", None)

    def test_load_builtins_gz(self):
        import gzip, json
        from pathlib import Path
        from library_model import load_builtins
        root = Path(__file__).resolve().parents[2]
        with gzip.open(root / "data" / "builtins.json.gz", "rt", encoding="utf-8-sig") as f:
            raw = json.load(f)
        self.assertGreater(len(raw.get("prompts") or []), 500)
        bun = load_builtins()
        self.assertGreater(len(bun["prompts"]), 0)
        self.assertTrue(any(p.get("body_en") for p in (raw.get("prompts") or [])[:50]))
        zh = sum(1 for p in (raw.get("prompts") or []) if p.get("body_zh"))
        en = sum(1 for p in (raw.get("prompts") or []) if p.get("body_en"))
        # vendor skills may ship EN-only bodies; prompts.chat entries are bilingual
        self.assertGreaterEqual(zh, 3000)
        self.assertGreaterEqual(en, 3000)
        self.assertTrue(bun.get("source"))
        roles = {r["id"] for r in bun["roles"]}
        self.assertIn("vendor-prompts-chat", roles)

    def test_clean_prompt_bilingual(self):
        from prompts_store import _clean_prompt
        p = _clean_prompt({
            "id": "bp-pc-test",
            "name": "测试",
            "name_en": "Test",
            "name_zh": "测试",
            "body": "中文正文",
            "body_en": "English body",
            "body_zh": "中文正文",
            "role_id": "role-pc-dev",
            "category_id": "cat-pc-dev",
            "builtin": True,
        })
        self.assertEqual(p["body_en"], "English body")
        self.assertEqual(p["name_zh"], "测试")
        self.assertEqual(p["locale"], "zh")

    def test_tree_has_categories(self):
        from library_model import load_builtins, tree_payload, ensure_defaults
        bun = load_builtins()
        roles, cats = ensure_defaults(bun["roles"], bun["categories"])
        summaries = [{
            "id": p["id"], "name": p.get("name"), "role_id": p.get("role_id"),
            "category_id": p.get("category_id"), "order": p.get("order") or 0,
            "pinned": False, "favorite": False, "archived": False,
        } for p in bun["prompts"][:20]]
        tree = tree_payload(roles, cats, summaries)
        self.assertFalse(tree.get("flat"))
        # find a pc role with categories
        pc = next(r for r in tree["roles"] if r["id"].startswith("vendor-"))
        self.assertTrue(pc["categories"])

    def test_prompt_catalog_status(self):
        from prompt_catalog import catalog_status
        st = catalog_status(bundled_count=10)
        self.assertEqual(st["active"], "bundled")
        self.assertIn("github.com/f/prompts.chat", st["source"])

    def test_store_merge_prompts_chat(self):
        from prompts_store import PromptStore
        s = PromptStore()
        ids = [p["id"] for p in s._prompts if p.get("builtin")]
        self.assertTrue(any(i.startswith("bp-") for i in ids))
        # old developer suite roles should be gone after prune (not in new seed)
        role_ids = {r["id"] for r in s._roles}
        self.assertIn("vendor-prompts-chat", role_ids)
        self.assertNotIn("role-backend", role_ids)


if __name__ == "__main__":
    unittest.main()
