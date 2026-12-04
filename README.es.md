# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español** · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

Un banco de trabajo de construcción y gestión de indicaciones: escriba y organice indicaciones, importe paquetes de habilidades y, de forma opcional, llame a un LLM para generarlas o refinarlas.

PromptBuilder es un backend Python más una IU web. La versión **2.12.8** consta en `VERSION.txt` y en el README existente. Este repositorio no incluye instaladores listos.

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
