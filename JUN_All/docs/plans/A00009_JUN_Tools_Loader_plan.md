---
title: A00009_JUN_Tools_Loader 계획서 - 마야 셸프 상태를 프로파일로 저장 · 불러오기 · 저장소 동기화
aliases: [JUN_Tools_Loader, A00009, 툴 로더, 셸프 로더, Shelf Loader, shelf profile]
tags: [plan, maya-python, shelf, git, profile, pyside]
updated: 2026-12-07
---

# A00009_JUN_Tools_Loader 계획서

**이 PC 마야의 셸프 상태를 프로파일로 저장하고, 다른 PC 에서 그 프로파일을 불러와 같은 셸프를 그대로 쓰게** 하는 툴.
프로파일은 git 저장소에 두고 툴 안의 `Push` / `Pull` 버튼으로 PC 사이에 옮긴다.

- **작성일**: 2026-12-07
- **상태**: **v01.00 구현** (2026-12-07, P1 ~ P6) — 시험 순수 25 · git 13 · 드롭 4 · 오프스크린 UI 17 모두 통과.
  **마야 GUI 확인(13-1 Q1 · Q3 ~ Q5, 11-4 S1 ~ S10) 대기**. 사용법 [`../A00009_JUN_Tools_Loader.md`](../A00009_JUN_Tools_Loader.md)
- **프로파일 저장소**: 로컬 `~/Documents/maya/JUN_Tools_Loader/repo` (고정) ·
  **원격 `https://github.com/elom1213/JUN_Tools_Loader_repo.git`** (사용자 지정 2026-12-07, 툴의 Remote URL 기본값)
- **형태**: arch B (in-Maya PySide), `JUN_All/tools/A00009_JUN_Tools_Loader/`
- **대상**: **Maya 2023 이상** (2023 · 2024 = PySide2 / Python 3.9 · 3.10, 2025+ = PySide6 / Python 3.11).
  `Framework.qt.qt` 래퍼만 쓴다. **이 PC 에는 Maya 2024 만 설치**돼 있다 — 2023 확인은 다른 PC 에서(11-4).
- **이 문서만으로 구현할 수 있도록** 결정 · 파일 · 함수 · 다이얼로그 문구 · 시험 · 완료 기준을 모두 적는다.
  구현자가 새로 정해야 하는 것은 12장 "열린 결정" 뿐이고, 그것도 기본값을 정해 두었다.

---

## 0. 구현 결과 (2026-12-07) — 사용자 결정 · 계획과 달라진 점

사용자 결정 (2026-12-07):
- **D1** = 저장소 `~/Documents/maya/JUN_Tools_Loader/repo` 고정 + **탐색기로 여는 `Open Folder` 버튼**(Repository 줄, File 메뉴 `Open Profile Folder` 도).
  원격 = **`https://github.com/elom1213/JUN_Tools_Loader_repo.git`** (`core/settings.DEFAULT_REMOTE_URL`). 2026-12-07 `git ls-remote` 로 확인 — 접근 가능, **아직 비어 있음**(브랜치 없음).
- **D2 ~ D8** = 기본값 그대로.

| 항목 | 계획 | 실제 | 이유 |
|------|------|------|------|
| 저장소 위치 | Settings 에서 바꿀 수 있음 | **고정** (Settings 에는 표시만) | D1 |
| 안 열어 본 탭 저장 | 사용자 셸프 파일 복사 | **마야의 `loadShelf <i>` 로 먼저 버튼을 만들고** `saveShelf`. 실패하면 파일(`shelfFile<i>` 이름 → `shelf_<name>`) → 공장 폴더 | `startup/shelf.mel` 의 `loadShelf` 가 게으른 로드 그 자체다. Custom 탭 파일은 `shelf_Shelf1` 일 수 있다(`initShelf.mel`) |
| 프로시저 이름 | `proc_name_matches` 로 거부 | 저장 · 스테이징 때 **`set_proc_name` 으로 `shelf_<탭 이름>` 에 맞춤** | 위 Custom = shelf_Shelf1 경우. loadNewShelf / 제자리 채우기는 `shelf_<탭 이름>` 을 부른다 |
| 덮어쓴 셸프 영구화 | `user_shelf_dir/shelf_<name>` | **`shelfFile<i>` 이름으로** 저장 | 마야는 다음 시작 때 그 이름으로 읽는다 |
| 새 셸프 | `loadNewShelf` | `loadNewShelf` 뒤 자식이 0 이면 `loadShelf <i>` 한 번 더 | Q4 를 GUI 로 확인 전이라 안전하게 |
| Default 목록 | 공장 폴더 전부 | **`Shelf1` · `Shelf2` 제외**(버튼 0 개 템플릿), 처음 체크 = 지금 마야에 있는 셸프만 | 되돌리기 용도. 레거시 셸프(Fur · Hair · Muscle …)를 실수로 다 만들지 않게 |
| MAYA_APP 아래 아이콘 | 토큰 | **동봉** (JUN_ALL 아래만 토큰) | 다른 PC 의 `prefs/icons` 에는 그 파일이 없다 |
| 빈 원격 클론 | `clone -b` 실패 시 재시도 | 같음. 현재 브랜치는 **`symbolic-ref`** 로 읽음 | 커밋이 없는 클론에선 `rev-parse --abbrev-ref HEAD` 가 실패한다(시험 G0 에서 잡힘) |
| 처음 Pull / Push | Settings 의 Clone | **저장소가 없으면 Pull / Push 가 Clone 을 제안** | 처음 쓰는 PC 에서 버튼 하나로 |

**v01.01 (2026-12-07, 실사용에서 발견)** — 사용자 첫 저장에서 `JUN_01_Def_01`(버튼 50)이 **0 개로 저장**됐다. `is_loaded` 가 optionVar `shelfLoad<i>` 도 믿었는데
이 값은 **prefs 에 지난 세션 값(1)이 남아** 이번 세션에 안 연 탭(자식 0)을 '로드됨' 으로 봤다 → 빈 탭을 `saveShelf`. 대역 backend 는 이 값과 버튼 유무가
늘 같아 못 잡았다. 수정: `is_loaded` = 자식 수만 + `capture_shelf_text` 안전장치(얻은 셸프가 비었는데 파일에 버튼이 있으면 파일). 같은 날 아이콘도 보강 —
다른 PC 절대 경로(`C:/Users/admin/.../2023/prefs/icons/...`)가 이 PC 에 없으면 같은 파일 이름을 아이콘 폴더에서 찾아 동봉. 시험 R0 ~ R3.

마야 소스로 해결한 탐침: **Q2** — `saveShelf` 는 확장자 없는 경로를 받고 `.mel` 을 붙인다(`addNewShelfTab.mel` 의 호출). **Q1** 도 소스로 확인(`loadShelf` 는 자식이 0 일 때만 만든다).
GUI 확인이 남은 것: Q3(제자리 채우기) · Q4(loadNewShelf 직후 버튼) · Q5(재시작 후 유지) — 사용자 GUI 확인 S4 · S5 · S7 이 같은 것을 본다.

---

## 목차

1. 요구사항 (사용자 요청 → 기능 번호)
2. 진단 — 마야 셸프가 실제로 동작하는 방식 (MEL 소스 확인)
3. 방식 결정
4. 데이터 구조 (프로파일 폴더 · json · 설정)
5. 툴 구조 (파일 트리)
6. core 모듈 명세 (함수 단위)
7. UI 명세 (배치 · 버튼 · 다이얼로그 · 로그 문구)
8. Push / Pull 명세
9. 다른 PC 로 옮길 때 깨지는 것 — 경로 · 아이콘
10. 단계별 작업 (P0 ~ P6) 과 완료 기준
11. 시험 계획
12. 열린 결정 (기본값 포함)
13. 부록 — P0 탐침 스니펫 · 실제 셸프 파일 예

---

## 1. 요구사항

사용자 요청(2026-12-07)을 기능 단위로 나눈다. 번호는 시험 · 완료 기준에서 그대로 쓴다.

