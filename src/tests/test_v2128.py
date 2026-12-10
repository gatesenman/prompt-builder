"""2.13.1 — role system_prompt · lint · compare_revisions · cases CRUD."""
from __future__ import annotations
import os
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


class TestVersion2128(unittest.TestCase):
    def test_version_files(self):
        ver = (ROOT / "VERSION.txt").read_text(encoding="utf-8").strip()
        self.assertRegex(ver, r"^\d+\.\d+\.\d+$")
        api = (ROOT / "src" / "api.py").read_text(encoding="utf-8")
        self.assertIn(f'APP_VERSION = "{ver}"', api)
        for name in ("get_role_system_prompt", "set_role_system_prompt", "list_cases",
                     "save_case", "delete_case", "run_case", "render_prompt", "compare_revisions"):
            self.assertIn(f"def {name}", api)
        iss = (ROOT / "installer" / "PromptBuilder.iss").read_text(encoding="utf-8")
        self.assertIn(f'#define MyAppVersion "{ver}"', iss)
        setup = (ROOT / "installer" / "setup_main.py").read_text(encoding="utf-8")
        self.assertIn(f'APP_VERSION = "{ver}"', setup)
        cl = (ROOT / "docs" / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## 2.13.1", cl)

    def test_ui_markers(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        for m in ("roleSysOverlay", "applyRoleSysToggle", "roleSysChip", "setApplyRoleSys",
                  "revCompareSel", "diffModeSeg", "caseOverlay", "caseSave"):
            self.assertIn(m, html)
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        for m in ("openRoleSysPrompt", "withRoleSystem", "renderCasesPanel", "paintDiffView",
                  "体检", "含角色设定", "data-rev-check"):
            self.assertIn(m, js)
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertTrue(css.strip())  # stylesheet present
        self.assertIn("cases-panel", css)


class TempStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["PROMPTBUILDER_DATA_DIR"] = self.tmp.name
        import settings_store
        settings_store._cache["mtime"] = settings_store._cache["data"] = None
        self._store = None
        self._api = None

    def tearDown(self):
        os.environ.pop("PROMPTBUILDER_DATA_DIR", None)
        self.tmp.cleanup()

    def store(self):
        from prompts_store import PromptStore
        if not hasattr(self, "_store") or self._store is None:
            self._store = PromptStore()
        return self._store

    def api(self):
        from api import Api
        from revisions_store import RevisionsStore
        if not hasattr(self, "_api") or self._api is None:
            self._api = Api(self.store(), revisions=RevisionsStore())
        return self._api


class TestRoleSystemPrompt(TempStore):
    def test_persist_and_migrate(self):
        st = self.store()
        role = st.create_role("测试角色")
        self.assertEqual(role.get("system_prompt"), "")
        updated = st.set_role_system_prompt(role["id"], "你是专家。")
        self.assertEqual(updated["system_prompt"], "你是专家。")
        got = st.get_role(role["id"])
        self.assertEqual(got["system_prompt"], "你是专家。")
        # tree flag
        tree = st.tree()
        r = next(x for x in tree["roles"] if x["id"] == role["id"])
        self.assertTrue(r.get("has_system_prompt"))
        self.assertEqual(r.get("system_prompt"), "你是专家。")

    def test_builtin_writable(self):
        st = self.store()
        tree = st.tree()
        builtin = next(r for r in tree["roles"] if r.get("builtin"))
        updated = st.set_role_system_prompt(builtin["id"], "本地覆盖设定")
        self.assertIsNotNone(updated)
        self.assertEqual(updated["system_prompt"], "本地覆盖设定")

    def test_api_get_set_and_render(self):
        api = self.api()
        st = self.store()
        role = st.create_role("渲染角色")
        st.set_role_system_prompt(role["id"], "SYS_LINE")
        p = st.create("p1", "Hello {{name}}", role_id=role["id"])
        r = api.get_role_system_prompt(role["id"])
        self.assertTrue(r["ok"])
        self.assertEqual(r["system_prompt"], "SYS_LINE")
        out = api.render_prompt(p["body"], {"name": "世界"}, prompt_id=p["id"], apply_role_system=True)
        self.assertTrue(out.get("applied"))
        self.assertIn("SYS_LINE", out["final"])
        self.assertIn("Hello 世界", out["final"])
        out2 = api.render_prompt(p["body"], {"name": "世界"}, prompt_id=p["id"], apply_role_system=False)
        self.assertFalse(out2.get("applied"))
        self.assertNotIn("SYS_LINE", out2["final"])


class TestLint(TempStore):
    def test_unused_unfilled_high_tokens_format(self):
        from prompt_syntax import analyze
        body = "你好 {{name}}"
        a = analyze(body, {"name": "A", "extra": "B"})
        codes = {i["code"] for i in a["issues"]}
        self.assertIn("unused_values", codes)

        long_body = ("输出 JSON 格式。\n" + ("字" * 7000))
        a2 = analyze(long_body, {})
        codes2 = {i["code"] for i in a2["issues"]}
        self.assertTrue("high_tokens" in codes2 or "long_body" in codes2)
        huge = "字" * 13000
        a2b = analyze(huge, {})
        self.assertIn("high_tokens", {i["code"] for i in a2b["issues"]})

        a3 = analyze("只写一句话 {{x}}", {"x": "1"})
        codes3 = {i["code"] for i in a3["issues"]}
        self.assertIn("missing_output_format", codes3)

        # required empty unified as issue
        a4 = analyze("必填 {{req!}}", {})
        levels = {i["code"]: i["level"] for i in a4["issues"]}
        self.assertTrue(any(c.startswith("required") or "empty" in c or c == "required_empty" for c in levels))


class TestCompareRevisions(TempStore):
    def test_compare_current(self):
        api = self.api()
        st = self.store()
        p = st.create("diffme", "line1\nline2")
        # save a revision
        r1 = api.save_revision(p["id"], note="v1")
        self.assertTrue(r1.get("ok") or r1.get("revision") or "id" in str(r1))
        st.update(p["id"], {"body": "line1\nline2\nline3", "name": "diffme2"})
        revs = api.list_revisions(p["id"])
        self.assertTrue(len(revs) >= 1)
        rid = revs[0]["id"]
        cmp = api.compare_revisions(p["id"], rid, "current")
        self.assertTrue(cmp["ok"])
        self.assertTrue(cmp.get("name_changed"))
        ops = {d["op"] for d in cmp["diff"]}
        self.assertTrue("ins" in ops or "eq" in ops)
        self.assertTrue(cmp.get("combined_diff"))


class TestCases(TempStore):
    def test_crud_and_run_dry(self):
        api = self.api()
        st = self.store()
        p = st.create("cased", "问：{{q}}\n请输出 JSON")
        r = api.save_case(p["id"], {"name": "样例1", "values": {"q": "你好"}, "expect": "你好", "notes": "n"})
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["cases"]), 1)
        cid = r["cases"][0]["id"]
        listed = api.list_cases(p["id"])
        self.assertEqual(len(listed["cases"]), 1)
        run = api.run_case(p["id"], cid, apply_role_system=False)
        self.assertTrue(run["ok"])
        self.assertFalse(run["used_ai"])
        self.assertIn("你好", run["final"] or run["rendered"] or "")
        self.assertIsNone(run["soft_match"])
        self.assertEqual(run["match"], "n/a")
        self.assertEqual(api.list_cases(p["id"])["cases"][0]["last_run"], {})
        # update
        r2 = api.save_case(p["id"], {"id": cid, "name": "样例1b", "values": {"q": "世界"}, "expect": "世界"})
        self.assertTrue(r2["ok"])
        self.assertEqual(r2["cases"][0]["name"], "样例1b")
        # cap
        for i in range(9):
            api.save_case(p["id"], {"name": f"c{i}", "values": {"q": str(i)}})
        over = api.save_case(p["id"], {"name": "overflow", "values": {"q": "x"}})
        self.assertFalse(over.get("ok"))
        # delete
        d = api.delete_case(p["id"], cid)
        self.assertTrue(d["ok"])
        self.assertEqual(len(d["cases"]), 9)

    def test_cases_survive_reload(self):
        st = self.store()
        p = st.create("persist", "{{a}}")
        st.update(p["id"], {"cases": [{"id": "c1", "name": "t", "values": {"a": "1"}, "expect": "1"}]})
        st2 = self.store()
        got = st2.get(p["id"])
        self.assertEqual(len(got["cases"]), 1)
        self.assertEqual(got["cases"][0]["values"]["a"], "1")
        self.assertEqual(got["cases"][0]["check"], "contains")


