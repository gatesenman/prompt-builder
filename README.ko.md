# PromptBuilder

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · **한국어** · [Español](README.es.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Português](README.pt.md) · [Русский](README.ru.md)

프롬프트 작성·관리 워크벤치. 카탈로그는 **벤더 › 그룹 › 프롬프트**. 스킬은 앱 내 **플러그인 마켓**에서 관리하며, 관련 파일은 내부 스토어에서만 읽습니다(IDE 전역 skills에 쓰지 않음).

버전 **2.14.0** 은 `VERSION.txt` 에 기록됩니다.

## 2.14 요약

- 내장 카탈로그: **벤더 › 그룹 › 프롬프트** (약 **3469**개, **9**개 벤더: prompts.chat + 엔지니어링 Skills).
- **플러그인 마켓** 수명주기: 설치 / 업데이트 / 제거 / 삭제 / 사용·중지.
- 플러그인은 PromptBuilder **내부 스토어만** (`%LOCALAPPDATA%\PromptBuilder\plugins` 또는 `~/.prompt_builder/plugins`). `~/.claude/skills`, `.agents/skills`, 프로젝트 agent 디렉터리에는 쓰지 않습니다.
- 저작권: Copyright © 2026 gaosichun540（ken · https://x.com/gaosichun540）

## 스크린샷

![메인: 벤더 › 그룹 › 프롬프트 (v2.14.0)](docs/screenshots/01-main.png)

*메인 창 — 왼쪽 트리는 **벤더 › 그룹 › 프롬프트**. 제목 표시줄 **v2.14.0**.*

![플러그인 마켓(내부 스토어만)](docs/screenshots/02-plugins.png)

*플러그인 마켓 — 설치 / 업데이트 / 제거. 내부 스토어만.*

![설정 → 정보: 2.14.0](docs/screenshots/03-settings.png)

*설정 → 정보 — 버전 **2.14.0**, 저작권, 프롬프트 DB.*

## 설치

### Windows 설치 파일(권장)

[v2.14.0 Release](https://github.com/gatesenman/prompt-builder/releases/tag/v2.14.0) 에서 **`PromptBuilder-Setup-2.14.0.exe`** 다운로드.

### 소스에서 실행

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

자세한 내용: [docs/INSTALL.md](docs/INSTALL.md), [docs/BUILD.md](docs/BUILD.md).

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

