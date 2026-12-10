---
title: B00000_License_Checker 사용법 - 라이선스 파일을 찾아 유효한지 확인
aliases: [License Checker, B00000, 라이선스 검사기, jlic]
tags: [tool, maya-python, licensing, pyside, standalone]
updated: 2026-12-10
---

# B00000_License_Checker

**이 PC 에서 라이선스 파일(`*.jlic`)을 찾아, 유효한지 아닌지와 그 이유를 알려 주는 검사기.**
마야 안에서도, 마야 없이 윈도우에서도 같은 창이 열린다.
계획 · 결정은 [`plans/B00000_License_Checker_plan.md`](plans/B00000_License_Checker_plan.md),
상위 계획은 [`plans/JUN_Tool_Licensing_plan.md`](plans/JUN_Tool_Licensing_plan.md).

- 버전: v01.02 (2026-12-10) — **라이선스 등록**: 파일을 창에 드래그 & 드롭 (2-1)
- 형태: PySide 창 하나 + 진입점 두 개 (마야 셸프 / 윈도우 스탠드얼론)
- 검사 로직: `Framework/license/` (이 툴은 화면만 맡는다 — 릴리즈 툴의 `jun_license.guard()` 와 같은 순서: 오프라인 검사 → 온라인 해지)

---

## 1. 실행

| 환경 | 방법 |
|------|------|
| 마야 | `tools/B00000_License_Checker/__dragDrop_B00000.py` 를 뷰포트로 드래그&드롭 → 셸프에 `License` 버튼 |
| 윈도우 (마야 창 없이) | `tools/B00000_License_Checker/run_standalone.bat` 더블클릭 |

`run_standalone.bat` 는 설치된 마야의 `mayapy` (2027 → 2022 순)를 찾아 창을 띄운다. 파이썬 · PySide 를 따로 깔 필요가 없다.
마야가 없는 PC 에서는 PATH 의 `python` 을 쓰므로 PySide6 가 깔려 있어야 한다.

## 2. 화면

```
This PC    Machine ID [0F7D-8CA3-....-....]  [Copy]
License    Tool [ (optional) ]
           [Search] [Browse...] [Register] [Open License Folder]
           ┄ Drop a license file (*.jlic) on this window to register it on this PC. ┄
           File          Status   Licensee    Expires      Registered
           studio.jlic   OK       studio-A    2027-03-07   Yes
┌────────────────────────────────────────────────────┐
│ VALID  -  The license is valid until 2027-03-07 ... │   초록 = 통과 · 노랑 = 유예 · 빨강 = 실패
└────────────────────────────────────────────────────┘
Details    License ID · Licensee · Issued · Expires · Tools · PC · File
[log]
```

| 조작 | 동작 |
|------|------|
| `Copy` | 이 PC 의 지문(Machine ID)을 클립보드로. **라이선스를 요청할 때 개발자에게 보내는 값** |
| `Search` | 라이선스 폴더를 다시 찾는다 (창을 열 때 한 번 자동으로 찾는다) |
| `Browse...` | 아무 위치의 `.jlic` 하나를 목록에 더해 **검사만** 한다 (등록은 아님) |
| **파일을 창에 드롭** | 검사한 뒤 라이선스 폴더로 복사 = **등록** (2-1) |
| `Register` | 목록에서 고른 파일을 등록 (`File > Register Selected` 도 같다) |
| `Open License Folder` | 기본 라이선스 폴더를 탐색기로 연다 (없으면 만든다) |
| `Tool` 칸 | 비우면 라이선스 자체만 검사. 툴 폴더 이름(예: `A00410_SecondaryMotion`)을 넣으면 그 툴이 열리는지까지 본다 |
| 목록의 행 | 고르면 그 파일의 결과와 내용이 결과 띠 · Details 에 나온다 |

파일이 여럿이면 통과한 것(가장 오래 남은 것)을 먼저 골라 보여 준다. 통과가 없으면 가장 아까운 실패를 보여 준다.

### 2-1. 등록 — 드래그 & 드롭 (v01.02~)