class TestEvaluationComparison(TempStore):
    def setUp(self):
        super().setUp()
        role = self.store().create_role("评测角色")
        self.store().set_role_system_prompt(role["id"], "original system")
        self.prompt = self.store().create("Comparison", "Baseline {{q}}", role_id=role["id"])
        self.pid = self.prompt["id"]
        self.rid = self.api().save_revision(self.pid, note="stable")["revision"]["id"]
        self.target = {"api_key": "never-export-this-key", "provider": "local", "model": "fake"}

    def test_pair_preserves_evidence_and_does_not_mutate_cases(self):
        api = self.api()
        for name, rule in (("regression", "contains"), ("fixed", "contains"),
                           ("error", "contains"), ("manual", "none"), ("same", "contains")):
            case = api.save_case(self.pid, {"name": name, "values": {"q": name}, "expect": "OK", "check": rule})
            self.assertTrue(case["ok"])
        calls = []

        def chat(targets, *, rendered, system, **kwargs):
            calls.append((targets[0]["model"], rendered, system, kwargs["temperature"]))
            version, label = rendered.split()
            if label == "error" and version == "Current":
                return [{"ok": False, "error": "provider timeout"}]
            ok = (label, version) not in {("regression", "Current"), ("fixed", "Baseline")}
            return [{"ok": True, "text": "OK" if ok else "different"}]

        with patch.object(api, "_resolve_targets", return_value=[self.target]), \
                patch("ai_service.run_parallel_test", side_effect=chat):
            result = api.run_comparison(self.pid, self.rid, "Current {{q}}", True)
        self.assertTrue(result["ok"])
        self.assertNotIn("save_error", result)
        run = result["run"]
        self.assertEqual(run["summary"], {"regression": 1, "fixed": 1, "error": 1, "unchanged": 1, "manual": 1})
        self.assertEqual(calls[:2], [("fake", "Baseline regression", "original system", 0),
                                     ("fake", "Current regression", "original system", 0)])
        self.assertEqual(len(calls), 10)
        self.assertIn("provider timeout", run["results"][2]["current"]["error"])
        self.assertEqual(api.list_comparisons(self.pid)[0]["id"], run["id"])
        self.assertEqual(self.store().get(self.pid)["body"], "Baseline {{q}}")
        self.assertTrue(all(not row["last_run"] for row in api.list_cases(self.pid)["cases"]))
        self.assertFalse(api.get_comparison("another-prompt", run["id"])["ok"])

    def test_exports_reload_and_replay_saved_inputs_and_strip_credentials(self):
        api = self.api()
        self.assertTrue(api.save_case(self.pid, {"name": "```\n<raw>", "values": {"q": "original"},
                                                "expect": "OK", "check": "contains"})["ok"])
        with patch.object(api, "_resolve_targets", return_value=[self.target]), \
                patch("ai_service.run_parallel_test", return_value=[{"ok": True, "text": "OK"}]) as chat:
            original = api.run_comparison(self.pid, self.rid, "Current {{q}}", True)["run"]
            self.store().set_role_system_prompt(self.prompt["role_id"], "changed system")
            self.assertTrue(api.delete_revision(self.pid, self.rid)["ok"])
            self.assertTrue(api.delete_case(self.pid, api.list_cases(self.pid)["cases"][0]["id"])["ok"])
            self.assertTrue(api.rerun_comparison(self.pid, original["id"])["ok"])
            self.assertEqual(chat.call_args.kwargs["system"], "original system")
            self.assertEqual(chat.call_args.kwargs["rendered"], "Current original")
        md_path, json_path = (Path(self.tmp.name) / "report.md", Path(self.tmp.name) / "fixture.json")
        with patch.object(api, "_save_dialog", side_effect=[str(md_path), str(json_path)]):
            self.assertTrue(api.export_comparison(self.pid, original["id"], "markdown")["ok"])
            self.assertTrue(api.export_comparison(self.pid, original["id"], "fixture")["ok"])
        self.assertIn("````text\n```\n<raw>\n````", md_path.read_text(encoding="utf-8"))
        fixture_text = json_path.read_text(encoding="utf-8")
        self.assertNotIn("never-export-this-key", fixture_text)
        fixture = json.loads(fixture_text)
        self.assertEqual(fixture["cases"][0]["values"], {"q": "original"})
        fixture["model"] = {"name": "untrusted", "api_key": "untrusted-key"}
        json_path.write_text(json.dumps(fixture), encoding="utf-8")
        with patch.object(api, "_open_dialog", return_value=str(json_path)):
            restored = api.load_comparison_fixture()
        self.assertTrue(restored["ok"])
        self.assertNotIn("model", restored["fixture"])
        with patch.object(api, "_resolve_targets", return_value=[self.target]), \
                patch("ai_service.run_parallel_test", return_value=[{"ok": True, "text": "OK"}]) as chat:
            self.assertTrue(api.run_comparison_fixture(self.pid, restored["fixture"])["ok"])
            self.assertEqual(chat.call_args.args[0], [self.target])
            self.assertFalse(api.run_comparison_fixture(self.pid, {**fixture, "cases": []})["ok"])
            self.assertEqual(chat.call_count, 2)
        self.assertEqual(len(api.list_comparisons(self.pid)), 3)


