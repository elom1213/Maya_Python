---
title: JUN 라이선스 방식 C 구현 계획서 - 세 저장소 · 온라인 해지 · V02 배포
aliases: [License C Rollout, 라이선스 C 구현, 방식 C, revocation, V02 release, 킬 스위치 구현]
tags: [plan, maya-python, release, licensing, security, implementation]
updated: 2026-12-08
---

# JUN 라이선스 방식 C 구현 계획서 (C Rollout)

**상위 계획 [`JUN_Tool_Licensing_plan.md`](JUN_Tool_Licensing_plan.md) 의 방식 C 를 실제로 배포하는 작업 지시서.**
이 문서 하나만 보고 구현할 수 있게 쓴다 — 파일 경로 · 모듈 API · 파일 형식 · 주입 코드 · 시험 · 단계 순서까지.

- **작성일**: 2026-12-08
- **상태**: **S1~S6 구현 완료 (2026-12-08), 로컬 커밋만. 2026-12-10 V02 를 집행(enforce) 빌드로 전환 — 주입 블록 fail-closed · 검사기 guard 제외 · 연락처 확정(빌더 v01.05, 실측은 `A00510_release_builder.md` 8장).** S2(온라인·guard, 시험 22) · S5(빌더 주입, 시험 43) = Maya_Python. S3(매니저 `0031_JUN_License_Manager`) · S4(해지 `0031_maya_python_Release_Revocation` 초기 발행) · S6(V02 `0030_maya_python_Release_v02` 빌드·검증) = 외부 repo 로컬 커밋. **남음**: 매니저 PySide 발급 창(S3 의 GUI 부분 — CLI 로는 동작), 외부 3저장소 push(요청 시), enforce 전환 빌드. 아래 11장 참고.
- **전제**: P0·P1 은 이미 끝났다 — `Framework/license/{ed25519,jun_license,machine_id}.py`, 발급 CLI `dev/license_issuer/issue_license.py`, 검사기 `tools/B00000_License_Checker`. 이 계획은 그 위에 **온라인 해지(P4) · 매니저 툴(P2) · V02 빌드(P3)** 를 얹는다.
- **집행 모드**: V02 는 **관찰 모드(`ENFORCE=False`)** — 검사는 돌지만 차단은 안 한다. 기존 사용자를 막지 않으려는 결정(D10).

> 전역 규칙: 대화는 한국어, **코드·UI·로그·커밋 메시지·이 저장소 밖 파일 문구는 영어**. 푸시는 그 턴에 요청이 있을 때만.

---

## 0. 확정 파라미터 (한눈에)

| 항목 | 값 | 근거 |
|------|-----|------|
| 방식 | C (오프라인 서명 A + 온라인 해지 B) | D1·D2 |
| 서명 | Ed25519 순수 파이썬(기구현) | D3 |
| 집행 모드 | **관찰(`ENFORCE=False`)** 로 V02 시작 | D10 |
| 기본 만료 | **90 일**(발급일 + 90) | D12 |
| 만료 유예 | **7 일**(`grace_days`) | D12 |
| 오프라인 허용 | 마지막 성공 온라인 확인 **7 일 초과 → 차단**(enforce 시) | D11 |
| 해지 목록 | `Maya_Tool_Revoke/revocation.json`(개인키 서명) | D4 |
| 적용 툴 | V02 = 기존 5 툴 + 검사기, `tools:["*"]` | D7 |
| 개인키 | `~/.jun_license/` 암호화 + 오프라인 백업, **repo 금지** | D9 |

**세 저장소 (주소 확정)**

| # | 저장소 | 공개 | 로컬 경로 |
|---|--------|------|-----------|
| 1 | https://github.com/elom1213/JUN_License_Manager.git | **비공개** | `C:\Users\USER\Desktop\JP\0031_JUN_License_Manager` |
| 2 | https://github.com/elom1213/Maya_Tool_Release_V02.git | 배포 | 사용자 PC (dev 는 빌드 산출을 push) |
| 3 | https://github.com/elom1213/Maya_Tool_Revoke.git | 공개 읽기 | dev clone + push, 사용자는 raw GET |

