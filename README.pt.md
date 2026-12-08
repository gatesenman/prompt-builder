# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · **Português** · [Русский](README.ru.md)

Uma bancada de construção e gestão de pedidos: escreva e organize pedidos, importe pacotes de competências e, de forma opcional, chame um LLM para os gerar ou refinar.

O PromptBuilder é um backend Python mais uma IU Web. A versão **2.13.0** está registada em `VERSION.txt` e no README existente. Este repositório não inclui instaladores prontos.

## Capturas de ecrã

![Editor de prompts com variáveis de modelo e campos de formulário](docs/screenshots/01-main.png)

*Editor de prompts com variáveis de modelo e campos de formulário*

![Seleção rápida: pesquisar e inserir prompts guardados](docs/screenshots/02-quick-pick.png)

*Seleção rápida: pesquisar e inserir prompts guardados*

![Caixa de diálogo de definições: ativação com //, posição da janela e aplicações excluídas](docs/screenshots/03-settings.png)

*Caixa de diálogo de definições: ativação com //, posição da janela e aplicações excluídas*

## Funcionalidades

- Bancada de ambiente de trabalho para pedidos e competências (ver o README raiz e `docs/`).
- Importe pacotes de competências via `PromptBuilder-skills-import.json`.
- Backend Python mais uma IU Web; no Windows pode usar `启动.bat` ou `run.py`.

## Requisitos

Python e as dependências de `requirements.txt`.

## Instalação

Pode executá-lo a partir da raiz do repositório (`run.py`, `requirements.txt`, `src/`, `web/`). Não estão incluídos instaladores prontos.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

No Windows também pode fazer duplo clique em `启动.bat`. Ver `docs/INSTALL.md` e `docs/BUILD.md` para pormenores de instalação e compilação.

## Stack tecnológica

- Python
- Interface web (`web/`)

## Documentação

- [Guia de instalação](docs/INSTALL.md)
- [Guia de compilação](docs/BUILD.md)
- [Registo de alterações](docs/CHANGELOG.md)

## Contribuir

Issues e pull requests são bem-vindos. Consulte [CONTRIBUTING.md](CONTRIBUTING.md). Se existir [SECURITY.md](SECURITY.md), reporte problemas de segurança em privado conforme esse ficheiro, e siga [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) ao participar.

## Licença

Este repositório não inclui um ficheiro LICENSE, pelo que a licença não está especificada.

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