| # | 요구 | 이 계획에서 |
|---|------|-------------|
| R1 | `__dragDrop` 파일로 셸프에 아이콘 생성 → 클릭하면 툴 실행 | 다른 툴과 같은 `__dragDrop_A00009.py` (5장) |
| R2 | 지금 마야에 있는 셸프를 리스트(TSL)로 보여 준다 | 왼쪽 `Maya Shelves` 리스트 (7-2) |
| R3 | 셸프마다 체크박스, **체크한 셸프만** 저장 | 체크 리스트 + `Save to Profile` (6-4, 7-3) |
| R4 | 저장은 사용자가 만든 **프로파일** 로 분류 | 프로파일 = 폴더 하나 (4-1) |
| R5 | 프로파일 생성 · 삭제 · 이름 수정 | `New` · `Delete` · `Rename` (6-2, 7-3) |
| R6 | 기본 마야 세팅인 **Default 프로파일** | 읽기 전용, 실행 중인 마야의 공장 셸프 (2-5, 4-4) |
| R7 | 원하는 프로파일을 골라 불러오기 | 오른쪽 `Profile Shelves` 리스트 + `Load into Maya` (7-4) |
| R8 | 이미 있는 이름의 셸프 → **덮어쓸지 / 취소할지** 팝업 | `Overwrite` / `Cancel` (7-5) |
| R9 | 없는 이름의 셸프 → **새로 만들지 / 취소할지** 팝업 | `Create` / `Cancel` (7-5) |
| R10 | 저장소로 **Push / Pull** 을 쉽게 | `Pull` · `Push` 버튼, 프로파일 폴더만 스테이징 (8장) |
| R11 | **Maya 2023 이상**에서 동작 | 11-4, 문법 · API 제한 (5-3) |
| R12 | (암묵) 다른 PC 에서 **같은 모습**으로 동작 | 아이콘 동봉 · 경로 토큰 (9장) |

R12 는 요청 문장에 없지만 "다른 PC 에서 그대로 쓸 수 있다" 의 핵심이다. 이 PC 의 실제 셸프 파일이
**다른 PC 의 절대 경로**를 이미 담고 있다(13-2) — 그대로 복사하면 아이콘이 깨진다.

---

## 2. 진단 — 마야 셸프의 실제 동작

`C:\Program Files\Autodesk\Maya2024\scripts\` 의 MEL 소스를 읽어 확인했다. **[확인]** = 소스에서 읽음,
**[P0]** = GUI 마야에서 탐침으로 확인해야 함(셸프는 GUI 전용이라 mayapy 로는 안 된다 — 메모 `shelf-childarray-has-separators`).

### 2-1. 셸프 = 파일 하나 = 전역 프로시저 하나 [확인]

- 셸프 `X` 는 사용자 셸프 폴더(`cmds.internalVar(userShelfDir=True)`, 이 PC = `~/Documents/maya/2024/prefs/shelves/`)의
  `shelf_X.mel` 파일이다.
- 파일 내용은 `global proc shelf_X () { shelfButton ... ; separator ... ; }` 하나. 버튼에 **`-parent` 가 없다**
  → 프로시저를 부를 때의 **현재 부모 레이아웃**에 버튼이 생긴다. 이것이 6-5 "제자리 다시 채우기" 의 근거.
- 셸프 탭 = `$gShelfTopLevel`(shelfTabLayout) 의 자식 `shelfLayout`. 이름 = 탭 이름.
- **셸프 폴더 경로는 마야 버전마다 다르다** (`.../maya/2023/prefs/shelves`, `.../2024/...`). 툴은 항상 `internalVar` 로 묻는다.

### 2-2. 탭 목록과 optionVar [확인]

`addNewShelfTab.mel` · `deleteShelfTab.mel` 이 관리하는 optionVar (1 부터, 탭 순서):

| optionVar | 뜻 |
|-----------|-----|
| `shelfName<i>` | i 번째 탭 이름 |
| `shelfFile<i>` | `shelf_<name>` (확장자 없음) |
| `shelfLoad<i>` | **1 = 버튼이 이미 만들어짐, 0 = 아직** (게으른 로드) |
| `shelfAlign<i>` | `left` 등 |

### 2-3. ★ 게으른 로드 — 안 열어 본 탭은 버튼이 0 개 [확인 + P0]

마야는 시작할 때 **보이는 탭만** 버튼을 만들고, 나머지 탭은 처음 클릭할 때(`shelfTabChange`) 만든다(`shelfLoad<i>` = 0).
그래서 `cmds.shelfLayout(tab, q=True, childArray=True)` 가 **빈 리스트** 를 줄 수 있다.

→ **저장할 때 열어 보지 않은 탭을 `saveShelf` 로 쓰면 빈 셸프가 저장된다.** 반드시 6-4 규칙으로 처리한다:
`shelfLoad` 가 0 이고 자식이 없으면 **사용자 셸프 폴더의 `shelf_X.mel` 파일을 그대로 복사**한다.

### 2-4. 생성 · 삭제 · 저장 프로시저 [확인]

| 프로시저 / 명령 | 하는 일 | 쓸지 |
|-----------------|---------|------|
| `loadNewShelf "<path>/shelf_X.mel"` | 파일을 `source` → `addNewShelfTab X` → 사용자 폴더에 저장. **같은 이름이 있으면 `error`** | **새 셸프 만들기에 쓴다** (6-5) |
| `addNewShelfTab X` | 탭 생성 + optionVar 추가 + 저장 | `loadNewShelf` 가 부름 |
| `deleteShelfTab X` | **`confirmDialog` 를 띄운다** · optionVar 당기기 · 파일을 `.deleted` 로 이름 바꿈 | **쓰지 않는다** (자체 확인창이 우리 팝업과 겹침) |
| `saveShelf <shelfLayout> <경로(확장자 없이)>` | 셸프 하나를 `.mel` 로 쓴다 | 저장 · 덮어쓰기 뒤 영구화 [P0: 확장자 처리] |
| `saveAllShelves $gShelfTopLevel` | 전부 저장 (셸프 메뉴 Save All Shelves) | 쓰지 않는다 |

`loadNewShelf` 는 `MAYA_LOCATION/scripts/shelves/` 기준이 아니라 **넘긴 전체 경로**를 `source` 한다(`exists($fileName)` 검사).
파일 이름에서 `shelf_` 와 `.mel` 을 떼어 셸프 이름을 정하므로 **스테이징 파일 이름이 반드시 `shelf_<name>.mel`** 이어야 한다.

### 2-5. 공장(기본) 셸프 [확인]

`C:\Program Files\Autodesk\Maya2024\scripts\shelves\shelf_*.mel` — Animation · Curves · Dynamics · Fluids · Fur · FX ·
FXCaching · General · Hair · MotionGraphics · Muscle · NCloth · PaintEffects · Polygons · Rendering · Rigging · Sculpting ·
Shelf1 · Shelf2 · Surfaces 등. 경로 = `os.environ["MAYA_LOCATION"] + "/scripts/shelves"`.
**마야 버전마다 목록이 다르다** → Default 프로파일은 파일로 저장하지 않고 **실행 중인 마야에서 그때 읽는다**(4-4).
MASH · Arnold · Bifrost · XGen 셸프는 플러그인이 만들므로 이 폴더에 없다 — Default 에도 없다(정상).

### 2-6. 셸프 파일 안의 PC 의존 정보 [확인 — 이 PC 실제 파일]

- `-image "C:/Users/admin/Documents/maya/2022/prefs/icons/JUN_ICON_CUBE.jpg"` — **다른 PC · 다른 마야 버전의 절대 경로**
  (`shelf_Custom.mel` 134 행 외 다수, 13-2). 이 PC 에서도 이미 깨져 있을 수 있다.
- `-image "DOOTOOL_icon.png"` — 이름만. 마야 아이콘 경로(XBMLANGPATH: 사용자 `prefs/icons` 포함)에서 찾는다.
- `-command` 안의 절대 경로 — JUN 툴 버튼은 `ROOT = r"C:/Users/USER/Desktop/JP/.../JUN_All"` 를 박는다(각 `__dragDrop_*.py`).
- `-mi` / `-mip` (버튼 우클릭 메뉴), `-doubleClickCommand` 도 같은 파일에 있다 — 파일째 옮기면 같이 옮겨진다.

### 2-7. 셸프 이름 규칙 [확인 + P0]

`startup/validateShelfName.mel` 이 검사한다. 프로시저 이름(`shelf_<name>`) 이 되므로 **영문자 · 숫자 · `_`** 만 안전하다.
툴은 불러올 때 이름을 바꾸지 않는다(파일 안 프로시저 이름과 같아야 하므로) — 저장할 때 이미 마야에 있던 이름이라 유효하다.

---

## 3. 방식 결정

### 3-1. 저장 형식 — 셸프 `.mel` 을 통째로 (채택) vs 버튼을 json 으로

| | A. `.mel` 통째 (채택) | B. 버튼 플래그를 질의해 json |
|---|---|---|
| 충실도 | **마야가 쓴 그대로** — 구분선 · 우클릭 메뉴 · 더블클릭 · 스타일 전부 | 질의 안 한 플래그는 잃는다 (`-mi` 등은 질의가 번거로움) |
| 게으른 로드 탭 | 파일 복사로 해결 (2-3) | 버튼이 없어서 질의 불가 |
| 불러오기 | 마야 자신의 `loadNewShelf` / `source` | 버튼을 다시 만드는 코드를 우리가 유지 |
| 다른 PC 경로 | 텍스트 치환 (9장) | 값 치환 |
| 미리보기 | 파일을 간단히 읽어(6-3) 버튼 수 · 라벨 · 아이콘만 | 자연스러움 |

→ **A**. 버튼 내용은 마야가 직렬화하고, 우리는 파일을 고르고 · 옮기고 · 경로만 고친다.

### 3-2. 덮어쓰기 — "제자리 다시 채우기" (채택) vs 지우고 새로 만들기

- 지우고 새로 만들기: `deleteShelfTab` 은 확인창을 띄우고 탭을 맨 뒤로 보낸다. 직접 `deleteUI` + optionVar 정리를 흉내 내면 마야 버전마다 깨질 위험.
- **제자리 다시 채우기 (채택)**: 기존 `shelfLayout` 의 자식을 모두 지우고, 그 레이아웃을 `setParent` 한 뒤
  스테이징한 `shelf_X.mel` 을 `source` 하고 `shelf_X()` 를 부른다 → **탭 위치 · optionVar 그대로**, 버튼만 바뀐다.
  그다음 `shelfLoad<i>` = 1, `saveShelf` 로 사용자 폴더 파일도 바꾼다(다음 마야 시작에도 유지).

### 3-3. 프로파일 저장소 — 별도 git 저장소 (채택)

프로파일을 툴 폴더(= `Maya_Python` 저장소 안)에 두면 `Push` 가 코드 저장소에 셸프 데이터를 섞는다.
→ **프로파일 전용 저장소**(예: 사용자가 만든 private GitHub 저장소 `JUN_Shelf_Profiles`)를 로컬 폴더에 클론해 쓴다.
A00210_FileManager 의 `git_sync.py` 와 같은 방식(시스템 git 을 `subprocess` 로)이되, **그 파일의 인코딩 버그는 고친다**(8-5).

### 3-4. 리스트 위젯

셸프 이름은 마야 노드가 아니므로 `JUN_mod_tsl_qt_v01`(노드 · 선택 동기화 위젯) 대신 **`QListWidget` + 체크박스 +
`JUN_mod_checkList_qt_v01`**(Shift/Ctrl 다중 체크 · Space 공용 동작)을 쓴다. 사용자 말의 "tsl" 은 이 리스트다.

---

## 4. 데이터 구조

### 4-1. 폴더 배치

```
~/Documents/maya/JUN_Tools_Loader/          ← cmds.internalVar(userAppDir=True) + "JUN_Tools_Loader" (마야 버전 무관)
├── settings.json                           ← 이 PC 설정 (저장소 밖, 4-3)
└── repo/                                   ← 프로파일 git 저장소 클론 (Settings 에서 바꿀 수 있음)
    ├── .gitignore
    ├── README.md                           ← 처음 Init 때 한 줄 안내 (선택)
    └── profiles/
        └── <ProfileName>/
            ├── profile.json
            ├── shelves/
            │   ├── shelf_Custom.mel        ← 토큰화된 셸프 파일 (9장)
            │   └── shelf_JUN_01_Def_01.mel
            └── icons/
                └── JUN_ICON_CUBE.jpg       ← 절대 경로 아이콘의 사본 (9-2)
