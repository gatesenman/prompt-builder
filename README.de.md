# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · **Deutsch** · [Português](README.pt.md) · [Русский](README.ru.md)

Arbeitsplatz zum Erstellen und Verwalten von Prompts. Katalog **Anbieter › Gruppe › Prompt** und integrierter **Plugin-Marktplatz**. Dateien werden nur aus dem internen Store gelesen (keine Schreibzugriffe auf globale IDE-Skills).

Version **2.14.0** in `VERSION.txt`.

## Neu in 2.14

- Eingebauter Katalog **Anbieter › Gruppe › Prompt** (~**3469** Prompts, **9** Anbieter: prompts.chat + Engineering-Skills).
- **Plugin-Marktplatz**-Lebenszyklus: installieren / aktualisieren / deinstallieren / löschen / aktivieren / deaktivieren.
- Plugins **nur** in den internen PromptBuilder-Store (`%LOCALAPPDATA%\PromptBuilder\plugins` oder `~/.prompt_builder/plugins`). Nie nach `~/.claude/skills`, `.agents/skills` oder Projekt-Agent-Ordnern.
- Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## Screenshots

![Hauptfenster: Anbieter › Gruppe › Prompt (v2.14.0)](docs/screenshots/01-main.png)

*Hauptfenster — Baum **Anbieter › Gruppe › Prompt**; Titelleiste **v2.14.0**.*

![Plugin-Marktplatz (nur interner Store)](docs/screenshots/02-plugins.png)

*Plugin-Marktplatz — installieren / aktualisieren / deinstallieren. Nur interner Store.*

![Einstellungen → Info: 2.14.0](docs/screenshots/03-settings.png)

*Einstellungen → Info — Version **2.14.0**, Copyright und Prompt-DB-Status.*

## Installation

### Windows-Installer (empfohlen)

**`PromptBuilder-Setup-2.14.0.exe`** aus dem [Release v2.14.0](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0) laden.

### Aus dem Quellcode starten

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Siehe [docs/INSTALL.md](docs/INSTALL.md) und [docs/BUILD.md](docs/BUILD.md).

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

