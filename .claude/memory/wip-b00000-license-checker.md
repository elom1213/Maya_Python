---
name: wip-b00000-license-checker
description: B00000_License_Checker + Framework/license + 방식 C 전면(세 저장소 · guard 관찰 · V02 빌드) - 검사 로직 위치 · 형식 · 개인키 · 세 repo · 남은 것
metadata:
  node_type: memory
  type: project
  originSessionId: 020a0bb4-adb0-4dd0-9f67-798ef59b43fd
  modified: 2026-12-10T00:06:29.286Z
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

**방식 C 전면 구현 (2026-12-08, 계획서 `JUN_License_C_Rollout_plan.md`, 결정 D1~D12 확정)** — 세 저장소 구조. 외부 3개는 **로컬 커밋만**, push 는 그 턴 요청 시.
- **온라인·집행** `Framework/license`: `online.py`(서명된 `revocation.json` GET·검증, urllib, 위조목록 거부, 일반 User-Agent) · `jun_license.ENFORCE`(기본 False=관찰) · `OFFLINE_MAX_DAYS=7` · `evaluate_online`(서버시각으로 만료 교정 · 오프라인 7일 초과 차단 · 시계 되돌림 OFFLINE_STALE) · `guard(tool)`(관찰=로그만 True / enforce=차단) · `state.json` = `<Documents>/maya/JUN_License/.state`(클라가 쓰는 best-effort, 개인키 없어 서명 못 함). 시험 `Framework/tests/test_license_online.py` 22.
- **빌더** `dev/A00510_release_builder/app/core/license_inject.py`: 진입 함수(run/main) 본문 첫 줄에 guard 블록 자동 주입(도크스트링 보존 · 멱등 · 마커 `# --- JUN license guard`) · `set_enforce`(복사본 `ENFORCE=False`→True) · `LICENSE_TEXT`. `release(..., inject_guard, enforce_license, license_text)`. **dev 원본 불변, 복사본만.** 시험 `tests/test_license_inject.py` 43(실제 6툴 compile).
- **세 저장소**: ① 매니저 `C:\...\JP\0031_JUN_License_Manager`(remote JUN_License_Manager, 비공개) = `manager/{issue_cli,revoke_cli,_bootstrap}.py` + `vendor/Framework/license`(프로덕션과 바이트 동일 — canonical 일치, 골든 시험으로 드리프트 방어) + `ledger/{issued.jsonl,revoked.json}` + README 도식. **개인키·`.jlic` 는 `.gitignore`(repo 금지).** ② 해지 `C:\...\JP\0031_maya_python_Release_Revocation`(remote Maya_Tool_Revoke, 공개) = 서명된 `revocation.json`(raw URL `.../Maya_Tool_Revoke/main/revocation.json`), `revoke_cli.py add/remove/publish --revoke-repo`. ③ V02 `C:\...\JP\0030_maya_python_Release_v02`(remote Maya_Tool_Release_V02) = 5툴+검사기, guard 관찰 주입, Framework/license 동봉, **MIT→독점 LICENSE**, install.bat REPO_URL 만 V02 로 리타깃(나머지 스캐폴딩은 v01 그대로).
- **파라미터**: 만료 기본 90일 · 유예 7일 · 오프라인 7일 · 관찰 시작(기존 사용자 보호, 배포 보류). 연락처 LICENSE 7번 = `<CONTACT>` 미정.
- **남은 것** — 매니저 PySide 발급 창(S3 GUI, CLI 로는 동작), 외부 3저장소 push(요청 시), 마야 GUI 확인(사람). (`enforce=True` 전환 빌드는 2026-12-10 완료, 아래)