```

`profiles/` 밖은 Push 대상이 아니다(8-2). 마야 버전과 무관한 위치라 2023 · 2024 가 같은 프로파일을 본다.

### 4-2. `profile.json`

```json
{
  "format": 1,
  "name": "Animator_Main",
  "created": "2026-12-07T15:20:00",
  "updated": "2026-12-07T15:20:00",
  "maya_version": "2024",
  "shelves": [
    {"name": "Custom", "file": "shelves/shelf_Custom.mel", "order": 0, "buttons": 51, "separators": 3},
    {"name": "JUN_01_Def_01", "file": "shelves/shelf_JUN_01_Def_01.mel", "order": 1, "buttons": 12, "separators": 0}
  ],
  "icons": ["icons/JUN_ICON_CUBE.jpg"],
  "tokens": {"JUN_ALL": true}
}
```

- `order` = 저장할 때의 탭 순서(불러오기 순서도 이것).
- `buttons` / `separators` = 6-3 파서로 센 값(미리보기 · 시험용).
- `tokens` = 이 프로파일 파일에 어떤 토큰이 들어 있는지(9-1). 불러올 때 치환 대상.
- **PC 이름 · 사용자 이름은 넣지 않는다** (공유 저장소에 개인 정보 남기지 않기).
- `format` 이 모르는 값이면 불러오기를 거부하고 `"Profile '{0}' uses format {1}, this tool reads up to {2}."` 로그.

### 4-3. `settings.json` (이 PC 전용, git 밖)

```json
{
  "remote_url": "https://github.com/elom1213/JUN_Tools_Loader_repo.git",
  "branch": "main",
  "last_profile": "Animator_Main",
  "path_remap": [["D:/OldTools", "C:/Tools"]],
  "apply_to_all_default": false
}
```

optionVar 를 쓰지 않는 이유: optionVar 는 **마야 버전마다 prefs 가 따로**라 2023 · 2024 가 설정을 공유하지 못한다.

### 4-4. Default 프로파일 (가상, 읽기 전용)

- 콤보 맨 위에 항상 `Default (Maya <버전>)` 로 보인다. 폴더가 없고 `profiles/` 에도 쓰지 않는다 → Push 대상 아님.
- 내용 = `MAYA_LOCATION/scripts/shelves/shelf_*.mel` 을 **그때** 읽은 목록(2-5). 순서 = 파일 이름 순.
- `Save to Profile` · `Rename` · `Delete` 비활성. `Load into Maya` 만 가능 → 공장 셸프로 되돌리기.
- 사용자가 `Default` 라는 이름으로 프로파일을 만들 수 없다(대소문자 무시, 6-2).

---

## 5. 툴 구조

```
tools/A00009_JUN_Tools_Loader/
├── __init__.py                 # from .launch import run
├── launch.py                   # A00630 launch.py 복제 (dev/릴리즈 배치 구분, run(reload_module=True))
├── __dragDrop_A00009.py        # A00630 드롭 파일 복제 - 라벨 "Loader", 구분선 RuntimeError 방어 포함
├── CHANGELOG.md
├── icon/
│   ├── A00009_JUN_Tools_Loader.svg
│   └── A00009_JUN_Tools_Loader.png      # 32x32 (메모 new-tool-needs-icon 규격, 배경 틀 동일)
├── app/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── version.py          # VERSION = "01.00", LAST_UPDATE = "2026-12-xx"
│   ├── core/                   # ★ maya 를 import 하는 것은 maya_shelf.py 하나뿐
│   │   ├── __init__.py
│   │   ├── settings.py         # settings.json 읽기/쓰기 (순수)
│   │   ├── profile_store.py    # 프로파일 폴더 CRUD · profile.json (순수)
│   │   ├── mel_shelf.py        # 셸프 .mel 읽기(버튼 수 · 아이콘) · 경로 토큰화/복원 (순수)
│   │   ├── git_repo.py         # git subprocess (순수, Qt/maya 없음)
│   │   ├── shelf_ops.py        # 저장/불러오기 순서 - backend 를 받아서 동작 (순수 + backend 주입)
│   │   └── maya_shelf.py       # MayaShelfBackend - cmds/mel 호출 전부 여기 (GUI 마야 전용)
│   └── ui/
│       ├── __init__.py
│       ├── main_window.py      # MainWindow (QWidget), WINDOW_OBJECT_NAME = "A00009_JUN_Tools_Loader_window"
│       ├── dialogs.py          # 덮어쓰기/생성 확인, 프로파일 이름 입력, Settings
│       └── shelf_list.py       # 체크 리스트 + All 체크박스 (QListWidget + JUN_mod_checkList_qt_v01)
└── tests/
    ├── _common.py              # sys.path · check() · finish()
    ├── fake_backend.py         # MayaShelfBackend 와 같은 메서드를 가진 대역 (파일 시스템으로 흉내)
    ├── test_profile_store.py   # 순수
    ├── test_mel_shelf.py       # 순수 (13-2 형태의 픽스처 .mel)
    ├── test_git_repo.py        # 순수 - 임시 bare 저장소 + 클론 2 개 = PC 2 대
    ├── test_shelf_ops.py       # 순수 - fake_backend
    └── test_ui_offscreen.py    # mayapy 오프스크린 - fake_backend 주입, 다이얼로그는 대역 함수
