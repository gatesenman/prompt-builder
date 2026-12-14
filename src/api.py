"""JavaScript bridge for the PromptBuilder main window."""
from __future__ import annotations
import json, os, re, shutil, uuid, zipfile
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import evaluation_store
from agent_skills import SkillPreview, export as export_agent_skill, inspect as inspect_agent_skill
from paths import backups_dir, data_dir, history_path, prompts_path, revisions_path, settings_path
from prompt_syntax import analyze, normalize_newlines, sample_values, variables_of
from prompts_store import CASES_CAP, CASE_CHECKS, PromptStore
from settings_store import load_settings, save_settings

APP_VERSION = "2.19.0"


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"{value} is not JSON")


def _check_case_output(output: str, expect: str, check: str) -> bool | None:
    if check == "json":
        try:
            json.loads(output, parse_constant=_reject_json_constant)
        except (ValueError, RecursionError):
            return False
        return True
    if check in ("contains", "not_contains") and expect:
        contains = expect.casefold() in output.casefold()
        return contains if check == "contains" else not contains
    return None

# Starter templates the user can dismiss (Markdown + variables only — not a wizard).
STARTERS = [
    {
        "id": "starter-rewrite",
        "name": "润色改写",
        "body": (
            "请将以下内容润色为{{风格|专业、简洁}}的中文，保留原意，不要扩写：\n\n"
            "{{原文:多行}}\n\n"
            "额外要求：{{要求|}}\n"
        ),
        "tags": ["写作"],
    },
    {
        "id": "starter-translate",
        "name": "中英互译",
        "body": (
            "请将以下内容翻译为{{目标语言|英文}}，语气{{语气|自然、准确}}：\n\n"
            "{{原文:多行}}\n"
        ),
        "tags": ["翻译"],
    },
    {
        "id": "starter-summary",
        "name": "摘要总结",
        "body": (
            "请用{{字数|200}}字以内总结以下内容，列出{{要点数:数字|3}}个要点：\n\n"
            "{{内容:多行}}\n"
        ),
        "tags": ["总结"],
    },
    {
        "id": "starter-code-explain",
        "name": "代码讲解",
        "body": (
            "请讲解以下{{语言|Python}}代码的作用、关键逻辑与潜在风险：\n\n"
            "```{{语言|Python}}\n{{代码:多行}}\n```\n\n"
            "受众：{{受众|有经验的开发者}}\n"
        ),
        "tags": ["开发"],
    },
    {
        "id": "starter-meeting",
        "name": "会议纪要",
        "body": (
            "根据以下会议记录整理纪要：\n\n{{记录:多行}}\n\n"
            "输出结构：\n1. 议题\n2. 决议\n3. 待办（负责人 / 截止）\n"
            "语气：{{语气|简洁、客观}}\n"
        ),
        "tags": ["工作"],
    },
]


def _dialog_path(result) -> str | None:
    if not result:
        return None
    return result if isinstance(result, str) else result[0]


def _log_path() -> str:
    try:
        import applog
        return applog.path()
    except Exception:
        return ""


def _safe_filename(name: str) -> str:
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", name or "prompt").strip(" .")
    return (s or "prompt")[:80]


def _diff_lines(a: str, b: str) -> list[dict]:
    """Simple line diff for the version compare UI (no external dep)."""
    import difflib
    a_lines = (a or "").splitlines()
    b_lines = (b or "").splitlines()
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_lines, b_lines).get_opcodes():
        if tag == "equal":
            for line in a_lines[i1:i2]:
                out.append({"op": "eq", "text": line})
        elif tag == "delete":
            for line in a_lines[i1:i2]:
                out.append({"op": "del", "text": line})
        elif tag == "insert":
            for line in b_lines[j1:j2]:
                out.append({"op": "ins", "text": line})
        elif tag == "replace":
            for line in a_lines[i1:i2]:
                out.append({"op": "del", "text": line})
            for line in b_lines[j1:j2]:
                out.append({"op": "ins", "text": line})
    return out


