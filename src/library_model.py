"""Role › Category › Prompt tree helpers (library schema v8; vendor›group›prompt + plugin packs)."""
from __future__ import annotations
import json, uuid
from copy import deepcopy
from pathlib import Path
from typing import Any

from builtin_variables import normalize_prompt_variables
from paths import builtins_path
from prompt_syntax import normalize_newlines

_BUILTINS_CACHE: dict | None = None

FORMAT_LIBRARY = "promptbuilder-prompts"
VERSION = 10  # 2.16 prune obsolete roles/examples/legacy builtins

DEFAULT_ROLE_ID = "role-mine"
DEFAULT_CAT_ID = "cat-mine-uncat"


def _new_role_id() -> str:
    return f"role-{uuid.uuid4().hex[:10]}"


def _new_cat_id() -> str:
    return f"cat-{uuid.uuid4().hex[:10]}"


def default_user_role() -> dict:
    return {
        "id": DEFAULT_ROLE_ID,
        "name": "我的提示",
        "icon": "folder",
        "description": "你创建与导入的提示词",
        "builtin": False,
        "system": True,  # cannot delete; can rename
        "order": 0,
        "system_prompt": "",
    }


def default_user_category() -> dict:
    return {
        "id": DEFAULT_CAT_ID,
        "role_id": DEFAULT_ROLE_ID,
        "name": "未分类",
        "builtin": False,
        "system": True,
        "order": 0,
    }


def _clean_role(item: dict, *, fallback_order: int = 0) -> dict | None:
    if not isinstance(item, dict):
        return None
    name = (str(item.get("name") or "").strip() or "未命名角色")[:40]
    # system_prompt / persona: role-level system message (2.12.8); migrate missing → ""
    sp = item.get("system_prompt")
    if sp is None:
        sp = item.get("persona")
    system_prompt = str(sp if sp is not None else "")[:8000]
    out = {
        "id": str(item.get("id") or _new_role_id()),
        "name": name,
        "icon": (str(item.get("icon") or "folder").strip() or "folder")[:32],
        "description": (str(item.get("description") or "").strip())[:200],
        "builtin": bool(item.get("builtin")),
        "system": bool(item.get("builtin") or item.get("system")),
        "order": int(item.get("order") if item.get("order") is not None else fallback_order),
        "system_prompt": system_prompt,
    }
    for k in ("name_en", "name_zh", "plugin_id", "vendor_id", "repo", "license"):
        if item.get(k):
            out[k] = str(item.get(k))[:200]
    return out


def _clean_category(item: dict, *, fallback_order: int = 0) -> dict | None:
    if not isinstance(item, dict):
        return None
    rid = str(item.get("role_id") or "").strip()
    if not rid:
        return None
    name = (str(item.get("name") or "").strip() or "未命名分类")[:40]
    out = {
        "id": str(item.get("id") or _new_cat_id()),
        "role_id": rid,
        "name": name,
        "builtin": bool(item.get("builtin")),
        "system": bool(item.get("system") or item.get("builtin")),
        "order": int(item.get("order") if item.get("order") is not None else fallback_order),
    }
    if item.get("name_en"):
        out["name_en"] = str(item.get("name_en") or "")[:80]
    return out


def _prompts_chat_identity(item: dict) -> tuple[str, str] | None:
    if item.get("source") != "prompts.chat":
        return None
    title, body = item.get("name_en"), item.get("body_en")
    if not isinstance(title, str) or not isinstance(body, str):
        return None
    body = normalize_newlines(body).strip()
    if item.get("plugin_id") == "prompts-chat" and body.startswith("[PromptBuilder managed · install-and-go]\n"):
        _, found, core = body.partition("\n---\n")
        if found:
            body = core.strip()
    return (title.strip().casefold(), body) if title.strip() and body else None


