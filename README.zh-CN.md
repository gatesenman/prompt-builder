# PromptBuilder 提示词工作台

## 2.14 厂商 › 分组 › 提示词 · 插件市场

- 内置目录改为 **厂商 › 分组 › 提示词**（prompts.chat + 多家工程 Skills）。
- **插件市场**：安装 / 卸载 / 删除 / 更新 / 启用禁用；插件只进入 PromptBuilder **内部商店**，不写入 `~/.claude/skills`、`.agents/skills` 或项目目录。
- 每条提示词说明：在 PromptBuilder 内即用即走统一管理，相关文件从内部插件目录读取。
- 版权：Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）


[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

提示词构建与技能管理工作台：编写和组织提示词，导入技能包，并可选用大模型生成或精修。

PromptBuilder 由 Python 后端和 Web 界面组成。版本 **2.14.0** 记录在 `VERSION.txt` 和现有说明中。本仓库不包含现成安装包。

## 界面截图

![提示词编辑器：模板变量与表单字段](docs/screenshots/01-main.png)

*提示词编辑器：模板变量与表单字段*

![快速选择：搜索并插入已保存的提示词](docs/screenshots/02-quick-pick.png)

*快速选择：搜索并插入已保存的提示词*

![设置对话框：// 唤醒、浮框位置与排除的程序](docs/screenshots/03-settings.png)

*设置对话框：// 唤醒、浮框位置与排除的程序*

## 2.13 提示词库

- **2.14.0 全量双语**：内置 prompts.chat 每条均有中英文（`body_zh`/`body_en`）；缺译部分经 DeepSeek 全量补全。


- 内置 **[prompts.chat](https://github.com/f/prompts.chat)** 开源提示词（中英双语；提示词数据 CC0）。
- **检查 / 在线更新提示词库**：设置 → 关于 →「检查提示词库更新」「从 GitHub 更新」。
- **分类管理**：角色下可新建分类，手动添加或用 **AI 添加提示词**（需在设置中配置 API Key，密钥仅存本机）。
- **提示词版本**：关于页显示当前提示词库版本标签（bundled 或在线 etag/sha）。
- **版权**：gaosichun540（ken，x.com）。

## 功能特性

- 用于提示词和技能的桌面工作台（详见根目录说明和 `docs/`）。
- 可通过 `PromptBuilder-skills-import.json` 导入技能包。
- Python 后端加 Web 界面；Windows 上可用 `启动.bat` 或 `run.py`。

## 运行环境

需要 Python 以及 `requirements.txt` 中的依赖。

## 安装

可从仓库根目录运行（`run.py`、`requirements.txt`、`src/`、`web/`）。本仓库不含现成安装包。

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Windows 也可双击 `启动.bat`。安装与构建细节见 `docs/INSTALL.md` 和 `docs/BUILD.md`。

## 技术栈

- Python
- Web UI (`web/`)

## 相关文档

- [安装说明](docs/INSTALL.md)
- [构建说明](docs/BUILD.md)
- [更新日志](docs/CHANGELOG.md)

## 贡献

欢迎通过 Issue 和 Pull Request 参与，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。参与时请遵守 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 安全

请通过 [GitHub Security Advisories](https://github.com/gatesenman/prompt-builder/security/advisories/new) 私下报告安全漏洞，不要在公开 Issue 中报告。详见 [SECURITY.md](SECURITY.md)。

## 许可证

本项目使用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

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

