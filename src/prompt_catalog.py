"""Online prompt/skill database sync from GitHub vendors (prompts.chat + plugin packs) + optional ZH companion.

Prompt *app* updates (installer) are separate — see check_app_update in api.py.
This module only refreshes the built-in prompt catalog.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import sys
import urllib.error
import urllib.request
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from atomic_io import write_json_atomic
from paths import prompt_db_meta_path, prompt_db_path

csv.field_size_limit(min(sys.maxsize, 16 * 1024 * 1024))

UPSTREAM_CSV = "https://raw.githubusercontent.com/f/prompts.chat/main/prompts.csv"
UPSTREAM_REPO = "https://github.com/f/prompts.chat"
ZH_CSV = "https://raw.githubusercontent.com/CHENJIAMIAN/awesome-chatgpt-prompts-zh-CN/main/prompts_zh-CN.csv"
ZH_EN_CSV = "https://raw.githubusercontent.com/CHENJIAMIAN/awesome-chatgpt-prompts-zh-CN/main/prompts.csv"
ZH_REPO = "https://github.com/CHENJIAMIAN/awesome-chatgpt-prompts-zh-CN"
USER_AGENT = "PromptBuilder/2.15 (+https://github.com/gatesenman/prompt-builder)"
TIMEOUT = 60


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _http_get(url: str, *, etag: str = "") -> tuple[bytes, dict]:
    headers = {"User-Agent": USER_AGENT, "Accept": "text/csv,*/*"}
    if etag:
        headers["If-None-Match"] = etag
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = resp.read()
            meta = {
                "etag": (resp.headers.get("ETag") or "").strip(),
                "last_modified": (resp.headers.get("Last-Modified") or "").strip(),
                "status": getattr(resp, "status", 200),
                "url": url,
            }
            return data, meta
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return b"", {"status": 304, "etag": etag, "url": url}
        raise


def load_meta() -> dict:
    path = prompt_db_meta_path()
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def save_meta(meta: dict) -> None:
    write_json_atomic(prompt_db_meta_path(), meta, backup=False)


def load_overlay() -> dict | None:
    path = prompt_db_path()
    try:
        if not path.is_file():
            return None
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else None
    except Exception:
        return None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_remote(meta: dict | None = None) -> dict:
    """HEAD-ish check via GET with If-None-Match. Returns status for UI."""
    meta = meta or load_meta()
    if not load_overlay():
        meta = {}
    etag = str(meta.get("etag") or "")
    try:
        data, info = _http_get(UPSTREAM_CSV, etag=etag)
    except Exception as e:
        return {"ok": False, "error": f"无法连接 GitHub：{e}", "update_available": False}
    if info.get("status") == 304:
        return {
            "ok": True,
            "update_available": False,
            "etag": etag,
            "version_label": meta.get("version_label") or meta.get("content_sha256", "")[:12],
            "prompt_count": meta.get("prompt_count"),
            "updated_at": meta.get("updated_at"),
            "source": UPSTREAM_REPO,
            "message": "提示词库已是最新",
        }
    sha = _sha256(data)
    local = str(meta.get("content_sha256") or "")
    available = bool(sha and sha != local)
    # quick count
    try:
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8", errors="replace"))))
        remote_count = sum(1 for r in rows if (r.get("type") or "TEXT").upper() == "TEXT")
    except Exception:
        remote_count = None
    return {
        "ok": True,
        "update_available": available or not local,
        "etag": info.get("etag") or "",
        "last_modified": info.get("last_modified") or "",
        "content_sha256": sha,
        "remote_prompt_count": remote_count,
        "local_prompt_count": meta.get("prompt_count"),
        "version_label": (info.get("etag") or sha)[:16],
        "source": UPSTREAM_REPO,
        "message": "发现提示词库更新" if (available or not local) else "提示词库已是最新",
        "_bytes": len(data),
    }


def _build_from_csv_bytes(en_bytes: bytes, zh_en_bytes: bytes | None, zh_bytes: bytes | None) -> dict:
    from prompts_chat_import import build
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        en_p = td_path / "en.csv"
        zh_en_p = td_path / "zh_en.csv"
        zh_p = td_path / "zh.csv"
        en_p.write_bytes(en_bytes)
        if zh_en_bytes:
            zh_en_p.write_bytes(zh_en_bytes)
        else:
            zh_en_p.write_text("act,prompt,for_devs,type,contributor\n", encoding="utf-8")
        if zh_bytes:
            zh_p.write_bytes(zh_bytes)
        else:
            zh_p.write_text("行动,提示\n", encoding="utf-8")
        previous = (load_overlay() or {}).get("prompts")
        return build(en_p, zh_en_p, zh_p, previous=previous if isinstance(previous, list) else ())


def apply_remote_update(*, include_zh: bool = True) -> dict:
    """Download upstream CSV (+ optional ZH), rebuild catalog, write overlay + meta."""
    try:
        en_data, en_info = _http_get(UPSTREAM_CSV)
    except Exception as e:
        return {"ok": False, "error": f"下载 prompts.csv 失败：{e}"}
    if not en_data:
        return {"ok": False, "error": "远程内容为空"}
    zh_en = zh = None
    if include_zh:
        try:
            zh_en, _ = _http_get(ZH_EN_CSV)
        except Exception:
            zh_en = None
        try:
            zh, _ = _http_get(ZH_CSV)
        except Exception:
            zh = None
    try:
        catalog = _build_from_csv_bytes(en_data, zh_en, zh)
    except Exception as e:
        return {"ok": False, "error": f"解析提示词库失败：{e}"}
    if not catalog.get("prompts"):
        return {"ok": False, "error": "远程目录没有可用的提示词，保留当前目录"}

    # Full bilingual: fill any remaining EN-only rows when a translate key is available
    translate_stats = {}
    try:
        from prompt_translate import fill_missing_zh
        translate_stats = fill_missing_zh(catalog)
    except Exception as e:  # noqa: BLE001
        translate_stats = {"ok": False, "message": f"补译跳过：{e}"}

    sha = _sha256(en_data)
    version_label = (en_info.get("etag") or sha)[:16].strip('"')
    meta = {
        "source": UPSTREAM_REPO,
        "data_file": "prompts.csv",
        "zh_companion": ZH_REPO if zh else "",
        "etag": en_info.get("etag") or "",
        "last_modified": en_info.get("last_modified") or "",
        "content_sha256": sha,
        "version_label": version_label,
        "prompt_count": len(catalog.get("prompts") or []),
        "updated_at": _now(),
        "license": "CC0-1.0 (prompt data)",
    }
    # Persist compact overlay (same shape as builtins)
    try:
        write_json_atomic(prompt_db_path(), catalog, backup=False, indent=None)
        save_meta(meta)
    except OSError as e:
        return {"ok": False, "error": f"保存在线目录失败：{e}"}
    msg = f"已更新提示词库（{meta['prompt_count']} 条）"
    if translate_stats.get("filled"):
        msg += f"；{translate_stats.get('message') or ''}"
    elif translate_stats.get("remaining"):
        msg += f"；{translate_stats.get('message') or ''}"
    return {
        "ok": True,
        "meta": meta,
        "prompt_count": meta["prompt_count"],
        "version_label": version_label,
        "message": msg,
        "translate": translate_stats,
    }


def catalog_status(bundled_count: int = 0) -> dict:
    meta = load_meta()
    overlay = load_overlay()
    active = "overlay" if overlay else "bundled"
    return {
        "active": active,
        "prompt_count": bundled_count or len((overlay or {}).get("prompts") or []),
        "version_label": meta.get("version_label") or ("bundled" if active == "bundled" else ""),
        "updated_at": meta.get("updated_at") or "",
        "etag": meta.get("etag") or "",
        "content_sha256": meta.get("content_sha256") or "",
        "source": meta.get("source") or UPSTREAM_REPO,
        "zh_companion": meta.get("zh_companion") or ZH_REPO,
        "license": meta.get("license") or "CC0-1.0",
    }


def check_plugins_remote() -> dict:
    """High-level: list marketplace plugins and whether local install exists.

    Full zipball refresh is performed by plugin_store.update_plugin per vendor.
    """
    try:
        from plugin_store import list_plugins, ensure_seed_installed
        ensure_seed_installed()
        return list_plugins()
    except Exception as e:
        return {"ok": False, "error": str(e)}
