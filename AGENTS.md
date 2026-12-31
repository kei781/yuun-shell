# yuun-shell 개발 규칙

1. docs/spec.md에서 요구 ID와 실패 조건을 먼저 작성한다. 경계가 달라지면 docs/architecture.md의 결정과 복구 절차도 갱신한다.
2. 한 수용 조건씩 구현하고 tests/check 및 tests/smoke를 실행한다. 하드웨어에서만 가능한 검증은 docs/roadmap.md에 분리한다.
3. Cinnamon, 기본 세션, 로그인 관리자 설정, 전역 Qt와 기존 사용자 설정을 수정하지 않는다. 중첩 또는 headless Sway부터 검증한다.
4. 프롬프트와 모델 응답을 명령 문자열로 실행하지 않는다. 에이전트의 외부 전송 범위가 바뀌면 명세 및 동의 UI를 함께 변경한다.
5. 실측 기록, 로그, 스크린샷, 자격 증명은 .local/에 둔다. 공개 전 git diff --cached와 작성자 메타데이터를 확인하고 필요한 파일만 지정해 추가한다.