def _read_builtins_raw() -> dict | None:
    """Read the bundled catalog and supplement it with online entries."""
    overlay = None
    try:
        from paths import prompt_db_path
        path = prompt_db_path()
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(raw, dict) and raw.get("prompts"):
                overlay = raw
    except Exception:
        pass
    bundled = _read_bundled_catalog()
    if overlay is None or bundled is None:
        catalog = overlay or bundled
        return {**catalog, "online_aliases": {}} if catalog is not None else None
    combined = dict(bundled)
    combined["online_aliases"] = {}
    for field in ("roles", "categories", "prompts"):
        seed = bundled.get(field) or []
        remote = overlay.get(field)
        if not isinstance(remote, list):
            continue
        entries = {
            item["id"]: item
            for item in remote
            if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]
        }
        for item in seed:
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                entries.pop(item["id"], None)
        if field == "prompts":
            bundled_keys = {}
            for item in seed:
                if isinstance(item, dict) and isinstance(item.get("id"), str):
                    key = _prompts_chat_identity(item)
                    if key is not None:
                        bundled_keys[key] = item["id"]
            for pid, item in list(entries.items()):
                key = _prompts_chat_identity(item)
                if key in bundled_keys:
                    combined["online_aliases"][pid] = {
                        "id": bundled_keys[key],
                        "role_id": item.get("role_id"),
                        "category_id": item.get("category_id"),
                    }
                    del entries[pid]
        combined[field] = [*seed, *entries.values()]
    return combined


def _read_bundled_catalog() -> dict | None:
    try:
        from paths import builtins_gz_path
        import gzip
        gz = builtins_gz_path()
        if gz.is_file():
            with gzip.open(gz, "rt", encoding="utf-8-sig") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    try:
        path = builtins_path()
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return None


def load_builtins() -> dict:
    """Load vendor catalog builtins (prompts.chat + engineering skills). Returns {roles, categories, prompts, source}."""
    global _BUILTINS_CACHE
    empty = {"roles": [], "categories": [], "prompts": [], "source": {}}
    # Cache key: overlay mtime or 'bundled'
    try:
        from paths import prompt_db_path
        ov = prompt_db_path()
        import os as _os
        _lim = _os.environ.get("PROMPTBUILDER_BUILTINS_LIMIT") or "0"
        key = ((str(ov.resolve()), ov.stat().st_mtime_ns) if ov.is_file() else ("bundled", 0)) + (_lim,)
    except Exception:
        key = ("bundled", 0)
    if _BUILTINS_CACHE and _BUILTINS_CACHE.get("_key") == key:
        return {k: v for k, v in _BUILTINS_CACHE.items() if k != "_key"}
    raw = _read_builtins_raw()
    if not isinstance(raw, dict):
        return empty
    roles, cats, prompts = [], [], []
    for i, r in enumerate(raw.get("roles") or []):
        c = _clean_role(r, fallback_order=(i + 1) * 10)
        if c:
            c["builtin"] = True
            c["system"] = True
            if r.get("name_en"):
                c["name_en"] = str(r.get("name_en") or "")[:80]
            roles.append(c)
    for i, c in enumerate(raw.get("categories") or []):
        cc = _clean_category(c, fallback_order=(i + 1) * 10)
        if cc:
            cc["builtin"] = True
            cc["system"] = True
            cats.append(cc)
    seen_prompt_ids = set()
    for p in raw.get("prompts") or []:
        if isinstance(p, dict):
            pid = p.get("id")
            if isinstance(pid, str) and pid:
                if pid in seen_prompt_ids:
                    continue
                seen_prompt_ids.add(pid)
            prompts.append(normalize_prompt_variables(p))  # cleaned later by store._clean_prompt
    # Tests / constrained runs can cap bundled size
    try:
        import os
        lim = int(os.environ.get("PROMPTBUILDER_BUILTINS_LIMIT") or "0")
    except ValueError:
        lim = 0
    if lim > 0:
        prompts = prompts[:lim]
    out = {
        "roles": roles,
        "categories": cats,
        "prompts": prompts,
        "online_aliases": raw.get("online_aliases") or {},
        "source": raw.get("source") if isinstance(raw.get("source"), dict) else {},
        "version": raw.get("version"),
        "note": raw.get("note") or "",
    }
    _BUILTINS_CACHE = {**out, "_key": key}
    return out