기본 브랜치는 세 repo 모두 `main` 으로 가정한다(GitHub 기본). 다르면 S1 에서 확인해 맞춘다.

---

## 1. 데이터 흐름 (구현의 지도)

```
  [개발자 PC]                                          [사용자 PC — Maya]
  ┌──────────────────────────────┐
  │ 1. JUN_License_Manager (비공개)│
  │   - 개인키(~/.jun_license, repo밖)│
  │   - 발급 GUI/CLI → license.jlic │──── license.jlic (메일/USB) ────▶ <Documents>/maya/JUN_License/
  │   - 발급 대장 issued.jsonl      │
  │   - revoke → revocation.json 서명│
  └───────────────┬──────────────┘
                  │ git push (서명된 revocation.json)
                  ▼
  ┌──────────────────────────────┐        clone/pull         ┌──────────────────────────────┐
  │ 3. Maya_Tool_Revoke (공개)     │                           │ 2. Maya_Tool_Release_V02       │
  │   revocation.json              │                           │   5툴 + 검사기 + Framework/license│
  └───────────────┬──────────────┘                           └───────────────┬──────────────┘
                  │  HTTPS GET (검증 + 오프라인 ≤ 7일)                            │ git clone / scripts/update
                  └───────────────────────── 사용자 PC ───────────────────────┘
```

사용자 관점 3 화살표(README 도식 = 8장): **①에서 받은 `.jlic`**, **②를 clone**, **③에서 내려받아 유효 검사**.

---

## 2. 파일 형식

### 2-1. `license.jlic` (기존 — 변경 없음)

```json
{
  "payload": {
    "licensee": "studio-A / 홍길동",
    "machine_id": "<SHA-256 앞 32자 또는 *>",
    "issued": "2026-12-08",
    "expires": "2027-03-08",
    "tools": ["*"],
    "license_id": "JLIC-20261208-AB12",
    "grace_days": 7
  },
  "signature": "<base64(ed25519(canonical_payload))>"
}
```

서명 대상 = `jun_license.canonical_payload(payload)`(`sort_keys`, 공백 없는 UTF-8). **발급·검사·해지 세 곳이 반드시 이 함수 하나를 공유**한다.

### 2-2. `revocation.json` (신규 — 서명)

`Maya_Tool_Revoke` 루트에 둔다. payload 를 **같은 개인키로 서명**(license.jlic 과 동일 서명 체계·동일 `canonical_payload`).

```json
{
  "payload": {
    "revoked": ["JLIC-20261208-AB12", "JLIC-20260101-99FF"],
    "server_date": "2026-12-08",
    "updated": "2026-12-08T09:00:00Z",
    "format": 1
  },
  "signature": "<base64>"
}
```

- `revoked`: 차단할 `license_id` 목록.
- `server_date`: **신뢰할 수 있는 '오늘'.** 클라이언트가 시계 조작(T3)을 교정하고, 오프라인 수명(7일)을 재는 기준.
- raw URL: `https://raw.githubusercontent.com/elom1213/Maya_Tool_Revoke/main/revocation.json`

### 2-3. 로컬 상태 기록 `license_state.json` (신규 — 클라이언트가 씀)

위치: `<Documents>/maya/JUN_License/.state/state.json` (검사 로직이 쓰기 가능한 사용자 폴더. `Framework` 안이 아님 — 릴리즈본은 읽기전용으로 다룬다).

```json
{ "last_server_date": "2026-12-08", "last_online_check": "2026-12-08", "format": 1 }
```

- 온라인 확인에 성공할 때마다 `server_date` 로 갱신.
- **한계(정직하게)**: 클라이언트엔 개인키가 없어 이 파일을 서명 못 한다 → 지우거나 고칠 수 있다. 이는 **best-effort**(상위 계획 T3 △, T5 ✗). 파일을 지우면 "확인 기록 없음" 으로 보고, enforce 모드에선 설치 시점 기준 유예 안에서만 통과 → 이후 온라인 1회 필요. 소스를 뜯는 사용자는 못 막는다(0장).

