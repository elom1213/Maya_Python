---
title: A00009_JUN_Tools_Loader 사용법 - 셸프 프로파일 저장 · 불러오기 · Push/Pull
aliases: [JUN_Tools_Loader, A00009, 툴 로더, 셸프 로더]
tags: [tool, maya-python, shelf, git, profile]
updated: 2026-12-07
---

# A00009_JUN_Tools_Loader

**이 PC 마야의 셸프를 프로파일로 저장하고, 다른 PC 에서 그 프로파일을 불러와 같은 셸프를 쓰게** 하는 툴.
프로파일은 git 저장소에 두고 툴 안의 `Pull` / `Push` 로 PC 사이에 옮긴다.
in-Maya PySide 툴(arch B), **Maya 2023 이상**. 계획 · 진단은 [`plans/A00009_JUN_Tools_Loader_plan.md`](plans/A00009_JUN_Tools_Loader_plan.md).

- 버전: v01.01 (2026-12-07)
- 프로파일 저장소(고정): `~/Documents/maya/JUN_Tools_Loader/repo`
- 원격(기본값): `https://github.com/elom1213/JUN_Tools_Loader_repo.git`

---

## 1. 설치

`JUN_All/tools/A00009_JUN_Tools_Loader/__dragDrop_A00009.py` 를 마야 뷰포트로 드래그&드롭 → 지금 보이는 셸프에 `Loader` 버튼이 생긴다.
버튼을 누르면 창이 열린다. (원하는 셸프 — 예: Custom — 를 먼저 선택해 두고 드롭.)

## 2. 화면

```
Profile [ Default (Maya 2024) v ] [New] [Rename] [Delete]
┌ Maya Shelves (this PC)  [x] All ┐ ┌ Profile Shelves      [x] All ┐
│ [x] Custom   (51 button(s))     │ │ [x] Custom (51 button(s), overwrite) │
│ [ ] Rigging  (?, not opened yet)│ │ [x] JUN_02 (8 button(s), new)        │
│ [Refresh]                       │ │                                      │
│ [Save to Profile]               │ │ [Load into Maya]                     │
└─────────────────────────────────┘ └──────────────────────────────────────┘
Repository  C:/Users/<you>/Documents/maya/JUN_Tools_Loader/repo
            (main)  2 local change(s)
            [Pull] [Push]                     [Open Folder] [Settings...]
[log]
```

- 체크박스: Shift / Ctrl 로 여러 행을 고른 뒤 그중 하나를 체크하면 고른 행 전부가 바뀐다. `Space` = 뒤집기. `All` = 전부 체크 / 해제.
- `not opened yet` = 이번 마야 세션에서 한 번도 안 연 탭. 마야는 탭을 처음 열 때 버튼을 만든다 — 저장할 때 툴이 먼저 만들어 준다.

## 3. 저장 (이 PC → 프로파일)

1. `New` 로 프로파일을 만든다 (이름: 영문 · 한글 · 숫자 가능, `\ / : * ? " < > |` 불가, `Default` 불가).
2. 왼쪽에서 저장할 셸프를 체크 → `Save to Profile`.
3. **저장 = 그 프로파일의 셸프를 체크한 것으로 교체**한다. 이미 셸프가 있는 프로파일이면 확인창에
   `New` / `Updated` / `Removed`(이번에 체크 안 해서 프로파일에서 빠질 셸프)가 보인다.

저장할 때 하는 일:
- 셸프를 마야가 쓰는 `.mel` 그대로 저장 (구분선 · 우클릭 메뉴 · 더블클릭 명령 포함).
- 아이콘: 절대 경로 아이콘과 사용자 아이콘 폴더(`prefs/icons`)의 아이콘을 프로파일 `icons/` 에 **동봉**. 마야 내장 아이콘은 그대로.
  다른 PC 의 경로를 가리키는 아이콘은 **같은 파일 이름을 이 PC 의 `prefs/icons` 에서 찾아** 동봉한다(v01.01).
  그래도 없으면 로그에 `Icon not found, kept as is` 로 알린다.
- **`icons/` 에 없는 아이콘도 정상일 수 있다**: JUN 툴 아이콘은 동봉하지 않고 `{{JUN_ALL}}` 경로로 저장하며(그 PC 의 JUN_All 폴더 아이콘을 씀),
  `commandButton.png` 같은 마야 내장 아이콘은 어느 PC 에나 있다.
