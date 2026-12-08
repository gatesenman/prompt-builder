# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · **Русский**

Рабочее место для создания и управления промптами. Каталог **Вендор › Группа › Промпт** и встроенный **маркетплейс плагинов**. Файлы читаются только из внутреннего хранилища (не пишутся в глобальные IDE skills).

Версия **2.14.0** в `VERSION.txt`.

## Новое в 2.14

- Встроенный каталог **Вендор › Группа › Промпт** (~**3469** промптов, **9** вендоров: prompts.chat + инженерные skill-пакеты).
- Жизненный цикл **маркетплейса**: установка / обновление / удаление / удаление файлов / вкл / выкл.
- Плагины **только** во внутреннее хранилище PromptBuilder (`%LOCALAPPDATA%\PromptBuilder\plugins` или `~/.prompt_builder/plugins`). Никогда в `~/.claude/skills`, `.agents/skills` или agent-папки проекта.
- Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## Снимки экрана

![Главное окно: Вендор › Группа › Промпт (v2.14.0)](docs/screenshots/01-main.png)

*Главное окно — дерево **Вендор › Группа › Промпт**; заголовок **v2.14.0**.*

![Маркетплейс плагинов (только внутреннее хранилище)](docs/screenshots/02-plugins.png)

*Маркетплейс — установка / обновление / удаление. Только внутреннее хранилище.*

![Настройки → О программе: 2.14.0](docs/screenshots/03-settings.png)

*Настройки → О программе — версия **2.14.0**, копирайт и статус БД промптов.*

## Установка

### Установщик Windows (рекомендуется)

Скачайте **`PromptBuilder-Setup-2.14.0.exe`** из [Release v2.14.0](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0).

### Запуск из исходников

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

См. [docs/INSTALL.md](docs/INSTALL.md) и [docs/BUILD.md](docs/BUILD.md).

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