---

## 3. `Framework/license` 추가 작업

기존 3 모듈은 유지. **신규 `online.py` + `jun_license.py` 에 온라인·집행 로직 추가.**

### 3-1. 신규 `Framework/license/online.py`

```python
REVOCATION_URL = "https://raw.githubusercontent.com/elom1213/Maya_Tool_Revoke/main/revocation.json"
TIMEOUT_SEC = 4

def fetch_revocation(url=REVOCATION_URL, timeout=TIMEOUT_SEC, public_key=None):
    """urllib 로 GET → 서명 검증 → payload dict. 실패(네트워크·타임아웃·검증실패)면 None.
       예외를 밖으로 내지 않는다. jun_license.signature_ok 로 검증(위조 목록 거부)."""

def is_revoked(payload, license_id):      # payload["revoked"] 에 있으면 True
def server_date(payload):                 # -> datetime.date 또는 None
```

- 검증 실패한 목록은 **없는 것으로 취급**(공격자가 빈 목록을 끼워 넣어도 서명이 안 맞아 무시 → 오프라인 수명 로직이 결국 차단).
- `urllib.request` 표준 라이브러리만. 마야 번들 파이썬에서 동작.

### 3-2. `jun_license.py` 에 추가

```python
ENFORCE = False            # 관찰 모드. 라이선스 배포 준비되면 True 로 빌드(D10).
OFFLINE_MAX_DAYS = 7       # 마지막 온라인 확인이 이보다 오래면 차단(D11).

# 새 상태 코드
REVOKED = "REVOKED"
OFFLINE_STALE = "OFFLINE_STALE"     # 오프라인인데 마지막 확인이 7일 초과
OK_OFFLINE = "OK_OFFLINE"           # 오프라인이지만 7일 이내 → 통과

def state_path(): ...               # <Documents>/maya/JUN_License/.state/state.json
def _read_state() / _write_state(server_date): ...

def evaluate_online(result, today=None, fetcher=None, state=None):
    """오프라인 검사(evaluate_file)가 OK/OK_GRACE 인 result 를 받아 온라인·수명까지 본다.
       fetcher · state · today 는 시험 주입. -> 갱신된 LicenseResult."""
    # 1) fetch_revocation 성공:
    #      - _write_state(server_date)
    #      - is_revoked(license_id) → REVOKED
    #      - server_date 로 만료 재평가(시계 조작 교정)
    #      - 통과 → OK (온라인 확인됨)
    # 2) 실패(오프라인):
    #      - last = state.last_server_date
    #      - last 없음 → OFFLINE_STALE(enforce 시 차단) / 관찰 시 통과
    #      - today < last (시계 되돌림 의심) → OFFLINE_STALE
    #      - (today - last).days > OFFLINE_MAX_DAYS → OFFLINE_STALE
    #      - 그 외 → OK_OFFLINE

def guard(tool_name, logger=None, enforce=None, _deps=None):
    """릴리즈 진입 파일이 부르는 한 줄. -> bool(계속해도 되나).
       enforce=None 이면 모듈 상수 ENFORCE 를 따른다.
       - 오프라인 평가(best of evaluate_all) → 온라인 평가(evaluate_online)
       - logger 가 있으면 사유를 영어로 남긴다.
       - 통과 → True.
       - 실패 & enforce=False(관찰) → logger 에 "[OBSERVE] would block: ..." 남기고 True.
       - 실패 & enforce=True → show_block_dialog(reason) 후 False.
       어떤 예외도 밖으로 내지 않는다(검사가 깨져도 관찰 모드에선 True)."""

def show_block_dialog(reason):
    """PySide 가 있으면 작은 영어 안내창(사유 코드 + 재발급/연락 방법), 없으면 print.
       마야·스탠드얼론 양쪽에서 안전하게(없으면 조용히 넘어간다)."""
```

- **관찰 모드 핵심**: `guard` 는 `ENFORCE=False` 면 **항상 True** 를 돌려주고 로그만 남긴다. 그래서 같은 진입 코드로 두 모드를 다 쓴다(빌더가 상수만 바꾼다).
- 기존 `check()` 는 그대로 둔다(검사기 B00000 가 쓴다). `guard()` 가 릴리즈 진입용.

