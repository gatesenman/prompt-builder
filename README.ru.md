# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · **Русский**

Рабочая среда построения и управления промптами: пишите и организуйте промпты, импортируйте пакеты навыков и по желанию вызывайте LLM для генерации или доработки.

PromptBuilder — серверная часть на Python плюс веб-интерфейс. Версия **2.13.0** записана в `VERSION.txt` и в существующем README. Готовых установщиков в этом репозитории нет.

## Снимки экрана

![Редактор промптов с переменными шаблона и полями формы](docs/screenshots/01-main.png)

*Редактор промптов с переменными шаблона и полями формы*

![Быстрый выбор: поиск и вставка сохранённых промптов](docs/screenshots/02-quick-pick.png)

*Быстрый выбор: поиск и вставка сохранённых промптов*

![Диалог настроек: вызов через //, положение всплывающего окна и исключённые программы](docs/screenshots/03-settings.png)

*Диалог настроек: вызов через //, положение всплывающего окна и исключённые программы*

## Возможности

- Настольная рабочая среда для промптов и навыков (см. корневой README и `docs/`).
- Импортируйте пакеты навыков через `PromptBuilder-skills-import.json`.
- Серверная часть на Python плюс веб-интерфейс; в Windows можно использовать `启动.bat` или `run.py`.

## Требования

Python и зависимости из `requirements.txt`.

## Установка

Можно запускать из корня репозитория (`run.py`, `requirements.txt`, `src/`, `web/`). Готовых установщиков нет.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

В Windows можно также дважды щёлкнуть `启动.bat`. См. `docs/INSTALL.md` и `docs/BUILD.md` об установке и сборке.

## Технологии

- Python
- Веб-интерфейс (`web/`)

## Документация

- [Руководство по установке](docs/INSTALL.md)
- [Руководство по сборке](docs/BUILD.md)
- [Журнал изменений](docs/CHANGELOG.md)

## Участие

Приветствуются обращения и запросы на слияние. См. [CONTRIBUTING.md](CONTRIBUTING.md). Если есть [SECURITY.md](SECURITY.md), сообщайте о проблемах безопасности конфиденциально по описанной там процедуре и соблюдайте [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Лицензия

В этом репозитории нет файла LICENSE, поэтому лицензия не указана.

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

