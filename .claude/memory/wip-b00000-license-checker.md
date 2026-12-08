---
name: wip-b00000-license-checker
description: B00000_License_Checker v01.00 + Framework/license (라이선싱 계획 P0 · P1) - 검사 로직 위치 · 정해진 형식 · 개인키 위치 · 남은 단계
metadata:
  node_type: memory
  type: project
  originSessionId: 020a0bb4-adb0-4dd0-9f67-798ef59b43fd
  modified: 2026-12-08T00:49:33.768Z
---

`B00000_License_Checker` v01.00 (2026-12-08) — 라이선스 파일(`*.jlic`)을 찾아 유효한지 알려 주는 검사기.
계획서 `JUN_All/docs/plans/B00000_License_Checker_plan.md`, 상위 `JUN_Tool_Licensing_plan.md`, 사용법 `docs/B00000_License_Checker.md`.
`B` 번호 계열 = 라이선스 · 배포 기반 (사용자 지정).

**검사 로직은 툴이 아니라 `Framework/license/` 에 있다** (`ed25519` · `machine_id` · `jun_license`). 툴은 화면만.
릴리즈 툴이 P3 에서 부를 `jun_license.check(tool_name) -> (ok, reason)` 와 같은 코드라야 "검사기는 통과인데 툴은 막힘" 이 안 생긴다 — 검사 규칙을 툴 쪽에 따로 쓰지 말 것.

**배포 뒤에는 바꾸기 어려운 것 (바꾸면 발급한 라이선스가 전부 무효)**
- 서명 대상 = `jun_license.canonical_payload` (sort_keys · 공백 없는 JSON, UTF-8). 발급 쪽도 이 함수 하나만 쓴다.
- PC 지문 = `MachineGuid` + 시스템 드라이브 볼륨 시리얼의 SHA-256 앞 32 글자 (`machine_id.SCHEME = "jun-machine-v1"`). MAC · 사용자명은 일부러 뺐다.
- 공개키는 **신뢰 목록 `TRUSTED_PUBLIC_KEYS`** (라이선싱 계획서 3-4 · D8, 발급 PC 마다 다른 키). 지금 원소 1.
- 찾는 곳 = `JUN_LICENSE_DIR` → `<Documents>/maya/JUN_License` → `%APPDATA%/JUN/license`. Documents 는 `SHGetFolderPathW` 로 (마야 안팎 같은 폴더).

**개인키** — 이 PC 의 `%USERPROFILE%\.jun_license\jun_license_private.key` (저장소 밖, 평문 hex), 발급 대장 `issued.jsonl` 도 같은 폴더.
발급은 `dev/license_issuer/issue_license.py` (keygen · pubkey · issue). 암호화 저장(D9)은 열린 결정 — 표준 라이브러리에 인증 암호가 없다.
`keygen --force` 는 기존 라이선스를 전부 무효로 만든다 → 사용자 확인 없이 하지 말 것.

**진입점 두 개** — `launch.run()` (마야 셸프) · `launch.main()` (스탠드얼론, `run_standalone.bat` 가 mayapy 를 찾아 띄움).
`MainWindow(parent)` 가 부모를 받아서 `main_window.py` 는 maya 를 import 하지 않는다 (UI 시험 U20 이 고정).

**시험** — `Framework/tests/test_license.py` 순수 66 (python · mayapy), `tools/B00000_License_Checker/tests/test_ui_offscreen.py` 20.
임시 키쌍을 `public_key=` 로 주입 · `MAYA_APP_DIR` / `APPDATA` / `JUN_LICENSE_DIR` 을 임시 폴더로 — 실제 키 · 실제 Documents 를 건드리지 않는다.
mayapy 스모크 끝의 Fatal Error 는 `maya.standalone` 뒤 `os._exit` 때 마야 자체 종료 처리에서 나는 것 (툴과 무관).

**남은 것** — 마야 GUI · bat 더블클릭 · 다른 PC 지문 확인(사람), 릴리즈 빌드 · 배포(사용자 요청 시), P2 발급 창, P3 진입 파일 61개에 `check()`, P4 온라인 해지.
QLabel 에 긴 경로(띄어쓰기 없음)를 넣으면 창 최소 폭이 경로 길이만큼 밀린다 → 읽기 전용 QLineEdit 로.

관련: [[release-layout-launch-py]] · [[wip-release-builder-qt]] · [[new-tool-needs-icon]]