### 3-3. 집행 모드 전환 방법

`ENFORCE` 는 **빌드 산출물의** `Framework/license/jun_license.py` 에서 바뀐다. dev 소스는 항상 `False`.
릴리즈 빌더(7-2)가 복사 후 그 파일의 `ENFORCE = False` → `ENFORCE = True` 로 **텍스트 치환**한다(옵션). V02 는 치환 안 함(관찰).

---

## 4. 릴리즈 진입 파일에 넣는 코드 (주입)

각 툴의 진입 `run()`(maya.cmds 툴 = `launcher.py`, Qt 툴 = `launch.py`) 맨 앞, 창 띄우기 직전에 **한 블록**:

```python
# --- JUN license guard (release only) ---
try:
    from Framework.license import jun_license
    if not jun_license.guard("A00050_uvTool"):   # 툴 폴더 이름
        return
except Exception:
    pass   # 검사 자체가 깨져도 툴을 막지 않는다 (관찰 롤아웃 기간)
# --- end guard ---
```

- 관찰 모드에선 `guard` 가 True → `return` 안 함. enforce 모드에선 실패 시 True 가 아니라 False → `return` 으로 창을 안 띄움.
- `IS_RELEASE`([[release-layout-launch-py]]) 가 True 일 때만 의미 있다. dev 트리엔 `Framework.license` 가 있으나 라이선스 파일이 없어 관찰 로그만 남는다 — dev 동작엔 영향 없음.
- 주입 위치는 빌더가 자동으로(7-2). 수동 삽입이 필요하면 위 블록을 그 자리에 둔다.

---

## 5. 매니저 툴 저장소 `JUN_License_Manager` (repo #1, 비공개)

로컬 `C:\Users\USER\Desktop\JP\0031_JUN_License_Manager`. 발급 GUI(P2) + 대장 + 해지 발행을 **한 곳**에서.

```
0031_JUN_License_Manager/            (repo: JUN_License_Manager, PRIVATE)
├── .gitignore                       # keys/ , *.key , *.jlic , __pycache__/ , .venv/
├── README.md                        # 8장 도식 포함
├── manager/
│   ├── license_lib/                 # vendored: ed25519.py · jun_license.py · machine_id.py 의 복사본
│   │   └── __init__.py
│   ├── issue_cli.py                 # 현 dev/license_issuer/issue_license.py 를 옮겨 + --ledger 추가
│   ├── revoke_cli.py                # revoke --id ... → revocation.json 재생성·서명
│   ├── app/                         # PySide6 GUI
│   │   ├── config/version.py
│   │   ├── core/                    # issue/revoke/ledger 로직(GUI 비의존)
│   │   └── ui/main_window.py        # 발급 폼 + 대장 테이블 + 해지 버튼
│   └── launch.py                    # run()/main()
├── ledger/
│   ├── issued.jsonl                 # 발급 대장(append, 커밋됨 — 비밀값 없음)
│   └── revoked.json                 # 해지 소스 목록(id 배열) → revocation.json 의 원천
└── keys/                            # .gitignore — 개인키는 여기에 두되 커밋 안 함(또는 ~/.jun_license 유지)
```

### 5-1. vendoring (라이브러리 복사)

- 매니저는 Maya_Python 저장소에 의존하지 않게 **`Framework/license` 세 모듈을 `manager/license_lib/` 로 복사**한다.
- **드리프트 방지**: `manager/tests/test_canonical_golden.py` — 고정 payload 하나의 `canonical_payload` 바이트를 **골든 값**과 대조. 체커(배포본)와 글자 하나라도 달라지면 실패. 복사 갱신 시 이 시험을 반드시 돌린다.
- 갱신 스크립트 `manager/sync_lib.py`(선택): Maya_Python 경로를 받아 세 파일을 복사 후 골든 시험 실행.

### 5-2. 발급 CLI/GUI (P2)

