# PromptBuilder 提示词工作台

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

提示词构建与技能管理工作台：以 **厂商 › 分组 › 提示词** 浏览大型中英双语目录，并在应用内 **插件市场** 管理技能包。提示词在 PromptBuilder 内即用即走，相关文件从程序内部插件商店读取——**不会**安装到 IDE 全局 Skills 目录。

版本 **2.23.0** 记录在 `VERSION.txt`。

## 在 CI 中复跑提示词评测

在桌面的版本对比中选择「导出用例 JSON」。从发行页下载源码压缩包或检出仓库，使用 Python 3.10 或更新版本运行。把 `PROMPTBUILDER_EVAL_API_KEY` 配置为 CI 密钥。

```bash
python scripts/evaluate.py comparison.json --model gpt-4o-mini --base-url https://api.openai.com/v1 --json-out report.json
```

命令只使用 Python 标准库。省略 `--json-out` 时，JSON 报告写到标准输出。复跑使用命令行指定的模型和接口。Anthropic 和 Gemini 接口分别指定 `--kind anthropic` 和 `--kind gemini`。

| 退出码 | 含义 |
| --- | --- |
| 0 | 没有新增失败或运行错误 |
| 1 | 至少有一个用例从基线通过变为当前稿未通过 |
| 2 | 用例无法完成评测，或输入、配置、报告写入出错 |

两版都失败以及待人工核对的用例仍会出现在报告中。用例和报告包含提示词、输入或模型输出，分享前请检查内容。

## Agent Skills 目录检查与导出

- 从「插件 → 检查技能目录」选择包含 `SKILL.md` 的本地目录，检查 YAML 元数据、名称及兼容要求。
- 核对文件清单和 `SKILL.md` 源文后，可将技能及其资料完整复制到指定目录。导出不覆盖同名目录，应用不会执行技能脚本。

## 提示词回归对比

- 在「表单 → 提示词评测 → 版本对比」选择历史版本，使用相同的用例、规则、角色设定和默认模型评测基线与当前稿。
- 查看新增失败、修复和运行错误，并逐条展开两边的渲染输入和模型输出。
- 本地保留评测记录，可导出 Markdown 报告，也可以导出和导入用例 JSON 复跑。

## 目录与市场

- 内置目录改为 **厂商 › 分组 › 提示词**（约 **3469** 条，**9** 家厂商）：[prompts.chat](https://github.com/f/prompts.chat) 以及多家工程 Skills（gstack、mattpocock/skills、BMAD-METHOD、addyosmani/agent-skills、superpowers、OpenSpec、100x-engineer-skill、ponytail）。
- **插件市场**全生命周期：安装 / 更新 / 卸载 / 删除 / 启用 / 禁用。
- 插件**只**进入 PromptBuilder **内部商店**（Windows：`%LOCALAPPDATA%\PromptBuilder\plugins`；其他：`~/.prompt_builder/plugins`）。**不会**写入 `~/.claude/skills`、`.agents/skills` 或项目内 agent 目录。
- 每条提示词说明：在本软件内使用，并从内部插件目录读取相关文件。

## 界面截图

![主界面：厂商 › 分组 › 提示词树与编辑器（v2.14.0）](docs/screenshots/01-main.png)

*主界面 — 左侧为 **厂商 › 分组 › 提示词** 树（prompts.chat + 工程 Skills 厂商）；中间编辑器；右侧表单 / 预览。标题栏显示 **v2.14.0**。*

![插件市场：仅安装到内部商店的安装 / 更新 / 卸载](docs/screenshots/02-plugins.png)

*插件市场 — 安装、更新、禁用、卸载、删除。插件**只**装进 PromptBuilder 内部商店（绝不会写入 `~/.claude`、`.agents` 或项目目录）。*

![设置 → 关于：版本 2.16.0与提示词库状态](docs/screenshots/03-settings.png)

*设置 → 关于 — 应用版本 **2.16.0**、数据目录，以及 prompts.chat 库状态（内置厂商目录 + 市场 130+ 包）。*

## 功能特性

- **中英双语目录**（EN + ZH 字段），按厂商 / 分组导航与搜索。
- **应用内解耦** — 提示词在 PromptBuilder 内使用；相关 Skill 文件从内部插件商店读取，不写入 IDE Skills 目录。
- **市场全生命周期** — 对内置与可选包进行安装、更新、卸载、删除、启用 / 禁用。
- **AI 添加** — 按描述生成新提示词（在设置 → AI 配置自备 API Key，密钥仅存本机）。
- **提示词库 / GitHub 更新** — 设置 → 关于可检查或从 GitHub 刷新 prompts.chat 数据库。
- 桌面工作台：`//` 快速选择、模板变量、Markdown 预览、本地版本历史。
- 关于页提供版本检查，并可打开 GitHub Releases。

## 安装

### Windows 安装包（推荐）

从 [GitHub Releases](https://github.com/gatesenman/prompt-builder/releases/latest) 下载 **`PromptBuilder-Setup-2.23.0.exe`**。安装包未签名，Windows 可能提示 SmartScreen。

### 从源码运行

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Windows 也可双击 `启动.bat`。详见 [docs/INSTALL.md](docs/INSTALL.md) 与 [docs/BUILD.md](docs/BUILD.md)。

## 运行环境

需要 Python 以及 `requirements.txt` 中的依赖（桌面壳使用 pywebview；Windows 需要 WebView2）。

## 技术栈

- Python 后端（`src/`）
- Web UI（`web/`），嵌入桌面壳运行

## 相关文档

- [安装说明](docs/INSTALL.md)
- [构建说明](docs/BUILD.md)
- [更新日志](docs/CHANGELOG.md)
- [产品路线图](docs/ROADMAP.zh-CN.md)

## 贡献

欢迎通过 Issue 和 Pull Request 参与，详见 [CONTRIBUTING.md](CONTRIBUTING.md)。安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。参与时请遵守 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 安全

请通过 [GitHub Security Advisories](https://github.com/gatesenman/prompt-builder/security/advisories/new) 私下报告安全漏洞，不要在公开 Issue 中报告。详见 [SECURITY.md](SECURITY.md)。

## 许可证

本项目使用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

## 版本检查与更新

- **当前版本**：`VERSION.txt` / 关于对话框（**2.23.0**）。
- **检查最新版**：打开 [GitHub Releases](https://github.com/gatesenman/prompt-builder/releases/latest)，或在设置 → 关于使用「检查应用更新」。
- **在线更新**：桌面安装版可从关于页下载最新 Release 安装包；源码运行请 `git pull` 后按需重装依赖。
- **命令行检查（可选）**：

```bash
curl -s https://api.github.com/repos/gatesenman/prompt-builder/releases/latest | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tag_name'), d.get('html_url'))"
```

## 更新日志

完整历史见 [docs/CHANGELOG.md](docs/CHANGELOG.md)（含 2.14.0 与更早的 2.13 / 2.12 说明）。