```

### 5-1. 왜 backend 를 주입하나

셸프 명령(`shelfLayout`, `saveShelf`, `loadNewShelf`)은 **GUI 마야에서만** 동작한다. mayapy 에서는 셸프가 없다.
그래서 마야 호출을 `MayaShelfBackend` 한 클래스에 모으고, 저장/불러오기 순서(`shelf_ops`)는 backend 를 인자로 받는다.
시험은 `FakeShelfBackend`(임시 폴더 = 사용자 셸프 폴더 · 공장 폴더, dict = 탭 목록)로 순서를 전부 검증하고,
**진짜 backend 는 P0 탐침 + GUI 확인(11-3)** 으로만 확인한다.

### 5-2. 진입점 · 테마

- `launch.run()` → `MainWindow()` → `ThemeManager.load_theme_to_widget(w, "coral_dark")` → `show()`.
  창 부모는 `Framework.qt.maya_window` 의 마야 메인 창(다른 in-Maya 툴과 같게).
- 메뉴바 = `Framework.qt.MOD_menuBar_qt_v01` (File: `Settings...`, `Open Profile Folder`, `Open Maya Shelf Folder` / Help: `Docs`).
- 로그 = `Framework.qt.MOD_log_qt_v01` (레벨 색, 메모 framework-log-level-colors).

### 5-3. Maya 2023 호환 규칙 (R11)

- **Python 3.9 문법**: `match` 금지, `X | None` 타입 표기 금지, `dict | dict` 금지, 괄호 with 여러 줄 금지. f-string 은 가능.
- **numpy 쓰지 않는다** (필요 없음).
- Qt 는 `from Framework.qt.qt import *` 만. `exec_()` / `exec()` 차이는 래퍼가 흡수하는지 확인하고, 아니면 `getattr(dlg, "exec_", None) or dlg.exec`.
- PySide6 의 enum 은 `Qt.CheckState.Checked` 처럼 범위가 있는 이름도 받으므로 **래퍼 기준 표기**(`Qt.Checked`)가 2025 에서 되는지 P4 에서 확인.
- 마야 명령은 2023 에도 있는 것만: `shelfLayout` · `shelfTabLayout` · `saveShelf` · `internalVar` · `optionVar` · MEL `loadNewShelf` (2000 년부터 있음).
- `subprocess.run(..., encoding="utf-8", errors="replace")` (3.9 지원).

---

## 6. core 모듈 명세

모든 공개 함수는 예외로 죽지 않고 **`(ok, message)`** 또는 명시된 값을 돌려준다(UI 가 로그만 찍으면 되게).
메시지는 **영어** (전역 규칙 6장).

### 6-1. `settings.py`

```python
APP_DIR_NAME = "JUN_Tools_Loader"

def default_app_dir(user_app_dir):          # user_app_dir = cmds.internalVar(userAppDir=True) - UI 가 넘김
    return os.path.join(user_app_dir, APP_DIR_NAME)

class Settings:
    KEYS = {"repo_dir": "", "remote_url": "", "branch": "main", "last_profile": "",
            "path_remap": [], "apply_to_all_default": False}
    def __init__(self, path): ...           # path = <app_dir>/settings.json
    def load(self): ...                     # 없거나 깨지면 기본값 + 깨진 파일은 settings.json.bad 로 이름 바꿈
    def save(self): ...                     # 임시 파일에 쓰고 os.replace (원자적)
    def get(self, key): ... ; def set(self, key, value): ...
```

저장소 위치는 설정이 아니라 고정 `<app_dir>/repo` (D1 결정, 0장). `remote_url` 기본값 = `DEFAULT_REMOTE_URL`.

### 6-2. `profile_store.py`

```python
DEFAULT_NAME = "Default"
FORMAT = 1
_BAD = '<>:"/\\|?*'

class ProfileStore:
    def __init__(self, repo_dir): self.root = os.path.join(repo_dir, "profiles")

    def list_names(self):                    # 폴더 중 profile.json 이 있는 것, 대소문자 무시 정렬
    def validate_name(self, name, exclude=None):
        """(ok, msg). 규칙: 앞뒤 공백 제거 후 1~64 자, _BAD 글자 없음, 제어문자 없음,
        '.' 로 끝나지 않음, Windows 예약어(CON, PRN, AUX, NUL, COM1-9, LPT1-9) 아님,
        'Default' 아님(대소문자 무시), 기존 이름과 대소문자 무시 중복 아님(exclude 는 제외 - Rename 용)."""
    def create(self, name):                  # 폴더 + 빈 profile.json(shelves=[])
    def rename(self, old, new):              # 대소문자만 바뀌면 임시 이름 거쳐 두 번 rename(Windows), profile.json name 도
    def delete(self, name):                  # shutil.rmtree. 실패(파일 잠김)하면 (False, msg)
    def read(self, name):                    # dict 또는 None (format 검사)
    def path(self, name, *parts):
    def write_snapshot(self, name, shelves, icons, tokens, maya_version):
        """저장 = 스냅샷 교체(12장 D2). shelves = [{"name", "text", "buttons", "separators"}] (text = 토큰화된 mel),
        icons = {"JUN_ICON_CUBE.jpg": "<원본 절대 경로>"}.
        1) <name>/.tmp_snapshot 에 shelves/ icons/ profile.json 을 다 쓴다
        2) 기존 shelves/ icons/ 를 지우고 .tmp_snapshot 내용으로 옮긴다
        3) created 는 유지, updated 갱신
        중간에 실패하면 .tmp_snapshot 을 지우고 기존 것은 그대로 (False, msg)."""
    def diff_snapshot(self, name, shelf_names):
        """확인창용: (added, updated, removed) 셸프 이름 리스트 - 7-3 확인 문구."""
```

### 6-3. `mel_shelf.py`

```python
def summarize(text):
    """{"buttons": n, "separators": n, "labels": [...], "images": [...]} - 미리보기 · 시험용.
    줄 단위로: 'shelfButton' 으로 시작하는 문장 수, 'separator' 문장 수,
    -label / -imageOverlayLabel / -image / -image1 의 "..." 값(MEL 이스케이프 \\" 처리)."""

def proc_name_matches(text, shelf_name):
    """'global proc shelf_<name>' 이 있는지 - 다른 셸프 파일이 섞이는 실수 방지."""

def image_values(text):
    """[(start, end, value)] - -image / -image1 / -image2 / -image3 의 문자열 값 위치."""

def tokenize(text, roots):
    """roots = {"JUN_ALL": "C:/.../JUN_All"} - 값 안의 그 경로를 {{JUN_ALL}} 로 바꾼다.
    비교는 대소문자 무시 + 슬래시 정규화(\\ \\\\ / 세 가지 표기 다, 9-1). 바뀐 토큰 이름 집합도 돌려준다."""

def detokenize(text, values):
    """{{JUN_ALL}} → 이 PC 값. 값이 없는 토큰이 남으면 그대로 두고 missing 목록을 돌려준다."""

def apply_remap(text, pairs):
    """settings.path_remap 의 (from, to) 를 같은 정규화로 치환."""

def rewrite_images(text, mapping):
    """{원래 -image 값: 새 값} - 9-2 아이콘 동봉 때 절대 경로를 파일 이름만으로."""
```

**파싱은 완전한 MEL 파서가 아니다.** 셸프 파일은 마야가 쓴 정형 텍스트라 줄 단위로 충분하다(13-2 형태).
`-command` 문자열 안에 `shelfButton` 글자가 들어 있어도 줄 **시작**만 세므로 영향 없다 — 시험 M3.

### 6-4. `shelf_ops.py` — 저장

```python
def list_maya_shelves(backend):
    """[{"name", "index"(1부터), "loaded": bool, "buttons": n or None}] 탭 순서.
    buttons = 로드된 탭이면 자식 중 shelfButton 수, 아니면 파일을 summarize 한 값, 둘 다 없으면 None."""

