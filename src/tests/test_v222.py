"""2.22 — built-in prompts.chat placeholder variables."""
from __future__ import annotations
import gzip
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def _load_builtins():
    with gzip.open(ROOT / "data" / "builtins.json.gz", "rt", encoding="utf-8-sig") as f:
        return json.load(f)


def _load_overrides():
    return json.loads((ROOT / "data" / "builtin_variables.json").read_text(encoding="utf-8"))


class TestDollarVariableConversion(unittest.TestCase):
    def test_named_defaults(self):
        from builtin_variables import convert_dollar_vars
        self.assertEqual(
            convert_dollar_vars("Write about ${topic} in ${tone:formal} tone"),
            "Write about {{topic}} in {{tone|formal}} tone",
        )
        self.assertEqual(convert_dollar_vars("${城市：里斯本}"), "{{城市|里斯本}}")
        self.assertEqual(convert_dollar_vars("${bankroll:$50 SC}"), "{{bankroll|$50 SC}}")
        self.assertEqual(convert_dollar_vars("${evidence:arrived at 10:30}"),
                         "{{evidence|arrived at 10:30}}")

    def test_shell_and_code_like_expressions_are_unchanged(self):
        from builtin_variables import convert_dollar_vars
        for value in ("${PORT:-8080}", "${TOKEN:?}", "${d.pkg}", "${cmd[@]}",
                      "${Math.round(x)}", r"\${x}"):
            with self.subTest(value=value):
                self.assertEqual(convert_dollar_vars(value), value)

    def test_fences_and_inline_code(self):
        from builtin_variables import convert_dollar_vars
        for example in (
            "```bash\necho ${HOME}\n```",
            '```python\nmessage = "${name}"\n```',
            "```${language}\n// ${generated_code}\n```",
        ):
            self.assertEqual(convert_dollar_vars(example), example)
        self.assertEqual(convert_dollar_vars("```\nHi ${name}\n```"),
                         "```\nHi {{name}}\n```")
        code_like = "```\n${c.repo} ${name}\n```"
        self.assertEqual(convert_dollar_vars(code_like), code_like)
        self.assertEqual(convert_dollar_vars("`${x}`"), "`{{x}}`")


class TestBracketOverridesAndNormalization(unittest.TestCase):
    def test_bracket_overrides(self):
        from builtin_variables import apply_bracket_overrides
        self.assertEqual(
            apply_bracket_overrides(
                "for [[描述目标受众]] and [CITY], [CITY NAME]",
                {"[[描述目标受众]]": "目标受众", "[CITY]": "城市", "[CITY NAME]": "城市"},
            ),
            "for {{目标受众}} and {{城市}}, {{城市}}",
        )

    def test_normalization_gates_and_idempotence(self):
        from builtin_variables import normalize_prompt_variables
        non_builtin = {"source": "other", "body": "${name}"}
        self.assertIs(normalize_prompt_variables(non_builtin), non_builtin)
        denied = {"source": "prompts.chat", "id": "bp-985f467c4f", "body": "${name}"}
        self.assertIs(normalize_prompt_variables(denied), denied)

        prompt = {
            "source": "prompts.chat",
            "id": "bp-test",
            "body": "[CITY] ${region}",
            "body_en": "[CITY] ${region}",
            "body_zh": "[CITY] ${region}",
        }
        overrides = {"bp-test": {"en": {"[CITY]": "city"}, "zh": {"[CITY]": "城市"}}}
        once = normalize_prompt_variables(prompt, overrides)
        twice = normalize_prompt_variables(once, overrides)
        self.assertEqual(once, twice)
        self.assertEqual(once["body"], "{{城市}} {{region}}")
        self.assertEqual(once["body_en"], "{{city}} {{region}}")
        self.assertEqual(once["body_zh"], "{{城市}} {{region}}")


class TestBuiltinVariableData(unittest.TestCase):
    def test_override_catalog_integrity(self):
        from prompt_syntax import variables_of
        raw = _load_builtins()
        prompts = {p["id"]: p for p in raw["prompts"]}
        overrides = _load_overrides()["prompts"]
        self.assertEqual(len(overrides), 47)
        self.assertEqual(sum(len(m.get("en") or {}) + len(m.get("zh") or {})
                             for m in overrides.values()), 285)
        for prompt_id, languages in overrides.items():
            self.assertIn(prompt_id, prompts, prompt_id)
            for lang, body_key in (("en", "body_en"), ("zh", "body_zh")):
                for token, spec in (languages.get(lang) or {}).items():
                    with self.subTest(prompt=prompt_id, language=lang, token=token):
                        self.assertIn(token, prompts[prompt_id].get(body_key) or "")
                        self.assertEqual(len(variables_of("{{" + spec + "}}")), 1)

    def test_catalog_variable_count_and_parser_errors(self):
        from builtin_variables import normalize_prompt_variables
        from prompt_syntax import analyze
        prompts = [p for p in _load_builtins()["prompts"] if p.get("source") == "prompts.chat"]
        with_variables = 0
        for prompt in prompts:
            normalized = normalize_prompt_variables(prompt)
            if analyze(normalized.get("body") or "")["variables"]:
                with_variables += 1
            before = [i for i in analyze(prompt.get("body") or "")["issues"] if i["level"] == "error"]
            after = [i for i in analyze(normalized.get("body") or "")["issues"] if i["level"] == "error"]
            self.assertLessEqual(len(after), len(before), prompt.get("id"))
        self.assertGreaterEqual(with_variables, 840)

    def test_spot_checked_prompts(self):
        from builtin_variables import normalize_prompt_variables
        from prompt_syntax import variables_of
        prompts = {p["id"]: p for p in _load_builtins()["prompts"]}
        photo = normalize_prompt_variables(prompts["bp-4ec624ab46"])
        photo_vars = {v["name"] for v in variables_of(photo["body_zh"])}
        self.assertTrue({"背景颜色", "服装风格"} <= photo_vars)

        meeting = normalize_prompt_variables(prompts["bp-e45bf08c8e"])
        meeting_vars = {v["name"]: v for v in variables_of(meeting["body_en"])}
        self.assertEqual(meeting_vars["Minutes"]["control"], "number")
        self.assertEqual(meeting_vars["Minutes"]["default"], "10")

    def test_output_examples_do_not_become_required_fields(self):
        from builtin_variables import normalize_prompt_variables
        from prompt_syntax import analyze
        prompts = {p["id"]: p for p in _load_builtins()["prompts"]}
        for prompt_id, values, example in (
            ("bp-c8f284d711", {"location": "London", "niche_1": "bakeries", "niche_2": "cafés"},
             "${suggested_price_technical}"),
            ("bp-004230fdd4", {"topic": "Procurement"}, "${main_conclusion}"),
        ):
            prompt = normalize_prompt_variables(prompts[prompt_id])
            for key in ("body_en", "body_zh"):
                with self.subTest(prompt=prompt_id, field=key):
                    result = analyze(prompt[key], values)
                    self.assertEqual({v["name"] for v in result["variables"]}, values.keys())
                    self.assertFalse(result["missing"])
                    self.assertIn(example, result["rendered"])

        for prompt_id in ("bp-8d5c1cf122", "bp-b0ba1b3291", "bp-2aa0d6f2c2"):
            original = prompts[prompt_id]
            self.assertEqual(normalize_prompt_variables(original), original)