**받은 `.jlic` 파일을 이 창 아무 데나 끌어다 놓으면 끝이다.** 검사기가 파일을 검사하고, 통과하면
기본 라이선스 폴더(`<Documents>\maya\JUN_License\`)로 복사한다. 릴리즈 툴은 그 폴더에서 라이선스를 찾으므로
**한 번 등록하면 라이선스가 유효한 동안 다시 할 일이 없다** (원본 파일은 그대로 남고, 지워도 된다).

- **`Browse...` 만으로는 툴이 열리지 않는다.** Browse 는 그 자리의 파일을 검사만 한다. 유효하지만 등록되지 않은 파일은
  결과 띠가 노란 `VALID - NOT REGISTERED` 로 나오고 `Registered` 열이 `No` 다 → `Register` 를 누르거나 드롭한다.
- 유효하지 않은 파일(다른 PC 용 · 만료 · 서명 불일치)은 **복사하지 않고** 목록에 올려 이유만 보여 준다.
- 같은 이름의 파일이 이미 있으면: 내용이 같으면 그대로(`Already registered`), 다르면 덮어쓴다(갱신 받은 라이선스).
- 확장자가 `.jlic` 이 아닌 유효 파일은 `.jlic` 을 붙여 복사한다 (툴은 `*.jlic` 만 찾는다).
- 여러 파일을 한꺼번에 놓아도 된다. 폴더 · 글자는 받지 않는다.
- 등록을 없애려면 `Open License Folder` 로 폴더를 열어 파일을 지운다.

## 3. 라이선스 파일을 두는 곳

앞에 있을수록 먼저 찾는다. 하위 폴더는 뒤지지 않는다.

1. 환경변수 `JUN_LICENSE_DIR` (폴더 또는 파일, 여러 개는 `;` 로)
2. **`<Documents>\maya\JUN_License\`** ← 기본 (`Open License Folder` 가 여는 곳)
3. `%APPDATA%\JUN\license\`

`<Documents>` 는 윈도우가 아는 문서 폴더다 (OneDrive 로 옮겨진 PC 에서도 맞다). `MAYA_APP_DIR` 을 쓰는 PC 는 그 아래 `JUN_License`.

## 4. 결과 코드

| 코드 | 뜻 | 사용자가 할 일 |
|------|----|----------------|
| `OK` | 유효 | — |
| `OK_GRACE` | 만료됐지만 유예일 안 (통과) | 갱신 요청 |
| `OK_OFFLINE` | 해지 목록을 못 받았지만 마지막 온라인 확인이 7일 이내 (통과) | 인터넷 연결 확인 |
| `REVOKED` | 개발자가 해지 목록에 올렸다 (v01.01) | 개발자에게 문의 |
| `OFFLINE_STALE` | 해지 목록을 못 받았고 온라인 확인 기록이 없거나 7일 초과 · 시계가 되돌려짐 | 인터넷에 한 번 연결 |
| `NOT_FOUND` | 라이선스 파일이 없다 | Machine ID 를 보내 발급 요청 → 받은 파일을 라이선스 폴더에 |
| `EXPIRED` | 만료 + 유예일도 지남 | 갱신 요청 |
| `WRONG_MACHINE` | 다른 PC 용으로 발급된 파일 | 이 PC 의 Machine ID 로 재발급 요청 |
| `TOOL_NOT_COVERED` | 이 라이선스에 그 툴이 없다 | 툴 추가 요청 |
| `BAD_SIGNATURE` | 내용이 바뀌었거나 개발자가 발급한 파일이 아니다 | 받은 파일을 그대로 다시 넣기 (편집 금지) |
| `BAD_FORMAT` · `UNREADABLE` | 라이선스 파일이 아니거나 읽을 수 없다 | 파일 확인 |

검사 순서는 서명 → PC 지문 → 만료(+유예) → 툴 범위 → **온라인 해지**(v01.01). 앞 단계를 통과한 파일이 있을 때만 서명된 해지 목록(`revocation.json`)을 `Search` 한 번에 한 번 받는다. 해지 목록의 서버 날짜로 만료를 다시 계산한다(PC 시계 되돌리기 방어). **서명이 틀린 파일의 내용은 화면에 보여 주지 않는다** (믿을 수 없는 값이므로).

## 5. Machine ID (PC 지문)

레지스트리 `MachineGuid` 와 시스템 드라이브 볼륨 시리얼을 합쳐 해시한 값이다. 원본 값은 어디에도 남지 않는다.
같은 PC 에서는 계정이 달라도 같은 값이고, 윈도우를 다시 설치하거나 시스템 드라이브를 포맷하면 바뀐다 (재발급).

## 6. 발급 (개발자 PC 에서만)

`dev/license_issuer/issue_license.py` — 릴리즈본에는 실리지 않는다 (`dev/` 는 릴리즈 제외).

```
python dev/license_issuer/issue_license.py issue --licensee "studio-A" --machine 0F7D-8CA3-... --expires 2027-03-07
                                                  [--tools "*"] [--grace 7] [--id JLIC-...] [--out a.jlic]
python dev/license_issuer/issue_license.py pubkey      # 공개키 출력 + 코드에 박힌 값과 같은지 확인
python dev/license_issuer/issue_license.py keygen      # 키쌍 생성 (처음 한 번)
```

- `--machine "*"` = 모든 PC, `--tools "A,B"` = 그 툴만, `"*"` = 전체.
- **개인키는 저장소 밖 `%USERPROFILE%\.jun_license\jun_license_private.key`** 에 있다. 잃으면 새 라이선스를 발급할 수 없고, 새면 누구나 발급할 수 있다 — 백업하고 저장소에 넣지 않는다.
- 발급할 때마다 같은 폴더의 `issued.jsonl` 에 한 줄 남는다 (누구 · 어느 PC · 언제까지).
- `keygen --force` 로 키를 바꾸면 **지금까지 발급한 라이선스가 전부 무효**가 된다. 바꿨으면 `Framework/license/jun_license.py` 의 `TRUSTED_PUBLIC_KEYS` 도 바꾼다.
- **발급 PC 를 늘릴 때는 개인키를 복사하지 않는다.** 그 PC 에서 `keygen` 을 따로 하고 나온 공개키를 `TRUSTED_PUBLIC_KEYS` 에 한 줄 더한다 (목록의 아무 키로든 서명이 맞으면 유효 — 라이선싱 계획서 3-4).
- 개인키 파일은 지금 **평문**이다. 암호(passphrase) 암호화 저장은 라이선싱 계획서 D9 의 열린 결정이다.

## 7. 구조

```
Framework/license/
├── ed25519.py        순수 파이썬 Ed25519 (검증 · 서명)
├── machine_id.py     PC 지문
└── jun_license.py    찾기 · 검사 · check(tool_name) -> (ok, reason)

tools/B00000_License_Checker/
├── launch.py                 run() = 마야 · main() = 스탠드얼론
├── run_standalone.bat
├── __dragDrop_B00000.py
├── app/config/version.py
├── app/core/register.py      등록 = 라이선스 폴더로 복사 (검사 규칙은 없다)
├── app/ui/main_window.py
├── icon/
└── tests/test_ui_offscreen.py

dev/license_issuer/issue_license.py
Framework/tests/test_license.py
```

## 8. 시험

```
python Framework/tests/test_license.py                                 # 순수 66 항목 (mayapy 로도)
mayapy tools/B00000_License_Checker/tests/test_ui_offscreen.py         # 오프스크린 UI 37 항목 (등록 R0~R12 포함)
```

시험은 임시 키쌍 · 임시 폴더만 쓴다 (실제 개인키 · 실제 문서 폴더를 건드리지 않는다).

## 9. 아직 없는 것

exe 빌드. 해지 목록은 GitHub raw 로 받으므로 **해지를 푸시한 뒤 반영까지 최대 5분쯤**(CDN 캐시) 걸릴 수 있다.
릴리즈 툴의 guard 는 지금 관찰 모드(`ENFORCE=False`)라 실패해도 로그만 남긴다 — 이 검사기는 집행 모드와 무관하게 실제 판정을 보여 준다.
