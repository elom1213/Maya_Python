---
title: B00000_License_Checker 계획서 - 라이선스 파일을 찾아 유효한지 알려 주는 검사기
aliases: [License Checker, B00000, 라이선스 검사기, jlic checker]
tags: [plan, maya-python, release, licensing, pyside]
updated: 2026-12-08
---

# B00000_License_Checker 계획서

**이 PC 에서 라이선스 파일(`*.jlic`)을 찾아, 유효한지 아닌지와 그 이유를 알려 주는 작은 창.**
[`JUN_Tool_Licensing_plan.md`](JUN_Tool_Licensing_plan.md) 의 방식 A(오프라인 서명 파일)를 실제로 돌려 보는 첫 산출물이다.

- **작성일**: 2026-12-08
- **상태**: **v01.00 구현** (2026-12-08, S1 ~ S4) — 시험 순수 66 · 오프스크린 UI 20 통과. **마야 GUI · `run_standalone.bat` 더블클릭 · 다른 PC 지문 확인 대기.** 사용법 [`../B00000_License_Checker.md`](../B00000_License_Checker.md). 배포(릴리즈 빌드 · 릴리즈 저장소 반영)는 이 작업의 범위가 아니다.
- **형태**: PySide 창 하나 + **진입점 두 개** (마야 셸프 / 윈도우 스탠드얼론)
- **위치**: `tools/B00000_License_Checker/` (화면) + `Framework/license/` (검사 로직)

---

## 1. 왜 만드는가

| 목적 | 내용 |
|------|------|
| 미지수 확인 | 서명 검증이 사용자 PC 의 파이썬에서 실제로 도는지를, 진입 파일 61개에 `check()` 를 넣기 전에 툴 하나로 먼저 확인한다 (라이선싱 계획서 D3) |
| 발급 흐름 | 사용자가 **PC 지문**을 복사해 개발자에게 보내야 라이선스를 발급할 수 있다 |
| 문의 대응 | "왜 막혔나" 를 사유 코드(서명 / PC / 만료 / 툴 범위)로 바로 보여 준다 |
| 형식 확정 | 파일 형식 · 찾는 위치 · PC 지문 계산법은 배포 뒤에 바꾸기 어렵다. 작은 툴에서 먼저 굳힌다 |

**원칙 — 검사 로직은 툴 안에 두지 않는다.** 로직은 `Framework/license/` 에 두고 이 툴은 화면만 맡는다.
나중에 실제 툴이 부를 `jun_license.check()` 와 같은 코드를 쓰므로 "검사기는 통과인데 툴은 막힘" 이 생기지 않는다.

---

## 2. 범위

| 한다 | 하지 않는다 (라이선싱 계획서의 뒤 단계) |
|------|----------------------------------------|
| `*.jlic` 찾기 (정해진 폴더 + Browse) | 각 툴 진입 파일에 `check()` 삽입 · 차단 창 (P3) |
| 서명 검증 (Ed25519, 공개키) | 온라인 해지 목록 · 서버 시각 (P4) |
| PC 지문 일치 · 만료 · 유예일 · 툴 범위 | 마지막 확인 시각 기록 = 시계 되돌리기 방지 (4장 6) |
| PC 지문 표시 + 복사 | 발급 대장 창 (P2 의 PySide 발급 툴) |
| 시험용 최소 발급 스크립트 (`dev/`, 배포 제외) | `.pyc` · 난독화 (P5), exe 빌드 |

---

## 3. 결정 (기본값으로 진행, 바꾸려면 구현 전에)