class Api:
    def __init__(self, store: PromptStore,
                 on_hide: Callable[[], None] | None = None,
                 on_quit: Callable[[], None] | None = None,
                 on_settings_changed: Callable[[dict], dict] | None = None,
                 get_quick_status: Callable[[], dict] | None = None,
                 revisions=None, history=None):
        self._store = store
        self._revisions = revisions
        self._history = history
        self._on_hide = on_hide
        self._on_quit = on_quit
        self._on_settings_changed = on_settings_changed
        self._get_quick_status = get_quick_status
        self._window = None
        self._skill_preview: tuple[str, SkillPreview] | None = None
        self._restart: Callable[[bool], dict] | None = None

    def set_restart(self, fn: Callable[[bool], dict]) -> None:
        self._restart = fn

    def set_window(self, window) -> None:
        self._window = window

    def _record_fill(self, prompt_id: str, values: dict | None, result: str) -> None:
        if not self._history:
            return
        if not load_settings().get("history_enabled", True):
            return
        p = self._store.get(prompt_id) if prompt_id else None
        if not p:
            return
        try:
            self._history.add(prompt_id, p.get("name") or "", values or {}, result or "")
        except Exception:
            pass

    def _auto_revision(self, prompt_id: str, before: dict | None, after: dict | None) -> None:
        if not self._revisions or not after:
            return
        try:
            if before and before.get("body") == after.get("body") and before.get("name") == after.get("name"):
                return
            self._revisions.add(prompt_id, after.get("name") or "", after.get("body") or "",
                                source="auto", skip_unchanged=True)
        except Exception:
            pass

    # ------------------------------------------------------------ bootstrap
    def get_bootstrap(self) -> dict[str, Any]:
        from settings_store import ONBOARDING_VERSION
        settings = self.get_settings()
        sort = settings.get("library_sort") or "recent"
        from prompt_catalog import catalog_status
        from library_model import load_builtins
        try:
            from plugin_store import ensure_seed_installed
            ensure_seed_installed()
        except Exception:
            pass
        bun = load_builtins()
        return {
            "onboarding": int(settings.get("onboarding") or 0) < ONBOARDING_VERSION,
            "version": APP_VERSION,
            "settings": settings,
            "prompts": self._store.list(sort=sort),
            "tree": self._store.tree(""),
            "tags": self._store.all_tags(),
            "starters": [] if settings.get("starters_dismissed") else list(STARTERS),
            "stats": self._store.local_stats(),
            "quick": self.quick_status(),
            "migration": self._store.migration,
            "recovered": self._store.recovered,
            "data_dir": str(data_dir()),
            "log_path": _log_path(),
            "prompt_db": catalog_status(bundled_count=len(bun.get("prompts") or [])),
            "builtins_source": bun.get("source") or {},
            "plugins": self.list_plugins(),
        }

    # ------------------------------------------------------------ prompts
    def list_prompts(self, query: str = "", sort: str = "", tag: str = "",
                     favorites_only: bool = False, archived_only: bool = False) -> list:
        s = sort or load_settings().get("library_sort") or "recent"
        return self._store.list(query or "", archived_only=bool(archived_only),
                                tag=tag or None, favorites_only=bool(favorites_only), sort=s)

    def get_prompt(self, prompt_id: str) -> dict | None:
        return self._store.get(prompt_id)

    def create_prompt(self, name: str = "", body: str | None = None,
                      role_id: str = "", category_id: str = "",
                      keywords=None, summary: str = "") -> dict:
        kwargs = {}
        if role_id:
            kwargs["role_id"] = role_id
        if category_id:
            kwargs["category_id"] = category_id
        if keywords is not None:
            kwargs["keywords"] = keywords
        if summary:
            kwargs["summary"] = summary
        if body is not None:
            return self._store.create(name or "", body, **kwargs)
        return self._store.create(name or "", **kwargs)

    def create_from_starter(self, starter_id: str) -> dict:
        st = next((x for x in STARTERS if x["id"] == starter_id), None)
        if not st:
            return {"ok": False, "error": "模板不存在"}
        p = self._store.create(st["name"], st["body"])
        if st.get("tags"):
            p = self._store.set_tags(p["id"], st["tags"]) or p
        return {"ok": True, "prompt": p}

    def dismiss_starters(self) -> dict:
        save_settings({"starters_dismissed": True})
        return {"ok": True, "settings": self.get_settings()}

    def save_prompt(self, prompt_id: str, patch: dict) -> dict:
        before = self._store.get(prompt_id)
        allowed = {k: v for k, v in (patch or {}).items()
                   if k in ("name", "body", "tags", "keywords", "summary", "favorite", "pinned",
                            "category_id", "role_id", "order", "last_ai_run")}
        p = self._store.update(prompt_id, allowed)
        if p and ("body" in allowed or "name" in allowed):
            self._auto_revision(prompt_id, before, p)
        return {"ok": bool(p), "prompt": p}

    def duplicate_prompt(self, prompt_id: str) -> dict:
        p = self._store.duplicate(prompt_id)
        return {"ok": bool(p), "prompt": p}

    def rename_prompt(self, prompt_id: str, name: str) -> dict:
        return self.save_prompt(prompt_id, {"name": name})

    def delete_prompt(self, prompt_id: str) -> dict:
        """Permanent delete; returns the removed prompt so the UI can offer "撤销"."""
        taken = self._store.take(prompt_id)
        if taken and self._revisions:
            try:
                self._revisions.purge_prompt(prompt_id)
            except Exception:
                pass
        return {"ok": bool(taken), **(taken or {})}

    def restore_prompt(self, prompt: dict, index: int = 0) -> dict:
        p = self._store.restore(prompt, index)
        return {"ok": bool(p), "prompt": p}

    def save_test_values(self, prompt_id: str, values: dict) -> dict:
        p = self._store.update(prompt_id, {"test_values": values or {}})
        return {"ok": bool(p), "count": len((p or {}).get("test_values") or {})}

    def list_cases(self, prompt_id: str) -> dict:
        p = self._store.get(prompt_id)
        if not p:
            return {"ok": False, "cases": [], "error": "提示词不存在"}
        return {"ok": True, "cases": list(p.get("cases") or [])}

    def save_case(self, prompt_id: str, case: dict | None = None) -> dict:
        """Create or update one case. Pass id to update; omit for new."""
        p = self._store.get(prompt_id)
        if not p:
            return {"ok": False, "error": "提示词不存在"}
        if p.get("builtin") or p.get("system"):
            return {"ok": False, "error": "内置提示词请先复制后编辑"}
        previous = p.get("cases") or []
        cases = deepcopy(previous)
        case = case if isinstance(case, dict) else {}
        cid = str(case.get("id") or "").strip()
        name = (str(case.get("name") or "用例").strip() or "用例")[:60]
        old = next((c for c in cases if c["id"] == cid), None)
        if cid and old is None:
            return {"ok": False, "error": "用例已删除，请重新打开提示词"}
        values = case.get("values", (old or {}).get("values", {}))
        if not isinstance(values, dict):
            return {"ok": False, "error": "用例变量格式无效"}
        values = {str(k)[:80]: str(v if v is not None else "")[:4000] for k, v in values.items()}
        expect = str(case.get("expect") or "")[:8000]
        check = case.get("check", "contains" if expect.strip() else "none")
        if check not in CASE_CHECKS:
            return {"ok": False, "error": "未知的评测规则"}
        if check in ("contains", "not_contains") and not expect.strip():
            return {"ok": False, "error": "请填写用于检查的期望文本"}
        if check in ("none", "json"):
            expect = ""
        notes = str(case.get("notes") or "")[:500]
        inputs = {"values": values, "expect": expect, "check": check}
        if old is not None:
            if any(old.get(key) != value for key, value in inputs.items()):
                old["last_run"] = {}
            old.update(name=name, notes=notes, **inputs)
        else:
            if len(cases) >= CASES_CAP:
                return {"ok": False, "error": "每个提示词最多 10 个用例"}
            cid = f"case-{uuid.uuid4().hex[:10]}"
            cases.append({"id": cid, "name": name, "notes": notes, "last_run": {}, **inputs})
        updated = self._store.update_cases(prompt_id, previous, cases)
        if not updated:
            return {"ok": False, "error": "用例已变化，请重试"}
        saved = next(c for c in updated["cases"] if c["id"] == cid)
        return {"ok": True, "case": saved, "cases": updated["cases"]}

    def delete_case(self, prompt_id: str, case_id: str) -> dict:
        p = self._store.get(prompt_id)
        if not p:
            return {"ok": False, "error": "提示词不存在"}
        if p.get("builtin") or p.get("system"):
            return {"ok": False, "error": "内置提示词请先复制后编辑"}
        previous = p.get("cases") or []
        cases = [c for c in previous if c["id"] != case_id]
        updated = self._store.update_cases(prompt_id, previous, cases)
        if not updated:
            return {"ok": False, "error": "用例已变化，请重试"}
        return {"ok": True, "cases": updated["cases"]}

    def run_case(self, prompt_id: str, case_id: str, apply_role_system: bool | None = None,
                 mode: str = "preview", body: str | None = None) -> dict:
        batch = self.run_cases(prompt_id, [case_id], apply_role_system, mode, body)
        if not batch["ok"]:
            return batch
        return {"ok": True, **batch["results"][0], "cases": batch["cases"],
                "persisted": batch["persisted"]}

    def run_cases(self, prompt_id: str, case_ids: list | None = None,
                  apply_role_system: bool | None = None, mode: str = "preview",
                  body: str | None = None) -> dict:
        """Render a snapshot of the cases and optionally send them to the default model."""
        if mode not in ("preview", "model"):
            return {"ok": False, "error": "未知的运行方式"}
        p = self._store.get(prompt_id)
        if not p:
            return {"ok": False, "error": "提示词不存在"}
        previous = p.get("cases") or []
        cases = deepcopy(previous)
        if case_ids is not None and (
            not isinstance(case_ids, list) or not case_ids
            or any(cid not in [c["id"] for c in cases] for cid in case_ids)
        ):
            return {"ok": False, "error": "用例不存在"}
        selected = cases if case_ids is None else [c for c in cases if c["id"] in case_ids]
        if not selected:
            return {"ok": False, "error": "请先保存用例"}

        target = None
        if mode == "model":
            target = self._evaluation_target()
            if target is None:
                return self._evaluation_model_error()

        use_system = (self.get_settings().get("apply_role_system_prompt", True)
                      if apply_role_system is None else bool(apply_role_system))
        system = self._role_system_prompt_for(role_id=p["role_id"]) if use_system else ""
        template = p["body"] if body is None else body
        results = []
        for case in selected:
            result = self._evaluate_case(case, template, system, target)
            results.append(result)
            if target:
                case["last_run"] = result["last_run"]

        updated = None
        if target and not (p.get("builtin") or p.get("system")):
            updated = self._store.update_cases(prompt_id, previous, cases, body=normalize_newlines(template))
        return {"ok": True, "results": results, "cases": updated["cases"] if updated else None,
                "persisted": bool(updated)}

    @staticmethod
    def _evaluate_case(case: dict, template: str, system: str, target: dict | None) -> dict:
        from ai_service import run_parallel_test

        report = analyze(template, case["values"])
        rendered = report["rendered"]
        final = Api._format_rendered_prompt(rendered, system)["final"]
        expect = case["expect"].strip()
        check = case["check"]
        output = error = ""
        soft = None
        if report["missing"]:
            error = "缺少必填变量：" + "、".join(report["missing"])
        elif report["issue_counts"]["error"]:
            error = next(issue["message"] for issue in report["issues"] if issue["level"] == "error")
        elif not rendered.strip():
            error = "渲染内容为空"
        elif target:
            try:
                rows = run_parallel_test([target], rendered=rendered, system=system,
                                         temperature=0, timeout=30.0)
                row = (rows or [{}])[0]
                if row.get("ok"):
                    output = row.get("text") or ""
                    if output.strip():
                        soft = _check_case_output(output, expect, check)
                    else:
                        error = "模型返回了空输出"
                else:
                    error = row.get("error") or "模型请求失败"
            except Exception as exc:
                error = str(exc) or "模型请求失败"
        match = "error" if error else {True: "pass", False: "fail", None: "n/a"}[soft]
        model = target["model"] if target else ""
        last_run = {"at": datetime.now().isoformat(timespec="seconds"), "output": output[:8000],
                    "ok": match in ("pass", "n/a"), "match": match, "error": error[:500], "model": model}
        return {"id": case["id"], "name": case["name"], "used_ai": target is not None,
                "rendered": rendered[:8000], "final": final[:8000], "output": output[:8000],
                "expect": expect, "check": check, "match": match, "soft_match": soft,
                "error": error[:500], "model": model, "applied_role_system": bool(system),
                "last_run": last_run, "dry_run": target is None}

    def _evaluation_target(self) -> dict | None:
        targets = self._resolve_targets({})
        if targets and targets[0].get("model") and targets[0].get("api_key"):
            return targets[0]
        return None

    @staticmethod
    def _evaluation_model_error() -> dict:
        return {"ok": False, "error": "请在设置 → AI 模型中配置默认模型及 API Key"}

    def run_comparison(self, prompt_id: str, baseline_id: str, body: str,
                       apply_role_system: bool) -> dict:
        prompt = self._store.get(prompt_id)
        if not prompt or not prompt.get("cases"):
            return {"ok": False, "error": "请先保存评测用例"}
        baseline = self._revisions.get(prompt_id, baseline_id) if self._revisions else None
        if not baseline:
            return {"ok": False, "error": "基线版本不存在"}
        if not isinstance(body, str):
            return {"ok": False, "error": "当前稿正文格式无效"}
        body = normalize_newlines(body)
        if body == baseline["body"]:
            return {"ok": False, "error": "当前稿与基线正文相同，请选择其他版本"}
        fixture = {
            "format": evaluation_store.FIXTURE_FORMAT, "version": 1,
            "prompt_id": prompt_id, "prompt_name": prompt["name"],
            "baseline": {"id": baseline_id, "saved_at": baseline["saved_at"],
                         "label": baseline["note"] or baseline["name"], "body": baseline["body"]},
            "current": {"body": body},
            "system": self._role_system_prompt_for(role_id=prompt["role_id"]) if apply_role_system else "",
            "cases": [{key: case[key] for key in ("id", "name", "values", "check", "expect")}
                      for case in prompt["cases"]],
        }
        return self._run_comparison(fixture)

    def list_comparisons(self, prompt_id: str) -> list[dict]:
        return evaluation_store.list_runs(prompt_id)

    def get_comparison(self, prompt_id: str, run_id: str) -> dict:
        run = evaluation_store.get(prompt_id, run_id)
        return {"ok": True, "run": run} if run else {"ok": False, "error": "找不到这次评测"}

    def rerun_comparison(self, prompt_id: str, run_id: str) -> dict:
        if not self._store.get(prompt_id):
            return {"ok": False, "error": "提示词不存在"}
        run = evaluation_store.get(prompt_id, run_id)
        if not run:
            return {"ok": False, "error": "找不到这次评测"}
        return self._run_comparison(run["fixture"])

    def load_comparison_fixture(self) -> dict:
        from atomic_io import MAX_BACKUP_FILE_BYTES
        path = self._open_dialog(("JSON (*.json)",))
        if not path:
            return {"ok": False, "cancelled": True}
        try:
            with Path(path).open("rb") as file:
                content = file.read(MAX_BACKUP_FILE_BYTES + 1)
            if len(content) > MAX_BACKUP_FILE_BYTES:
                raise ValueError("用例 JSON 超过文件大小上限")
            fixture = evaluation_store.validate_fixture(json.loads(content.decode("utf-8-sig")))
        except (OSError, ValueError, RecursionError) as exc:
            return {"ok": False, "error": f"无法读取用例 JSON：{exc}"}
        return {"ok": True, "fixture": fixture}

    def run_comparison_fixture(self, prompt_id: str, value: dict) -> dict:
        if not self._store.get(prompt_id):
            return {"ok": False, "error": "提示词不存在"}
        try:
            fixture = evaluation_store.validate_fixture(value)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        fixture["prompt_id"] = prompt_id
        return self._run_comparison(fixture)

    def _run_comparison(self, fixture: dict) -> dict:
        target = self._evaluation_target()
        if target is None:
            return self._evaluation_model_error()
        fixture["model"] = {"name": target["model"], "provider": target.get("provider", ""),
                            "temperature": 0}
        summary = dict.fromkeys(evaluation_store.CHANGES, 0)
        results = []
        for case in fixture["cases"]:
            baseline = self._evaluate_case(case, fixture["baseline"]["body"], fixture["system"], target)
            current = self._evaluate_case(case, fixture["current"]["body"], fixture["system"], target)
            change = evaluation_store.classify(baseline["match"], current["match"])
            summary[change] += 1
            results.append({"name": case["name"], "baseline": baseline, "current": current, "change": change})
        run = {"id": "e-" + uuid.uuid4().hex, "at": datetime.now().astimezone().isoformat(timespec="seconds"),
               "fixture": fixture, "summary": summary, "results": results}
        try:
            evaluation_store.save(run)
        except (OSError, ValueError) as exc:
            return {"ok": True, "run": run, "save_error": str(exc)}
        return {"ok": True, "run": run}

    def export_comparison(self, prompt_id: str, run_id: str, kind: str) -> dict:
        run = evaluation_store.get(prompt_id, run_id)
        if not run:
            return {"ok": False, "error": "找不到这次评测"}
        if kind not in ("markdown", "fixture"):
            return {"ok": False, "error": "未知的导出格式"}
        suffix, filter_name = ("md", "Markdown") if kind == "markdown" else ("json", "JSON")
        filename = _safe_filename(run["fixture"]["prompt_name"]) + "-comparison." + suffix
        path = self._save_dialog(filename, (f"{filter_name} (*.{suffix})",))
        if not path:
            return {"ok": False, "cancelled": True}
        try:
            if kind == "markdown":
                Path(path).write_text(evaluation_store.markdown(run), encoding="utf-8")
            else:
                from atomic_io import write_json_atomic
                write_json_atomic(Path(path), run["fixture"], backup=False)
        except OSError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "path": path}

    # ------------------------------------------------------------ organize
    def set_favorite(self, prompt_id: str, on: bool) -> dict:
        p = self._store.set_flags(prompt_id, favorite=bool(on))
        return {"ok": bool(p), "prompt": p}

    def set_pinned(self, prompt_id: str, on: bool) -> dict:
        p = self._store.set_flags(prompt_id, pinned=bool(on))
        return {"ok": bool(p), "prompt": p}

    def set_tags(self, prompt_id: str, tags) -> dict:
        p = self._store.set_tags(prompt_id, tags)
        return {"ok": bool(p), "prompt": p, "tags": self._store.all_tags()}

    def set_keywords(self, prompt_id: str, keywords) -> dict:
        p = self._store.set_keywords(prompt_id, keywords)
        return {"ok": bool(p), "prompt": p}

    def list_tags(self) -> list:
        return self._store.all_tags()

    # ------------------------------------------------------------ tree (2.8)
    def get_tree(self, query: str = "") -> dict:
        return self._store.tree(query or "")

    def list_roles(self) -> list:
        return self._store.roles()

    def list_categories(self, role_id: str = "") -> list:
        return self._store.categories(role_id or None)

    def create_role(self, name: str = "", icon: str = "folder", description: str = "") -> dict:
        r = self._store.create_role(name or "", icon or "folder", description or "")
        return {"ok": True, "role": r}

    def rename_role(self, role_id: str, name: str) -> dict:
        r = self._store.rename_role(role_id, name)
        return {"ok": bool(r), "role": r, "error": None if r else "无法重命名（内置角色请「复制后编辑」提示词）"}

    def update_role(self, role_id: str, patch: dict | None = None) -> dict:
        r = self._store.update_role(role_id, patch or {})
        return {"ok": bool(r), "role": r, "error": None if r else "角色不存在"}

    def get_role_system_prompt(self, role_id: str) -> dict:
        r = self._store.get_role(role_id)
        if not r:
            return {"ok": False, "system_prompt": "", "error": "角色不存在"}
        return {"ok": True, "role_id": r["id"], "name": r.get("name") or "",
                "system_prompt": r.get("system_prompt") or "", "builtin": bool(r.get("builtin"))}

    def set_role_system_prompt(self, role_id: str, text: str = "") -> dict:
        r = self._store.set_role_system_prompt(role_id, text or "")
        return {"ok": bool(r), "role": r, "error": None if r else "角色不存在"}

    def delete_role(self, role_id: str) -> dict:
        return self._store.delete_role(role_id)

    def reorder_roles(self, role_ids: list) -> dict:
        return self._store.reorder_roles(list(role_ids or []))

    def create_category(self, role_id: str, name: str = "") -> dict:
        c = self._store.create_category(role_id, name or "")
        return {"ok": bool(c), "category": c}

    def rename_category(self, category_id: str, name: str) -> dict:
        c = self._store.rename_category(category_id, name)
        return {"ok": bool(c), "category": c, "error": None if c else "无法重命名内置分类"}

    def delete_category(self, category_id: str) -> dict:
        return self._store.delete_category(category_id)

    def reorder_categories(self, role_id: str, category_ids: list) -> dict:
        return self._store.reorder_categories(role_id, list(category_ids or []))

    def move_prompt(self, prompt_id: str, category_id: str) -> dict:
        p = self._store.move_prompt(prompt_id, category_id)
        return {"ok": bool(p), "prompt": p}

    def move_prompt_to_role(self, prompt_id: str, role_id: str) -> dict:
        """Move user prompt into a role group. Builtins: refuse with Chinese error."""
        p0 = self._store.get(prompt_id)
        if p0 and (p0.get("builtin") or p0.get("system")):
            return {"ok": False, "prompt": None, "error": "内置提示词请先复制后编辑"}
        p = self._store.move_prompt_to_role(prompt_id, role_id)
        if not p:
            return {"ok": False, "prompt": None, "error": "无法移动到该角色"}
        return {"ok": True, "prompt": p}

    def breadcrumb(self, prompt_id: str) -> dict:
        return self._store.breadcrumb(prompt_id)

    def copy_builtin(self, prompt_id: str) -> dict:
        p = self._store.copy_builtin(prompt_id)
        return {"ok": bool(p), "prompt": p}

    def archive_prompt(self, prompt_id: str) -> dict:
        p = self._store.archive(prompt_id)
        return {"ok": bool(p), "prompt": p}

    def unarchive_prompt(self, prompt_id: str) -> dict:
        p = self._store.unarchive(prompt_id)
        return {"ok": bool(p), "prompt": p}

    def batch_archive(self, ids: list) -> dict:
        return self._store.batch_archive(list(ids or []))

    def batch_delete(self, ids: list) -> dict:
        r = self._store.batch_delete(list(ids or []))
        if self._revisions:
            for t in r.get("taken") or []:
                try:
                    self._revisions.purge_prompt((t.get("prompt") or {}).get("id") or "")
                except Exception:
                    pass
        return r

    def restore_many(self, taken: list) -> dict:
        n = self._store.restore_many(list(taken or []))
        return {"ok": n > 0, "count": n}

    def export_selected(self, ids: list) -> dict:
        ids = set(str(x) for x in (ids or []))
        payload = self._store.export_payload()
        payload["prompts"] = [p for p in payload["prompts"] if p["id"] in ids]
        if not payload["prompts"]:
            return {"ok": False, "error": "未选择提示词"}
        path = self._save_dialog("promptbuilder_selected.json", ("JSON (*.json)",))
        if not path:
            return {"ok": False, "cancelled": True}
        from atomic_io import write_json_atomic
        write_json_atomic(Path(path), payload, backup=False)
        return {"ok": True, "count": len(payload["prompts"]), "path": path}

    # ------------------------------------------------------------ versions
    def list_revisions(self, prompt_id: str) -> list:
        if not self._revisions:
            return []
        return self._revisions.list(prompt_id)

    def save_revision(self, prompt_id: str, note: str = "") -> dict:
        p = self._store.get(prompt_id)
        if not p or not self._revisions:
            return {"ok": False, "error": "无法保存版本"}
        rev = self._revisions.add(prompt_id, p.get("name") or "", p.get("body") or "",
                                  note=note or "", source="manual", skip_unchanged=False)
        return {"ok": bool(rev), "revision": rev}

    def restore_revision(self, prompt_id: str, rev_id: str) -> dict:
        if not self._revisions:
            return {"ok": False, "error": "无版本历史"}
        rev = self._revisions.get(prompt_id, rev_id)
        if not rev:
            return {"ok": False, "error": "版本不存在"}
        before = self._store.get(prompt_id)
        # snapshot current before restoring
        if before and self._revisions:
            self._revisions.add(prompt_id, before.get("name") or "", before.get("body") or "",
                                note="还原前自动保存", source="auto", skip_unchanged=True)
        p = self._store.update(prompt_id, {"name": rev["name"], "body": rev["body"]})
        return {"ok": bool(p), "prompt": p, "revision": rev}

    def compare_revisions(self, prompt_id: str, rev_a: str, rev_b: str) -> dict:
        """Compare two revisions, or a revision vs current (rev_b == 'current')."""
        if not self._revisions:
            return {"ok": False, "error": "无版本历史"}
        a = self._revisions.get(prompt_id, rev_a)
        if rev_b == "current":
            cur = self._store.get(prompt_id)
            if not cur:
                return {"ok": False, "error": "提示词不存在"}
            b = {"id": "current", "name": cur["name"], "body": cur["body"], "saved_at": cur.get("updated_at")}
        else:
            b = self._revisions.get(prompt_id, rev_b)
        if not a or not b:
            return {"ok": False, "error": "版本不存在"}
        name_a = a.get("name") or ""
        name_b = b.get("name") or ""
        body_a = a.get("body") or ""
        body_b = b.get("body") or ""
        # Combined name+body text for unified view; separate name_diff for UI header
        combined_a = f"# {name_a}\n\n{body_a}"
        combined_b = f"# {name_b}\n\n{body_b}"
        return {
            "ok": True, "a": a, "b": b,
            "diff": _diff_lines(body_a, body_b),
            "name_diff": _diff_lines(name_a, name_b),
            "combined_diff": _diff_lines(combined_a, combined_b),
            "name_changed": name_a != name_b,
        }

    def delete_revision(self, prompt_id: str, rev_id: str) -> dict:
        if not self._revisions:
            return {"ok": False}
        return {"ok": self._revisions.delete(prompt_id, rev_id)}

    # ------------------------------------------------------------ fill history
    def list_history(self, prompt_id: str = "", limit: int = 50) -> list:
        if not self._history:
            return []
        return self._history.list(prompt_id=prompt_id or None, limit=int(limit or 50))

    def get_history(self, hid: str) -> dict | None:
        if not self._history:
            return None
        return self._history.get(hid)

    def clear_history(self, prompt_id: str = "") -> dict:
        if not self._history:
            return {"ok": False, "count": 0}
        n = self._history.clear(prompt_id=prompt_id or None)
        return {"ok": True, "count": n}

    def delete_history(self, hid: str) -> dict:
        if not self._history:
            return {"ok": False}
        return {"ok": self._history.delete(hid)}

    def rerun_history(self, hid: str) -> dict:
        """Return prompt + values so the UI can re-open the form / insert again."""
        h = self.get_history(hid)
        if not h:
            return {"ok": False, "error": "记录不存在"}
        p = self._store.get(h["prompt_id"])
        return {"ok": True, "history": h, "prompt": p,
                "prompt_missing": p is None}

    # ------------------------------------------------------------ observe / maintain
    def get_stats(self) -> dict:
        return self._store.local_stats()

    def health_check(self) -> dict:
        return self._store.health_check()

    def backup_data(self) -> dict:
        """Zip the whole data folder (prompts, settings, revisions, history, backups)."""
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        path = self._save_dialog(f"PromptBuilder-backup-{stamp}.zip", ("ZIP (*.zip)",))
        if not path:
            return {"ok": False, "cancelled": True}
        root = data_dir()
        try:
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for fp in root.rglob("*"):
                    if not fp.is_file():
                        continue
                    # skip nested backup zips the user may have saved inside data_dir
                    if fp.suffix.lower() == ".zip" and "backup" in fp.name.lower():
                        continue
                    zf.write(fp, arcname=str(fp.relative_to(root)))
            return {"ok": True, "path": path, "bytes": Path(path).stat().st_size}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def restore_data_backup(self) -> dict:
        """Restore from a zip previously made by backup_data. Does NOT wipe unknown files."""
        path = self._open_dialog(("ZIP (*.zip)",))
        if not path:
            return {"ok": False, "cancelled": True}
        root = data_dir()
        try:
            # safety snapshot of current library first
            from atomic_io import snapshot
            try:
                snapshot(prompts_path(), backups_dir(), keep=10, min_interval_s=0)
            except Exception:
                pass
            from atomic_io import extract_backup_zip
            extracted = extract_backup_zip(Path(path), root)
            # reload in-memory stores
            self._store.load()
            if self._revisions:
                self._revisions.load()
            if self._history:
                self._history.load()
            return {"ok": True, "extracted": extracted, "count": len(extracted),
                    "restart_hint": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ------------------------------------------------------------ debug
    def analyze(self, body: str, values: dict | None = None) -> dict:
        return analyze(body or "", values or {})

    def sample_values(self, body: str) -> dict:
        return sample_values(variables_of(body or ""))

    def _role_system_prompt_for(self, prompt_id: str = "", role_id: str = "") -> str:
        rid = (role_id or "").strip()
        if not rid and prompt_id:
            p = self._store.get(prompt_id)
            if p:
                rid = p.get("role_id") or ""
        if not rid:
            return ""
        r = self._store.get_role(rid)
        return (r.get("system_prompt") or "").strip() if r else ""

    def render_prompt(self, body: str = "", values: dict | None = None,
                      prompt_id: str = "", role_id: str = "",
                      apply_role_system: bool | None = None) -> dict:
        """Render body with values; optionally prepend role system_prompt."""
        from prompt_syntax import render as _render
        rendered = _render(body or "", values or {})
        settings = self.get_settings()
        use = settings.get("apply_role_system_prompt", True) if apply_role_system is None else bool(apply_role_system)
        sp = self._role_system_prompt_for(prompt_id, role_id) if use else ""
        return self._format_rendered_prompt(rendered, sp)

    @staticmethod
    def _format_rendered_prompt(rendered: str, sp: str) -> dict:
        final = sp + "\n\n---\n\n" + rendered if sp else rendered
        return {"ok": True, "rendered": rendered, "final": final, "system_prompt": sp,
                "applied": bool(sp), "separator": "---"}

    def copy_text(self, text: str, prompt_id: str = "", values: dict | None = None) -> dict:
        try:
            import winput
            ok = winput.set_text(text or "")
            if ok and prompt_id:
                self._store.touch_used(prompt_id, values or {})
                self._record_fill(prompt_id, values or {}, text or "")
            return {"ok": ok}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ------------------------------------------------------------ import / export
    def _save_dialog(self, filename: str, types: tuple) -> str | None:
        import webview
        if not self._window:
            return None
        return _dialog_path(self._window.create_file_dialog(
            webview.SAVE_DIALOG, directory="", save_filename=filename, file_types=types))

    def _open_dialog(self, types: tuple, multiple: bool = False):
        import webview
        if not self._window:
            return None
        res = self._window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=multiple, file_types=types)
        if not res:
            return None
        return list(res) if multiple else _dialog_path(res)

    def _folder_dialog(self) -> str | None:
        import webview
        if not self._window:
            return None
        return _dialog_path(self._window.create_file_dialog(webview.FileDialog.FOLDER, allow_multiple=False))

    def inspect_skill_directory(self) -> dict:
        source = self._folder_dialog()
        if not source:
            return {"ok": False, "cancelled": True}
        self._skill_preview = None
        try:
            preview = inspect_agent_skill(Path(source))
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        preview_id = uuid.uuid4().hex
        self._skill_preview = (preview_id, preview)
        return {"ok": True, "id": preview_id, **preview.as_dict()}

    def export_skill_directory(self, preview_id: str) -> dict:
        selected = self._skill_preview
        if not selected or selected[0] != preview_id or selected[1].errors:
            return {"ok": False, "error": "请先检查并预览要导出的技能目录。"}
        parent = self._folder_dialog()
        if not parent:
            return {"ok": False, "cancelled": True}
        if self._skill_preview is not selected:
            return {"ok": False, "error": "技能预览已切换，请重新选择要导出的目录。"}
        try:
            destination = export_agent_skill(selected[1], Path(parent))
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "path": str(destination)}

    def export_library(self) -> dict:
        path = self._save_dialog("promptbuilder_prompts.json", ("JSON (*.json)",))
        if not path:
            return {"ok": False, "cancelled": True}
        payload = self._store.export_payload()
        from atomic_io import write_json_atomic
        write_json_atomic(Path(path), payload, backup=False)
        return {"ok": True, "count": len(payload["prompts"]), "path": path}

    def import_library(self) -> dict:
        path = self._open_dialog(("JSON (*.json)",))
        if not path:
            return {"ok": False, "cancelled": True}
        try:
            if Path(path).stat().st_size > 20 * 1024 * 1024:
                return {"ok": False, "error": "文件过大（超过 20 MB）"}
            raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        except Exception as e:
            return {"ok": False, "error": f"读取失败：{e}"}
        return self._store.import_payload(raw)

    def export_markdown(self, prompt_id: str) -> dict:
        p = self._store.get(prompt_id)
        if not p:
            return {"ok": False, "error": "提示词不存在"}
        path = self._save_dialog(_safe_filename(p["name"]) + ".md", ("Markdown (*.md)", "All files (*.*)"))
        if not path:
            return {"ok": False, "cancelled": True}
        Path(path).write_text(p["body"], encoding="utf-8")
        return {"ok": True, "path": path}

    def import_markdown(self) -> dict:
        paths = self._open_dialog(("Markdown (*.md;*.markdown;*.txt)", "All files (*.*)"), multiple=True)
        if not paths:
            return {"ok": False, "cancelled": True}
        created, errors = [], []
        for pth in paths:
            try:
                created.append(self._store.import_markdown(pth)["id"])
            except Exception as e:
                errors.append(f"{Path(pth).name}: {e}")
        return {"ok": bool(created), "count": len(created), "ids": created, "errors": errors}

    # ------------------------------------------------------------ settings
    def get_settings(self) -> dict:
        s = load_settings()
        s["autostart"] = self._autostart_on()
        # never send raw encrypted blobs to UI list views — use list_ai_profiles
        if "ai_profiles" in s:
            s["ai_profiles"] = self._public_ai_profiles(s.get("ai_profiles") or [])
        return s

    def set_settings(self, patch: dict) -> dict:
        # AI profiles go through save_ai_profile / delete_ai_profile — never via set_settings
        patch = {k: v for k, v in dict(patch or {}).items()
                 if k not in ("admin_mode", "ai_profiles", "ai_default_profile")}  # see set_admin_mode / AI APIs
        err = ""
        if "autostart" in patch:
            try:
                err = self._apply_autostart(bool(patch["autostart"]))
            except Exception as e:
                err = str(e)
        cur = save_settings(patch)
        quick = None
        if self._on_settings_changed and any(k in patch for k in ("quick_enabled",
                                                                 "quick_exclude", "quick_skip_fullscreen",
                                                                 "quick_preview", "theme", "quick_follow")):
            quick = self._on_settings_changed(cur)
        return {"ok": not err, "error": err, "settings": self.get_settings(),
                "quick": quick or self.quick_status()}

    def _apply_autostart(self, on: bool) -> str:
        from autostart import set_autostart
        from winapi import self_elevated
        if load_settings().get("admin_mode") and self_elevated():
            import elevation
            if elevation.task_exists():
                r = elevation.register(on)
                set_autostart(False)
                return "" if r.get("ok") else (r.get("error") or "开机自启设置失败")
        r = set_autostart(on)
        return "" if r.get("ok") else (r.get("error") or "开机自启设置失败")

    def _autostart_on(self) -> bool:
        try:
            from autostart import is_autostart_enabled
            if is_autostart_enabled():
                return True
        except Exception:
            pass
        s = load_settings()
        return bool(s.get("admin_mode") and s.get("autostart"))

    # ------------------------------------------------------------ admin mode
    def admin_status(self) -> dict:
        import elevation
        from winapi import self_elevated
        s = load_settings()
        return {"supported": elevation.supported(), "enabled": bool(s.get("admin_mode")),
                "elevated": self_elevated(), "task": elevation.task_exists()}

    def set_admin_mode(self, on: bool) -> dict:
        import elevation
        from autostart import set_autostart
        from winapi import self_elevated
        on = bool(on)
        autostart = self._autostart_on()
        elevated = self_elevated()
        if on:
            r = elevation.register(autostart) if elevated else \
                elevation.run_elevated_helper(elevation.REGISTER_ARG, "--autostart" if autostart else "")
            if not r.get("ok"):
                return {**r, "status": self.admin_status()}
            if autostart:
                set_autostart(False)
            save_settings({"admin_mode": True, "autostart": autostart})
            return {"ok": True, "restart": not elevated, "status": self.admin_status()}
        r = elevation.unregister() if elevated else (
            elevation.run_elevated_helper(elevation.UNREGISTER_ARG) if elevation.task_exists() else {"ok": True})
        if not r.get("ok"):
            return {**r, "status": self.admin_status()}
        save_settings({"admin_mode": False, "autostart": autostart})
        if autostart:
            set_autostart(True)
        return {"ok": True, "restart": elevated, "status": self.admin_status()}

    def restart_app(self, elevated: bool) -> dict:
        if not self._restart:
            return {"ok": False, "error": "不支持"}
        return self._restart(bool(elevated))

    # ------------------------------------------------------------ misc
    def complete_onboarding(self) -> dict:
        from settings_store import ONBOARDING_VERSION
        save_settings({"onboarding": ONBOARDING_VERSION})
        return {"ok": True}

    
    def open_external(self, url: str = "") -> dict:
        """Open an https URL in the system browser."""
        import webbrowser
        u = str(url or "").strip()
        if not (u.startswith("https://") or u.startswith("http://")):
            return {"ok": False, "error": "仅允许 http(s) 链接"}
        try:
            webbrowser.open(u)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def open_data_dir(self) -> dict:
        try:
            os.startfile(str(data_dir()))  # type: ignore[attr-defined]
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def quick_status(self) -> dict:
        if self._get_quick_status:
            try:
                return self._get_quick_status()
            except Exception as e:
                return {"mode": "error", "error": str(e)}
        return {"mode": "off"}




    # ------------------------------------------------------------ plugin marketplace (2.15) — internal store only
    def list_plugins(self) -> dict:
        from plugin_store import ensure_seed_installed, list_plugins
        try:
            ensure_seed_installed()
        except Exception:
            pass
        return list_plugins()

    def install_plugin(self, plugin_id: str, ref: str = "") -> dict:
        from plugin_store import install_plugin, ensure_seed_installed
        ensure_seed_installed()
        return install_plugin(str(plugin_id or ""), ref=str(ref or ""))

    def update_plugin(self, plugin_id: str) -> dict:
        from plugin_store import update_plugin
        return update_plugin(str(plugin_id or ""))

    def uninstall_plugin(self, plugin_id: str, delete_files: bool = True) -> dict:
        from plugin_store import uninstall_plugin
        return uninstall_plugin(str(plugin_id or ""), delete_files=bool(delete_files))

    def delete_plugin(self, plugin_id: str) -> dict:
        from plugin_store import delete_plugin
        return delete_plugin(str(plugin_id or ""))

    def set_plugin_enabled(self, plugin_id: str, enabled: bool = True) -> dict:
        from plugin_store import set_plugin_enabled
        return set_plugin_enabled(str(plugin_id or ""), bool(enabled))

    def open_plugins_dir(self) -> dict:
        from plugin_store import plugins_dir
        try:
            os.startfile(str(plugins_dir()))  # type: ignore[attr-defined]
            return {"ok": True, "path": str(plugins_dir())}
        except Exception:
            try:
                import subprocess, sys
                path = str(plugins_dir())
                if sys.platform == "darwin":
                    subprocess.Popen(["open", path])
                else:
                    subprocess.Popen(["xdg-open", path])
                return {"ok": True, "path": path}
            except Exception as e:
                return {"ok": False, "error": str(e)}


    # ------------------------------------------------------------ prompt DB + app update (2.15)
    def get_prompt_db_status(self) -> dict:
        from prompt_catalog import catalog_status
        from library_model import load_builtins
        bun = load_builtins()
        st = catalog_status(bundled_count=len(bun.get("prompts") or []))
        st["builtins_source"] = bun.get("source") or {}
        st["ok"] = True
        return st

    def check_prompt_db_update(self) -> dict:
        """Check GitHub prompts.chat for a newer prompts.csv (does not download full body unless needed)."""
        from prompt_catalog import check_remote, load_meta
        return check_remote(load_meta())

    def update_prompt_db(self, include_zh: bool = True) -> dict:
        """Download prompts.chat CSV (+ ZH companion) and rebuild local prompt DB overlay, then remesh builtins."""
        from prompt_catalog import apply_remote_update
        r = apply_remote_update(include_zh=bool(include_zh))
        if not r.get("ok"):
            return r
        # Remerge builtins from overlay into the live store
        try:
            import library_model as _lm
            _lm._BUILTINS_CACHE = None
            changed = self._store._merge_builtins()
            self._store._normalize_prompt_placement()
            if changed:
                self._store.save()
        except Exception as e:
            return {"ok": False, "error": f"提示词库已下载，但合并失败：{e}", "meta": r.get("meta")}
        sort = load_settings().get("library_sort") or "recent"
        return {
            **r,
            "tree": self._store.tree(""),
            "prompts": self._store.list(sort=sort),
            "prompt_db": self.get_prompt_db_status(),
        }

    def check_app_update(self) -> dict:
        """Compare APP_VERSION with latest GitHub release (app installer update, not prompt DB)."""
        try:
            from github_release_update import check_for_update
            info = check_for_update("prompt-builder", APP_VERSION, owner="gatesenman")
            return {
                "ok": bool(info.ok),
                "update_available": bool(info.available),
                "current": info.current or APP_VERSION,
                "latest": info.latest or APP_VERSION,
                "release_url": info.release_url or "https://github.com/gatesenman/prompt-builder/releases",
                "download_url": info.download_url or "",
                "name": info.asset_name or "",
                "message": info.message or "",
                "error": None if info.ok else info.message,
            }
        except Exception:
            pass
        import json
        import urllib.request
        url = "https://api.github.com/repos/gatesenman/prompt-builder/releases/latest"
        req = urllib.request.Request(url, headers={
            "User-Agent": f"PromptBuilder/{APP_VERSION}",
            "Accept": "application/vnd.github+json",
        })
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            return {"ok": False, "error": f"无法检查应用更新：{e}", "update_available": False,
                    "current": APP_VERSION}
        tag = str(data.get("tag_name") or "").lstrip("vV")
        html = data.get("html_url") or "https://github.com/gatesenman/prompt-builder/releases"
        available = bool(tag) and tag != APP_VERSION
        return {
            "ok": True,
            "update_available": available,
            "current": APP_VERSION,
            "latest": tag or APP_VERSION,
            "release_url": html,
            "name": data.get("name") or "",
            "message": f"发现新版本 {tag}" if available else "已是最新版本",
        }

    def set_prompt_locale(self, locale: str = "zh") -> dict:
        locale = (locale or "zh").strip().lower()
        if locale not in ("zh", "en"):
            return {"ok": False, "error": "locale 仅支持 zh / en"}
        save_settings({"prompt_locale": locale})
        return {"ok": True, "settings": self.get_settings()}

    def prompt_localized(self, prompt_id: str, locale: str = "") -> dict:
        """Return a prompt with name/body switched to zh or en when bilingual fields exist."""
        p = self._store.get(prompt_id)
        if not p:
            return {"ok": False, "error": "未找到提示词"}
        loc = (locale or load_settings().get("prompt_locale") or "zh").strip().lower()
        out = dict(p)
        if loc == "en":
            if out.get("name_en"):
                out["name"] = out["name_en"]
            if out.get("body_en"):
                out["body"] = out["body_en"]
        else:
            if out.get("name_zh"):
                out["name"] = out["name_zh"]
            if out.get("body_zh"):
                out["body"] = out["body_zh"]
            elif out.get("body_en") and not out.get("body"):
                out["body"] = out["body_en"]
        out["display_locale"] = loc
        return {"ok": True, "prompt": out}

    def ai_create_prompt(self, goal: str, audience: str = "", extra: str = "",
                         profile_id: str = "", model: str = "",
                         role_id: str = "", category_id: str = "",
                         name: str = "") -> dict:
        """Generate a prompt with AI and save it as a new user prompt (optional category)."""
        from ai_service import run_generate
        targets = self._ai_targets(profile_id, model)
        if not targets:
            return {"ok": False, "error": "请先在设置中配置至少一个 AI 模型，并填入 API Key"}
        r = run_generate(targets[0], goal, audience, extra)
        if not r.get("ok"):
            return r
        body = (r.get("text") or "").strip()
        if not body:
            return {"ok": False, "error": "AI 未返回内容"}
        title = (name or "").strip() or (goal.strip().splitlines()[0][:40] if goal.strip() else "AI 生成的提示词")
        kwargs = {}
        if role_id:
            kwargs["role_id"] = role_id
        if category_id:
            kwargs["category_id"] = category_id
        p = self._store.create(title, body, **kwargs)
        # tag as AI-created
        try:
            tags = list(p.get("tags") or [])
            if "AI生成" not in tags:
                tags.append("AI生成")
            p = self._store.set_tags(p["id"], tags) or p
        except Exception:
            pass
        return {"ok": True, "prompt": p, "text": body, "model": r.get("model"), "profile_id": r.get("profile_id")}

    # ------------------------------------------------------------ AI workshop (2.11)

    def _public_ai_profiles(self, profiles: list | None = None) -> list:
        from ai_crypto import decrypt_secret, mask_secret
        out = []
        for p in profiles if profiles is not None else (load_settings().get("ai_profiles") or []):
            key = decrypt_secret(p.get("api_key_enc") or "")
            out.append({
                "id": p.get("id"),
                "name": p.get("name"),
                "preset": p.get("preset"),
                "kind": p.get("kind"),
                "base_url": p.get("base_url"),
                "default_model": p.get("default_model"),
                "models": list(p.get("models") or []),
                "has_key": bool(key),
                "api_key_masked": mask_secret(key),
            })
        return out

    def list_ai_presets(self) -> list:
        from ai_providers import list_presets
        return list_presets()

    def list_ai_models(self, spec: dict | None = None) -> dict:
        """Fetch models for a profile or ad-hoc {kind, base_url, api_key, preset, profile_id}."""
        from ai_crypto import decrypt_secret
        from ai_providers import list_models, preset_models
        spec = dict(spec or {})
        kind = str(spec.get("kind") or "openai")
        base_url = str(spec.get("base_url") or "")
        api_key = str(spec.get("api_key") or "")
        preset = str(spec.get("preset") or "")
        pid = str(spec.get("profile_id") or "").strip()
        if pid:
            s = load_settings()
            prof = next((p for p in (s.get("ai_profiles") or []) if p.get("id") == pid), None)
            if prof:
                kind = kind or prof.get("kind") or "openai"
                if not base_url:
                    base_url = prof.get("base_url") or ""
                if not api_key:
                    api_key = decrypt_secret(prof.get("api_key_enc") or "")
                if not preset:
                    preset = prof.get("preset") or ""
                if not kind:
                    kind = prof.get("kind") or "openai"
                # prefer stored kind from profile when caller left default
                if spec.get("kind") in (None, "", "openai") and prof.get("kind"):
                    kind = prof.get("kind") or kind
        # if key empty but profile has key, already filled above
        r = list_models(kind=kind, base_url=base_url, api_key=api_key, preset=preset)
        if (not r.get("models")) and preset:
            r = {"ok": True, "models": preset_models(preset), "source": "preset",
                 "error": r.get("error") or ""}
        return r

    def list_ai_profiles(self) -> dict:
        s = load_settings()
        return {
            "ok": True,
            "profiles": self._public_ai_profiles(),
            "default_profile": s.get("ai_default_profile") or "",
        }

    def save_ai_profile(self, profile: dict) -> dict:
        """Create or update a provider profile. Pass api_key to set/replace; omit/empty to keep."""
        import uuid
        from ai_crypto import decrypt_secret, encrypt_secret, is_masked_secret
        profile = dict(profile or {})
        s = load_settings()
        profiles = list(s.get("ai_profiles") or [])
        pid = str(profile.get("id") or "").strip()
        is_new = not pid
        if is_new:
            pid = "aip-" + uuid.uuid4().hex[:10]
        existing = next((p for p in profiles if p.get("id") == pid), None)
        api_key = profile.get("api_key")
        existing_plain = decrypt_secret((existing or {}).get("api_key_enc") or "")
        if api_key is None or str(api_key).strip() == "" or is_masked_secret(str(api_key), existing_plain):
            enc = (existing or {}).get("api_key_enc") or ""
        else:
            enc = encrypt_secret(str(api_key).strip())
        models = profile.get("models")
        if not isinstance(models, list):
            models = (existing or {}).get("models") or []
        models = [str(m).strip() for m in models if str(m).strip()][:40]
        row = {
            "id": pid,
            "name": str(profile.get("name") or (existing or {}).get("name") or "未命名")[:80],
            "preset": str(profile.get("preset") or (existing or {}).get("preset") or "custom")[:40],
            "kind": str(profile.get("kind") or (existing or {}).get("kind") or "openai")[:20],
            "base_url": str(profile.get("base_url") if profile.get("base_url") is not None else (existing or {}).get("base_url") or "")[:300],
            "api_key_enc": enc,
            "default_model": str(profile.get("default_model") or (existing or {}).get("default_model") or (models[0] if models else ""))[:120],
            "models": models,
        }
        if existing:
            profiles = [row if p.get("id") == pid else p for p in profiles]
        else:
            profiles.append(row)
        patch = {"ai_profiles": profiles}
        if profile.get("make_default") or not s.get("ai_default_profile"):
            patch["ai_default_profile"] = pid
        save_settings(patch)
        return {"ok": True, "profile": self._public_ai_profiles([row])[0],
                "profiles": self._public_ai_profiles()}

    def delete_ai_profile(self, profile_id: str) -> dict:
        s = load_settings()
        profiles = [p for p in (s.get("ai_profiles") or []) if p.get("id") != profile_id]
        patch = {"ai_profiles": profiles}
        if s.get("ai_default_profile") == profile_id:
            patch["ai_default_profile"] = profiles[0]["id"] if profiles else ""
        save_settings(patch)
        return {"ok": True, "profiles": self._public_ai_profiles()}

    def set_ai_default_profile(self, profile_id: str) -> dict:
        s = load_settings()
        ids = {p.get("id") for p in (s.get("ai_profiles") or [])}
        if profile_id and profile_id not in ids:
            return {"ok": False, "error": "配置不存在"}
        save_settings({"ai_default_profile": profile_id or ""})
        return {"ok": True, "default_profile": profile_id or ""}

    def _resolve_targets(self, spec) -> list:
        """spec: profile_id+model | list of {profile_id, model} | {targets: [...]}"""
        from ai_crypto import decrypt_secret
        from ai_service import resolve_target_from_profile
        s = load_settings()
        profiles = {p["id"]: p for p in (s.get("ai_profiles") or [])}
        items = []
        if isinstance(spec, dict) and "targets" in spec:
            items = list(spec.get("targets") or [])
        elif isinstance(spec, list):
            items = spec
        elif isinstance(spec, dict):
            items = [spec]
        else:
            items = []
        out = []
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                continue
            pid = it.get("profile_id") or it.get("id") or s.get("ai_default_profile")
            prof = profiles.get(pid)
            if not prof:
                continue
            key = decrypt_secret(prof.get("api_key_enc") or "")
            model = it.get("model") or prof.get("default_model") or ""
            t = resolve_target_from_profile(prof, key, model)
            t["id"] = f"{pid}:{model}:{i}"
            t["label"] = f"{prof.get('name') or pid} · {model}"
            out.append(t)
        return out

    def ai_generate(self, goal: str, audience: str = "", extra: str = "",
                    profile_id: str = "", model: str = "") -> dict:
        from ai_service import run_generate
        targets = self._resolve_targets({"profile_id": profile_id, "model": model})
        if not targets:
            return {"ok": False, "error": "请先在设置中配置至少一个 AI 模型，并填入 API Key"}
        if not (goal or "").strip():
            return {"ok": False, "error": "请填写目标描述"}
        r = run_generate(targets[0], goal, audience, extra)
        return {"ok": r.get("ok"), "text": r.get("text") or "", "error": r.get("error") or "",
                "latency_ms": r.get("latency_ms"), "model": targets[0].get("model"),
                "label": targets[0].get("label")}

    def ai_rewrite(self, body: str, instruction: str = "",
                   profile_id: str = "", model: str = "") -> dict:
        from ai_service import run_rewrite
        targets = self._resolve_targets({"profile_id": profile_id, "model": model})
        if not targets:
            return {"ok": False, "error": "请先配置 AI 模型与 API Key"}
        if not (body or "").strip():
            return {"ok": False, "error": "正文为空"}
        r = run_rewrite(targets[0], body, instruction)
        return {"ok": r.get("ok"), "text": r.get("text") or "", "error": r.get("error") or "",
                "latency_ms": r.get("latency_ms"), "model": targets[0].get("model"),
                "original": body}

    def ai_review(self, body: str, profile_id: str = "", model: str = "") -> dict:
        from ai_service import run_review
        targets = self._resolve_targets({"profile_id": profile_id, "model": model})
        if not targets:
            return {"ok": False, "error": "请先配置 AI 模型与 API Key"}
        if not (body or "").strip():
            return {"ok": False, "error": "正文为空"}
        r = run_review(targets[0], body)
        return {"ok": r.get("ok"), "text": r.get("text") or "", "error": r.get("error") or "",
                "latency_ms": r.get("latency_ms"), "model": targets[0].get("model")}

    def ai_parallel_test(self, rendered: str = "", targets: list | None = None,
                         system: str = "", user: str = "") -> dict:
        from ai_service import run_parallel_test
        ts = self._resolve_targets(targets or [])
        if not ts:
            return {"ok": False, "error": "请至少选择一个模型"}
        if not ((rendered or user or "").strip()):
            return {"ok": False, "error": "测试内容为空 — 请先在表单填好变量并预览"}
        rows = run_parallel_test(ts, rendered=rendered, system=system, user=user)
        return {"ok": True, "results": rows}

    def ai_fill_form(self, variables: list | None = None, user_text: str = "",
                     profile_id: str = "", model: str = "") -> dict:
        """Fill variable form from natural language (// quick form + optional main UI)."""
        from ai_service import run_fill_form
        targets = self._resolve_targets({"profile_id": profile_id, "model": model})
        if not targets or not (targets[0].get("api_key") or "").strip():
            return {"ok": False, "values": {}, "error": "请先在设置 → AI 模型中配置 API Key",
                    "need_settings": True}
        r = run_fill_form(targets[0], variables or [], user_text)
        r["need_settings"] = False
        if "label" not in r:
            r["label"] = targets[0].get("label")
        if "model" not in r:
            r["model"] = targets[0].get("model")
        return r

    def ai_judge(self, rendered: str, results: list, profile_id: str = "", model: str = "") -> dict:

        """Optional AI judge: score each parallel-test output 1–5 with short rationale."""
        from ai_service import run_judge
        targets = self._resolve_targets({"profile_id": profile_id, "model": model})
        if not targets:
            return {"ok": False, "error": "请配置用于打分的评判模型与 API Key"}
        if not results:
            return {"ok": False, "error": "没有可打分的结果"}
        r = run_judge(targets[0], rendered or "", results or [])
        return {"ok": r.get("ok"), "scores": r.get("scores") or [], "text": r.get("text") or "",
                "error": r.get("error") or "", "latency_ms": r.get("latency_ms"),
                "model": targets[0].get("model")}

    def save_ai_run(self, prompt_id: str, run: dict) -> dict:
        """Persist last multi-model test run on the prompt (local)."""
        if not isinstance(run, dict):
            return {"ok": False, "error": "无效的试跑数据"}
        # cap payload
        results = []
        for row in (run.get("results") or [])[:12]:
            if not isinstance(row, dict):
                continue
            results.append({
                "id": str(row.get("id") or "")[:80],
                "label": str(row.get("label") or "")[:80],
                "model": str(row.get("model") or "")[:80],
                "ok": bool(row.get("ok")),
                "text": str(row.get("text") or "")[:8000],
                "error": str(row.get("error") or "")[:500],
                "latency_ms": int(row.get("latency_ms") or 0),
                "user_score": int(row.get("user_score") or 0),
                "ai_score": int(row.get("ai_score") or 0),
                "ai_note": str(row.get("ai_note") or "")[:400],
            })
        payload = {
            "at": run.get("at") or "",
            "rendered_preview": str(run.get("rendered_preview") or "")[:400],
            "results": results,
            "sort": str(run.get("sort") or "score"),
        }
        p = self._store.update(prompt_id, {"last_ai_run": payload})
        return {"ok": bool(p), "prompt": p}

    # ------------------------------------------------------------ window
    def hide_window(self) -> dict:
        if self._on_hide:
            self._on_hide()
        return {"ok": True}

    def quit_app(self) -> dict:
        if self._on_quit:
            self._on_quit()
        return {"ok": True}
