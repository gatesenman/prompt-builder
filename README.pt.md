# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · **Português** · [Русский](README.ru.md)

Bancada para criar e gerir prompts. Catálogo **Fornecedor › Grupo › Prompt** e **mercado de plugins** integrado. Ficheiros lidos apenas do armazenamento interno (nunca escritos em skills globais do IDE).

Versão **2.14.0** em `VERSION.txt`.

## Novidades 2.14

- Catálogo **Fornecedor › Grupo › Prompt** (~**3469** prompts, **9** fornecedores: prompts.chat + packs de skills de engenharia).
- Ciclo de vida do **mercado de plugins**: instalar / atualizar / desinstalar / eliminar / ativar / desativar.
- Plugins **apenas** no armazenamento interno do PromptBuilder (`%LOCALAPPDATA%\PromptBuilder\plugins` ou `~/.prompt_builder/plugins`). Nunca em `~/.claude/skills`, `.agents/skills` ou pastas agent do projeto.
- Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## Capturas de ecrã

![Janela principal: Fornecedor › Grupo › Prompt (v2.14.0)](docs/screenshots/01-main.png)

*Janela principal — árvore **Fornecedor › Grupo › Prompt**; barra de título **v2.14.0**.*

![Mercado de plugins (só armazenamento interno)](docs/screenshots/02-plugins.png)

*Mercado de plugins — instalar / atualizar / desinstalar. Só armazenamento interno.*

![Definições → Acerca de: 2.14.0](docs/screenshots/03-settings.png)

*Definições → Acerca de — versão **2.14.0**, copyright e estado da BD de prompts.*

## Instalação

### Instalador Windows (recomendado)

Descarregue **`PromptBuilder-Setup-2.14.0.exe`** a partir do [Release v2.14.0](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0).

### Executar a partir do código-fonte

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Ver [docs/INSTALL.md](docs/INSTALL.md) e [docs/BUILD.md](docs/BUILD.md).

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

