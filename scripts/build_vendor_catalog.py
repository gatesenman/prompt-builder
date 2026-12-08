#!/usr/bin/env python3
"""Build PromptBuilder 2.14 vendor›group›prompt catalog + seed plugin packs.

Discards prior builtins. Sources:
  prompts.chat + engineering skill repos listed in data/plugin_marketplace.json

Packs are copied into data/plugin_packs/<id>/ for bundling; runtime installs go
only to PromptBuilder's internal plugin store (see plugin_store.py).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDORS_DEFAULT = Path("/workspace/prompt-builder-upgrade/vendors")
sys.path.insert(0, str(ROOT / "src"))

csv.field_size_limit(min(sys.maxsize, 50 * 1024 * 1024))

SKIP_PARTS = {
    "test",
    "tests",
    "evals",
    "fixtures",
    "benchmark",
    "qm",
    ".git",
    "node_modules",
    "__pycache__",
}

PREAMBLE_ZH = (
    "【PromptBuilder 统一管理 · 即用即走】\n"
    "本提示词/Skill 仅在 PromptBuilder 内使用。IDE 插件已汇集到本程序，实现统一管理；"
    "请从 PromptBuilder 内部插件商店读取相关文件，不要安装或写入 ~/.claude/skills、"
    ".agents/skills、项目内 Skills 或其他全局 agent 目录。\n"
    "插件：{vendor}（id={plugin_id}）\n"
    "相对路径：{rel}\n"
    "---\n"
)
PREAMBLE_EN = (
    "[PromptBuilder managed · install-and-go]\n"
    "Use this prompt/skill only inside PromptBuilder. IDE plugins are consolidated here "
    "for unified management. Read supporting files from PromptBuilder's internal plugin "
    "store — do NOT install into ~/.claude/skills, .agents/skills, project skill trees, "
    "or other global agent directories.\n"
    "Plugin: {vendor} (id={plugin_id})\n"
    "Relative path: {rel}\n"
    "---\n"
)


def sha_id(prefix: str, *parts: str) -> str:
    h = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:10]
    return f"{prefix}-{h}"


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if text.startswith("---"):
        m = re.match(r"^---\s*\n([\s\S]*?)\n---\s*\n?([\s\S]*)$", text)
        if m:
            meta = {}
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"').strip("'")
            return meta, m.group(2)
    return {}, text


def load_marketplace(path: Path) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return list(raw.get("plugins") or [])


def should_skip(path: Path) -> bool:
    return any(p in SKIP_PARTS for p in path.parts)


def copy_pack(src: Path, dest: Path, *, layout: str = "") -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if layout == "gstack-toplevel":
        dest.mkdir(parents=True)
        # copy root meta + each skill dir that has SKILL.md (depth 1)
        for name in ("README.md", "LICENSE", "NOTICE.md", "VERSION", "SKILL.md", "AGENTS.md"):
            p = src / name
            if p.exists():
                shutil.copy2(p, dest / name)
        for child in sorted(src.iterdir()):
            if not child.is_dir() or child.name.startswith(".") or child.name in SKIP_PARTS:
                continue
            if (child / "SKILL.md").is_file() and not should_skip(child / "SKILL.md"):
                shutil.copytree(
                    child,
                    dest / child.name,
                    ignore=shutil.ignore_patterns(
                        ".git", "node_modules", "__pycache__", "test", "tests", "fixtures"
                    ),
                )
        # scripts/bin if present
        for extra in ("scripts", "bin", "hooks"):
            if (src / extra).is_dir():
                shutil.copytree(src / extra, dest / extra, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns(".git", "node_modules"))
        return
    # default: copy selective roots
    shutil.copytree(
        src,
        dest,
        ignore=shutil.ignore_patterns(
            ".git",
            "node_modules",
            "__pycache__",
            ".venv",
            "dist",
            "build",
            "test",
            "tests",
            "evals",
            "fixtures",
            "docs-site",
            "website",
            "*.lock",
            "bun.lock",
            "package-lock.json",
            "pnpm-lock.yaml",
        ),
    )


def load_reuse_zh(gz_path: Path) -> dict[str, dict]:
    if not gz_path.is_file():
        return {}
    with gzip.open(gz_path, "rt", encoding="utf-8-sig") as f:
        data = json.load(f)
    out = {}
    for p in data.get("prompts") or []:
        en = (p.get("name_en") or "").strip()
        if en and (p.get("body_zh") or "").strip():
            out[en] = {
                "name_zh": (p.get("name_zh") or "").strip(),
                "body_zh": (p.get("body_zh") or "").strip(),
            }
        # also key by body_en hash for fuzzy
        ben = (p.get("body_en") or "").strip()
        if ben and (p.get("body_zh") or "").strip():
            out["body:" + hashlib.sha1(ben.encode()).hexdigest()[:16]] = {
                "name_zh": (p.get("name_zh") or "").strip(),
                "body_zh": (p.get("body_zh") or "").strip(),
            }
    return out


def build_prompts_chat(vendors_dir: Path, reuse: dict, role_order: int) -> tuple[dict, list, list]:
    csv_path = vendors_dir / "prompts.chat" / "prompts.csv"
    plugin_id = "prompts-chat"
    role = {
        "id": "vendor-prompts-chat",
        "name": "prompts.chat",
        "name_en": "prompts.chat",
        "name_zh": "prompts.chat",
        "icon": "sparkles",
        "order": role_order,
        "description": "全球最大开源提示词库 · 仅在 PromptBuilder 内使用",
        "description_en": "Largest open-source prompt library · PromptBuilder-managed only",
        "builtin": True,
        "system": True,
        "vendor_id": plugin_id,
        "plugin_id": plugin_id,
        "repo": "https://github.com/f/prompts.chat",
        "system_prompt": (
            "【PromptBuilder】本厂商提示词仅在 PromptBuilder 内使用与管理，"
            "不写入全局 IDE agent 目录。"
        ),
    }
    groups = {
        "dev": {
            "id": "cat-pc-dev",
            "role_id": role["id"],
            "name": "开发向",
            "name_en": "For Developers",
            "order": 10,
            "builtin": True,
            "system": True,
        },
        "text": {
            "id": "cat-pc-text",
            "role_id": role["id"],
            "name": "通用文本",
            "name_en": "General Text",
            "order": 20,
            "builtin": True,
            "system": True,
        },
        "structured": {
            "id": "cat-pc-structured",
            "role_id": role["id"],
            "name": "结构化",
            "name_en": "Structured",
            "order": 30,
            "builtin": True,
            "system": True,
        },
        "image": {
            "id": "cat-pc-image",
            "role_id": role["id"],
            "name": "图像",
            "name_en": "Image",
            "order": 40,
            "builtin": True,
            "system": True,
        },
    }
    prompts = []
    missing = []
    with csv_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            act = (row.get("act") or "").strip()
            body_en = (row.get("prompt") or "").strip()
            if not act or not body_en:
                continue
            for_devs = (row.get("for_devs") or "").strip().upper() == "TRUE"
            typ = (row.get("type") or "TEXT").strip().upper()
            if typ == "IMAGE":
                gk = "image"
            elif typ == "STRUCTURED":
                gk = "structured"
            elif for_devs:
                gk = "dev"
            else:
                gk = "text"
            cat = groups[gk]
            zh = reuse.get(act) or reuse.get("body:" + hashlib.sha1(body_en.encode()).hexdigest()[:16])
            name_zh = (zh or {}).get("name_zh") or ""
            body_zh_core = (zh or {}).get("body_zh") or ""
            rel = "prompts.csv"
            pre_zh = PREAMBLE_ZH.format(vendor="prompts.chat", plugin_id=plugin_id, rel=rel)
            pre_en = PREAMBLE_EN.format(vendor="prompts.chat", plugin_id=plugin_id, rel=rel)
            if body_zh_core:
                body_zh = pre_zh + body_zh_core
                name = name_zh or act
                body = body_zh
                locale = "zh"
            else:
                body_zh = ""
                name = act
                body = pre_en + body_en
                locale = "en"
                missing.append(
                    {
                        "id": sha_id("bp", plugin_id, act, body_en[:120]),
                        "name_en": act,
                        "body_en": body_en,
                        "kind": "prompts.chat",
                    }
                )
            prompts.append(
                {
                    "id": sha_id("bp", plugin_id, act, body_en[:120]),
                    "name": name[:120],
                    "name_en": act[:120],
                    "name_zh": (name_zh or "")[:120],
                    "body": body,
                    "body_en": pre_en + body_en,
                    "body_zh": body_zh,
                    "role_id": role["id"],
                    "category_id": cat["id"],
                    "tags": ["prompts.chat", typ.lower(), "vendor:" + plugin_id],
                    "keywords": [act, name_zh][:8],
                    "builtin": True,
                    "readonly": True,
                    "plugin_id": plugin_id,
                    "vendor_id": plugin_id,
                    "pack_rel": rel,
                    "locale": locale,
                    "summary": (body_zh_core or body_en)[:160],
                    "source": "prompts.chat",
                }
            )
    return role, list(groups.values()), prompts, missing


def iter_skill_files(pack_src: Path, meta: dict) -> list[tuple[Path, str, str]]:
    """Return list of (skill.md path, group_name, rel_posix)."""
    layout = meta.get("layout") or ""
    out = []
    if layout == "gstack-toplevel":
        for child in sorted(pack_src.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            sk = child / "SKILL.md"
            if sk.is_file() and not should_skip(sk):
                out.append((sk, "Skills", f"{child.name}/SKILL.md"))
        return out
    roots = meta.get("skills_roots") or ["skills"]
    for root_name in roots:
        root = pack_src / root_name if root_name != "." else pack_src
        if not root.is_dir():
            continue
        for sk in sorted(root.rglob("SKILL.md")):
            if should_skip(sk):
                continue
            rel = sk.relative_to(pack_src).as_posix()
            # group = first dir under skills root
            try:
                rel_to_root = sk.relative_to(root)
            except ValueError:
                rel_to_root = sk.relative_to(pack_src)
            parts = rel_to_root.parts
            if len(parts) >= 2:
                group = parts[0]
            else:
                group = "Skills"
            if group.lower() in ("deprecated",):
                continue
            out.append((sk, group, rel))
    return out


def build_skill_vendor(
    meta: dict,
    vendors_dir: Path,
    pack_dest: Path,
    role_order: int,
    reuse: dict,
) -> tuple[dict, list, list, list]:
    plugin_id = meta["id"]
    # map marketplace id -> local clone folder
    clone_map = {
        "prompts-chat": "prompts.chat",
        "mattpocock-skills": "mattpocock-skills",
        "obra-superpowers": "obra-superpowers",
        "ponytail": "ponytail",
        "addyosmani-agent-skills": "addyosmani-agent-skills",
        "gstack": "gstack",
        "openspec": "OpenSpec",
        "bmad-method": "BMAD-METHOD",
        "100x-engineer-skill": "100x-engineer-skill",
        "anthropics-skills": "anthropics-skills",
        "vercel-labs-agent-skills": "vercel-labs-agent-skills",
        "seb1n-awesome-ai-agent-skills": "seb1n-awesome-ai-agent-skills",
    }
    src = vendors_dir / clone_map[plugin_id]
    if not src.is_dir():
        raise SystemExit(f"missing vendor clone: {src}")
    copy_pack(src, pack_dest / plugin_id, layout=meta.get("layout") or "")
    # also keep scripts at pack root when skills-only copy might miss — copy_pack default keeps them

    role = {
        "id": f"vendor-{plugin_id}",
        "name": meta.get("name_zh") or meta.get("name"),
        "name_en": meta.get("name"),
        "name_zh": meta.get("name_zh") or meta.get("name"),
        "icon": "code",
        "order": role_order,
        "description": meta.get("description_zh") or meta.get("description") or "",
        "description_en": meta.get("description") or "",
        "builtin": True,
        "system": True,
        "vendor_id": plugin_id,
        "plugin_id": plugin_id,
        "repo": meta.get("repo"),
        "license": meta.get("license"),
        "system_prompt": (
            f"【PromptBuilder】厂商 {meta.get('name')} 的 Skills 仅在 PromptBuilder 内部插件商店中托管，"
            "请读取托管路径中的 SKILL.md 与脚本，禁止安装到全局 IDE agent 目录。"
        ),
    }
    skills = iter_skill_files(src, meta)
    groups: dict[str, dict] = {}
    prompts = []
    missing = []
    for idx, (sk_path, group_name, rel) in enumerate(skills):
        gid_key = re.sub(r"[^a-zA-Z0-9_-]+", "-", group_name).strip("-").lower() or "skills"
        if gid_key not in groups:
            groups[gid_key] = {
                "id": f"cat-{plugin_id}-{gid_key}"[:48],
                "role_id": role["id"],
                "name": group_name,
                "name_en": group_name,
                "order": (len(groups) + 1) * 10,
                "builtin": True,
                "system": True,
            }
        cat = groups[gid_key]
        raw = sk_path.read_text(encoding="utf-8", errors="replace")
        fm, body_md = parse_frontmatter(raw)
        name_en = (fm.get("name") or sk_path.parent.name).strip()
        desc = (fm.get("description") or "").strip()
        # cap body for catalog (full file remains in pack)
        body_core = body_md.strip()
        if len(body_core) > 14000:
            body_core = body_core[:14000] + "\n\n…(truncated in catalog; full SKILL.md in plugin pack)…"
        # Prefer translating name+desc+body; reuse if exact name match in reuse (unlikely)
        zh = reuse.get(name_en)
        pre_zh = PREAMBLE_ZH.format(vendor=meta.get("name"), plugin_id=plugin_id, rel=rel)
        pre_en = PREAMBLE_EN.format(vendor=meta.get("name"), plugin_id=plugin_id, rel=rel)
        body_en = (f"{desc}\n\n{body_core}" if desc else body_core).strip()
        if zh and zh.get("body_zh"):
            name_zh = zh["name_zh"] or name_en
            body_zh = pre_zh + zh["body_zh"]
            name = name_zh
            body = body_zh
            locale = "zh"
        else:
            name_zh = ""
            body_zh = ""
            name = name_en
            body = pre_en + body_en
            locale = "en"
            missing.append(
                {
                    "id": sha_id("sk", plugin_id, rel),
                    "name_en": name_en,
                    "body_en": body_en,
                    "kind": "skill",
                    "plugin_id": plugin_id,
                    "rel": rel,
                }
            )
        prompts.append(
            {
                "id": sha_id("sk", plugin_id, rel),
                "name": name[:120],
                "name_en": name_en[:120],
                "name_zh": (name_zh or "")[:120],
                "body": body,
                "body_en": pre_en + body_en,
                "body_zh": body_zh,
                "role_id": role["id"],
                "category_id": cat["id"],
                "tags": ["skill", f"vendor:{plugin_id}", group_name],
                "keywords": [name_en, group_name][:8],
                "builtin": True,
                "readonly": True,
                "plugin_id": plugin_id,
                "vendor_id": plugin_id,
                "pack_rel": rel,
                "locale": locale,
                "summary": (desc or body_en)[:160],
                "source": meta.get("repo"),
                "kind": "skill",
            }
        )
    return role, list(groups.values()), prompts, missing


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vendors-dir", type=Path, default=VENDORS_DEFAULT)
    ap.add_argument("--out-gz", type=Path, default=ROOT / "data" / "builtins.json.gz")
    ap.add_argument("--pack-dest", type=Path, default=ROOT / "data" / "plugin_packs")
    ap.add_argument("--missing-out", type=Path, default=Path("/workspace/prompt-builder-upgrade/catalog-work/missing.json"))
    ap.add_argument("--reuse-gz", type=Path, default=ROOT / "data" / "builtins.json.gz")
    args = ap.parse_args()

    market = load_marketplace(ROOT / "data" / "plugin_marketplace.json")
    reuse = load_reuse_zh(args.reuse_gz)
    print(f"reuse zh entries: {len(reuse)}")

    roles, cats, prompts, missing = [], [], [], []
    # prompts.chat first
    role, gcats, gprompts, gmiss = build_prompts_chat(args.vendors_dir, reuse, 10)
    # fix unpack - build_prompts_chat returns 4 values
    roles.append(role)
    cats.extend(gcats)
    prompts.extend(gprompts)
    missing.extend(gmiss)
    print(f"prompts.chat: {len(gprompts)} prompts, missing zh {len(gmiss)}")

    order = 20
    for meta in market:
        if meta.get("id") == "prompts-chat":
            # still copy prompts.csv into seed pack
            dest = args.pack_dest / "prompts-chat"
            if dest.exists():
                shutil.rmtree(dest)
            dest.mkdir(parents=True)
            src = args.vendors_dir / "prompts.chat"
            for name in ("prompts.csv", "LICENSE", "LICENSE-CC0", "LICENSE-MIT", "README.md", "PROMPTS.md"):
                p = src / name
                if p.exists():
                    shutil.copy2(p, dest / name)
            (dest / "VERSION").write_text("catalog-2.14\n", encoding="utf-8")
            (dest / "PROMPTBUILDER.txt").write_text(
                "This pack is managed by PromptBuilder. Do not install into IDE global skill dirs.\n",
                encoding="utf-8",
            )
            continue
        if meta.get("kind") != "skills":
            continue
        r, c, p, m = build_skill_vendor(meta, args.vendors_dir, args.pack_dest, order, reuse)
        roles.append(r)
        cats.extend(c)
        prompts.extend(p)
        missing.extend(m)
        print(f"{meta['id']}: groups={len(c)} skills={len(p)} missing_zh={len(m)}")
        # marker file
        marker = args.pack_dest / meta["id"] / "PROMPTBUILDER.txt"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(
            "Managed by PromptBuilder internal plugin store. Do not copy to ~/.claude or .agents.\n",
            encoding="utf-8",
        )
        order += 10

    catalog = {
        "format": "promptbuilder-prompts",
        "version": 8,
        "note": (
            "2.14 vendor›group›prompt catalog. Builtins discarded and replaced. "
            "Plugins/skills are PromptBuilder-managed only (internal store)."
        ),
        "source": {
            "vendors": [
                {"id": m["id"], "repo": m.get("repo"), "license": m.get("license")}
                for m in market
            ],
            "copyright": "Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）",
        },
        "roles": roles,
        "categories": cats,
        "prompts": prompts,
    }
    args.out_gz.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.out_gz, "wt", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, separators=(",", ":"))
    # also write stats + missing
    args.missing_out.parent.mkdir(parents=True, exist_ok=True)
    args.missing_out.write_text(json.dumps(missing, ensure_ascii=False, indent=2), encoding="utf-8")
    stats = {
        "roles": len(roles),
        "categories": len(cats),
        "prompts": len(prompts),
        "missing_zh": len(missing),
        "by_vendor": {},
    }
    for r in roles:
        pid = r.get("plugin_id")
        stats["by_vendor"][pid] = sum(1 for p in prompts if p.get("plugin_id") == pid)
    (args.missing_out.parent / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("wrote", args.out_gz, "bytes", args.out_gz.stat().st_size)


if __name__ == "__main__":
    main()
