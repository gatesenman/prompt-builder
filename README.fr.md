# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · **Français** · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

Atelier pour créer et gérer des prompts. Catalogue **Fournisseur › Groupe › Prompt** et **marketplace de plugins** intégré. Les fichiers sont lus uniquement depuis le magasin interne (jamais écrits dans les skills IDE globaux).

Version **2.14.0** dans `VERSION.txt`.

## Nouveautés 2.14

- Catalogue **Fournisseur › Groupe › Prompt** (~**3469** prompts, **9** fournisseurs : prompts.chat + packs de skills ingénierie).
- Cycle de vie du **marketplace** : installer / mettre à jour / désinstaller / supprimer / activer / désactiver.
- Plugins **uniquement** dans le magasin interne PromptBuilder (`%LOCALAPPDATA%\PromptBuilder\plugins` ou `~/.prompt_builder/plugins`). Jamais `~/.claude/skills`, `.agents/skills` ni dossiers agent du projet.
- Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## Captures d’écran

![Fenêtre principale : Fournisseur › Groupe › Prompt (v2.14.0)](docs/screenshots/01-main.png)

*Fenêtre principale — arbre **Fournisseur › Groupe › Prompt** ; barre de titre **v2.14.0**.*

![Marketplace de plugins (magasin interne uniquement)](docs/screenshots/02-plugins.png)

*Marketplace — installer / mettre à jour / désinstaller. Magasin interne seulement.*

![Paramètres → À propos : 2.14.0](docs/screenshots/03-settings.png)

*Paramètres → À propos — version **2.14.0**, copyright et état de la base prompts.*

## Installation

### Installateur Windows (recommandé)

Téléchargez **`PromptBuilder-Setup-2.14.0.exe`** depuis la [Release v2.14.0](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0).

### Exécuter depuis les sources

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Voir [docs/INSTALL.md](docs/INSTALL.md) et [docs/BUILD.md](docs/BUILD.md).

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