class TestBuiltinLoadingAndMerge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_data_dir = os.environ.get("PROMPTBUILDER_DATA_DIR")
        self.old_limit = os.environ.get("PROMPTBUILDER_BUILTINS_LIMIT")
        os.environ["PROMPTBUILDER_DATA_DIR"] = self.tmp.name
        os.environ.pop("PROMPTBUILDER_BUILTINS_LIMIT", None)
        import library_model
        import settings_store
        library_model._BUILTINS_CACHE = None
        settings_store._cache["mtime"] = settings_store._cache["data"] = None

    def tearDown(self):
        import library_model
        import settings_store
        if self.old_data_dir is None:
            os.environ.pop("PROMPTBUILDER_DATA_DIR", None)
        else:
            os.environ["PROMPTBUILDER_DATA_DIR"] = self.old_data_dir
        if self.old_limit is None:
            os.environ.pop("PROMPTBUILDER_BUILTINS_LIMIT", None)
        else:
            os.environ["PROMPTBUILDER_BUILTINS_LIMIT"] = self.old_limit
        library_model._BUILTINS_CACHE = None
        settings_store._cache["mtime"] = settings_store._cache["data"] = None
        self.tmp.cleanup()

    def test_load_builtins_returns_normalized_bodies(self):
        from library_model import load_builtins
        raw = {p["id"]: p for p in _load_builtins()["prompts"]}
        loaded = {p["id"]: p for p in load_builtins()["prompts"]}
        self.assertIn("{{背景颜色}}", loaded["bp-4ec624ab46"]["body"])
        self.assertNotEqual(loaded["bp-4ec624ab46"]["body"], raw["bp-4ec624ab46"]["body"])

    def test_load_builtins_normalizes_the_online_overlay(self):
        from library_model import load_builtins
        from prompt_catalog import apply_remote_update
        from prompts_store import PromptStore
        from unittest.mock import patch

        original = load_builtins()
        skill = next(p for p in original["prompts"] if p["source"] != "prompts.chat")
        store = PromptStore()
        saved = store.update(skill["id"], {"test_values": {"example": "keep me"}})
        self.assertIsNotNone(saved)

        csv = b"act,prompt,for_devs,type,contributor\nOnline Regression,Update about ${topic},FALSE,TEXT,\n"
        with patch("prompt_catalog._http_get", return_value=(csv, {})), \
                patch("prompt_translate.fill_missing_zh", return_value={}):
            self.assertTrue(apply_remote_update(include_zh=False)["ok"])

        updated = load_builtins()
        by_id = {p["id"]: p for p in updated["prompts"]}
        self.assertTrue({p["id"] for p in original["prompts"]} <= by_id.keys())
        self.assertTrue({r["id"] for r in original["roles"]} <= {r["id"] for r in updated["roles"]})
        self.assertTrue({c["id"] for c in original["categories"]} <= {c["id"] for c in updated["categories"]})
        added = next(p for p in updated["prompts"] if p["name_en"] == "Online Regression")
        self.assertEqual(added["body"], "Update about {{topic}}")
        refreshed = PromptStore()
        self.assertEqual(refreshed.get(skill["id"])["test_values"], {"example": "keep me"})
        self.assertIsNotNone(refreshed.get(added["id"]))

    def test_store_refreshes_builtin_body_and_preserves_test_values(self):
        from prompts_store import PromptStore
        raw = {p["id"]: p for p in _load_builtins()["prompts"]}
        store = PromptStore()
        prompt = next(p for p in store._prompts if p["id"] == "bp-4ec624ab46")
        original = raw[prompt["id"]]
        for key in ("body", "body_en", "body_zh"):
            prompt[key] = original.get(key) or ""
        prompt["test_values"] = {"background": "saved value"}
        store.save()

        refreshed = PromptStore()
        updated = next(p for p in refreshed._prompts if p["id"] == prompt["id"])
        self.assertIn("{{背景颜色}}", updated["body"])
        self.assertNotEqual(updated["body"], original["body"])
        self.assertEqual(updated["test_values"], {"background": "saved value"})


if __name__ == "__main__":
    unittest.main()
