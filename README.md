# PromptBuilder

## 2.14 厂商 › 分组 › 提示词 · 插件市场

- 内置目录改为 **厂商 › 分组 › 提示词**（prompts.chat + 多家工程 Skills）。
- **插件市场**：安装 / 卸载 / 删除 / 更新 / 启用禁用；插件只进入 PromptBuilder **内部商店**，不写入 `~/.claude/skills`、`.agents/skills` 或项目目录。
- 每条提示词说明：在 PromptBuilder 内即用即走统一管理，相关文件从内部插件目录读取。
- 版权：Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）


**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

A prompt building and management workbench: write and organize prompts, import skill packs, and optionally call an LLM to generate or refine them.

PromptBuilder is a Python backend plus a web UI. Version **2.14.0** is recorded in `VERSION.txt` and the existing README. Ready-made installers are not included in this repository.

## Screenshots

![Prompt editor with template variables and form fields](docs/screenshots/01-main.png)

*Prompt editor with template variables and form fields*

![Quick Pick: search and insert saved prompts](docs/screenshots/02-quick-pick.png)

*Quick Pick: search and insert saved prompts*

![Settings dialog: // wake-up, popup position, and excluded apps](docs/screenshots/03-settings.png)

*Settings dialog: // wake-up, popup position, and excluded apps*

## 2.13 Prompt library

- **2.14.0**: every bundled prompt is fully bilingual EN+ZH (DeepSeek completed remaining Chinese).


- Built-in catalog from **[prompts.chat](https://github.com/f/prompts.chat)** (world's largest open-source prompt library; prompt data CC0), with **EN + ZH** fields. Chinese text where available from [awesome-chatgpt-prompts-zh-CN](https://github.com/CHENJIAMIAN/awesome-chatgpt-prompts-zh-CN) (CC0).
- **Prompt DB version / online update**: Settings → About → check or update from GitHub (`prompts.csv`).
- **Categories**: Role › Category › Prompt; create/rename/delete categories; add prompts into a category.
- **AI add**: generate a new prompt from a description (configure your own API key in Settings → AI; keys stay local).
- **Copyright**: gaosichun540 (ken, x.com).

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

## 版本检查与更新

- **当前版本**：见本仓库 `package.json` / `VERSION` / 应用关于对话框中的版本号。
- **检查最新版**：打开 [GitHub Releases](https://github.com/gatesenman/prompt-builder/releases/latest)，或在桌面应用中使用 **帮助 → 检查更新…**（若提供）。
- **在线更新**：桌面安装版可从关于/帮助入口下载最新 Release 安装包并打开安装；库与 CLI 请使用对应包管理器或 `git pull` 后按文档重新安装。
- **命令行检查（可选）**：

```bash
curl -s https://api.github.com/repos/gatesenman/prompt-builder/releases/latest | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tag_name'), d.get('html_url'))"
```

## 版权说明

Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

