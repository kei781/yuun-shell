# yuun-shell

Quickshell과 QML로 만든 실험용 Wayland 데스크톱 셸입니다. Sway 위에서 앱을 검색하고 열린 창을 전환합니다. 빠른 설정에서 음량과 밝기를 조절하고 로컬 AI가 제안한 변경을 검토할 수 있습니다.

[요구 명세](docs/spec.md) · [아키텍처](docs/architecture.md) · [로드맵](docs/roadmap.md) · [개발 규칙](AGENTS.md)

## 실행

검증 기준은 Quickshell 0.3.2, 호환 Qt 6 및 Wayland 플러그인, QtQuick, Sway 1.11, Python 3입니다. 음량은 wpctl, 밝기는 brightnessctl이 필요합니다. 직접 쓰기가 거부되면 busctl로 활성 로그인 세션의 밝기 제어를 요청합니다.

- 런처에서 이름을 입력하고 방향키로 선택한 뒤 Enter를 누릅니다. 설정을 열면 음량과 밝기가 표시되며 읽기 실패는 — 로 표시됩니다.
- 기존 X11 또는 Wayland 화면에서 `session/preview`로 중첩 Sway를 엽니다. 창을 닫아 종료합니다. 앱 실행과 설정 변경은 실제 사용자 환경에 적용됩니다.
- 이미 Sway를 실행 중이면 `qs -p shell`로 셸만 열 수 있습니다.
- AI는 127.0.0.1 포트 11434의 Ollama와 설치된 로컬 모델이 필요합니다. 기본 모델은 `qwen3:4b`입니다. 시작 전 `YUUN_MODEL`로 변경할 수 있습니다. 로컬 모델만 선택하세요.
- `YUUN_REDUCE_MOTION=1`로 모션을 줄여 시작합니다.

## 테스트

`tests/check`는 desktop-file-utils와 Python으로 서비스, 설치 충돌 및 제거를 검사합니다. `tests/smoke`는 grim, wtype, zenity를 사용합니다. 로그와 화면 캡처는 Git에서 제외된 .local/에만 생성됩니다.

## 독립 세션과 복구

잠금과 절전 복귀가 검증되기 전에는 실험용으로만 사용하세요. 로그인 화면에서 사용할 시스템 PATH에 sway와 qs를 먼저 준비하세요. 프로젝트 로컬 테스트 런타임은 시스템 설치에 포함되지 않습니다.

1. 중첩 테스트 후 `sudo session/manage install`로 전용 파일을 설치합니다. 기존 Yuun 항목이 있으면 중단합니다.
2. 작업을 저장하고 로그아웃한 뒤 LightDM에서 Yuun을 선택합니다. 내장 eDP-1 배율은 2입니다. 다른 패널은 설치 전 session/sway.conf에서 조정하세요.
3. Super+Space는 앱, Super+A는 AI, Super+S는 설정입니다. Esc로 닫습니다. Super+Return은 터미널, Super+Q는 활성 창 닫기입니다.
4. 셸 장애 시 Super+Shift+R로 재시작합니다. Super+Shift+E는 열린 앱을 포함해 세션을 즉시 종료합니다. 로그인 화면에서 Cinnamon을 다시 선택하세요.
5. 입력이 멈췄다면 Ctrl+Alt+F3에서 로그인하고 `loginctl list-sessions`와 `loginctl session-status ID`로 Yuun 세션을 식별합니다. 저장하지 않은 작업이 사라질 수 있습니다. 해당 세션에만 `loginctl terminate-session ID`를 사용하세요.
6. Cinnamon으로 복귀한 뒤 같은 소스에서 `sudo session/manage remove`로 제거합니다. 기본 로그인 설정은 변경하지 않습니다.

## 라이선스

[MIT + No Capture License 1.1](LICENSE) (LicenseRef-MITNC-1.1) 적용. 소스 공개 라이선스이며 제2조의 이용 제한을 확인하세요.

## AI 사용 시 유의점

모델 준비 상태는 Ollama의 설치 목록을 기준으로 합니다. 모델은 의도를 잘못 해석할 수 있습니다. 변경을 원할 때만 승인 버튼의 실제 동작과 수치를 확인하고 누르세요. Esc로 제안을 폐기합니다. 승인 전에는 장치 설정을 변경하지 않습니다.
