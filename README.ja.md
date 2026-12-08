# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語** · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

プロンプトの構築と管理の作業台。プロンプトを書いて整理し、スキルパックをインポートし、任意で LLM を呼び出して生成や精錬ができます。

PromptBuilder は Python バックエンドと Web UI です。版 **2.12.8** は `VERSION.txt` と既存 README に記録されています。完成済みインストーラーはこのリポジトリに含まれません。

## スクリーンショット

![テンプレート変数とフォーム欄があるプロンプトエディター](docs/screenshots/01-main.png)

*テンプレート変数とフォーム欄があるプロンプトエディター*

![クイックピック：保存したプロンプトを検索して挿入](docs/screenshots/02-quick-pick.png)

*クイックピック：保存したプロンプトを検索して挿入*

![設定ダイアログ：// による呼び出し、ポップアップ位置、除外するアプリ](docs/screenshots/03-settings.png)

*設定ダイアログ：// による呼び出し、ポップアップ位置、除外するアプリ*

## 機能

- プロンプトとスキル向けのデスクトップ作業台（ルートの README と `docs/` を参照）。
- `PromptBuilder-skills-import.json` でスキルパックをインポートします。
- Python バックエンドと Web UI。Windows では `启动.bat` または `run.py` が使えます。

## 動作環境

Python と `requirements.txt` の依存関係。

## インストール

リポジトリのルート（`run.py`、`requirements.txt`、`src/`、`web/`）から実行できます。既製のインストーラーは含まれません。

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Windows では `启动.bat` をダブルクリックすることもできます。インストールと構築の詳細は `docs/INSTALL.md` と `docs/BUILD.md` を参照してください。

## 技術スタック

- Python
- Web UI（`web/`）

## 関連ドキュメント

- [インストール案内](docs/INSTALL.md)
- [ビルド案内](docs/BUILD.md)
- [変更履歴](docs/CHANGELOG.md)

## 貢献

Issue とプルリクエストを歓迎します。詳細は [CONTRIBUTING.md](CONTRIBUTING.md) を参照してください。 [SECURITY.md](SECURITY.md) がある場合は、その手順に従ってセキュリティ問題を非公開で報告し、参加時は [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) を守ってください。

## ライセンス

このリポジトリには LICENSE ファイルがなく、ライセンスは未指定です。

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