**V02 집행 전환 (2026-12-10, 빌더 v01.05)** — 사용자가 "발급한 라이선스가 있어야 쓸 수 있는지" 확인을 요청 → 관찰 빌드라 그냥 열렸다. 사용자 지시로 집행 빌드로 전환, 연락처 = `junny.park1213@gmail.com`.
- 집행 빌드의 주입 블록은 **fail-closed** (`guard(tool, enforce=True)`, 결과가 True 가 아니면 return). 예전 `except Exception: pass` 는 `Framework/license` 폴더만 지우면 통과했다. 관찰 블록은 그대로 (관찰은 절대 안 막는다).
- **검사기(B00000)는 guard 제외** (`release_builder.NO_GUARD_TOOLS`) — 막히면 Machine ID 를 못 봐서 발급 요청을 못 한다.
- `release(license_text=True)` 는 LICENSE 를 `dest_parent`(= `tools/`)에 쓴다 → V02 루트 LICENSE 는 `LICENSE_TEXT` 로 따로 쓴다. 빌더 창에는 라이선스 옵션이 없어 스크립트로 `release(..., enforce_license=True)` 를 부른다.
- 실측법: mayapy 에서 릴리즈본 진입 함수를 부르되 `JL.guard` 를 감싸 통과 시 `BaseException` 을 던지고(창을 안 만들게), `show_block_dialog` 를 바꿔 끼운다(오프스크린 QMessageBox 방지). `JUN_LICENSE_DIR` · `MAYA_APP_DIR` · `APPDATA` 는 임시 폴더.
- 재빌드 줄바꿈 때문에 `git status` 는 300+ 파일이 바뀐 것처럼 보인다 — 실제 변경은 `git diff --numstat` 로.
- **push 전에 사용자가 볼 것**: `A00240_PathTool/data/profiles/*.json` 에 개발자 개인 경로 · 프로젝트 폴더 이름이 그대로 실린다 (2026-12-10 보고함, 결정 대기).

**v01.01 (2026-12-08) 검사기도 온라인 해지를 본다** — v01.00 은 `evaluate_file`(오프라인)만 불러 해지된 라이선스가 VALID 로 보였다(사용자 해지 테스트에서 발견).
`main_window._apply_online` 이 오프라인 통과분에 `evaluate_online` 을 더한다 = `guard()` 와 같은 순서. 검사 단계를 `jun_license` 에 더하면 검사기 화면에도 붙였는지 볼 것.
시험 주입은 `w.online_deps = dict(fetcher, state_io)` (없으면 실제 해지 목록 · 실제 state.json 을 쓴다). UI 시험 24. GitHub raw 는 푸시 뒤 최대 5분쯤 캐시.

**v01.02 (2026-12-10) 등록 = 드래그 & 드롭** — 사용자가 V02 시험 중 "Browse 로는 VALID 인데 툴은 안 열림" 을 발견(Browse 는 검사만, guard 는 라이선스 폴더만 본다) → 창에 `.jlic` 을 드롭하면 검사 후 `default_dir()` 로 복사.
복사 로직은 **툴의 `app/core/register.py`** (`Framework/license` 를 고치면 매니저 vendor 사본과 어긋난다 - 검사 규칙이 아닌 것은 툴 쪽에). `Register` 버튼 · `Registered` 열 · 띠 `VALID - NOT REGISTERED`.
드롭을 창이 받으려면 자식 위젯(QLineEdit · 로그창)의 `setAcceptDrops(False)` — 안 끄면 입력 칸이 경로를 글자로 받는다. UI 시험 37 (python · mayapy 2024). 실제 탐색기 드롭은 사람 확인 대기.
dev 의 검사기를 고치면 **V02 의 검사기도 다시 빌드**해야 사용자가 시험하는 쪽에 반영된다 (`release(["B00000_License_Checker"], <V02>/tools, enforce_license=True)`).

**이전(P0·P1) 남은 것** — 마야 GUI · bat 더블클릭 · 다른 PC 지문 확인(사람).
QLabel 에 긴 경로(띄어쓰기 없음)를 넣으면 창 최소 폭이 경로 길이만큼 밀린다 → 읽기 전용 QLineEdit 로.

관련: [[release-layout-launch-py]] · [[wip-release-builder-qt]] · [[new-tool-needs-icon]]
