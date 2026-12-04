# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · **Deutsch** · [Português](README.pt.md) · [Русский](README.ru.md)

Eine Werkbank zum Bauen und Verwalten von Prompts: Schreiben und ordnen Sie Prompts, importieren Sie Fähigkeitspakete und rufen Sie optional ein LLM auf, um sie zu erzeugen oder zu verfeinern.

PromptBuilder ist ein Python-Backend plus eine Web-Oberfläche. Version **2.12.8** steht in `VERSION.txt` und im vorhandenen README. Fertige Installer sind in diesem Repository nicht enthalten.

## Screenshots

![Prompt-Editor mit Template-Variablen und Formularfeldern](docs/screenshots/01-main.png)

*Prompt-Editor mit Template-Variablen und Formularfeldern*

![Schnellauswahl: gespeicherte Prompts suchen und einfügen](docs/screenshots/02-quick-pick.png)

*Schnellauswahl: gespeicherte Prompts suchen und einfügen*

![Einstellungsdialog: Aufruf mit //, Position des Popups und ausgeschlossene Programme](docs/screenshots/03-settings.png)

*Einstellungsdialog: Aufruf mit //, Position des Popups und ausgeschlossene Programme*

## Funktionen

- Desktop-Werkbank für Prompts und Fähigkeiten (siehe das README im Stammverzeichnis und `docs/`).
- Importieren Sie Fähigkeitspakete über `PromptBuilder-skills-import.json`.
- Python-Backend plus eine Web-Oberfläche; unter Windows können Sie `启动.bat` oder `run.py` nutzen.

## Voraussetzungen

Python und die Abhängigkeiten in `requirements.txt`.

## Installation

Sie können es aus dem Wurzelverzeichnis des Repositories ausführen (`run.py`, `requirements.txt`, `src/`, `web/`). Fertige Installer sind nicht enthalten.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Unter Windows können Sie auch `启动.bat` doppelklicken. Siehe `docs/INSTALL.md` und `docs/BUILD.md` für Installations- und Erstellungshinweise.

## Technik

- Python
- Web-Oberfläche (`web/`)

## Dokumentation

- [Installationsanleitung](docs/INSTALL.md)
- [Build-Anleitung](docs/BUILD.md)
- [Änderungsprotokoll](docs/CHANGELOG.md)

## Mitwirken

Issues und Pull Requests sind willkommen. Siehe [CONTRIBUTING.md](CONTRIBUTING.md). Falls [SECURITY.md](SECURITY.md) vorhanden ist, melden Sie Sicherheitsprobleme vertraulich gemäß dieser Datei, und halten Sie sich beim Mitwirken an [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Lizenz

Dieses Repository enthält keine LICENSE-Datei; die Lizenz ist daher nicht angegeben.
