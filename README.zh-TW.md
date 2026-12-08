# PromptBuilder 提示詞工作臺

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

提示詞構建與技能管理工作臺：以 **廠商 › 分組 › 提示詞** 瀏覽大型中英雙語目錄，並在應用內 **外掛市場** 管理技能包。提示詞在 PromptBuilder 內即用即走，相關檔案從程式內部外掛商店讀取——**不會**安裝到 IDE 全域 Skills 目錄。

版本 **2.14.0** 記錄在 `VERSION.txt`。

## 2.14 新特性

- 內建目錄改為 **廠商 › 分組 › 提示詞**（約 **3469** 條，**9** 家廠商）：prompts.chat 與多家工程 Skills。
- **外掛市場**全生命週期：安裝 / 更新 / 解除安裝 / 刪除 / 啟用 / 停用。
- 外掛**只**進入 PromptBuilder **內部商店**（Windows：`%LOCALAPPDATA%\PromptBuilder\plugins`；其他：`~/.prompt_builder/plugins`）。**不會**寫入 `~/.claude/skills`、`.agents/skills` 或專案內 agent 目錄。
- 版權：Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## 介面截圖

![主介面：廠商 › 分組 › 提示詞樹與編輯器（v2.14.0）](docs/screenshots/01-main.png)

*主介面 — 左側為 **廠商 › 分組 › 提示詞** 樹；標題列顯示 **v2.14.0**。*

![外掛市場：僅安裝到內部商店](docs/screenshots/02-plugins.png)

*外掛市場 — 安裝 / 更新 / 解除安裝 / 刪除。外掛**只**裝進內部商店。*

![設定 → 關於：版本 2.14.0](docs/screenshots/03-settings.png)

*設定 → 關於 — 應用版本 **2.14.0**、版權與提示詞庫狀態。*

## 安裝

### Windows 安裝包（建議）

從 [v2.14.0 Release](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0) 下載 **`PromptBuilder-Setup-2.14.0.exe`**。

### 從原始碼執行

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

詳見 [docs/INSTALL.md](docs/INSTALL.md) 與 [docs/BUILD.md](docs/BUILD.md)。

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

