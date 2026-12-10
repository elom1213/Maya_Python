---
name: wip-b00010-license-test
description: B00010_License_Test - 릴리즈본 라이선스 차단을 개발 PC 에서 확인하는 시험 툴, 개발 PC 의 마야가 릴리즈 버튼으로 dev 사본을 실행하는 함정
metadata:
  type: project
---

`B00010_License_Test` v01.00 (2026-12-10) — 유효하면 열리고 아니면 막히는 것만 하는 시험 툴. 사용법 `JUN_All/docs/B00010_License_Test.md`.

**함정 (이 툴을 만든 이유)** — 개발 PC 의 `Documents\maya\scripts\userSetup.py` 가 dev `JUN_All` 을 `sys.path` 앞에 올린다.
릴리즈본 셸프 버튼은 릴리즈 경로를 뒤에 append 하고 `import tools.<이름>` 을 하므로, `tools`(네임스페이스 패키지) 안의 같은 이름은
**dev 사본**(검사 블록 없음)이 잡힌다. 사용자가 "해지했는데 릴리즈 NamingTool 이 열린다" 고 보고한 원인.
→ 개발 PC 의 마야에서 릴리즈 툴이 열렸다는 것은 라이선스가 통과했다는 증거가 아니다. 판정은 릴리즈 로직을 직접 돌려 확인할 것.

**이 툴이 피하는 방법** — 셸프 명령이 `importlib.util.spec_from_file_location(..., <드롭한 폴더>/launch.py)` 로 **경로 로드**,
창 코드까지 `launch.py` 하나에 둔다(`tools.B00010...` 를 다시 import 하지 않게 - app/core · app/ui 분리를 일부러 안 함).
`Framework` 는 여전히 먼저 잡힌 사본(dev)이 쓰이지만 집행 블록이 `guard(tool, enforce=True)` 를 명시해 부르므로 막는다.

**주의** — `launch.py` 에 마커 글자 `# --- JUN license` + ` guard` 를 한 덩어리로 적으면 빌더가 주입을 건너뛴다(`license_inject.GUARD_MARKER`).
라이선스 `tools` 가 `*` 이거나 이 툴 이름을 포함해야 열린다.

**시험** — `tools/B00010_License_Test/tests/test_release_block.py` 16 (python · mayapy 2024): 임시 폴더에 집행 빌드 → dev 트리를 경로 앞에 둔 채
릴리즈본 `SHELF_COMMAND` 를 exec. 드롭 파일은 maya 를 import 하므로 가짜 `maya` 모듈을 잠깐 넣고 명령만 꺼낸다.
`JL.TRUSTED_PUBLIC_KEYS` · `ONLINE.fetch_revocation` · `JL.show_block_dialog` 를 바꿔 끼운다.

**남은 것** — 실제 마야 GUI 에서 드롭 설치 · 차단 안내창 확인(사람).

관련: [[wip-b00000-license-checker]] · [[wip-release-builder-qt]] · [[release-layout-launch-py]]