현 `issue_license.py` 로직 이전 + 변경:
- `keygen` / `pubkey` / `issue` 유지. **개인키는 여전히 `~/.jun_license/`**(repo 밖, D9). `keys/` 는 `.gitignore` 지만 기본은 `~/.jun_license` 를 쓴다.
- `issue` 기본값: `--grace 7`, **`--expires` 기본 = 오늘+90일**(안 주면 90일). `--tools` 기본 `*`.
- `--ledger <dir>` 추가(기본 = repo 의 `ledger/`). 대장은 `ledger/issued.jsonl` 에 append.
- GUI(`app/ui`): licensee · 만료일(기본 +90) · tools · PC 지문 입력 → `Issue` → `.jlic` 저장 + 대장 반영. 대장 테이블(누구·만료·툴·id·상태). 행 선택 → `Revoke`.
- UI·로그·파일 문구 전부 영어.

### 5-3. 해지 발행 CLI/GUI (P4 의 발행 쪽)

`revoke_cli.py` (+ GUI 버튼):
1. `ledger/revoked.json` 에 `license_id` 추가.
2. `revocation.json`(payload = revoked 목록 + `server_date=오늘` + `updated`) 생성 → 개인키로 서명.
3. `Maya_Tool_Revoke` 로컬 clone 경로(`--revoke-repo`)에 파일을 쓴다.
4. commit + push 는 **사람이**(또는 `--push` 옵션). 푸시는 전역 규칙상 요청 턴에만.

> `server_date` 를 **발행할 때마다 오늘로** 갱신 → 사용자가 주기적으로 받으면 시계 기준이 늘 최신. 해지할 게 없어도 가끔 재발행하면 오프라인 수명 타이머가 리셋된다.

### 5-4. `.gitignore` (처음부터)

```
keys/
*.key
*.jlic
__pycache__/
.venv/
*.pyc
```

---

## 6. 해지 저장소 `Maya_Tool_Revoke` (repo #3, 공개 읽기)

```
Maya_Tool_Revoke/
├── revocation.json     # 2-2 형식, 서명됨. 초기값 = 빈 목록 + 오늘 server_date
└── README.md           # "자동 생성 파일. 직접 고치지 말 것. 서명으로 검증됨."
```

- 초기 커밋: `revoked: []`, `server_date` = 생성일. 서명 포함(매니저로 생성).
- 사용자는 raw URL 로 GET 만. 쓰기는 dev 만.
- hosts 로 가짜 응답을 줘도 **서명이 안 맞아** 무시된다(2-1 서명 체계) → 결국 오프라인 수명으로 차단.

---

## 7. V02 릴리즈 빌드 (repo #2)

### 7-1. 구성

- 툴 6개: `A00050_uvTool` · `A00240_PathTool` · `A00290_BSTool` · `A00330_NamingTool` · `A00470_MaterialTool` · `B00000_License_Checker`.
- 각 툴에 `Framework` 사본(여기에 `Framework/license/` 포함 → 검사 로직 자동 동봉).
- `ENFORCE=False`(관찰). `LICENSE` = 9장 문구(기존 MIT 교체). `scripts/`, `install.bat`, `update.bat`, `userSetup.py` 는 기존 릴리즈 관례([[release-install-scripts]]) 유지.

### 7-2. 빌더(`A00510_release_builder`) 변경

1. **진입 파일에 guard 블록 자동 주입**(4장). 주입 지점 = 진입 `run()` 함수 본문 첫 줄(또는 `IS_RELEASE` 판정 직후). 툴 폴더 이름을 `guard("<name>")` 에 박는다. 이미 주입돼 있으면(마커 `# --- JUN license guard`) 건너뜀.
2. **`enforce_license` 옵션**(기본 False): True 면 복사된 `Framework/license/jun_license.py` 의 `ENFORCE = False` → `True` 치환.
3. **`LICENSE` 파일**을 릴리즈 루트에 9장 문구로 쓴다(옵션 `license_text_path` 또는 내장).
4. `.pyc` 변환([[JUN_Release_Pyc_plan]])은 **이번 V02 에선 끈다**(D5, 선택). 나중 빌드에서.