| ID | 항목 | 결정 | 이유 |
|----|------|------|------|
| L1 | 서명 라이브러리 | **순수 파이썬 Ed25519 검증** (`hashlib` 만) | 마야 파이썬에 `cryptography` 가 없다. 검증은 비밀값을 다루지 않아 순수 파이썬으로 충분. RFC 8032 시험 벡터로 고정 |
| L2 | PC 지문 재료 | 레지스트리 `MachineGuid` + 시스템 드라이브 볼륨 시리얼 → SHA-256 앞 32 글자 | MAC 은 VPN · 가상 어댑터로 값이 흔들린다. 사용자명은 뺀다 (PC 단위). 원본 값은 어디에도 남기지 않는다 |
| L3 | 찾는 위치 | ① 환경변수 `JUN_LICENSE_DIR` ② `<Documents>\maya\JUN_License\` ③ `%APPDATA%\JUN\license\` | `A00009` 와 같은 `Documents/maya` 관례. 하위 폴더는 뒤지지 않는다 |
| L4 | `<Documents>` 구하는 법 | 윈도우 API(`SHGetKnownFolderPath`) | 마야 안팎에서 **같은 폴더**를 봐야 한다. OneDrive 로 옮겨진 Documents 에서도 맞다 |
| L5 | 개인키 위치 | 저장소 밖 `%USERPROFILE%\.jun_license\` | 저장소에 절대 들어가지 않게. 공개키만 `jun_license.py` 에 박는다 |
| L9 | 공개키 | 하나가 아니라 **신뢰 목록** `TRUSTED_PUBLIC_KEYS` (지금은 원소 1) | 라이선싱 계획서 3-4 · D8 — 발급 PC 마다 다른 키. 배포 뒤에 바꾸기 어려워 처음부터 목록으로 |
| L10 | 개인키 암호화 | **아직 안 함** (평문 hex) | 라이선싱 계획서 D9 의 열린 결정. 표준 라이브러리에 인증 암호가 없어 방식부터 정해야 한다 |
| L6 | 스탠드얼론 실행 | `run_standalone.bat` 가 `mayapy` 를 찾아 띄운다 (없으면 PATH 의 `python`) | 마야 사용자는 파이썬 · PySide 를 따로 깔 필요가 없다. exe 는 필요해질 때 |
| L7 | `machine_id: "*"` | 허용 (모든 PC) | 서명 안에 있어 개발자만 발급할 수 있다. 스튜디오 단위 라이선스 · 시험용 |
| L8 | 번호 `B00000` | `B` = 라이선스 · 배포 기반 계열 | 사용자 지정 |

> 이번에 만드는 키쌍은 **시험용으로 시작하되 그대로 실사용 키가 될 수 있다.** 키를 다시 만들면 옛 키로 서명한 파일이 전부 무효가 되므로,
> 실제 발급을 시작하기 전에 한 번만 확정한다.

---

## 4. 구조

```
Framework/license/                    # 검사 로직 (Qt · maya 비의존) - 릴리즈 빌더가 툴마다 자동 동봉
├── ed25519.py        verify / sign / public_key_from_seed
├── machine_id.py     machine_id()
└── jun_license.py    find_license_files / evaluate_file / evaluate_all / best / check

tools/B00000_License_Checker/         # 화면
├── __init__.py                 run()
├── launch.py                   run() = 마야 · main() = 스탠드얼론
├── run_standalone.bat          mayapy 로 launch.py 실행
├── __dragDrop_B00000.py        셸프 버튼 설치
├── app/config/version.py
├── app/ui/main_window.py
├── icon/B00000_License_Checker.svg · .png
└── tests/

