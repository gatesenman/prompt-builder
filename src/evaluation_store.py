"""Local history and exports for paired prompt evaluations."""
from __future__ import annotations

import json
import re
from pathlib import Path
from threading import RLock

from atomic_io import read_json_safe, write_json_atomic
from paths import data_dir
from prompts_store import CASES_CAP, CASE_CHECKS

MAX_RUNS = 20
_LOCK = RLock()
_HISTORY_NAME = "evaluations.json"
MAX_HISTORY_BYTES = 8 * 1024 * 1024
MAX_FIXTURE_BYTES = 8 * 1024 * 1024

CHANGES = {
    "regression": "新增失败",
    "fixed": "已修复",
    "error": "运行错误",
    "unchanged": "判定相同",
    "manual": "待人工核对",
}
MATCHES = {"pass": "通过", "fail": "未通过", "error": "错误", "n/a": "人工核对"}
RULES = {"contains": "包含文字", "not_contains": "不含文字", "json": "合法 JSON", "none": "人工核对"}
FIXTURE_FORMAT = "promptbuilder-comparison"


def validate_fixture(value: object) -> dict:
    """Return fixture data only; callers resolve model configuration separately."""
    def strings(row: object, *keys: str) -> dict:
        if not isinstance(row, dict) or any(not isinstance(row.get(k), str) for k in keys):
            raise ValueError("用例 JSON 的字段格式无效")
        return {key: row[key] for key in keys}

    if not isinstance(value, dict) or value.get("format") != FIXTURE_FORMAT or value.get("version") != 1:
        raise ValueError("请选择 PromptBuilder 导出的版本评测 JSON")
    cases = value.get("cases")
    if not isinstance(cases, list) or not 1 <= len(cases) <= CASES_CAP:
        raise ValueError(f"用例 JSON 应包含 1 至 {CASES_CAP} 个用例")
    fixture = strings(value, "prompt_name", "system")
    fixture.update(format=FIXTURE_FORMAT, version=1,
                   baseline=strings(value.get("baseline"), "id", "saved_at", "label", "body"),
                   current=strings(value.get("current"), "body"), cases=[])
    for row in cases:
        case = strings(row, "id", "name", "check", "expect")
        values = row.get("values")
        if not isinstance(values, dict) or any(not isinstance(text, str) for text in values.values()):
            raise ValueError("用例变量格式无效")
        if case["check"] not in CASE_CHECKS or (
            case["check"] in ("contains", "not_contains") and not case["expect"].strip()
        ):
            raise ValueError("用例 JSON 的检查规则无效")
        fixture["cases"].append({**case, "values": values})
    if not fixture["prompt_name"].strip() or fixture["current"]["body"] == fixture["baseline"]["body"]:
        raise ValueError("用例 JSON 缺少提示词名称或两个不同的版本")
    return fixture


def read_fixture(path: Path) -> dict:
    with path.open("rb") as file:
        content = file.read(MAX_FIXTURE_BYTES + 1)
    if len(content) > MAX_FIXTURE_BYTES:
        raise ValueError("用例 JSON 超过文件大小上限")
    return validate_fixture(json.loads(content.decode("utf-8-sig")))


def classify(baseline: str, current: str) -> str:
    if "error" in (baseline, current):
        return "error"
    if "n/a" in (baseline, current):
        return "manual"
    if baseline == current:
        return "unchanged"
    return "regression" if current == "fail" else "fixed"


def _read() -> list[dict]:
    raw, _ = read_json_safe(data_dir() / _HISTORY_NAME, {})
    if not isinstance(raw, dict) or raw.get("version") != 1:
        return []
    items = raw.get("runs")
    if not isinstance(items, list):
        return []
    return [row for row in items if isinstance(row, dict) and
            all(key in row for key in ("id", "at", "fixture", "summary", "results"))]


def save(run: dict) -> None:
    with _LOCK:
        runs = [run, *_read()[:MAX_RUNS - 1]]
        data = {"version": 1, "runs": runs}
        while len(json.dumps(data, ensure_ascii=False).encode("utf-8")) > MAX_HISTORY_BYTES:
            if len(runs) == 1:
                raise ValueError("评测记录超过本地存储上限")
            runs.pop()
        write_json_atomic(data_dir() / _HISTORY_NAME, data, indent=None)


def list_runs(prompt_id: str) -> list[dict]:
    with _LOCK:
        return [
            {"id": run["id"], "at": run["at"], "baseline": run["fixture"]["baseline"]["label"],
             "model": run["fixture"]["model"], "summary": run["summary"]}
            for run in _read() if run["fixture"]["prompt_id"] == prompt_id
        ]


def get(prompt_id: str, run_id: str) -> dict | None:
    with _LOCK:
        return next((row for row in _read()
                     if row["id"] == run_id and row["fixture"]["prompt_id"] == prompt_id), None)


def _fenced(text: str) -> str:
    # Use a fence longer than any input run of backticks so the report renders as literal text.
    fence = "`" * max(3, 1 + max(map(len, re.findall(r"`+", text)), default=0))
    return f"{fence}text\n{text}\n{fence}\n"


def markdown(run: dict) -> str:
    fixture = run["fixture"]
    info = [
        f"提示词：{fixture['prompt_name']}",
        f"基线：{fixture['baseline']['label']} ({fixture['baseline']['id']})",
        f"模型：{fixture['model']['provider']} / {fixture['model']['name']}",
        f"时间：{run['at']}",
    ]
    report = ["# 提示词版本评测\n", _fenced("\n".join(info)),
              " · ".join(f"{label} {run['summary'][key]}" for key, label in CHANGES.items()) + "\n"]
    for index, row in enumerate(run["results"], start=1):
        report.extend([f"## 用例 {index} · {CHANGES[row['change']]}\n", _fenced(row["name"])])
        report.append(f"规则：{RULES[row['baseline']['check']]}\n")
        if row["baseline"]["expect"]:
            report.extend(["期望文本\n", _fenced(row["baseline"]["expect"])])
        for side, label in (("baseline", "基线"), ("current", "当前稿")):
            result = row[side]
            report.append(f"### {label} · {MATCHES[result['match']]}\n")
            if result["error"]:
                report.extend(["错误\n", _fenced(result["error"])])
            report.extend(["渲染输入\n", _fenced(result["final"])])
            if result["output"]:
                report.extend(["模型输出\n", _fenced(result["output"])])
    return "\n".join(report)
