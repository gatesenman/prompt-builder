# PromptBuilder 提示詞工作臺

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

提示詞構建與技能管理工作臺：編寫和組織提示詞，匯入技能包，並可選用大模型生成或精修。

PromptBuilder 由 Python 後端和 Web 介面組成。版本 **2.13.0** 記錄在 `VERSION.txt` 和現有說明中。本倉庫不包含現成安裝包。

## 介面截圖

![提示詞編輯器：模板變量與表單字段](docs/screenshots/01-main.png)

*提示詞編輯器：模板變量與表單字段*

![快速選擇：搜尋並插入已保存的提示詞](docs/screenshots/02-quick-pick.png)

*快速選擇：搜尋並插入已保存的提示詞*

![設定對話框：// 喚醒、浮框位置與排除的程式](docs/screenshots/03-settings.png)

*設定對話框：// 喚醒、浮框位置與排除的程式*

## 功能特色

- 用於提示詞和技能的桌面工作臺（詳見根目錄說明和 `docs/`）。
- 可通過 `PromptBuilder-skills-import.json` 匯入技能包。
- Python 後端加 Web 介面；Windows 上可用 `啓動.bat` 或 `run.py`。

## 執行環境

需要 Python 以及 `requirements.txt` 中的依賴。

## 安裝

可從倉庫根目錄運行（`run.py`、`requirements.txt`、`src/`、`web/`）。本倉庫不含現成安裝包。

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Windows 也可雙擊 `啓動.bat`。安裝與構建細節見 `docs/INSTALL.md` 和 `docs/BUILD.md`。

## 技術棧

- Python
- Web UI (`web/`)

## 相關文件

- [安裝說明](docs/INSTALL.md)
- [構建說明](docs/BUILD.md)
- [更新日誌](docs/CHANGELOG.md)

## 貢獻

歡迎透過 Issue 和 Pull Request 參與，詳見 [CONTRIBUTING.md](CONTRIBUTING.md)。安全問題請按 [SECURITY.md](SECURITY.md) 私下回報。參與時請遵守 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 安全性

請透過 [GitHub Security Advisories](https://github.com/gatesenman/prompt-builder/security/advisories/new) 私下回報安全漏洞，不要在公開 Issue 中回報。詳見 [SECURITY.md](SECURITY.md)。

## 授權條款

本專案使用 MIT 授權條款。詳見 [LICENSE](LICENSE) 檔案。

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

