# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · **Français** · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

Un banc de travail de construction et de gestion d'invites : rédigez et organisez des invites, importez des paquets de compétences et, facultativement, appelez un LLM pour les générer ou les affiner.

PromptBuilder est un backend Python plus une IU Web. La version **2.12.8** est indiquée dans `VERSION.txt` et dans le README existant. Ce dépôt ne contient pas d'installeurs prêts.

## Captures d'écran

![Éditeur de prompts avec variables de modèle et champs de formulaire](docs/screenshots/01-main.png)

*Éditeur de prompts avec variables de modèle et champs de formulaire*

![Sélection rapide : rechercher et insérer des prompts enregistrés](docs/screenshots/02-quick-pick.png)

*Sélection rapide : rechercher et insérer des prompts enregistrés*

![Boîte de dialogue Paramètres : activation par //, position de la fenêtre contextuelle et applications exclues](docs/screenshots/03-settings.png)

*Boîte de dialogue Paramètres : activation par //, position de la fenêtre contextuelle et applications exclues*

## Fonctionnalités

- Banc de travail bureau pour les invites et les compétences (voir le README racine et `docs/`).
- Importez des paquets de compétences via `PromptBuilder-skills-import.json`.
- Backend Python plus une IU Web ; sous Windows vous pouvez utiliser `启动.bat` ou `run.py`.

## Prérequis

Python et les dépendances de `requirements.txt`.

## Installation

Vous pouvez l'exécuter depuis la racine du dépôt (`run.py`, `requirements.txt`, `src/`, `web/`). Les installeurs tout faits ne sont pas inclus.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Sous Windows vous pouvez aussi double-cliquer sur `启动.bat`. Voir `docs/INSTALL.md` et `docs/BUILD.md` pour les détails d'installation et de construction.

## Pile technique

- Python
- Interface web (`web/`)

## Documentation

- [Guide d'installation](docs/INSTALL.md)
- [Guide de compilation](docs/BUILD.md)
- [Journal des modifications](docs/CHANGELOG.md)

## Contribution

Les issues et les pull requests sont les bienvenues. Voir [CONTRIBUTING.md](CONTRIBUTING.md). Si [SECURITY.md](SECURITY.md) existe, signalez les problèmes de sécurité en privé selon ce document, et respectez [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) lorsque vous participez.

## Licence

Ce dépôt n'inclut pas de fichier LICENSE ; la licence n'est donc pas spécifiée.
