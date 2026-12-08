"""Optional DeepSeek fill-in for missing Simplified Chinese prompt bodies."""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

API = "https://api.deepseek.com/chat/completions"
SYS = (
    "You are a professional translator. Translate English AI prompt templates into "
    "natural Simplified Chinese. Output ONLY JSON "
    '{"name_zh":"...","body_zh":"..."}. Preserve {{placeholders}}, code fences, URLs.'
)


def _key() -> str:
    return (os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("PROMPTBUILDER_TRANSLATE_KEY") or "").strip()


def available() -> bool:
    return bool(_key())


def translate_one(name_en: str, body_en: str, *, timeout: int = 180) -> dict[str, str]:
    key = _key()
    if not key:
        raise RuntimeError("未配置 DEEPSEEK_API_KEY")
    payload = {
        "model": os.environ.get("TRANSLATE_MODEL", "deepseek-chat"),
        "messages": [
            {"role": "system", "content": SYS},
            {"role": "user", "content": f"TITLE:\n{name_en}\n\nBODY:\n{body_en}"},
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    content = raw["choices"][0]["message"]["content"]
    cleaned = "".join(ch for ch in content if ch >= " " or ch in "\n\t")
    obj = json.loads(cleaned)
    name_zh = str(obj.get("name_zh") or "").strip() or name_en
    body_zh = str(obj.get("body_zh") or "").strip()
    if not body_zh:
        raise ValueError("empty body_zh")
    return {"name_zh": name_zh, "body_zh": body_zh}


def fill_missing_zh(catalog: dict[str, Any], *, limit: int = 0) -> dict[str, Any]:
    """Mutate catalog prompts missing body_zh. Returns stats."""
    prompts = catalog.get("prompts") or []
    todo = [p for p in prompts if isinstance(p, dict) and (p.get("body_en") or p.get("body")) and not (p.get("body_zh") or "").strip()]
    if limit > 0:
        todo = todo[:limit]
    if not todo:
        return {"ok": True, "filled": 0, "remaining": 0, "message": "无需补译"}
    if not available():
        return {
            "ok": False,
            "filled": 0,
            "remaining": len(todo),
            "message": f"有 {len(todo)} 条缺中文，但未配置 DEEPSEEK_API_KEY，已保留英文",
        }
    filled = 0
    errors = 0
    for p in todo:
        try:
            en_name = p.get("name_en") or p.get("name") or ""
            en_body = p.get("body_en") or p.get("body") or ""
            zh = translate_one(en_name, en_body)
            p["name_zh"] = zh["name_zh"]
            p["body_zh"] = zh["body_zh"]
            p["name"] = zh["name_zh"]
            p["body"] = zh["body_zh"]
            p["locale"] = "zh"
            tags = [t for t in (p.get("tags") or []) if t != "en-only"]
            if "bilingual" not in tags:
                tags.append("bilingual")
            p["tags"] = tags[:12]
            filled += 1
        except Exception:
            errors += 1
    remaining = sum(1 for p in prompts if isinstance(p, dict) and not (p.get("body_zh") or "").strip())
    return {
        "ok": errors == 0,
        "filled": filled,
        "errors": errors,
        "remaining": remaining,
        "message": f"已补译 {filled} 条" + (f"，失败 {errors}" if errors else ""),
    }