def capture_shelf_text(backend, name):
    """셸프 하나의 .mel 텍스트를 얻는다 (2-3 규칙).
    1) 탭이 로드됨(shelfLoad=1 또는 자식 > 0) → backend.save_shelf_to(name, 임시폴더/shelf_<name>) 후 읽기
    2) 아니면 → 사용자 셸프 폴더의 shelf_<name>.mel 을 읽기
    3) 그것도 없으면 → 공장 폴더 shelf_<name>.mel (기본 셸프를 한 번도 안 열어 본 경우)
    4) 다 없으면 (None, "Shelf '{0}': no buttons loaded and no shelf file found - open the tab once and retry.")
    읽은 뒤 proc_name_matches 검사."""

def save_profile(backend, store, profile, shelf_names, roots, user_icon_dirs, maya_version):
    """체크한 셸프만(R3). 각 셸프: capture → 아이콘 동봉(9-2) → tokenize(9-1) → summarize.
    store.write_snapshot 으로 한 번에 쓴다. 반환 (ok, msg, report) - report 는 셸프별 버튼 수 · 아이콘 · 경고."""
```

### 6-5. `shelf_ops.py` — 불러오기

```python
def plan_load(backend, profile_data, chosen_names):
    """[{"name", "action": "overwrite" | "create", "src": 파일 경로}] - 프로파일 order 순.
    지금 마야에 같은 이름의 탭이 있으면 overwrite, 없으면 create (R8/R9 결정은 UI 가 묻는다)."""

def stage_shelf(src_path, staging_dir, name, values, remap, icon_map):
    """프로파일 .mel → detokenize → apply_remap → rewrite_images → staging_dir/shelf_<name>.mel.
    반환 (path, missing_tokens)."""

def install_icons(profile_dir, icon_names, user_icon_dir):
    """프로파일 icons/ → 사용자 아이콘 폴더(<prefs>/icons). 같은 이름 · 같은 크기 · 같은 내용(해시)이면 건너뜀,
    내용이 다르면 덮어쓰지 않고 <stem>_JTL<n><ext> 로 복사하고 icon_map 에 새 이름을 돌려준다(남의 아이콘 보호)."""

def apply_one(backend, step, staged_path):
    """overwrite: backend.refill_shelf(name, staged_path)  (3-2)
       create   : backend.create_shelf(staged_path)       (loadNewShelf)
    둘 다 끝나면 backend.persist_shelf(name) (saveShelf → 사용자 셸프 폴더)."""
```

### 6-6. `maya_shelf.py` — `MayaShelfBackend` (GUI 마야 전용)

| 메서드 | 구현 | 비고 |
|--------|------|------|
| `top_level()` | `mel.eval("$tmp=$gShelfTopLevel")` | |
| `tab_names()` | `cmds.shelfTabLayout(top, q=True, childArray=True) or []` | |
| `tab_index(name)` | optionVar `shelfName<i>` 를 1..numberOfChildren 로 찾기 | |
| `is_loaded(name)` | `optionVar shelfLoad<i>` == 1 **또는** 자식 > 0 | 2-3 |
| `button_count(name)` | 자식 중 `cmds.objectTypeUI(c) == "shelfButton"` 수 | 구분선 RuntimeError 방어(메모) |
| `user_shelf_dir()` | `cmds.internalVar(userShelfDir=True)` — `;` 로 여러 개일 수 있음 → 첫 번째 | `deleteShelfTab` 이 `;` 로 나눔 |
| `factory_shelf_dir()` | `os.environ["MAYA_LOCATION"] + "/scripts/shelves"` | |
| `user_icon_dir()` | `cmds.internalVar(userBitmapsDir=True)` | |
| `save_shelf_to(name, path_no_ext)` | `cmds.saveShelf(top + "\|" + name, path_no_ext)` | [P0] 확장자 |
| `refill_shelf(name, staged)` | 자식 전부 `deleteUI` → `cmds.setParent(top + "\|" + name)` → `mel.eval('source "{0}"; shelf_{1}();')` → optionVar `shelfLoad<i>` = 1 | [P0] 3-2 |
| `create_shelf(staged)` | `mel.eval('loadNewShelf "{0}"'.format(staged))` (경로는 `/` 로) | [P0] |
| `persist_shelf(name)` | `save_shelf_to(name, user_shelf_dir + "shelf_" + name)` | |
| `select_tab(name)` | `cmds.shelfTabLayout(top, e=True, selectTab=name)` | 불러온 마지막 셸프를 보여 주기 |
| `maya_version()` | `cmds.about(version=True)` | |

- MEL 문자열에 넣는 경로는 `\` → `/`, `"` 는 셸프 이름 규칙상 없음.
- **실패해도 다음 셸프로 넘어간다.** 셸프마다 `try/except Exception as e` → 로그 `"Shelf '{0}' failed: {1}"`.
- 한 번의 Load 를 `cmds.undoInfo(openChunk/closeChunk)` 로 묶지 **않는다** — 셸프 UI 는 undo 대상이 아니다. 대신 7-5 확인창이 안전장치.

---

## 7. UI 명세

### 7-1. 배치 (창 제목 `JUN Tools Loader v01.00`)

```
File  Help
┌ Profile ──────────────────────────────────────────────────────────────────┐
│ Profile [ Default (Maya 2024)          ▾ ]  [New] [Rename] [Delete]        │
└───────────────────────────────────────────────────────────────────────────┘
┌ Maya Shelves (this PC)   [x] All ─┐  ┌ Profile Shelves   [x] All ──────────┐
│ [x] Custom              51        │  │ [x] Custom          51   overwrite   │
│ [x] JUN_01_Def_01       12        │  │ [x] JUN_02_Cage      8   new         │
│ [ ] Animation           (not      │  │                                      │
│     opened yet)                   │  │                                      │
│ [Refresh]                         │  │                                      │
│ [   Save to Profile   ]           │  │ [      Load into Maya      ]         │
└───────────────────────────────────┘  └──────────────────────────────────────┘
┌ Repository ───────────────────────────────────────────────────────────────┐
│ C:/Users/USER/Documents/maya/JUN_Tools_Loader/repo  (main)  2 local change(s) │
│ [Pull]  [Push]                                 [Open Folder]  [Settings...] │
└───────────────────────────────────────────────────────────────────────────┘
[ log ..................................................................... ]
```

- 두 리스트는 `QSplitter`(가로). 리스트마다 머리 줄에 `All` 3 상태 체크박스(일부 = PartiallyChecked, A00630 Show All 과 같은 규칙).
- 리스트 행 = 체크박스 + 이름 + 오른쪽 회색 글자(버튼 수 / 상태). 툴팁 = 파일 경로 · 아이콘 수 · 경고.
- 왼쪽 행 체크 상태는 **프로파일을 바꾸면 그 프로파일에 들어 있는 셸프로 다시 맞춘다**(다시 Save 하기 편하게). Default 선택 중엔 전부 해제.
- 오른쪽 상태 글자: `overwrite`(마야에 있음) · `new`(없음). 마야 탭이 바뀌면 `Refresh` 로 갱신.

### 7-2. 왼쪽 — Maya Shelves (R2)

- 창을 열 때 · `Refresh` 때 `list_maya_shelves`. 로드 안 된 탭은 `(not opened yet)` + 파일에서 센 수(있으면).
- 체크 = 저장 대상. **선택(하이라이트)과 체크는 별개** — `JUN_mod_checkList_qt_v01` 규칙(선택한 행 위 체크 = 선택 행 전부).

### 7-3. 프로파일 줄 · 저장 (R3 · R4 · R5 · R6)

| 버튼 | 동작 | 다이얼로그 문구 (영어) |
|------|------|------------------------|
| `New` | 이름 입력 → `validate_name` → `create` → 콤보 선택 | 제목 `New Profile`, 라벨 `Profile name:` / 오류 `"{0}"` (validate 메시지 그대로) |
| `Rename` | 입력(기본값 = 현재 이름) → `rename` | 제목 `Rename Profile` |
| `Delete` | 확인 → `delete` | `Delete profile '{0}' and its {1} shelf file(s)?\nThe deletion reaches other PCs on the next Push.` → `Delete` / `Cancel` |
| `Save to Profile` | 체크 0 개면 경고 로그. 아니면 `diff_snapshot` 확인창 → `save_profile` | 아래 |

