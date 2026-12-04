# PromptBuilder

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

A prompt building and management workbench: write and organize prompts, import skill packs, and optionally call an LLM to generate or refine them.

PromptBuilder is a Python backend plus a web UI. Version **2.12.8** is recorded in `VERSION.txt` and the existing README. Ready-made installers are not included in this repository.

## Screenshots

![Prompt editor with template variables and form fields](docs/screenshots/01-main.png)

*Prompt editor with template variables and form fields*

![Quick Pick: search and insert saved prompts](docs/screenshots/02-quick-pick.png)

*Quick Pick: search and insert saved prompts*

![Settings dialog: // wake-up, popup position, and excluded apps](docs/screenshots/03-settings.png)

*Settings dialog: // wake-up, popup position, and excluded apps*

## Features

- Desktop workbench for prompts and skills (see the root README and `docs/`).
- Import skill packs via `PromptBuilder-skills-import.json`.
- Python backend plus a web UI; on Windows you can use `启动.bat` or `run.py`.

## Requirements

Python and the dependencies in `requirements.txt`.

## Installation

You can run from the repository root (`run.py`, `requirements.txt`, `src/`, `web/`). Ready-made installers are not included.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

On Windows you can also double-click `启动.bat`. See `docs/INSTALL.md` and `docs/BUILD.md` for install and build details.

## Tech stack

- Python
- Web UI (`web/`)

## Documentation

- [Install guide](docs/INSTALL.md)
- [Build guide](docs/BUILD.md)
- [Changelog](docs/CHANGELOG.md)

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Please report security issues privately as described in [SECURITY.md](SECURITY.md), and follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) when participating.

## Security

Please report vulnerabilities privately via [GitHub Security Advisories](https://github.com/gatesenman/prompt-builder/security/advisories/new). Do not open public issues for security reports. See [SECURITY.md](SECURITY.md).

## License

This project is licensed under the MIT license. See the [LICENSE](LICENSE) file for details.
