# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español** · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

Un banco de trabajo de construcción y gestión de indicaciones: escriba y organice indicaciones, importe paquetes de habilidades y, de forma opcional, llame a un LLM para generarlas o refinarlas.

PromptBuilder es un backend Python más una IU web. La versión **2.13.0** consta en `VERSION.txt` y en el README existente. Este repositorio no incluye instaladores listos.

## Capturas de pantalla

![Editor de prompts con variables de plantilla y campos de formulario](docs/screenshots/01-main.png)

*Editor de prompts con variables de plantilla y campos de formulario*

![Selección rápida: buscar e insertar prompts guardados](docs/screenshots/02-quick-pick.png)

*Selección rápida: buscar e insertar prompts guardados*

![Diálogo de ajustes: activación con //, posición del cuadro emergente y aplicaciones excluidas](docs/screenshots/03-settings.png)

*Diálogo de ajustes: activación con //, posición del cuadro emergente y aplicaciones excluidas*

## Funciones

- Banco de trabajo de escritorio para indicaciones y habilidades (véase el README raíz y `docs/`).
- Importe paquetes de habilidades mediante `PromptBuilder-skills-import.json`.
- Backend Python más una IU web; en Windows puede usar `启动.bat` o `run.py`.

## Requisitos

Python y las dependencias de `requirements.txt`.

## Instalación

Puede ejecutarlo desde la raíz del repositorio (`run.py`, `requirements.txt`, `src/`, `web/`). No se incluyen instaladores listos.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

En Windows también puede hacer doble clic en `启动.bat`. Véase `docs/INSTALL.md` y `docs/BUILD.md` para detalles de instalación y compilación.

## Stack tecnológico

- Python
- Interfaz web (`web/`)

## Documentación

- [Guía de instalación](docs/INSTALL.md)
- [Guía de compilación](docs/BUILD.md)
- [Registro de cambios](docs/CHANGELOG.md)

## Contribuir

Se aceptan incidencias y solicitudes de incorporación. Consulte [CONTRIBUTING.md](CONTRIBUTING.md). Si existe [SECURITY.md](SECURITY.md), informe los problemas de seguridad en privado según ese documento, y siga [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) al participar.

## Licencia

Este repositorio no incluye un archivo LICENSE, por lo que la licencia no está especificada.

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