Save 확인창 (D2 = 스냅샷 교체):

```
Save 3 shelf(s) to profile 'Animator_Main'?

  New:      JUN_02_Cage
  Updated:  Custom, JUN_01_Def_01
  Removed:  OldShelf        (not checked now - it leaves this profile)

[Save]  [Cancel]
```

`Removed` 가 없으면 그 줄을 빼고, 프로파일이 비어 있으면(New 직후) 확인 없이 저장해도 된다.
Default 선택 중이면 `Save to Profile` · `Rename` · `Delete` 비활성 + 툴팁 `Default is Maya's own shelves - create a profile with New first.`

### 7-4. 오른쪽 — 불러오기 (R7)

- 콤보에서 프로파일을 고르면 그 `profile.json` 의 셸프 목록(Default 면 공장 폴더). 전부 체크된 채로 보인다.
- `Load into Maya` → `plan_load` → 셸프마다 7-5 확인 → 수락한 것만 `stage_shelf` + `apply_one` → `Refresh`.
- 끝나면 요약 로그: `Loaded 3 shelf(s) from 'Animator_Main': 2 overwritten, 1 created, 1 skipped.`

### 7-5. ★ 덮어쓰기 / 생성 팝업 (R8 · R9)

셸프 하나마다 `QMessageBox` 하나, **프로파일 order 순서대로**.

| 경우 | 제목 | 본문 | 버튼 |
|------|------|------|------|
| 마야에 있음 | `Overwrite Shelf` | `Shelf '{0}' already exists in Maya.\nOverwrite it with the profile's {1} button(s)?\n(Its current {2} button(s) will be replaced.)` | **`Overwrite`** / `Cancel` |
| 마야에 없음 | `Create Shelf` | `Shelf '{0}' does not exist in Maya.\nCreate a new shelf with {1} button(s)?` | **`Create`** / `Cancel` |

- `Cancel` = **이 셸프만 건너뛴다**, 나머지는 계속 묻는다.
- 셸프가 2 개 이상이면 `QCheckBox("Apply to the remaining shelves")` 를 붙인다(`QMessageBox.setCheckBox`).
  체크하고 누르면 **같은 종류(overwrite / create)** 의 남은 셸프에 같은 답을 쓴다 — 덮어쓰기와 생성은 따로 묻는다.
- 창을 닫으면(Esc / X) = `Cancel`.
- 기본 버튼(Enter) = `Cancel` (실수로 덮어쓰지 않게).

### 7-6. 저장소 줄 (R10)

- 경로 · 브랜치 · `git status --porcelain -- profiles` 줄 수를 보여 준다. 저장소가 아니면 `Not a git repository - use Settings to clone or init.` (빨간 글자).
- `Pull` / `Push` 는 8장. 실행 중엔 두 버튼 비활성 + 대기 커서.
- `Settings...` 다이얼로그: `Repository folder` (찾아보기) · `Remote URL` · `Branch` · `Path remap` 표(from / to, 행 추가 · 삭제) ·
  버튼 `Clone` (폴더가 비었고 URL 이 있을 때) · `Init` (URL 없이 로컬만) · `OK` / `Cancel`.

### 7-7. 로그 문구 (영어, 예)

```
Shelves: 18 in Maya (5 not opened yet).
Saved 3 shelf(s) to 'Animator_Main' (64 buttons, 4 icons copied).
Shelf 'Animation' was never opened: copied its shelf file instead.
Icon not found, kept as is: C:/Users/admin/Documents/maya/2022/prefs/icons/JUN_ICON_CONTGT.jpg
Overwrote shelf 'Custom' (51 buttons).
Created shelf 'JUN_02_Cage' (8 buttons).
Skipped shelf 'Custom' (cancelled).
Token {{JUN_ALL}} has no value on this PC: commands in 'JUN_01_Def_01' keep the placeholder.
Pull: already up to date.
Push: 1 commit pushed (Update shelf profiles: Animator_Main).
```

---

## 8. Push / Pull 명세 (`git_repo.py`)

### 8-1. 실행 규칙

```python
def run_git(repo_dir, *args, timeout=120):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")      # 자격 증명 프롬프트로 멈추지 않게 - GCM 창은 뜰 수 있음
    proc = subprocess.run(["git"] + list(args), cwd=repo_dir, capture_output=True,
                          encoding="utf-8", errors="replace",          # 8-5
                          timeout=timeout, env=env, creationflags=_NO_WINDOW)
    # FileNotFoundError → (False, "git not found. Install Git for Windows and make sure it is on PATH.")
    # TimeoutExpired   → (False, "git {0} timed out after {1} s.")
```

UI 는 대기 커서 + 버튼 비활성으로 동기 실행한다(프로파일 몇 MB 이하라 수 초). 스레드는 P6 에서 필요하면.

### 8-2. Push (스테이징 범위 = `profiles/` 만)

1. 저장소 · 원격 · 브랜치 확인. 현재 브랜치 ≠ 설정 브랜치면 중단 `This clone is on '{0}', settings say '{1}'.`
2. `git add -A -- profiles` (삭제 · 이름 변경 포함)
3. `git diff --cached --quiet -- profiles` 가 0 이면 → 커밋 없이 4 로(이미 커밋만 있고 안 올라간 경우를 위해)
4. 아니면 `git commit -m "Update shelf profiles: <바뀐 프로파일 이름, 쉼표>"` — 제목이 72 자를 넘으면 `Update shelf profiles (N)`.
   **사용자 이름 · PC 이름을 넣지 않는다.** git 신원이 없으면(`Please tell me who you are`) →
   `Git needs your name and email once: run  git config --global user.name "..."  and  user.email "..."` 로그 후 중단.
5. `git pull --rebase --autostash <remote> <branch>` — 실패하면 `git rebase --abort` 후
   `Pull before push hit a conflict in: <파일들>. Nothing was pushed.` (A00210 v01.60 교훈: 'rebase 중' 으로 남기지 않는다)
6. `git push <remote> HEAD:<branch>` — 거절(non-fast-forward)이면 5 → 6 을 **한 번만** 더.
7. 결과 로그 + 저장소 줄 갱신.

### 8-3. Pull

1. 1 과 같은 확인.
2. `git pull --rebase --autostash <remote> <branch>` — 로컬 미커밋 프로파일 변경은 autostash 로 지켜진다.
   충돌이면 `rebase --abort` + 충돌 파일 로그, 아무것도 바뀌지 않았다고 알림.
3. 성공하면 프로파일 콤보 · 오른쪽 리스트 다시 읽기. **마야 셸프에는 손대지 않는다** — 적용은 `Load into Maya` 로만.

### 8-4. 처음 쓰는 PC

- `Settings` 에 Remote URL 을 넣고 `Clone` → `git clone -b <branch> <url> <repo_dir>` (폴더가 비어야 함).
  원격 브랜치가 없으면(빈 저장소) `git clone <url>` 후 `git checkout -B <branch>`.
- URL 없이 `Init` → `git init` + `checkout -B main` + `.gitignore`(`*.tmp_snapshot/`, `__pycache__/`) + `profiles/.gitkeep`.
  나중에 URL 을 넣으면 `remote add origin <url>` (이미 있으면 `set-url`).
- **클론 실패를 로컬 Init 으로 조용히 바꾸지 않는다** (A00210 과 같은 정책).

### 8-5. ★ A00210 `git_sync.py` 를 그대로 복사하지 말 것

그 파일은 `text=True` 로 읽는다 → **로케일(cp949)로 디코딩** → 커밋 제목에 한글(프로파일 이름이 한글일 수 있다)이 있으면
리더 스레드에서 `UnicodeDecodeError` 가 나고 **출력이 조용히 None** 이 된다(메모 `release-install-scripts`).
여기서는 처음부터 `encoding="utf-8", errors="replace"`. (A00210 쪽 수정은 이 작업 범위 밖 — 보고만.)

---

## 9. 다른 PC 로 옮길 때 깨지는 것 (R12)

### 9-1. 경로 토큰

| 토큰 | 저장할 때 값 (이 PC) | 불러올 때 값 (그 PC) |
|------|----------------------|----------------------|
| `{{JUN_ALL}}` | 이 툴이 들어 있는 `JUN_All`(dev) 또는 저장소 루트(릴리즈) = `launch.ROOT` | 그 PC 의 `launch.ROOT` |
| `{{MAYA_APP}}` | `internalVar(userAppDir)` (`.../Documents/maya/`) | 그 PC 의 값 |