- JUN 툴 경로(`.../JUN_All`)는 `{{JUN_ALL}}` 로 바꿔 저장 → 다른 PC 에서는 그 PC 의 JUN_All 로 바뀐다.

## 4. 불러오기 (프로파일 → 이 PC)

1. 콤보에서 프로파일을 고른다. 오른쪽에 그 프로파일의 셸프가 보인다(`overwrite` = 마야에 같은 이름이 있음, `new` = 없음).
2. 불러올 셸프를 체크 → `Load into Maya`.
3. 셸프마다 팝업:
   - 있는 셸프 → **`Overwrite`** / `Cancel` — 덮어쓰면 그 탭의 버튼이 프로파일 것으로 바뀐다(**탭 위치는 그대로**).
   - 없는 셸프 → **`Create`** / `Cancel` — 새 탭이 맨 뒤에 생긴다.
   - `Cancel` = 그 셸프만 건너뛰고 다음 셸프를 묻는다. 셸프가 여럿이면 `Apply to the remaining shelves` 를 체크해 같은 종류에 같은 답을 쓸 수 있다.
4. 불러온 셸프는 사용자 셸프 폴더에도 저장되어 마야를 다시 켜도 유지된다.

**Default (Maya 2024)** = 지금 실행 중인 마야의 공장(기본) 셸프. 읽기 전용(저장 · 이름 변경 · 삭제 불가)이고,
처음에는 지금 마야에 있는 셸프만 체크돼 있다 — 기본 셸프로 되돌릴 때 쓴다.

> 셸프는 **버튼만** 옮긴다. 버튼이 부르는 스크립트 · 플러그인은 그 PC 에 설치돼 있어야 한다.

## 5. Pull / Push (PC 사이 이동)

| 버튼 | 하는 일 |
|------|---------|
| `Pull` | 다른 PC 가 올린 프로파일을 받는다. **마야 셸프는 바꾸지 않는다** — 적용은 `Load into Maya` 로 |
| `Push` | `profiles/` 폴더만 커밋해서 올린다 (저장소의 다른 파일은 넣지 않는다) |
| `Open Folder` | 프로파일 저장소 폴더를 탐색기로 연다 |
| `Settings...` | Remote URL · Branch · Path remap, 저장소가 없을 때 `Clone` / `Init` |

- **처음 쓰는 PC**: `Pull` 이나 `Push` 를 누르면 "저장소가 없다, 클론할까" 를 묻는다 → `Clone`. (폴더가 비어 있어야 한다.)
- 두 PC 가 **같은 셸프 파일**을 따로 바꾸고 둘 다 Push 하면 두 번째는 `Conflict with the remote in: ...` 로 멈춘다(아무것도 바뀌지 않음).
  그 PC 에서 `Pull` 할 수 없으면 바뀐 프로파일 폴더를 비켜 두고 Pull 후 다시 저장한다.
- git 이름 / 이메일이 없는 PC 는 Push 때 설정 방법을 로그로 알려 준다 (`git config --global user.name ...`).

## 6. Path remap

다른 PC 에서 경로가 다른 폴더가 있으면 `Settings > Path remap` 에 `From` / `To` 를 적는다 (예: `D:/OldTools` → `C:/Tools`).
불러올 때만 셸프 명령 · 아이콘 경로에 적용되고 프로파일 파일은 바뀌지 않는다.

## 7. 폴더 구조

```
~/Documents/maya/JUN_Tools_Loader/
├── settings.json                     ← 이 PC 설정 (git 밖)
└── repo/                             ← 프로파일 저장소 (원격 클론)
    └── profiles/<Profile>/
        ├── profile.json
        ├── shelves/shelf_<name>.mel
        └── icons/
```

툴 코드:

```
tools/A00009_JUN_Tools_Loader/
├── __dragDrop_A00009.py · launch.py · __init__.py · CHANGELOG.md
├── icon/A00009_JUN_Tools_Loader.svg / .png
├── app/config/version.py
├── app/core/  settings · profile_store · mel_shelf · git_repo · shelf_ops (순수) · maya_shelf (마야 호출)
├── app/ui/    main_window · shelf_list · dialogs
└── tests/     test_core_pure · test_git_repo · test_dragdrop (python) · test_ui_offscreen (mayapy)
```
