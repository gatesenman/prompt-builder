"""PromptBuilder internal plugin store + marketplace.

Plugins install ONLY under the app data directory (never ~/.claude, .agents,
project trees, or other IDE global skill paths). Skills/prompts instruct agents
to read supporting files from this managed store — 即用即走、统一管理.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from paths import (
    app_root,
    data_dir,
    plugin_marketplace_path,
    plugin_seed_packs_dir,
    plugins_dir,
    plugins_state_path,
)

USER_AGENT = "PromptBuilder/2.15 (+https://github.com/gatesenman/prompt-builder)"
FORBIDDEN_INSTALL_HINTS = (
    "~/.claude",
    ".claude/skills",
    ".agents/skills",
    ".codex/skills",
    "AppData/Roaming/Cursor",
)


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _load_json(path: Path, default: Any) -> Any:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        pass
    return default


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_marketplace() -> dict:
    raw = _load_json(plugin_marketplace_path(), {})
    if not isinstance(raw, dict):
        raw = {}
    plugins = raw.get("plugins") if isinstance(raw.get("plugins"), list) else []
    return {
        "format": raw.get("format") or "promptbuilder-plugin-marketplace",
        "version": int(raw.get("version") or 1),
        "note": raw.get("note")
        or "Plugins install only into PromptBuilder's internal store.",
        "plugins": [p for p in plugins if isinstance(p, dict) and p.get("id")],
    }


def load_state() -> dict:
    raw = _load_json(plugins_state_path(), {})
    if not isinstance(raw, dict):
        raw = {}
    installed = raw.get("installed") if isinstance(raw.get("installed"), dict) else {}
    return {"installed": installed, "updated_at": raw.get("updated_at") or ""}


def save_state(state: dict) -> None:
    state = dict(state or {})
    state["updated_at"] = _now()
    _save_json(plugins_state_path(), state)


def plugin_install_dir(plugin_id: str) -> Path:
    return plugins_dir() / plugin_id


def assert_internal_only(path: Path) -> None:
    """Refuse paths that look like global IDE / agent skill directories."""
    text = str(path).replace("\\", "/").lower()
    for hint in FORBIDDEN_INSTALL_HINTS:
        if hint.lower().replace("\\", "/") in text and "promptbuilder" not in text:
            raise RuntimeError(
                f"拒绝安装到 IDE/全局目录：{path}。插件只能装进 PromptBuilder 内部商店。"
            )
    root = plugins_dir().resolve()
    try:
        path.resolve().relative_to(root)
    except ValueError as e:
        raise RuntimeError(
            f"插件路径必须位于内部商店 {root} 内，收到：{path}"
        ) from e


def _bundled_seed_source() -> Path | None:
    """Return a directory of seed packs (may be inside read-only bundle)."""
    seed_root = plugin_seed_packs_dir()
    if seed_root.is_dir() and any(seed_root.iterdir()):
        return seed_root
    # Extract tar.xz into writable app data cache (bundle may be read-only when frozen)
    archive = None
    for cand in (
        seed_root.parent / "plugin_packs.tar.xz",
        app_root() / "data" / "plugin_packs.tar.xz",
        Path(__file__).resolve().parents[1] / "data" / "plugin_packs.tar.xz",
    ):
        if cand.is_file():
            archive = cand
            break
    if not archive:
        return None
    cache = data_dir() / "_seed_packs"
    marker = cache / ".from"
    need = True
    if cache.is_dir() and marker.is_file():
        try:
            need = marker.read_text(encoding="utf-8").strip() != str(archive.stat().st_mtime_ns)
        except Exception:
            need = True
    if need:
        if cache.exists():
            shutil.rmtree(cache)
        cache.mkdir(parents=True, exist_ok=True)
        import tarfile
        with tarfile.open(archive, "r:xz") as tf:
            tf.extractall(cache)
        # tar contains top-level plugin_packs/
        marker.write_text(str(archive.stat().st_mtime_ns), encoding="utf-8")
    unpacked = cache / "plugin_packs"
    if unpacked.is_dir():
        return unpacked
    return cache


def ensure_seed_installed(*, force: bool = False) -> dict:
    """Copy bundled seed packs into the internal store for builtin plugins."""
    market = load_marketplace()
    state = load_state()
    installed = state.setdefault("installed", {})
    seed_root = _bundled_seed_source()
    results = []
    if seed_root is None:
        save_state(state)
        return {"ok": False, "error": "未找到内置插件种子包", "results": []}
    for meta in market["plugins"]:
        pid = str(meta["id"])
        if not meta.get("builtin"):
            continue
        dest = plugin_install_dir(pid)
        seed = seed_root / pid
        entry = installed.get(pid) if isinstance(installed.get(pid), dict) else {}
        need = force or not dest.exists() or not entry.get("installed")
        if need and seed.exists():
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(seed, dest)
            assert_internal_only(dest)
            installed[pid] = {
                "id": pid,
                "name": meta.get("name"),
                "repo": meta.get("repo"),
                "enabled": True if entry.get("enabled") is None else bool(entry.get("enabled")),
                "builtin": True,
                "installed": True,
                "source": "seed",
                "version": entry.get("version") or _dir_version(dest),
                "installed_at": entry.get("installed_at") or _now(),
                "updated_at": _now(),
                "path": str(dest),
            }
            results.append({"id": pid, "ok": True, "action": "seeded"})
        elif pid not in installed:
            installed[pid] = {
                "id": pid,
                "name": meta.get("name"),
                "repo": meta.get("repo"),
                "enabled": True,
                "builtin": True,
                "installed": dest.exists(),
                "source": "seed" if dest.exists() else "missing-seed",
                "version": _dir_version(dest) if dest.exists() else "",
                "installed_at": _now() if dest.exists() else "",
                "updated_at": _now(),
                "path": str(dest) if dest.exists() else "",
            }
            results.append({"id": pid, "ok": dest.exists(), "action": "registered"})
    save_state(state)
    return {"ok": True, "results": results, "store": str(plugins_dir())}


def _dir_version(path: Path) -> str:
    for name in ("VERSION", "version.txt", "VERSION.txt"):
        p = path / name
        if p.is_file():
            return p.read_text(encoding="utf-8", errors="ignore").strip().splitlines()[0][:64]
    # content fingerprint
    h = hashlib.sha256()
    count = 0
    for f in sorted(path.rglob("*")):
        if f.is_file() and f.stat().st_size < 2_000_000:
            h.update(f.relative_to(path).as_posix().encode())
            h.update(str(f.stat().st_mtime_ns).encode())
            count += 1
            if count > 400:
                break
    return "sha-" + h.hexdigest()[:12]


def list_plugins() -> dict:
    market = load_marketplace()
    state = load_state()
    installed = state.get("installed") or {}
    items = []
    for meta in market["plugins"]:
        pid = str(meta["id"])
        inst = installed.get(pid) if isinstance(installed.get(pid), dict) else {}
        dest = plugin_install_dir(pid)
        items.append(
            {
                **meta,
                "installed": bool(inst.get("installed") or dest.exists()),
                "enabled": bool(inst.get("enabled", True)),
                "local_version": inst.get("version") or (_dir_version(dest) if dest.exists() else ""),
                "installed_at": inst.get("installed_at") or "",
                "updated_at": inst.get("updated_at") or "",
                "path": str(dest) if dest.exists() else "",
                "store_only": True,
            }
        )
    # include unknown installed
    known = {str(m["id"]) for m in market["plugins"]}
    for pid, inst in installed.items():
        if pid in known or not isinstance(inst, dict):
            continue
        items.append({**inst, "id": pid, "store_only": True})
    return {
        "ok": True,
        "store": str(plugins_dir()),
        "note": market.get("note"),
        "plugins": items,
        "forbidden": list(FORBIDDEN_INSTALL_HINTS),
    }


def _http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def _github_zipball(owner: str, repo: str, ref: str = "") -> tuple[bytes, str]:
    # Prefer codeload zipball of default branch
    if ref:
        url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{ref}"
        try:
            return _http_get(url), ref
        except Exception:
            url = f"https://codeload.github.com/{owner}/{repo}/zip/{ref}"
            return _http_get(url), ref
    # resolve default branch
    api = f"https://api.github.com/repos/{owner}/{repo}"
    meta = json.loads(
        _http_get(api).decode("utf-8")
        if False
        else urllib.request.urlopen(
            urllib.request.Request(
                api,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/vnd.github+json",
                },
            ),
            timeout=60,
        ).read().decode("utf-8")
    )
    branch = str(meta.get("default_branch") or "main")
    sha = ""
    try:
        c = json.loads(
            urllib.request.urlopen(
                urllib.request.Request(
                    f"https://api.github.com/repos/{owner}/{repo}/commits/{branch}",
                    headers={
                        "User-Agent": USER_AGENT,
                        "Accept": "application/vnd.github+json",
                    },
                ),
                timeout=60,
            )
            .read()
            .decode("utf-8")
        )
        sha = str(c.get("sha") or "")[:12]
    except Exception:
        pass
    data = _http_get(f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}")
    return data, sha or branch


def install_plugin(plugin_id: str, *, ref: str = "") -> dict:
    market = load_marketplace()
    meta = next((p for p in market["plugins"] if p.get("id") == plugin_id), None)
    if not meta:
        return {"ok": False, "error": f"未知插件：{plugin_id}"}
    owner, repo = meta.get("owner"), meta.get("repo_name")
    if not owner or not repo:
        return {"ok": False, "error": "插件缺少 GitHub owner/repo"}
    dest = plugin_install_dir(plugin_id)
    assert_internal_only(dest if dest.exists() else plugins_dir() / plugin_id)
    try:
        blob, version = _github_zipball(str(owner), str(repo), ref=ref)
    except Exception as e:
        # fallback to seed
        seed = plugin_seed_packs_dir() / plugin_id
        if seed.exists():
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(seed, dest)
            version = _dir_version(dest)
            source = "seed-fallback"
        else:
            return {"ok": False, "error": f"下载失败：{e}"}
    else:
        with tempfile.TemporaryDirectory(prefix="pb-plugin-") as td:
            zpath = Path(td) / "pack.zip"
            zpath.write_bytes(blob)
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(td)
            roots = [p for p in Path(td).iterdir() if p.is_dir() and p.name != "__MACOSX"]
            if not roots:
                return {"ok": False, "error": "压缩包为空"}
            src = roots[0]
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(src, dest)
            source = "github-zipball"
    assert_internal_only(dest)
    state = load_state()
    state.setdefault("installed", {})[plugin_id] = {
        "id": plugin_id,
        "name": meta.get("name"),
        "repo": meta.get("repo"),
        "enabled": True,
        "builtin": bool(meta.get("builtin")),
        "installed": True,
        "source": source,
        "version": version,
        "installed_at": _now(),
        "updated_at": _now(),
        "path": str(dest),
    }
    save_state(state)
    return {
        "ok": True,
        "id": plugin_id,
        "version": version,
        "path": str(dest),
        "message": "已安装到 PromptBuilder 内部插件商店（未写入任何 IDE/全局 agent 目录）",
    }


def update_plugin(plugin_id: str) -> dict:
    return install_plugin(plugin_id)


def uninstall_plugin(plugin_id: str, *, delete_files: bool = True) -> dict:
    state = load_state()
    installed = state.setdefault("installed", {})
    dest = plugin_install_dir(plugin_id)
    if delete_files and dest.exists():
        assert_internal_only(dest)
        shutil.rmtree(dest)
    if plugin_id in installed:
        installed[plugin_id]["installed"] = False
        installed[plugin_id]["enabled"] = False
        installed[plugin_id]["updated_at"] = _now()
        installed[plugin_id]["path"] = ""
        installed[plugin_id]["uninstalled_at"] = _now()
    save_state(state)
    return {
        "ok": True,
        "id": plugin_id,
        "message": "已从 PromptBuilder 内部商店卸载"
        + ("并删除文件" if delete_files else "（保留文件）"),
    }


def delete_plugin(plugin_id: str) -> dict:
    """Alias: uninstall + remove state entry."""
    r = uninstall_plugin(plugin_id, delete_files=True)
    state = load_state()
    state.get("installed", {}).pop(plugin_id, None)
    save_state(state)
    r["message"] = "已删除内部商店中的插件"
    return r


def set_plugin_enabled(plugin_id: str, enabled: bool) -> dict:
    state = load_state()
    installed = state.setdefault("installed", {})
    entry = installed.get(plugin_id) if isinstance(installed.get(plugin_id), dict) else {"id": plugin_id}
    entry["enabled"] = bool(enabled)
    entry["updated_at"] = _now()
    installed[plugin_id] = entry
    save_state(state)
    return {"ok": True, "id": plugin_id, "enabled": bool(enabled)}


def managed_path_for(plugin_id: str, rel: str = "") -> str:
    base = plugin_install_dir(plugin_id)
    if rel:
        return str((base / rel).resolve())
    return str(base.resolve())


def preamble_zh(plugin_name: str, plugin_id: str, rel_skill: str) -> str:
    path = managed_path_for(plugin_id, rel_skill)
    return (
        "【PromptBuilder 统一管理 · 即用即走】\n"
        f"本提示词/Skill 仅在 PromptBuilder 内使用，不要安装到 Claude Code / Cursor / Codex "
        f"等 IDE 的全局或项目 Skills 目录。相关文件请从 PromptBuilder 内部插件商店读取：\n"
        f"插件：{plugin_name}（id={plugin_id}）\n"
        f"托管路径：{path}\n"
        "禁止写入 ~/.claude/skills、.agents/skills 或其他全局 agent 目录。\n"
        "---\n"
    )


def preamble_en(plugin_name: str, plugin_id: str, rel_skill: str) -> str:
    path = managed_path_for(plugin_id, rel_skill)
    return (
        "[PromptBuilder managed · install-and-go]\n"
        "Use this prompt/skill only inside PromptBuilder. Do NOT install it into Claude Code / "
        "Cursor / Codex global or project skill directories. Read supporting files from "
        "PromptBuilder's internal plugin store:\n"
        f"Plugin: {plugin_name} (id={plugin_id})\n"
        f"Managed path: {path}\n"
        "Do not write to ~/.claude/skills, .agents/skills, or other global agent directories.\n"
        "---\n"
    )