### 7-3. 배포

- 빌드 산출 → `Maya_Tool_Release_V02` clone 에 복사 → commit(ASCII 제목) → push(요청 턴에).
- 기존 `Maya_Tool_Release`(v01)는 그대로 둔다. V02 가 라이선스 라인.

---

## 8. `JUN_License_Manager/README.md` 에 넣을 도식 (복붙용)

Mermaid(지원되는 뷰어) + ASCII(폴백) 둘 다 README 에 둔다.

````markdown
## How the three repositories work together

```mermaid
flowchart TD
    M["1. JUN_License_Manager (private)<br/>signs & issues license.jlic"]
    R["2. Maya_Tool_Release_V02<br/>tools + Framework/license"]
    V["3. Maya_Tool_Revoke (public)<br/>signed revocation.json"]
    U(("USER<br/>Maya on their PC"))
    M -- "license.jlic (email / USB)" --> U
    U -- "git clone / update" --> R
    U -- "HTTPS GET + verify (offline &le; 7 days)" --> V
    M -. "git push signed revocation.json" .-> V
```

```text
   [1] JUN_License_Manager (private)
         | issues signed license.jlic
         v
       (email / USB)
         |
         v
   ( USER ) ---- git clone / update ----> [2] Maya_Tool_Release_V02
         |
         | HTTPS GET revocation.json  (verify signature, allow if offline <= 7 days)
         v
   [3] Maya_Tool_Revoke (public)   <--- git push (signed) --- [1] JUN_License_Manager
```
````

세 화살표 = 사용자 요청: ① 매니저→user 의 `.jlic`, ② user→릴리즈 clone, ③ user→해지 GET.

---

## 9. 새 `LICENSE` 문구 (V02, 승인본)

```text
JUN Maya Tools - Software License Agreement
Copyright (c) 2026 Ji Hun Park (elom1213). All rights reserved.

1. Grant. The developer grants you a personal, non-exclusive, non-transferable,
   revocable license to use these tools on the authorized computer(s) for the
   licensed period only. This is a license to use, NOT a sale.

2. License file. Use requires a valid signed license file (*.jlic) issued by the
   developer. Each license is bound to a machine and an expiry date and may be
   limited to specific tools.

3. Restrictions. You may not copy, redistribute, sublicense, rent, sell, publish,
   or share the software or your license file; remove or disable the license
   check; or reverse engineer the software, except where such a restriction is
   prohibited by law.

4. Remote suspension. The software verifies its license periodically, including
   online. The developer may revoke a license or stop issuing renewals at any
   time, after which the software will stop working. Continued internet access
   may be required for verification.

5. Term and expiry. The license ends on its expiry date (default 90 days),
   subject to a short grace period, or earlier upon revocation.

6. No warranty. The software is provided "AS IS", without warranty of any kind.
   The developer is not liable for any damages arising from its use.

7. Contact. For a license, renewal, or questions: <CONTACT — 사용자가 채울 값>.
```

> 7번 연락처는 아직 미정(12장). 그 전까지는 플레이스홀더로 두고, 값이 정해지면 그 줄만 바꾼다.

---

## 10. 시험 (헤드리스, mayapy 불필요 — fetcher·state·today 주입)

**P4 온라인/수명** (순수 파이썬)
- 유효 + 온라인 성공 → `OK`, state 에 `last_server_date` 기록됨.
- 온라인 성공 + `license_id` 가 revoked 목록 → `REVOKED`.
- 위조된 revocation(다른 키 서명) → 목록 무시 → 오프라인 경로로.
- 오프라인(fetch None) + last 없음 → 관찰 통과 / enforce `OFFLINE_STALE`.
- 오프라인 + last 가 6일 전 → `OK_OFFLINE`. 8일 전 → `OFFLINE_STALE`.
- `today < last_server_date`(시계 되돌림) → `OFFLINE_STALE`.
- server_date 로 만료 교정: 로컬 시계는 과거라 통과인데 server_date 로는 만료 → `EXPIRED`.

