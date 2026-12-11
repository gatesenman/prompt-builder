# PromptBuilder

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

A prompt building and management workbench: browse a large bilingual catalog, organize prompts as **Vendor › Group › Prompt**, and manage skill packs through an **in-app plugin marketplace**. Prompts are used inside PromptBuilder and read related files from the app’s internal plugin store — they are never installed into IDE global skill directories.

Version **2.22.0** is recorded in `VERSION.txt`.

## Replay prompt comparisons in CI

Export **Fixture JSON** from a desktop comparison, then run this command from the release source archive or a checkout with Python 3.10 or later. Set `PROMPTBUILDER_EVAL_API_KEY` in your CI secret store.

```bash
python scripts/evaluate.py comparison.json --model gpt-4o-mini --base-url https://api.openai.com/v1 --json-out report.json
```

The command uses Python's standard library and writes the result to stdout when `--json-out` is omitted. It uses the model and endpoint supplied on the command line. Use `--kind anthropic` or `--kind gemini` for those API protocols.

| Exit code | Meaning |
| --- | --- |
| 0 | No new failures or evaluation errors |
| 1 | At least one case passed on the baseline and failed on the current version |
| 2 | A case could not be evaluated, or the command could not read its configuration or write the report |

Existing failures and cases for manual review appear in the report. Reports contain prompt inputs and outputs, so check both the fixture and the report before sharing them.

## Agent Skills directory inspection

- Open **Plugins → Inspect skill directory** to check a local Agent Skills folder against the specification.
- Review compatibility, the file tree, and the original `SKILL.md`, then export a copy to a folder you choose. Supporting files stay in their original locations. The app does not run the skills' scripts.

## Prompt regression checks

- Compare an earlier revision with the current draft using the same saved test cases, checks, role instructions, and default model.
- See new failures, fixes, provider or input errors, and cases for manual review. Open either result to inspect the rendered input and model output.
- Reopen or rerun saved comparisons, export a Markdown report, and export and import JSON fixtures for replay.

## Catalog and marketplace

- Built-in catalog is **Vendor › Group › Prompt** (~**3469** prompts, **9** vendors): [prompts.chat](https://github.com/f/prompts.chat) plus engineering skill packs (gstack, mattpocock/skills, BMAD-METHOD, addyosmani/agent-skills, superpowers, OpenSpec, 100x-engineer-skill, ponytail).
- **Plugin marketplace** lifecycle: install / update / uninstall / delete / enable / disable.
- Plugins go **only** to PromptBuilder’s internal store (`%LOCALAPPDATA%\PromptBuilder\plugins` on Windows, or `~/.prompt_builder/plugins`). They are **never** written to `~/.claude/skills`, `.agents/skills`, or project agent directories.
- Each prompt notes in-app use and that related files are read from the internal plugin directory.

## Screenshots

![Main window: Vendor › Group › Prompt tree and editor (v2.14.0)](docs/screenshots/01-main.png)

*Main window — left tree is **Vendor › Group › Prompt** (prompts.chat + engineering skill vendors); center editor; right form / preview. Title bar shows **v2.14.0**.*

![Plugin marketplace: install / update / uninstall to the internal store only](docs/screenshots/02-plugins.png)

*Plugin marketplace — install, update, disable, uninstall, and delete. Plugins are installed **only** into PromptBuilder’s internal store (never `~/.claude`, `.agents`, or project trees).*

![Settings → About: version 2.16.0 and prompt DB status](docs/screenshots/03-settings.png)

*Settings → About — app version **2.16.0**, data folder, and prompts.chat library status (bundled vendor catalog + 130+ marketplace packs).*

## Features

- **Bilingual catalog** (EN + ZH fields) with vendor / group navigation and search.
- **In-app only (decoupled)** — use prompts inside PromptBuilder; related skill files are read from the internal plugin store, not from IDE skill dirs.
- **Marketplace lifecycle** — install, update, uninstall, delete, enable / disable for bundled and optional packs.
- **AI add** — generate a new prompt from a description (configure your own API key in Settings → AI; keys stay local).
- **Prompt DB / GitHub update** — Settings → About can check or refresh the prompts.chat database from GitHub.
- Desktop workbench with `//` Quick Pick, template variables, Markdown preview, and local revisions.

## Installation

### Windows installer (recommended)

Download **`PromptBuilder-Setup-2.22.0.exe`** from [GitHub Releases](https://github.com/gatesenman/prompt-builder/releases/latest). Windows may show a SmartScreen prompt for the unsigned installer.

### Run from source

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

On Windows you can also double-click `启动.bat`. See [docs/INSTALL.md](docs/INSTALL.md) and [docs/BUILD.md](docs/BUILD.md).

## Requirements

Python and the dependencies in `requirements.txt` (desktop shell uses pywebview; Windows needs WebView2).

## Tech stack

- Python backend (`src/`)
- Web UI (`web/`) hosted inside a desktop shell

## Documentation

- [Install guide](docs/INSTALL.md)
- [Build guide](docs/BUILD.md)
- [Changelog](docs/CHANGELOG.md)
- [Product roadmap (简体中文)](docs/ROADMAP.zh-CN.md)

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Please report security issues privately as described in [SECURITY.md](SECURITY.md), and follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) when participating.

## Security

Please report vulnerabilities privately via [GitHub Security Advisories](https://github.com/gatesenman/prompt-builder/security/advisories/new). Do not open public issues for security reports. See [SECURITY.md](SECURITY.md).

## License

This project is licensed under the MIT license. See the [LICENSE](LICENSE) file for details.

## Version check and updates

- **Current version**: `VERSION.txt` / About dialog (**2.22.0**).
- **Latest release**: [GitHub Releases](https://github.com/gatesenman/prompt-builder/releases/latest), or **检查应用更新** in Settings → About.
- **Online update**: desktop builds can download the latest Release installer; for source runs use `git pull` and reinstall deps as needed.
- **CLI check (optional)**:

```bash
curl -s https://api.github.com/repos/gatesenman/prompt-builder/releases/latest | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tag_name'), d.get('html_url'))"
```

## Changelog

See [docs/CHANGELOG.md](docs/CHANGELOG.md) for the full history (including 2.14.0 and earlier 2.13 / 2.12 notes).
