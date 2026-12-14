#!/usr/bin/env python3
"""Build bilingual builtins.json from prompts.chat (EN) + zh-CN companion.

Sources:
  - EN: https://github.com/f/prompts.chat prompts.csv (CC0 prompt data / MIT code)
  - ZH: https://github.com/CHENJIAMIAN/awesome-chatgpt-prompts-zh-CN (CC0)

Usage:
  python3 scripts/build_prompts_chat_builtins.py \\
    --en /tmp/prompts_chat.csv \\
    --zh-en /tmp/zh_repo_en.csv \\
    --zh /tmp/prompts_zh.csv \\
    --out data/builtins.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from prompt_syntax import normalize_newlines

csv.field_size_limit(sys.maxsize)

MAX_BODY = 12000  # skip pathological rows
FORMAT = "promptbuilder-builtins"
VERSION = 7

ROLES = [
    {"id": "role-pc-dev", "name": "开发与技术", "name_en": "Developer & Tech", "icon": "code", "order": 10,
     "description": "编程、终端、架构、安全等开发向提示词"},
    {"id": "role-pc-write", "name": "写作与创意", "name_en": "Writing & Creative", "icon": "pen", "order": 20,
     "description": "文案、故事、编剧、润色"},
    {"id": "role-pc-biz", "name": "职场与商业", "name_en": "Business & Career", "icon": "briefcase", "order": 30,
     "description": "面试、营销、顾问、产品"},
    {"id": "role-pc-edu", "name": "教育与学习", "name_en": "Education & Learning", "icon": "book", "order": 40,
     "description": "教师、教练、学术、语言学习"},
    {"id": "role-pc-life", "name": "生活与娱乐", "name_en": "Life & Fun", "icon": "smile", "order": 50,
     "description": "旅行、健康、娱乐、日常助手"},
    {"id": "role-pc-other", "name": "其他角色", "name_en": "Other Roles", "icon": "sparkles", "order": 60,
     "description": "未归入上述分组的角色扮演提示词"},
]

CATS = [
    {"id": "cat-pc-dev", "role_id": "role-pc-dev", "name": "全部", "name_en": "All", "order": 0},
    {"id": "cat-pc-write", "role_id": "role-pc-write", "name": "全部", "name_en": "All", "order": 0},
    {"id": "cat-pc-biz", "role_id": "role-pc-biz", "name": "全部", "name_en": "All", "order": 0},
    {"id": "cat-pc-edu", "role_id": "role-pc-edu", "name": "全部", "name_en": "All", "order": 0},
    {"id": "cat-pc-life", "role_id": "role-pc-life", "name": "全部", "name_en": "All", "order": 0},
    {"id": "cat-pc-other", "role_id": "role-pc-other", "name": "全部", "name_en": "All", "order": 0},
]

DEV_KW = re.compile(
    r"\b(developer|engineer|programmer|coding|code|sql|linux|javascript|python|java|golang|rust|"
    r"devops|kubernetes|docker|api|debug|terminal|console|architect|security|hacker|ux/ui|"
    r"frontend|backend|fullstack|regex|git|github|software|tech writer|it architect|"
    r"ethereum|solidity|cyber)\b",
    re.I,
)
WRITE_KW = re.compile(
    r"\b(writer|writing|story|poet|novel|screenplay|copywriter|editor|journalist|"
    r"translator|proofread|blog|content|script|composer|songwriter|narrat)\b",
    re.I,
)
BIZ_KW = re.compile(
    r"\b(interview|recruiter|career|business|marketing|sales|seo|advertis|product manager|"
    r"startup|investor|consultant|negotiat|hr |human resources|brand|growth)\b",
    re.I,
)
EDU_KW = re.compile(
    r"\b(teacher|tutor|coach|mentor|professor|student|learn|education|instructor|"
    r"socratic|curriculum|exam|quiz|academic)\b",
    re.I,
)
LIFE_KW = re.compile(
    r"\b(travel|chef|cook|diet|fitness|yoga|doctor|therapist|friend|companion|"
    r"comedian|game|movie|music|fashion|parent|relationship|astrolog)\b",
    re.I,
)

# Light title glossary for EN-only rows (no ZH companion)
TITLE_GLOSS = {
    "linux terminal": "Linux 终端",
    "javascript console": "JavaScript 控制台",
    "english translator and improver": "英文翻译与润色",
    "job interviewer": "面试官",
    "travel guide": "旅行向导",
    "storyteller": "故事讲述者",
    "motivational coach": "励志教练",
    "excel sheet": "Excel 表格",
    "ux/ui developer": "UX/UI 开发者",
    "cyber security specialist": "网络安全专家",
    "sql terminal": "SQL 终端",
    "tech writer": "技术写作者",
    "plagiarism checker": "查重检测",
    "advertiser": "广告文案",
    "debater": "辩论者",
    "debate coach": "辩论教练",
    "stand-up comedian": "单口喜剧演员",
    "composer": "作曲家",
    "football commentator": "足球解说员",
    "spoken english teacher and improver": "英语口语教师与提升",
    "english pronunciation helper": "英语发音助手",
}


def slug_id(act: str) -> str:
    h = hashlib.sha1(act.strip().encode("utf-8")).hexdigest()[:10]
    return f"bp-pc-{h}"


def classify(act: str, prompt: str, for_devs: bool) -> str:
    if for_devs:
        return "role-pc-dev"
    blob = f"{act} {prompt[:400]}"
    if DEV_KW.search(blob):
        return "role-pc-dev"
    if WRITE_KW.search(blob):
        return "role-pc-write"
    if BIZ_KW.search(blob):
        return "role-pc-biz"
    if EDU_KW.search(blob):
        return "role-pc-edu"
    if LIFE_KW.search(blob):
        return "role-pc-life"
    return "role-pc-other"


def cat_for(role_id: str) -> str:
    return role_id.replace("role-", "cat-", 1)


def summarize(body: str, limit: int = 100) -> str:
    s = re.sub(r"\s+", " ", (body or "").strip())
    return (s[: limit - 1] + "…") if len(s) > limit else s


def title_zh_fallback(act: str) -> str:
    key = act.strip().casefold()
    if key in TITLE_GLOSS:
        return TITLE_GLOSS[key]
    # keep original Latin title if no glossary hit — UI can still show EN
    return act.strip()


def _content_key(title: str, body: str) -> tuple[str, str]:
    return title.strip().casefold(), normalize_newlines(body).strip()


def _body_suffix(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def load_zh_map(zh_en_path: Path, zh_path: Path) -> dict[tuple[str, str], dict]:
    with zh_en_path.open(newline="", encoding="utf-8") as f:
        en_rows = list(csv.DictReader(f))
    with zh_path.open(newline="", encoding="utf-8-sig") as f:
        zh_rows = list(csv.DictReader(f))
    out = {}
    for e, z in zip(en_rows, zh_rows):
        act = (e.get("act") or "").strip()
        if not act:
            continue
        out[_content_key(act, e.get("prompt") or "")] = {
            "name_zh": (z.get("行动") or "").strip() or act,
            "body_zh": z.get("提示") or "",
        }
    return out


def build(en_path: Path, zh_en_path: Path, zh_path: Path, *, previous: Sequence[dict] = ()) -> dict:
    zh_map = load_zh_map(zh_en_path, zh_path)
    prompts = []
    skipped = {"type": 0, "long": 0, "empty": 0}
    with en_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    order_by_role: dict[str, int] = {r["id"]: 0 for r in ROLES}
    for row in rows:
        ptype = (row.get("type") or "TEXT").strip().upper()
        if ptype != "TEXT":
            skipped["type"] += 1
            continue
        act = (row.get("act") or "").strip()
        body_en = row.get("prompt") or ""
        if not act or not body_en.strip():
            skipped["empty"] += 1
            continue
        if len(body_en) > MAX_BODY:
            skipped["long"] += 1
            continue
        for_devs = str(row.get("for_devs") or "").strip().upper() == "TRUE"
        role_id = classify(act, body_en, for_devs)
        z = zh_map.get(_content_key(act, body_en)) or {}
        name_zh = (z.get("name_zh") or "").strip() or title_zh_fallback(act)
        body_zh = (z.get("body_zh") or "").strip()
        # Prefer ZH as default display when available
        name = name_zh if body_zh else act
        body = body_zh if body_zh else body_en
        order_by_role[role_id] = order_by_role.get(role_id, 0) + 10
        contributor = (row.get("contributor") or "").strip()
        tags = ["prompts.chat"]
        if for_devs:
            tags.append("for_devs")
        if body_zh:
            tags.append("bilingual")
        else:
            tags.append("en-only")
        keywords = [act, name_zh][:8]
        if contributor:
            keywords.append(contributor)
        prompts.append({
            "id": slug_id(act),
            "name": name[:120],
            "name_en": act[:120],
            "name_zh": name_zh[:120],
            "body": body,
            "body_en": body_en,
            "body_zh": body_zh,
            "role_id": role_id,
            "category_id": cat_for(role_id),
            "order": order_by_role[role_id],
            "builtin": True,
            "system": True,
            "tags": tags,
            "keywords": keywords[:16],
            "summary": summarize(body_zh or body_en),
            "test_values": {},
            "source": "prompts.chat",
            "source_contributor": contributor,
            "locale": "zh" if body_zh else "en",
        })

    previous_by_id = {
        p["id"]: _content_key(p["name_en"], p["body_en"])
        for p in previous
        if isinstance(p, dict) and all(isinstance(p.get(k), str) for k in ("id", "name_en", "body_en"))
    }
    groups = defaultdict(dict)
    for p in prompts:
        groups[p["id"]][_content_key(p["name_en"], p["body_en"])] = p
    prompts = []
    for pid, group in groups.items():
        legacy = previous_by_id.get(pid, next(reversed(group)))
        for key, p in group.items():
            variant_id = f"{pid}-{_body_suffix(key[1])}"
            if key != legacy and (len(group) > 1 or variant_id in previous_by_id):
                p["id"] = variant_id
            prompts.append(p)

    roles = [{**r, "builtin": True, "system": True} for r in ROLES]
    cats = [{**c, "builtin": True, "system": True} for c in CATS]
    meta = {
        "format": FORMAT,
        "version": VERSION,
        "note": "2.13 builtins from prompts.chat (world's largest open-source prompt library); bilingual EN/ZH",
        "source": {
            "name": "prompts.chat",
            "repo": "https://github.com/f/prompts.chat",
            "data_file": "prompts.csv",
            "license": "CC0-1.0 (prompt data)",
            "zh_companion": "https://github.com/CHENJIAMIAN/awesome-chatgpt-prompts-zh-CN",
            "zh_license": "CC0-1.0",
            "en_rows": len(rows),
            "bundled_prompts": len(prompts),
            "skipped": skipped,
            "attribution": "Upstream prompts.chat (f.k.a. Awesome ChatGPT Prompts). Chinese translations from awesome-chatgpt-prompts-zh-CN where available.",
        },
        "roles": roles,
        "categories": cats,
        "prompts": prompts,
    }
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--en", type=Path, required=True)
    ap.add_argument("--zh-en", type=Path, required=True)
    ap.add_argument("--zh", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--gz", action="store_true", help="also write builtins.json.gz")
    args = ap.parse_args()
    data = build(args.en, args.zh_en, args.zh)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    args.out.write_text(text + "\n", encoding="utf-8")
    print(f"wrote {args.out} prompts={len(data['prompts'])} bytes={args.out.stat().st_size}")
    if args.gz:
        import gzip
        gz = args.out.with_suffix(args.out.suffix + ".gz")
        with gzip.open(gz, "wt", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {gz} bytes={gz.stat().st_size}")
    print("skipped", data["source"]["skipped"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