dev/license_issuer/issue_license.py   # 발급 CLI (keygen · issue · pubkey) - 릴리즈 제외
```

### 4-1. 라이선스 파일

라이선싱 계획서 3-1 의 형식 그대로. 서명 대상은 `payload` 를 `sort_keys` · 공백 없는 JSON 으로 만든 UTF-8 바이트
(`jun_license.canonical_payload` 하나를 발급 쪽과 검사 쪽이 함께 쓴다).

### 4-2. 검사 순서와 결과 코드

| 순서 | 검사 | 실패 코드 |
|------|------|-----------|
| 1 | 파일을 읽을 수 있고 모양이 맞나 | `UNREADABLE` · `BAD_FORMAT` |
| 2 | 서명 (틀리면 내용은 하나도 믿지 않는다) | `BAD_SIGNATURE` |
| 3 | PC 지문 | `WRONG_MACHINE` |
| 4 | 만료일 + 유예일 | `EXPIRED` (유예 안이면 통과 `OK_GRACE`) |
| 5 | 툴 범위 (툴 이름을 줬을 때만) | `TOOL_NOT_COVERED` |
| — | 전부 통과 | `OK` |
| — | 파일이 하나도 없음 | `NOT_FOUND` |

파일이 여럿이면 통과한 것 중 가장 오래 남은 것, 통과가 없으면 가장 아까운 실패(만료 > 툴 범위 > PC > 서명 > 형식) 하나를 대표로 보여 준다.

---

## 5. 화면

```
┌ License Checker v01.00 ─────────────────────────────┐
│ Help                                                  │
│ ┌ This PC ──────────────────────────────────────────┐ │
│ │ Machine ID  [3F2A-91C0-....-....        ] [Copy]   │ │
│ └────────────────────────────────────────────────────┘ │
│ ┌ License ───────────────────────────────────────────┐ │
│ │ Tool (optional) [                     ]             │ │
│ │ [Search]  [Browse...]  [Open License Folder]        │ │
│ │ ┌ File ──── Status ── Licensee ── Expires ───────┐  │ │
│ │ │ a.jlic    OK         studio-A    2027-03-07      │  │ │
│ │ └──────────────────────────────────────────────────┘  │ │
│ └────────────────────────────────────────────────────┘ │
│ ┌──────────────────────────────────────────────────┐   │
│ │  VALID - valid until 2027-03-07 (89 days left)    │   │  <- 초록 / 빨강 / 노랑(유예)
│ └──────────────────────────────────────────────────┘   │
│ [Log: 찾은 폴더 · 파일별 사유 · payload 내용]           │
└────────────────────────────────────────────────────────┘
```

- 창을 열면 바로 한 번 찾는다. `Search` 는 다시 찾기, `Browse...` 는 임의 파일 하나를 목록에 더해 검사.
- 목록에서 행을 고르면 그 파일의 결과와 내용이 결과 띠와 로그에 나온다.
- `Tool` 칸은 비우면 툴 범위를 보지 않는다. 툴 폴더 이름(예: `A00410_SecondaryMotion`)을 넣으면 그 툴이 열리는지까지 본다.
- `Open License Folder` 는 기본 폴더를 탐색기로 연다 (없으면 만든다).
- UI 문자열 · 로그는 전부 영어. 공용 위젯: `JUN_mod_menuBar_qt_v01` · `JUN_mod_log_qt_v01`.

### 진입점 두 개

| | 마야 | 스탠드얼론 |
|---|------|-----------|
| 실행 | 셸프 버튼 → `tools.B00000_License_Checker.run(True)` | `run_standalone.bat` → `launch.py` 의 `main()` |
| 부모 창 | 마야 메인 윈도우 | 없음 (자체 `QApplication`) |
| 테마 | `load_theme_to_widget(window, ...)` | 같은 함수 (창 하나뿐이라 구분할 이유가 없다) |
| 작업표시줄 | — | AppUserModelID + 창 아이콘 |

`MainWindow` 는 하나다. `maya_main_window()` 가 마야 밖에서 `None` 을 돌려주므로 화면 코드는 갈라지지 않는다.

---

## 6. 단계

| 단계 | 내용 | 완료 기준 |
|------|------|-----------|
| S1 | `Framework/license/` 세 모듈 | RFC 8032 벡터 통과 · 순수 시험 통과 |
| S2 | `dev/license_issuer` CLI + 키쌍 생성 → 공개키 박기 | 발급한 파일이 `evaluate_file` 에서 `OK` |
| S3 | 툴 화면 + 진입점 두 개 + 아이콘 | 오프스크린 UI 시험 통과, `mayapy` 스탠드얼론 실행 확인 |
| S4 | 사용법 문서 `docs/B00000_License_Checker.md` · WORKLOG · 메모 | — |
| (뒤) | 릴리즈 빌드 · 배포 | 이번 범위 아님 — 사용자 요청 시 |

---

## 7. 시험 (헤드리스)

**순수 (python, 마야 불필요)** — 시험마다 임시 키쌍을 만들어 `public_key=` 로 주입한다 (실제 개인키를 건드리지 않는다).

- Ed25519: RFC 8032 시험 벡터 (공개키 유도 · 서명 · 검증), 서명 한 비트 변조 → 실패.
- 유효 → `OK`. 만료 당일 → `OK`, 다음 날 → `EXPIRED`. 유예 마지막 날 → `OK_GRACE`, 그 다음 날 → `EXPIRED`.
- payload 한 글자 변조 → `BAD_SIGNATURE`. **다른 키로 서명한 위조 파일** → `BAD_SIGNATURE`.
- 다른 PC 지문 → `WRONG_MACHINE`. 지문 표기 차이(소문자 · 하이픈 없음) → 통과. `"*"` → 통과.
- 툴 범위: 목록에 있음 / `"*"` / 없음 → `TOOL_NOT_COVERED`. 툴 이름을 안 주면 범위를 보지 않음.
- 깨진 JSON · 빈 파일 · 필드 누락 · 큰 파일 → `BAD_FORMAT` (예외 없음).
- 찾기: 환경변수 폴더 · 파일 직접 지정 · 없는 폴더 · 중복 경로. `check()` 는 어떤 입력에도 예외를 내지 않는다.
- PC 지문: 두 번 불러 같은 값, 형식(4 글자 × 8).

**UI (mayapy + 오프스크린 Qt)** — 임시 폴더를 `JUN_LICENSE_DIR` 로 주고 창을 만들어 목록 행 수 · 상태 글자 · 결과 띠를 확인, `Copy` 가 클립보드에 지문을 넣는지 확인.

**사람이 확인할 것** — 마야 GUI 에서 셸프 설치 · 창 모양, `run_standalone.bat` 더블클릭 실행, 다른 PC 에서 지문이 다르게 나오는지.

---

## 8. 사용법

화면 조작 · 결과 코드의 전체 표는 [`../B00000_License_Checker.md`](../B00000_License_Checker.md). 여기는 처음부터 끝까지의 순서만 적는다.

### 8-1. 사용자 (라이선스를 받는 쪽)

1. **창을 연다.**
   - 마야: `tools/B00000_License_Checker/__dragDrop_B00000.py` 를 뷰포트로 드래그&드롭 → 셸프의 `License` 버튼.
   - 마야 창 없이: `tools/B00000_License_Checker/run_standalone.bat` 더블클릭 (설치된 마야의 `mayapy` 를 찾아 띄운다).
2. **`Machine ID` 옆 `Copy` 를 눌러 개발자에게 보낸다.** 이 값이 이 PC 의 지문이고, 라이선스는 이 값에 묶여 발급된다.
3. **받은 `.jlic` 파일을 라이선스 폴더에 넣는다.** `Open License Folder` 가 그 폴더(`<Documents>\maya\JUN_License\`)를 열어 준다. 파일 내용은 고치지 않는다 (한 글자라도 바뀌면 `BAD_SIGNATURE`).
4. **`Search` 를 누른다.** 결과 띠가 초록 `VALID` 면 끝.
   - 노랑 `VALID (GRACE PERIOD)` = 만료됐지만 유예일 안. 갱신을 요청한다.
   - 빨강 `NOT VALID [코드]` = 띠의 문장과 코드를 개발자에게 알린다 (4-2 표).
5. (선택) **특정 툴이 열리는지 보려면** `Tool` 칸에 툴 폴더 이름(예: `A00410_SecondaryMotion`)을 넣는다. 비우면 라이선스 자체만 본다.
6. (선택) 폴더에 넣기 전에 파일만 확인하려면 `Browse...` 로 고른다.

### 8-2. 개발자 (발급하는 쪽)

`JUN_All` 에서 실행한다. 개인키는 `%USERPROFILE%\.jun_license\` 에 있다 (저장소 밖).

```
# 처음 한 번 - 키쌍 생성. 나온 공개키를 Framework/license/jun_license.py 의 TRUSTED_PUBLIC_KEYS 에 더한다
python dev/license_issuer/issue_license.py keygen