- JUN 툴 셸프 버튼의 `ROOT = r"..."` 가 `{{JUN_ALL}}` 이 되어, **다른 PC 에서도 자기 JUN_All 을 가리킨다.**
- 비교는 대소문자 무시, `\` · `\\`(MEL 문자열 안 이스케이프) · `/` 세 표기를 다 찾는다. 치환할 때는 원래 표기를 지킨다
  (`/` 로 쓰여 있던 곳엔 `/`, `\\` 로 쓰여 있던 곳엔 `\\`).
- 더 긴 경로 토큰부터 치환한다(JUN_ALL 이 MAYA_APP 안에 있을 수도 있음).
- 그 밖의 경로는 `Settings > Path remap` (from → to) 로 불러올 때만 치환. 프로파일 파일은 바꾸지 않는다.

### 9-2. 아이콘 동봉

저장할 때 각 `-image*` 값:

| 값 | 처리 |
|----|------|
| 이름만 (`DOOTOOL_icon.png`) | 사용자 아이콘 폴더(`userBitmapsDir`)에 그 파일이 있으면 **동봉**, 없으면(마야 내장 · 플러그인 아이콘) 그대로 둔다 |
| 절대 경로이고 파일이 있음 | **동봉** + 셸프 텍스트의 값을 파일 이름만으로 (`rewrite_images`) |
| 절대 경로인데 파일이 없음 | 그대로 두고 경고 로그 (이미 깨진 아이콘, 2-6) |
| `{{JUN_ALL}}` 아래 (JUN 툴 아이콘) | 동봉하지 않는다 — 토큰으로 충분 |

`:/` 로 시작하는 값(마야 Qt 리소스)은 건드리지 않는다. 동봉 크기 상한 = 아이콘 하나 2 MB (넘으면 경고 + 건너뜀).

불러올 때 `install_icons` 로 사용자 아이콘 폴더에 복사 → 이름만 쓴 `-image` 가 XBMLANGPATH 로 찾아진다.

### 9-3. 없는 플러그인 · 스크립트

셸프 버튼이 부르는 플러그인 · 스크립트가 그 PC 에 없으면 버튼은 생기지만 누르면 실패한다. 툴은 이것을 고치지 않는다 —
문서(사용법)에 "셸프는 버튼만 옮긴다, 버튼이 부르는 툴은 그 PC 에 설치돼 있어야 한다" 로 적는다.

---

## 10. 단계별 작업

| 단계 | 내용 | 완료 기준 |
|------|------|-----------|
| **P0** | 마야 2024 GUI 탐침 (부록 13-1) — `saveShelf` 확장자 · 게으른 로드 탭의 자식 수 · 제자리 다시 채우기 · `loadNewShelf` 직후 버튼 생성 · 재시작 후 유지 | 13-1 표의 5 문항 답을 이 문서 0장(구현 결과)에 기록. 하나라도 예상과 다르면 3-2 / 6-6 을 고치고 시작 |
| **P1** | `settings.py` · `profile_store.py` · `mel_shelf.py` + 시험 | `test_profile_store` · `test_mel_shelf` 통과 (11-1) |
| **P2** | `git_repo.py` + 시험 (임시 bare 저장소) | `test_git_repo` 통과, 한글 프로파일 이름 커밋 포함 |
| **P3** | `shelf_ops.py` + `fake_backend.py` + `maya_shelf.py` | `test_shelf_ops` 통과. `maya_shelf` 는 P0 결과대로 |
| **P4** | UI (`main_window` · `shelf_list` · `dialogs`) | `test_ui_offscreen` 통과, 오프스크린 창 크기 보고(메모 offscreen-size-needs-theme: 테마 입힌 뒤 잰다) |
| **P5** | `launch.py` · `__init__.py` · `__dragDrop_A00009.py` · 아이콘 svg/png · `version.py` · `CHANGELOG.md` | 드롭 파일 importlib 시험(구분선 섞인 대역 셸프, 메모) 통과 · 아이콘 256 / 32 px 눈 확인 |
| **P6** | 문서 · 기록 — `docs/A00009_JUN_Tools_Loader.md`(사용법: 처음 PC 설정 → 저장 → Push → 다른 PC Pull → Load), WORKLOG, 메모, 루트 README 행(푸시 때), 포트폴리오 EN/KR(메모 update-portfolio-on-tool-work) | 사용자 GUI 확인(11-3 S1~S10) 대기로 보고 |

P1 · P2 는 서로 독립이라 같이 해도 된다. P3 은 P0 결과가 필요하다.

---

## 11. 시험 계획

### 11-1. 순수 (아무 파이썬, mayapy 도 가능)

| # | 파일 | 내용 |
|---|------|------|
| S-P1 | profile_store | 이름 검사: 빈칸 · `a/b` · `CON` · `default` · `Name.` · 65 자 · 중복(`anim` vs `Anim`) 거부, 한글 이름 허용 |
| S-P2 | profile_store | create → rename(대소문자만 `anim`→`Anim` 포함) → delete, 폴더 · json name 일치 |
| S-P3 | profile_store | write_snapshot 교체: 이전 셸프 파일이 남지 않음, created 유지 · updated 갱신 |
| S-P4 | profile_store | write_snapshot 중간 실패(쓰기 금지 파일 대역) → 기존 내용 그대로, .tmp_snapshot 없음 |
| S-P5 | profile_store | diff_snapshot added / updated / removed |
| M1 | mel_shelf | 13-2 픽스처: buttons · separators · labels · images 개수 정확 |
| M2 | mel_shelf | `\"` 가 든 `-command` 를 지나도 다음 버튼 파싱 정상 |
| M3 | mel_shelf | `-command` 안에 `shelfButton` 글자 → 버튼 수 안 늘어남 |
| M4 | mel_shelf | tokenize: `C:/x/JUN_All` · `C:\\x\\JUN_All` · `c:/X/jun_all` 세 표기 → `{{JUN_ALL}}`, detokenize 로 원래 표기 복원 |
| M5 | mel_shelf | `C:/x/JUN_All2` 는 `C:/x/JUN_All` 토큰에 걸리지 않음(경계 검사) |
| M6 | mel_shelf | rewrite_images: 절대 경로 → 파일 이름, `:/` 리소스 그대로 |
| M7 | mel_shelf | proc_name_matches: 다른 셸프 파일 거부 |

### 11-2. git (순수, 임시 폴더)

| # | 내용 |
|---|------|
| G1 | bare 원격 + 클론 A · B. A 에서 프로파일 저장 → Push → B Pull → 같은 파일 |
| G2 | A · B 가 **다른** 프로파일을 바꿔 둘 다 Push → 두 번째는 rebase 후 성공(8-2 의 5 · 6) |
| G3 | A · B 가 **같은** 셸프 파일을 다르게 바꿈 → 두 번째 Push 는 충돌 메시지 + `rebase --abort` → `git status` 가 rebase 중이 아님 |
| G4 | 저장소 루트에 `profiles/` 밖 파일 변경 → Push 커밋에 안 들어감 |
| G5 | 프로파일 이름 `애니_메인` → 커밋 · Push · 로그 출력이 깨지지 않음(UnicodeDecodeError 없음) |
| G6 | 원격 URL 잘못 → Clone 실패 메시지, 로컬 저장소 생기지 않음 |
| G7 | git 신원 없음(`-c` 로 빈 신원 흉내 또는 임시 HOME) → 안내 메시지, 커밋 안 됨 |
| G8 | 프로파일 Delete → Push → B Pull 하면 B 에서도 폴더 없음 |

### 11-3. 셸프 순서 (fake backend) · 오프스크린 UI

| # | 내용 |
|---|------|
| O1 | 로드 안 된 탭(자식 0, 파일 있음) 저장 → 파일 내용이 저장됨(빈 셸프 아님) |
| O2 | 로드 안 됨 + 사용자 파일 없음 + 공장 파일 있음 → 공장 파일 |
| O3 | plan_load: 있는 이름 = overwrite, 없는 이름 = create, order 순 |
| O4 | 아이콘: 같은 내용이면 복사 안 함, 다른 내용이면 `_JTL1` 이름 + 셸프 텍스트도 그 이름 |
| O5 | 토큰 값이 없으면 missing 경고, 다른 셸프는 계속 |
| U1 | 창: 왼쪽 리스트 = 대역 탭 순서, `(not opened yet)` 표시 |
| U2 | Default 선택 → Save / Rename / Delete 비활성 |
| U3 | 체크 2 개 Save → 확인창 대역이 Save → profile.json 셸프 2 개 |
| U4 | Load: overwrite 1 + create 1, 대역 답 = Overwrite / Cancel → 1 overwritten, 1 skipped 로그 |
| U5 | `Apply to the remaining shelves`: overwrite 3 개 중 첫 답에 체크 → 두 번째부터 안 묻는다, create 는 따로 묻는다 |
| U6 | Esc = Cancel |
| U7 | All 체크박스 3 상태 |

