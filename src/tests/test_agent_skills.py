import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent_skills
from api import Api


class TestAgentSkills(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "format-report"
        self.root.mkdir()
        self.output = Path(tmp.name) / "output"
        self.output.mkdir()
        self.skill = self.root / "SKILL.md"
        self.write_skill(
            "name: format-report\n"
            "description: >-\n  Format weekly status updates\n  for team review.\n"
            "compatibility: Python 3.13 and local files\n"
            "metadata: {version: '1.0'}"
        )

    def write_skill(self, frontmatter):
        self.skill.write_text(f"---\n{frontmatter}\n---\n\n# Instructions\n", encoding="utf-8-sig")

    def test_preview_and_export_preserve_the_reviewed_tree(self):
        payloads = {
            "scripts/sample.py": b"raise RuntimeError('Scripts are only copied')\n",
            "references/guide.md": "处理步骤".encode(),
            "assets/nested/data.bin": b"\xff\x00\x89",
        }
        for relative, data in payloads.items():
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (self.root / "assets" / "empty").mkdir()
        preview = agent_skills.inspect(self.root)
        self.assertEqual(preview.errors, [])
        self.assertEqual(preview.fields["description"], "Format weekly status updates for team review.")
        self.assertIn("Python 3.13", preview.fields["compatibility"])
        self.assertIn({"path": "assets/empty", "size": None}, preview.as_dict()["entries"])
        dest = agent_skills.export(preview, self.output)
        self.assertEqual(dest.name, "format-report")
        self.assertEqual((dest / "SKILL.md").read_bytes(), self.skill.read_bytes())
        self.assertTrue((dest / "assets" / "empty").is_dir())
        for relative, data in payloads.items():
            self.assertEqual((dest / relative).read_bytes(), data)

    def test_invalid_standard_fields_and_duplicate_keys(self):
        for content, wanted in [
            ("name: other\ndescription: report", "一致"),
            ("name: bad--name\ndescription: report", "name"),
            ("name: format-report\ndescription: '   '", "description"),
            ("name: format-report\ndescription: report\ncompatibility: " + "x" * 501, "compatibility"),
            ("name: format-report\ndescription: report\nmetadata: {version: 1}", "metadata"),
            ("name: format-report\ndescription: first\ndescription: second", "重复"),
            ("name: format-report\ndescription: !!python/name:builtins.print", "YAML"),
        ]:
            with self.subTest(content=content):
                self.write_skill(content)
                preview = agent_skills.inspect(self.root)
                self.assertTrue(any(wanted in error for error in preview.errors), preview.errors)
                with self.assertRaises(ValueError):
                    agent_skills.export(preview, self.output)

    def test_missing_or_malformed_skill_file(self):
        for data, wanted in [(b"\xff", "UTF-8"), (b"# Markdown without metadata", "YAML")]:
            with self.subTest(data=data):
                self.skill.write_bytes(data)
                self.assertIn(wanted, agent_skills.inspect(self.root).errors[0])
        self.skill.unlink()
        self.assertIn("缺少 SKILL.md", agent_skills.inspect(self.root).errors[0])

    def test_unicode_name_and_standard_fields(self):
        renamed = self.root.with_name("报告-整理")
        self.root.rename(renamed)
        self.root = renamed
        self.skill = renamed / "SKILL.md"
        self.write_skill("name: 报告-整理\ndescription: dates\nallowed-tools: Read\nmetadata: {extension: note}")
        preview = agent_skills.inspect(self.root)
        self.assertFalse(preview.errors)
        self.assertEqual(preview.fields["allowed-tools"], "Read")
        self.assertTrue(any("实验" in item for item in preview.warnings))
        self.write_skill("name: 报告-整理\ndescription: dates\nx-extension: note")
        self.assertIn("x-extension", agent_skills.inspect(self.root).errors[0])

    def test_refuses_to_copy_an_unreviewed_change_or_overwrite(self):
        note = self.root / "reference.txt"
        note.write_text("old", encoding="utf-8")
        preview = agent_skills.inspect(self.root)
        note.write_text("new", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "已变更"):
            agent_skills.export(preview, self.output)
        self.assertFalse((self.output / self.root.name).exists())
        preview = agent_skills.inspect(self.root)
        with self.assertRaisesRegex(ValueError, "源技能目录之外"):
            agent_skills.export(preview, self.root)
        existing = self.output / self.root.name
        existing.mkdir()
        (existing / "keep.txt").write_text("retain")
        with self.assertRaisesRegex(ValueError, "同名"):
            agent_skills.export(preview, self.output)
        self.assertEqual((existing / "keep.txt").read_text(), "retain")

    def test_failed_copy_cleans_up_new_destination(self):
        preview = agent_skills.inspect(self.root)
        with patch("agent_skills.shutil.copyfile", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                agent_skills.export(preview, self.output)
        self.assertFalse((self.output / self.root.name).exists())

    def test_does_not_follow_directory_links(self):
        link = self.root / "linked"
        if os.name == "nt":
            result = subprocess.run(["cmd.exe", "/c", "mklink", "/J", str(link), str(self.output)],
                                    capture_output=True)
            if result.returncode:
                self.skipTest("Cannot create a Windows junction")
        else:
            link.symlink_to(self.output, target_is_directory=True)
        (self.output / "unrelated.txt").write_text("external")
        preview = agent_skills.inspect(self.root)
        self.assertIn("linked", preview.errors[0])
        self.assertFalse(any("unrelated.txt" in entry.path for entry in preview.entries))

    def test_bridge_selects_native_folders_and_exports_the_current_preview(self):
        api = Api(Mock())
        window = Mock()
        api.set_window(window)
        window.create_file_dialog.side_effect = [(), (str(self.root),), (), (str(self.output),)]
        self.assertTrue(api.inspect_skill_directory()["cancelled"])
        checked = api.inspect_skill_directory()
        self.assertTrue(checked["ok"])
        self.assertFalse(api.export_skill_directory("stale-preview")["ok"])
        self.assertTrue(api.export_skill_directory(checked["id"])["cancelled"])
        result = api.export_skill_directory(checked["id"])
        self.assertTrue(result["ok"], result)
        self.assertTrue((Path(result["path"]) / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
