#!/usr/bin/env python3
"""Replay a PromptBuilder comparison fixture from a checkout or source archive."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_providers import validate_provider_url
from ai_service import resolve_target_from_profile
from atomic_io import write_json_atomic
from evaluation_runner import run_comparison
from evaluation_store import read_fixture


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="comparison JSON exported from the desktop app")
    parser.add_argument("--model", required=True, help="model ID")
    parser.add_argument("--base-url", required=True, help="trusted model API base URL")
    parser.add_argument("--kind", choices=("openai", "anthropic", "gemini"), default="openai",
                        help="API protocol (default: openai)")
    parser.add_argument("--json-out", type=Path, help="write report atomically to this file instead of stdout")
    args = parser.parse_args(argv)

    key = os.environ.get("PROMPTBUILDER_EVAL_API_KEY", "").strip()
    if not key:
        parser.error("set the PROMPTBUILDER_EVAL_API_KEY environment variable")
    model = args.model.strip()
    if not model:
        parser.error("--model must be nonempty")
    try:
        base_url = validate_provider_url(args.base_url)
        parsed = urlsplit(base_url)
        if not parsed.hostname or "?" in base_url or "#" in base_url:
            raise ValueError
    except ValueError:
        parser.error("--base-url must be an HTTP(S) API base URL without credentials, query or fragment")

    try:
        fixture = read_fixture(args.fixture)
        if args.json_out and (args.json_out.resolve() == args.fixture.resolve() or
                              (args.json_out.exists() and args.json_out.samefile(args.fixture))):
            parser.error("--json-out must not refer to the input fixture")
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(f"cannot read fixture or resolve report path: {exc}")

    target = resolve_target_from_profile(
        {"preset": args.kind, "kind": args.kind, "base_url": base_url}, key, model
    )
    run = run_comparison(fixture, target)
    try:
        if args.json_out:
            write_json_atomic(args.json_out, run, backup=False)
        else:
            print(json.dumps(run, indent=2, allow_nan=False))
    except OSError as exc:
        parser.error(f"cannot write report: {exc}")

    if run["summary"]["error"]:
        return 2
    return int(bool(run["summary"]["regression"]))


if __name__ == "__main__":
    sys.exit(main())
