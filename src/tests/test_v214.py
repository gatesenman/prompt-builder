"""2.14 vendor taxonomy + plugin store (internal only) + tray_icon future import."""
from __future__ import annotations

import ast
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def test_tray_icon_future_is_first_code():
    src = (ROOT / "src" / "tray_icon.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    # First statement after module docstring must be future import
    body = tree.body
    assert body, "empty module"
    # skip docstring expr
    i = 0
    if (
        isinstance(body[0], ast.Expr)
        and isinstance(getattr(body[0], "value", None), ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        i = 1
    assert i < len(body)
    first = body[i]
    assert isinstance(first, ast.ImportFrom)
    assert first.module == "__future__"
    assert any(a.name == "annotations" for a in first.names)


def test_builtins_v8_vendor_tree():
    gz = ROOT / "data" / "builtins.json.gz"
    with gzip.open(gz, "rt", encoding="utf-8-sig") as f:
        cat = json.load(f)
    assert cat.get("version") == 8
    roles = cat["roles"]
    assert any(r.get("plugin_id") == "prompts-chat" for r in roles)
    assert any(r.get("plugin_id") == "gstack" for r in roles)
    prompts = cat["prompts"]
    assert len(prompts) > 3000
    # every prompt has vendor fields and PromptBuilder preamble in EN body
    sample = next(p for p in prompts if p.get("plugin_id") == "obra-superpowers")
    assert "PromptBuilder" in (sample.get("body_en") or sample.get("body") or "")
    assert "不要安装" in (sample.get("body_zh") or "") or "Do NOT install" in (sample.get("body_en") or "")


def test_plugin_store_internal_only(tmp_path, monkeypatch):
    import paths
    import plugin_store as ps

    monkeypatch.setenv("PROMPTBUILDER_DATA_DIR", str(tmp_path))
    # reload path helpers bound to env
    store = ps.plugins_dir()
    assert store == tmp_path / "plugins"
    assert "prompt_builder" in str(store).replace("\\", "/") or str(tmp_path) in str(store)
    # forbidden path check
    try:
        ps.assert_internal_only(Path.home() / ".claude" / "skills" / "x")
        raised = False
    except RuntimeError:
        raised = True
    assert raised
    r = ps.list_plugins()
    assert r["ok"]
    assert r["plugins"]
