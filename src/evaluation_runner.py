"""Shared prompt evaluation for the desktop editor and the headless command."""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from urllib.parse import quote

from evaluation_store import CHANGES, classify
from prompt_syntax import analyze, format_rendered_prompt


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


def evaluate_case(case: dict, template: str, system: str, target: dict | None) -> dict:
    from ai_service import run_parallel_test

    report = analyze(template, case["values"])
    rendered = report["rendered"]
    final = format_rendered_prompt(rendered, system)["final"]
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
                text = row.get("text")
                output = text if isinstance(text, str) else ""
                if output.strip():
                    soft = _check_case_output(output, expect, check)
                else:
                    error = "模型返回了空输出"
            else:
                error = row.get("error") or "模型请求失败"
        except Exception as exc:
            error = str(exc) or "模型请求失败"
        key = (target.get("api_key") or "").strip()
        if error and key:
            error = error.replace(key, "[redacted]").replace(quote(key), "[redacted]")
    match = "error" if error else {True: "pass", False: "fail", None: "n/a"}[soft]
    model = target["model"] if target else ""
    last_run = {"at": datetime.now().isoformat(timespec="seconds"), "output": output[:8000],
                "ok": match in ("pass", "n/a"), "match": match, "error": error[:500], "model": model}
    return {"id": case["id"], "name": case["name"], "used_ai": target is not None,
            "rendered": rendered[:8000], "final": final[:8000], "output": output[:8000],
            "expect": expect, "check": check, "match": match, "soft_match": soft,
            "error": error[:500], "model": model, "applied_role_system": bool(system),
            "last_run": last_run, "dry_run": target is None}


def run_comparison(fixture: dict, target: dict) -> dict:
    """Replay validated cases against an explicitly resolved model target."""
    fixture = {**fixture, "model": {"name": target["model"], "provider": target.get("provider", ""),
                                    "temperature": 0}}
    summary = dict.fromkeys(CHANGES, 0)
    results = []
    for case in fixture["cases"]:
        baseline = evaluate_case(case, fixture["baseline"]["body"], fixture["system"], target)
        current = evaluate_case(case, fixture["current"]["body"], fixture["system"], target)
        change = classify(baseline["match"], current["match"])
        summary[change] += 1
        results.append({"name": case["name"], "baseline": baseline, "current": current, "change": change})
    return {"id": "e-" + uuid.uuid4().hex, "at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "fixture": fixture, "summary": summary, "results": results}
