# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · **한국어** · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

프롬프트 구축과 관리 작업대: 프롬프트를 작성하고 정리하고, 스킬 팩을 가져오며, 선택적으로 LLM을 호출해 생성하거나 다듬을 수 있습니다.

PromptBuilder는 Python 백엔드와 웹 UI입니다. 버전 **2.13.1**은 `VERSION.txt`와 기존 README에 기록되어 있습니다. 완성된 설치 프로그램은 이 저장소에 포함되지 않습니다.

## 스크린샷

![템플릿 변수와 폼 필드가 있는 프롬프트 편집기](docs/screenshots/01-main.png)

*템플릿 변수와 폼 필드가 있는 프롬프트 편집기*

![빠른 선택: 저장된 프롬프트 검색 및 삽입](docs/screenshots/02-quick-pick.png)

*빠른 선택: 저장된 프롬프트 검색 및 삽입*

![설정 대화 상자: // 호출, 팝업 위치 및 제외된 프로그램](docs/screenshots/03-settings.png)

*설정 대화 상자: // 호출, 팝업 위치 및 제외된 프로그램*

## 기능

- 프롬프트와 스킬을 위한 데스크톱 작업대(루트 README와 `docs/`를 보세요).
- `PromptBuilder-skills-import.json`으로 스킬 팩을 가져옵니다.
- Python 백엔드와 웹 UI. Windows에서는 `启动.bat` 또는 `run.py`를 쓸 수 있습니다.

## 요구 사항

Python과 `requirements.txt`의 의존성.

## 설치

저장소 루트(`run.py`, `requirements.txt`, `src/`, `web/`)에서 실행할 수 있습니다. 미리 만든 설치 프로그램은 포함되지 않습니다.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Windows에서는 `启动.bat`을 두 번 클릭할 수도 있습니다. 설치와 빌드 세부 사항은 `docs/INSTALL.md`와 `docs/BUILD.md`를 보세요.

## 기술 스택

- Python
- 웹 UI(`web/`)

## 관련 문서

- [설치 안내](docs/INSTALL.md)
- [빌드 안내](docs/BUILD.md)
- [변경 기록](docs/CHANGELOG.md)

## 기여

이슈와 풀 리퀘스트를 환영합니다. 자세한 내용은 [CONTRIBUTING.md](CONTRIBUTING.md)를 참고하세요. [SECURITY.md](SECURITY.md)가 있으면 그 안내에 따라 보안 문제를 비공개로 보고하고, 참여 시 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)를 지켜 주세요.

## 라이선스

이 저장소에는 LICENSE 파일이 없어 라이선스가 지정되지 않았습니다.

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

