# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語** · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

プロンプト構築・管理ワークベンチ。カタログは **ベンダー › グループ › プロンプト**。スキルはアプリ内 **プラグインマーケット** で管理し、関連ファイルは内部ストアからのみ読みます（IDE のグローバル skills には書き込みません）。

版 **2.14.0** は `VERSION.txt` に記録されています。

## 2.14 の要点

- 内蔵カタログは **ベンダー › グループ › プロンプト**（約 **3469** 件、**9** ベンダー：prompts.chat と各種エンジニアリング Skills）。
- **プラグインマーケット**のライフサイクル：インストール / 更新 / アンインストール / 削除 / 有効・無効。
- プラグインは PromptBuilder の **内部ストアのみ**（Windows: `%LOCALAPPDATA%\PromptBuilder\plugins`、他: `~/.prompt_builder/plugins`）。`~/.claude/skills` や `.agents/skills`、プロジェクトの agent ディレクトリには書き込みません。
- 著作権: Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## スクリーンショット

![メイン: ベンダー › グループ › プロンプト（v2.14.0）](docs/screenshots/01-main.png)

*メインウィンドウ — 左ツリーは **ベンダー › グループ › プロンプト**。タイトルバーは **v2.14.0**。*

![プラグインマーケット（内部ストアのみ）](docs/screenshots/02-plugins.png)

*プラグインマーケット — インストール / 更新 / アンインストール。内部ストアのみ。*

![設定 → 情報: 2.14.0](docs/screenshots/03-settings.png)

*設定 → 情報 — 版 **2.14.0**、著作権、プロンプト DB 状態。*

## インストール

### Windows インストーラー（推奨）

[v2.14.0 Release](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0) から **`PromptBuilder-Setup-2.14.0.exe`** を入手。

### ソースから実行

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

詳細は [docs/INSTALL.md](docs/INSTALL.md) / [docs/BUILD.md](docs/BUILD.md)。

## Documentation

- [Install guide](docs/INSTALL.md)
- [Build guide](docs/BUILD.md)
- [Changelog](docs/CHANGELOG.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security: [SECURITY.md](SECURITY.md). Conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## License

MIT — see [LICENSE](LICENSE).

## Version check and updates

- **Current**: `VERSION.txt` / About (**2.14.0**).
- **Releases**: https://github.com/gatesenman/prompt-builder/releases/latest
- **CLI**:

```bash
curl -s https://api.github.com/repos/gatesenman/prompt-builder/releases/latest | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tag_name'), d.get('html_url'))"
```

## Copyright

Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