class TestCaseModelRuns(TempStore):
    def test_batch_runs_checks_on_model_output_and_records_errors(self):
        api = self.api()
        p = self.store().create("suite", "{{q}}")
        for name, values, check, expect in [
            ("contains", {"q": "a"}, "contains", "answer"),
            ("negative", {"q": "answer"}, "not_contains", "answer"),
            ("json", {"q": "c"}, "json", ""),
            ("missing", {}, "none", ""),
            ("provider failed", {"q": "answer"}, "contains", "answer"),
            ("empty output", {"q": "answer"}, "contains", "answer"),
            ("manual", {"q": "b"}, "none", ""),
            ("partial match", {"q": "answer"}, "contains", "answer"),
        ]:
            self.assertTrue(api.save_case(p["id"], dict(name=name, values=values, check=check, expect=expect))["ok"])
        responses = [
            [{"ok": True, "text": "The ANSWER"}],
            [{"ok": True, "text": "answer"}],
            [{"ok": True, "text": '{"number": NaN}'}],
            [{"ok": False, "error": "timeout"}],
            [{"ok": True, "text": "  "}],
            [{"ok": True, "text": "human review"}],
            [{"ok": True, "text": "ans"}],
        ]
        target = {"model": "test-model", "api_key": "test"}
        with patch.object(api, "_resolve_targets", return_value=[target]) as resolve:
            with patch("ai_service.run_parallel_test", side_effect=responses) as request:
                self.assertTrue(api.run_cases(p["id"])["ok"])
                resolve.assert_not_called()
                request.assert_not_called()
                result = api.run_cases(p["id"], mode="model")
                resolve.assert_called_once_with({})
        expected = ["pass", "fail", "fail", "error", "error", "error", "n/a", "fail"]
        self.assertEqual([r["match"] for r in result["results"]], expected)
        self.assertEqual(result["results"][4]["output"], "")
        self.assertEqual(result["results"][4]["error"], "timeout")
        self.assertEqual(request.call_count, len(responses))
        self.assertTrue(result["persisted"])
        reloaded = type(self.store())().get(p["id"])["cases"]
        self.assertEqual([c["last_run"]["match"] for c in reloaded], expected)

    def test_edit_keeps_saved_inputs_and_concurrent_edit_keeps_new_rule(self):
        api = self.api()
        p = self.store().create("race", "{{q}}")
        c = api.save_case(p["id"], {"values": {"q": "saved"}, "check": "json"})["case"]
        edited = api.save_case(p["id"], {"id": c["id"], "name": "renamed", "check": "json"})["case"]
        self.assertEqual(edited["values"], {"q": "saved"})

        def edit_during_request(*args, **kwargs):
            api.save_case(p["id"], {"id": c["id"], "name": "edited", "check": "none"})
            return [{"ok": True, "text": ' {"ok": true} '}]

        with patch.object(api, "_resolve_targets", return_value=[{"model": "test", "api_key": "test"}]):
            with patch("ai_service.run_parallel_test", side_effect=edit_during_request):
                run = api.run_case(p["id"], c["id"], mode="model")
        self.assertEqual(run["match"], "pass")
        self.assertFalse(run["persisted"])
        current = api.list_cases(p["id"])["cases"][0]
        self.assertEqual(current["check"], "none")
        self.assertEqual(current["last_run"], {})


if __name__ == "__main__":
    unittest.main()
