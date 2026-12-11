"""Turn placeholders in bundled prompts.chat prompts into PromptBuilder {{...}} variables.

prompts.chat writes ``${name}`` / ``${name:default}``. Those become ``{{name}}`` / ``{{name|default}}``
unless they look like code: shell or JS fences, property access, calls, shell operators
(``${VAR:-x}``), or prompts in DENY that document ``${}`` syntax itself.
Square-bracket placeholders are converted only from the curated list in
``data/builtin_variables.json`` (exact literal tokens per prompt and language).
"""
from __future__ import annotations
import json
import re

CODE_LANGS = set(
    "sh bash zsh fish shell console shellscript powershell ps1 pwsh bat cmd "
    "js javascript jsx ts typescript tsx mjs cjs python py ruby rb java c cpp c++ csharp cs c# "
    "go golang rust rs r lua groovy kotlin kt kts dart scala php perl pl makefile make dockerfile "
    "yaml yml hcl terraform tf nginx vue svelte swift gradle jenkinsfile env dotenv ini toml "
    "json jsonc sql latex tex html xml css scss diff".split()
)
BS = chr(92)
DOLLAR = re.compile(r"(?<![$" + BS + BS + r"])\$\{([^{}\n]{1,200})\}")
BAD_CHARS = set("[]@#=$`{}<>!~^*+;|" + BS)
FENCE = re.compile(r"^\s{0,3}(```+|~~~+)\s*([^\s`]*)")
DENY = set("bp-985f467c4f bp-bb26de3e81 bp-76a2b3f1db bp-1f921af987 bp-8387eac2f4 bp-3be99f8b5a bp-fd05351f8f bp-b581765432 bp-9d36373510 bp-372323ee2d bp-f57a2db05f bp-573b92d47b".split())
# In reviewed templates, leave output examples intact and convert only confirmed inputs.
DOLLAR_INPUTS = {
    "bp-c8f284d711": frozenset(("location", "niche_1", "niche_2")),
    "bp-004230fdd4": frozenset(("topic",)),
    "bp-8d5c1cf122": frozenset(),
    "bp-b0ba1b3291": frozenset(),
    "bp-f0aef8df0c": frozenset(("name",)),
    "bp-2aa0d6f2c2": frozenset(),
}


def _new_stats() -> dict:
    from collections import Counter
    return {"ok": 0, "skip": Counter(), "fence": Counter()}


def split_inner(inner):
    m = re.match(r"^([^:：]*)[:：](.*)$", inner, re.S)
    return (m.group(1), m.group(2)) if m else (inner, None)


def name_ok(name):
    n = name.strip()
    if not n or any(c in BAD_CHARS for c in n) or n[0].isdigit():
        return False
    t = re.sub(r"(?i)\b(e\.g|i\.e|etc|vs)\.", " ", n)
    if re.search(r"[A-Za-z_]\w*\.[A-Za-z_]", t) or re.search(r"\w\(", t):
        return False
    return True


def is_var(inner):
    name, default = split_inner(inner)
    return name_ok(name) and not (default is not None and default[:1] in "-?=+")


def _conv_line(s, stats, input_names):
    def rep(m):
        inner = m.group(1)
        name, default = split_inner(inner)
        if not is_var(inner) or (input_names is not None and name.strip() not in input_names):
            stats["skip"][inner] += 1
            return m.group(0)
        stats["ok"] += 1
        return "{{%s}}" % name.strip() if default is None else "{{%s|%s}}" % (name.strip(), default.strip())
    return DOLLAR.sub(rep, s)


def convert_dollar_vars(text: str, stats: dict | None = None, *,
                        input_names: frozenset[str] | None = None) -> str:
    if not text or "${" not in text:
        return text or ""
    if stats is None:
        stats = _new_stats()
    lines = text.splitlines(keepends=True)
    out, i = [], 0
    while i < len(lines):
        f = FENCE.match(lines[i])
        if not f:
            out.append(_conv_line(lines[i], stats, input_names)); i += 1; continue
        mark, lang = f.group(1), f.group(2).lower()
        j = i + 1
        while j < len(lines):
            g = FENCE.match(lines[j])
            if g and g.group(1)[0] == mark[0] and len(g.group(1)) >= len(mark) and not g.group(2):
                break
            j += 1
        body = lines[i+1:j]
        code = lang in CODE_LANGS or lang.startswith("${") or any(
            not is_var(m.group(1)) for l in body for m in DOLLAR.finditer(l)
        )
        out.append(lines[i])
        if code:
            if any(DOLLAR.search(l) for l in body): stats["fence"][lang or "(none)"] += 1
            out.extend(body)
        else:
            out.extend(_conv_line(l, stats, input_names) for l in body)
        out.extend(lines[j:j+1])
        i = j + 1
    return "".join(out)


_OVERRIDES: dict | None = None


def load_bracket_overrides() -> dict:
    """{prompt_id: {"en": {token: spec}, "zh": {token: spec}}} from data/builtin_variables.json."""
    global _OVERRIDES
    if _OVERRIDES is None:
        from paths import app_root, resource_dir
        data = {}
        for p in (resource_dir() / "data" / "builtin_variables.json", app_root() / "data" / "builtin_variables.json"):
            if p.is_file():
                try:
                    data = json.loads(p.read_text(encoding="utf-8")).get("prompts") or {}
                except (OSError, ValueError):
                    data = {}
                break
        _OVERRIDES = data if isinstance(data, dict) else {}
    return _OVERRIDES


def apply_bracket_overrides(text: str, mapping: dict) -> str:
    if not text or not mapping:
        return text or ""
    for token in sorted(mapping, key=len, reverse=True):
        text = text.replace(token, "{{%s}}" % mapping[token])
    return text


def normalize_prompt_variables(p: dict, overrides: dict | None = None) -> dict:
    """Return a copy of a builtin prompt dict with placeholders converted. Idempotent."""
    if not isinstance(p, dict) or p.get("source") != "prompts.chat" or p.get("id") in DENY:
        return p
    ov = (load_bracket_overrides() if overrides is None else overrides).get(p.get("id")) or {}
    inputs = DOLLAR_INPUTS.get(p.get("id"))
    out = dict(p)
    for k in ("body", "body_en", "body_zh"):
        if isinstance(out.get(k), str):
            out[k] = convert_dollar_vars(out[k], input_names=inputs)
    if ov:
        en, zh = ov.get("en") or {}, ov.get("zh") or {}
        out["body_en"] = apply_bracket_overrides(out.get("body_en") or "", en)
        out["body_zh"] = apply_bracket_overrides(out.get("body_zh") or "", zh)
        out["body"] = apply_bracket_overrides(out.get("body") or "", zh if p.get("body_zh") else en)
    return out