다이얼로그는 `MainWindow.ask_shelf_action = <대역 함수>` 처럼 **메서드 하나로 묶어** 시험에서 바꿔 끼운다(실제 QMessageBox 를 시험에서 띄우지 않음).

### 11-4. 사람이 하는 GUI 확인 (마야 2024 · 2023)

| # | 확인 |
|---|------|
| S1 | 드롭 → 셸프 버튼 `Loader` + 아이콘 → 클릭하면 창 |
| S2 | 리스트가 셸프 탭과 같은 순서 · 개수, 안 열어 본 탭 표시 |
| S3 | 새 프로파일 → 2 개 체크 → Save → 폴더에 `.mel` 2 개 · 아이콘 |
| S4 | 같은 마야에서 셸프 하나 버튼을 지우고 Load → Overwrite 팝업 → 원래대로 · **탭 위치 그대로** |
| S5 | 셸프 하나를 삭제(셸프 메뉴 Delete Shelf)하고 Load → Create 팝업 → 다시 생김 |
| S6 | Cancel 을 누른 셸프는 그대로 |
| S7 | 마야 재시작 → 불러온 셸프 유지 |
| S8 | Default 프로파일 Load → 공장 셸프로 (Overwrite 여러 번 · Apply to remaining) |
| S9 | Push → GitHub 에 커밋 · 다른 PC(또는 다른 폴더 클론) Pull → Load → 아이콘 · JUN 툴 버튼 동작 |
| S10 | **Maya 2023** 에서 S1 · S2 · S4 · S9 (PySide2 / Python 3.9) |

---

## 12. 열린 결정 (기본값) — 2026-12-07 사용자 확정: D1 은 아래대로, D2 ~ D8 은 기본값

| # | 결정 | 기본값 | 다른 선택 |
|---|------|--------|-----------|
| D1 | 프로파일 저장소 위치 · 원격 | **확정** `~/Documents/maya/JUN_Tools_Loader/repo` (고정) + `Open Folder` 버튼, 원격 **`https://github.com/elom1213/JUN_Tools_Loader_repo.git`** | Maya_Python 저장소 안 (Push 가 코드 저장소와 섞임 — 비추천) |
| D2 | 같은 프로파일에 다시 Save | **스냅샷 교체** (체크 안 한 셸프는 프로파일에서 빠짐, 확인창에 `Removed` 로 보임) | 합치기 (체크한 것만 추가 · 갱신) |
| D3 | 팝업 `Cancel` 의 뜻 | **그 셸프만 건너뜀** + `Apply to the remaining shelves` | Cancel = 남은 전부 중단 |
| D4 | Default 프로파일 | **실행 중인 마야의 공장 셸프 폴더를 그때 읽음** (버전마다 다름, Push 안 함) | 저장된 고정 스냅샷 |
| D5 | 새로 만든 셸프 탭 위치 | 마야 기본(맨 뒤) | 프로파일 order 대로 재배치 (optionVar 재작성 필요 — 위험) |
| D6 | 경로 토큰 | `{{JUN_ALL}}` · `{{MAYA_APP}}` + 사용자 remap 표 | 토큰 없이 remap 만 |
| D7 | 아이콘 이름 충돌 | 내용 다르면 `_JTL<n>` 새 이름 | 덮어쓰기 |
| D8 | Push/Pull 실행 | 동기 + 대기 커서 (타임아웃 120 초) | QThread |

---

## 13. 부록

### 13-1. P0 탐침 (마야 2024 스크립트 에디터 Python 탭에 붙여 넣기)

```python
import os, maya.cmds as cmds, maya.mel as mel
top = mel.eval("$tmp=$gShelfTopLevel")
tabs = cmds.shelfTabLayout(top, q=True, childArray=True) or []
n = cmds.shelfTabLayout(top, q=True, numberOfChildren=True)
print("tabs", tabs)
for i in range(1, n + 1):                                    # Q1 게으른 로드: shelfLoad 0 인 탭의 자식 수
    name = cmds.optionVar(q="shelfName%d" % i)
    kids = cmds.shelfLayout(top + "|" + name, q=True, childArray=True) or []
    print(i, name, "load=", cmds.optionVar(q="shelfLoad%d" % i), "children=", len(kids))

tmp = os.path.join(cmds.internalVar(userTmpDir=True), "jtl_probe").replace("\\", "/")
os.makedirs(tmp, exist_ok=True)
cmds.saveShelf(top + "|" + tabs[0], tmp + "/shelf_" + tabs[0])   # Q2 확장자: .mel 이 붙나, 두 번 붙나
print(os.listdir(tmp))
```

```python
# Q3 제자리 다시 채우기 - 버릴 셸프(예: 새로 만든 'JTL_Test')에서만!
import maya.cmds as cmds, maya.mel as mel
top = mel.eval("$tmp=$gShelfTopLevel")
mel.eval('addNewShelfTab "JTL_Test"')
lay = top + "|JTL_Test"
cmds.setParent(lay)
cmds.shelfButton(label="A", command="print('A')", image1="pythonFamily.png")
path = cmds.internalVar(userTmpDir=True).replace("\\", "/") + "jtl_probe/shelf_JTL_Test.mel"
open(path, "w").write('global proc shelf_JTL_Test () {\n    shelfButton -label "B" -image1 "commandButton.png" -command "print(\\"B\\")" -sourceType "python";\n}\n')
for c in cmds.shelfLayout(lay, q=True, childArray=True) or []:
    cmds.deleteUI(c)
cmds.setParent(lay)
mel.eval('source "%s"; shelf_JTL_Test();' % path)
print([cmds.shelfButton(c, q=True, label=True) for c in cmds.shelfLayout(lay, q=True, childArray=True)])   # ['B'] 기대, 탭 위치 그대로?
```

| Q | 질문 | 기대 | 결과 |
|---|------|------|------|
| Q1 | 안 열어 본 탭의 `childArray` | 0 (shelfLoad 0) | |
| Q2 | `saveShelf(x, ".../shelf_X")` 의 파일 이름 | `shelf_X.mel` | |
| Q3 | 제자리 다시 채우기 후 버튼 · 탭 위치 | `['B']`, 위치 그대로 | |
| Q4 | `loadNewShelf "<tmp>/shelf_JTL_New.mel"` 직후 버튼이 보이나 (게으른 로드로 비어 있지 않나) | 보임 | |
| Q5 | Q3 · Q4 후 `saveShelf` → 마야 재시작 → 유지 | 유지 | |

탐침 뒤 `JTL_Test` · `JTL_New` 셸프는 셸프 메뉴 Delete Shelf 로 지운다.

### 13-2. 실제 셸프 파일 형태 (이 PC, `shelf_JUN_01_Def_01.mel` 앞부분)

```mel
global proc shelf_JUN_01_Def_01 () {
    global string $gBuffStr;
    global string $gBuffStr0;
    global string $gBuffStr1;


    shelfButton
        -enableCommandRepeat 1
        ...
        -annotation "DOOTOOL_renameTool" 
        -imageOverlayLabel "ReN" 
        -image "DOOTOOL_icon.png" 
        -image1 "DOOTOOL_icon.png" 
        -style "iconOnly" 
        -command "from DOOTOOL_PY_TOOL_Rename import *; DOOTOOL_PY_TOOL_Rename ( \"DOOTOOL_winName_rename\" ); " 
        -sourceType "python" 
        ...
    ;
```

`shelf_Custom.mel` (버튼 51 개)에는 `-image "C:/Users/admin/Documents/maya/2022/prefs/icons/JUN_ICON_CUBE.jpg"` 같은
**다른 PC 의 절대 경로**가 여러 개 있다 — 9-2 의 시험 픽스처로 이 형태를 쓴다(실제 파일을 저장소에 복사하지 말고, 필요한 줄만 흉내 낸 픽스처).
