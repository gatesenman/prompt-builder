# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español** · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

Banco de trabajo para crear y gestionar prompts. Catálogo **Proveedor › Grupo › Prompt** y **mercado de plugins** interno. Los archivos se leen solo del almacén interno (no se escriben en skills globales del IDE).

Versión **2.14.0** en `VERSION.txt`.

## Novedades 2.14

- Catálogo **Proveedor › Grupo › Prompt** (~**3469** prompts, **9** proveedores: prompts.chat + packs de skills de ingeniería).
- Ciclo de vida del **mercado de plugins**: instalar / actualizar / desinstalar / eliminar / activar / desactivar.
- Los plugins van **solo** al almacén interno de PromptBuilder (`%LOCALAPPDATA%\PromptBuilder\plugins` o `~/.prompt_builder/plugins`). Nunca a `~/.claude/skills`, `.agents/skills` ni carpetas agent del proyecto.
- Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## Capturas

![Ventana principal: Proveedor › Grupo › Prompt (v2.14.0)](docs/screenshots/01-main.png)

*Ventana principal — árbol **Proveedor › Grupo › Prompt**; barra de título **v2.14.0**.*

![Mercado de plugins (solo almacén interno)](docs/screenshots/02-plugins.png)

*Mercado de plugins — instalar / actualizar / desinstalar. Solo almacén interno.*

![Ajustes → Acerca de: 2.14.0](docs/screenshots/03-settings.png)

*Ajustes → Acerca de — versión **2.14.0**, copyright y estado de la BD de prompts.*

## Instalación

### Instalador de Windows (recomendado)

Descargue **`PromptBuilder-Setup-2.14.0.exe`** desde el [Release v2.14.0](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0).

### Ejecutar desde el código fuente

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Véase [docs/INSTALL.md](docs/INSTALL.md) y [docs/BUILD.md](docs/BUILD.md).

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