def ensure_defaults(roles: list[dict], categories: list[dict]) -> tuple[list[dict], list[dict]]:
    """Guarantee 我的提示 › 未分类 exist."""
    roles = list(roles)
    categories = list(categories)
    if not any(r["id"] == DEFAULT_ROLE_ID for r in roles):
        roles.insert(0, default_user_role())
    else:
        # keep system flag on default role
        for r in roles:
            if r["id"] == DEFAULT_ROLE_ID:
                r["system"] = True
                break
    if not any(c["id"] == DEFAULT_CAT_ID for c in categories):
        categories.insert(0, default_user_category())
    else:
        for c in categories:
            if c["id"] == DEFAULT_CAT_ID:
                c["system"] = True
                c["role_id"] = DEFAULT_ROLE_ID
                break
    return roles, categories


def sort_roles(roles: list[dict]) -> list[dict]:
    return sorted(roles, key=lambda r: (int(r.get("order") or 0), (r.get("name") or "").casefold()))


def sort_categories(cats: list[dict]) -> list[dict]:
    return sorted(cats, key=lambda c: (int(c.get("order") or 0), (c.get("name") or "").casefold()))


def tree_payload(roles: list[dict], categories: list[dict], prompt_summaries: list[dict],
                 *, hidden_builtins: set[str] | None = None) -> dict:
    """Build UI tree: Role › Category › Prompt (2.13 restores categories)."""
    hidden = hidden_builtins or set()
    roles = sort_roles(roles)
    categories = sort_categories(categories)
    by_role_prompts: dict[str, list] = {r["id"]: [] for r in roles}
    for p in prompt_summaries:
        if p.get("id") in hidden:
            continue
        if p.get("archived"):
            continue
        rid = p.get("role_id") or DEFAULT_ROLE_ID
        if rid not in by_role_prompts:
            rid = DEFAULT_ROLE_ID
        by_role_prompts.setdefault(rid, []).append(p)

    cats_by_role: dict[str, list] = {r["id"]: [] for r in roles}
    for c in categories:
        rid = c.get("role_id") or ""
        cats_by_role.setdefault(rid, []).append(c)

    def _sort_prompts(items: list) -> list:
        return sorted(items, key=lambda p: (
            0 if p.get("pinned") else 1,
            0 if p.get("favorite") else 1,
            int(p.get("order") or 0),
            (p.get("name") or "").casefold(),
        ))

    out_roles = []
    for r in roles:
        rid = r["id"]
        role_prompts = by_role_prompts.get(rid, [])
        role_cats = cats_by_role.get(rid, [])
        # group prompts under categories; orphans → first storage cat or synthetic
        by_cat: dict[str, list] = {c["id"]: [] for c in role_cats}
        orphan: list = []
        for p in role_prompts:
            cid = p.get("category_id") or ""
            if cid in by_cat:
                by_cat[cid].append(p)
            else:
                orphan.append(p)
        if orphan:
            if role_cats:
                by_cat.setdefault(role_cats[0]["id"], []).extend(orphan)
            else:
                # no categories — expose prompts flat under role
                pass
        out_cats = []
        for c in role_cats:
            items = _sort_prompts(by_cat.get(c["id"], []))
            # skip empty builtin "全部/默认" noise only when other cats have items? keep all for CRUD
            out_cats.append({
                **{k: c.get(k, False if k in ("builtin", "system") else (0 if k == "order" else ""))
                   for k in ("id", "name", "role_id", "builtin", "system", "order")},
                "count": len(items),
                "prompts": items,
            })
        flat_items = _sort_prompts(role_prompts) if not role_cats else []
        out_roles.append({
            **{k: r.get(k, False if k in ("builtin", "system") else (0 if k == "order" else ""))
               for k in ("id", "name", "icon", "description", "builtin", "system", "order", "system_prompt")},
            "count": len(role_prompts),
            "prompts": flat_items,  # used when categories empty
            "categories": out_cats,
            "has_system_prompt": bool((r.get("system_prompt") or "").strip()),
        })
    return {"roles": out_roles, "flat": False}