**집행 모드**
- `ENFORCE=False`: 실패 결과들 전부 `guard` → True + "[OBSERVE] would block" 로그.
- `ENFORCE=True`: 실패 → `guard` False(+ show_block_dialog 호출됨, 모킹).
- `guard` 는 내부 예외(네트워크·import)에서도 관찰 시 True.

**매니저 vendoring**
- `test_canonical_golden`: 고정 payload → 바이트가 골든과 동일.
- 발급 → 그 `.jlic` 을 vendored `jun_license.evaluate_file` 로 `OK`.
- 발급 기본 만료 = 오늘+90, grace=7 확인.

**빌더**
- 산출물 진입 파일에 guard 블록 1회만 주입(중복 호출에도 1회).
- `enforce_license=True` 빌드 → 산출 `jun_license.py` 에 `ENFORCE = True`.
- 산출물을 클린 경로에서 import → 관찰 모드면 창 뜸(차단 안 함), enforce + 라이선스 없음이면 `guard` False.

**사람이 확인** — 마야 GUI 에서 V02 설치·실행(관찰 로그 확인), 검사기로 PC 지문 확인, 실제 발급한 `.jlic` 로 `OK`, 해지 발행 후 raw GET 으로 `REVOKED`.

---

## 11. 단계 (위에서부터, 완료기준)

| 단계 | 내용 | 완료기준 | 상태 |
|------|------|----------|------|
| **S1** | 세 repo 로컬 준비 — #1 `0031_JUN_License_Manager`, #3 `0031_maya_python_Release_Revocation`, #2 `0030_maya_python_Release_v02` clone. 브랜치(main) | 세 clone 존재 | ✅ |
| **S2** | `Framework/license/online.py` + `jun_license.py`(ENFORCE·guard·evaluate_online·state) | 10장 P4·집행 시험 통과 | ✅ 22/22 |
| **S3** | 매니저 repo #1 — vendoring + `issue_cli`(90일 기본·--ledger) + `revoke_cli` + `.gitignore`(키 제외) + golden 시험 | 발급 → vendored 검사 `OK` | ✅ CLI (PySide 발급 창 = 남음) |
| **S4** | 해지 발행 — `revoke_cli` + repo #3 초기 `revocation.json`(빈 목록·서명) | online.fetch 가 검증 통과 | ✅ |
| **S5** | 빌더 변경 — guard 자동 주입 + `enforce_license` + `LICENSE` | 빌더 시험 통과 | ✅ 43/43 |
| **S6** | **V02 빌드**(6툴·관찰·새 LICENSE) → repo #2 | 클린 경로 import 시 관찰, 차단 없음 | ✅ 검증됨 |
| **S7** | README 도식(8장) 매니저 repo #1 | 도식 2종 | ✅ |
| **S8** | 문서·WORKLOG·메모 갱신 | 계획서 상태 · 메모 확장 | ✅ |

> 외부 3저장소(#1·#2·#3)는 **로컬 커밋까지** 돼 있고 push 는 각각 그 턴에 요청할 때. 매니저 PySide 발급 창과 `enforce=True` 전환 빌드는 사용자 요청 시.

> 푸시(repo #1·#2·#3)는 **각각 그 턴에 요청이 있을 때만.** 라이선스 실배포(enforce=True 빌드·발급)는 사용자가 "배포" 라고 할 때(D10, 요청 7 "보류 가능").

---

## 12. 열린 항목 · 관련

- **연락처**(LICENSE 7번·차단창) — 사용자가 정할 값. 정해지기 전엔 플레이스홀더.
- V02 repo 를 dev PC 어디에 clone 할지(빌드 대상 경로) — S1 에서 확정.
- `.pyc` 적용은 뒤 빌드에서([[JUN_Release_Pyc_plan]]).
- 관련: [`JUN_Tool_Licensing_plan.md`](JUN_Tool_Licensing_plan.md) · [`B00000_License_Checker_plan.md`](B00000_License_Checker_plan.md) · [`../Release_Layout.md`](../Release_Layout.md) · 메모 [[release-layout-launch-py]] · [[release-install-scripts]] · [[wip-release-builder-qt]]