# 발급 - 사용자가 보낸 Machine ID 로
python dev/license_issuer/issue_license.py issue --licensee "studio-A" --machine 0F7D-8CA3-... --expires 2027-03-07

# 선택 인자
#   --tools "A00410_SecondaryMotion,A00110_animTool_V02"   특정 툴만 (기본 "*" = 전체)
#   --grace 7                                               만료 뒤 유예일 (기본 7)
#   --machine "*"                                           모든 PC
#   --id JLIC-...  --out studio-A.jlic                      라이선스 ID · 저장할 파일 이름

# 지금 개인키의 공개키가 코드에 박힌 목록에 있는지 확인
python dev/license_issuer/issue_license.py pubkey
```

- 발급이 끝나면 방금 쓴 파일을 검사 쪽 코드로 되읽어 결과를 한 줄 찍는다 (`OK - ...` 가 나와야 한다).
- 발급 내역은 개인키 폴더의 `issued.jsonl` 에 한 줄씩 쌓인다.
- **사용을 끊으려면 갱신 파일을 발급하지 않는다** — 만료일 + 유예일이 지나면 `EXPIRED` 가 된다. 즉시 중단(온라인 해지)은 아직 없다 (라이선싱 계획서 P4).
- 발급 PC 를 늘릴 때는 개인키를 복사하지 않고 그 PC 에서 `keygen` 을 따로 한 뒤 공개키만 목록에 더한다 (L9).

### 8-3. 자주 나오는 경우

| 증상 | 원인 | 할 일 |
|------|------|-------|
| `NO LICENSE FILE` | 폴더에 `.jlic` 가 없다 | 로그의 `[found]` / `[missing]` 줄에서 실제로 찾은 폴더를 확인하고 그곳에 넣는다 |
| `WRONG_MACHINE` | 다른 PC 의 Machine ID 로 발급됐다 (PC 교체 · 윈도우 재설치 포함) | 이 PC 의 Machine ID 로 재발급 |
| `BAD_SIGNATURE` | 파일이 편집됐거나, 발급한 키가 코드의 공개키 목록에 없다 | 받은 원본을 다시 넣는다. 개발자는 `pubkey` 로 확인 |
| `TOOL_NOT_COVERED` | `Tool` 칸의 툴이 라이선스의 `tools` 에 없다 | 툴을 넣어 재발급, 또는 `Tool` 칸의 이름(툴 폴더 이름 그대로)을 확인 |
| bat 를 눌러도 창이 안 뜬다 | 마야(2022 이상)도 PySide6 가 깔린 `python` 도 없다 | 마야에서 셸프 버튼으로 연다 |

---

## 9. 관련

- 상위 계획: [`JUN_Tool_Licensing_plan.md`](JUN_Tool_Licensing_plan.md)
- 릴리즈 배치 · 진입 파일 규약: [`../Release_Layout.md`](../Release_Layout.md)
