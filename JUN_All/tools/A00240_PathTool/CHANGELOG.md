# Changelog — A00240_PathTool

All notable changes to this tool are documented here.

## [01.44] - 2026-12-14

- **[기능] `Copy Names` 탭 → `Copy Folders` 탭, Structure `Same as source` 추가** (사용자 요청).
  - 증상: `Content\JUN` 아래 폴더를 전부 체크해 다른 곳에 만들었더니 일부만 생겼다. 평면(Flat)에서는 모든 폴더가 목적지 **바로 아래**
    생기므로 여러 폴더 안의 같은 이름(`Animation` x3 · `Blueprint` x3 · `Material` · `Rig` · `Texture` x2)은 `duplicate` 가 되고
    **첫 폴더 하나만** 목적지 바로 아래 만들어졌다(22 개 중 7 개 누락, 구조도 사라짐).
  - `Keep hierarchy` 체크박스 → **`Structure` 콤보** 3 가지:
    - `Flat` (기본, 예전 그대로) : `<목적지>\<새 이름>`
    - `Keep hierarchy` (예전 체크박스) : 체크한 폴더끼리의 위치 관계 유지, 기준 = 체크한 폴더 부모들의 공통 조상
    - **`Same as source`** (신규) : 기준 = **트리 루트**. 체크한 폴더마다 `<목적지>\<루트 아래 상대 경로>` — 전부 체크하면 원본과 같은 구조.
      무엇을 체크했느냐에 따라 기준이 바뀌지 않는다(깊은 폴더 하나만 체크해도 제자리에). 루트 자신을 체크한 행은 목적지 폴더 자신.
      사이에 낀 체크 안 한 폴더는 원래 이름으로 함께 만들고, Rules 는 체크한 폴더에만.
  - **Flat 에서 이름이 겹칠 때의 안전장치** : 요약 줄이 경고색으로 `N duplicate name(s): use Structure 'Same as source'`,
    duplicate 행의 설명도 같은 안내. `Create Folders` 를 누르면 먼저 묻는다 — `Same as Source`(구조를 바꿔 만들기, 기본) /
    `Create Flat`(예전처럼) / `Cancel`.
  - 탭 이름 `Copy Names` → **`Copy Folders`** (이름만이 아니라 폴더 구조를 만든다). 로그 창 제목도. 파일 이름(`name_copy*.py`)은 그대로.
  - 코어 `name_copy.plan(..., structure=, root=)` — `keep_hierarchy=` 옛 호출은 그대로 동작. 공용 fileTree 에 `root_path()` 추가.
  - 검증: 실제 `Content\JUN`(읽기만) + 임시 목적지 28/28 — Flat 재현(15 ready / 7 duplicate) · Same as source 22 ready →
    만든 트리 == 원본 트리 · 다시 돌리면 전부 exists · 깊은 폴더 하나 · 규칙 · 옛 호출 호환 · 오프스크린 GUI(경고 · 묻기 3 갈래). **GUI 확인 아직.**

## [01.43] - 2026-12-13

- **[기능] ShortCut — Add Path 다이얼로그에 `Paste` 버튼** (사용자 요청). `Create > Path` 로 버튼을 만들 때 Path 줄 `Browse...` 옆의 `Paste` 를 누르면
  클립보드 텍스트를 Path 칸에 붙여넣는다.
  - 여러 줄이면 비지 않은 첫 줄. 탐색기 `경로로 복사`(Ctrl+Shift+C)가 붙이는 앞뒤 `"` 와 공백은 떼고 `normpath`. Copy Names 탭 Destination 의 `Paste` 와 같은 규칙.
  - 클립보드가 비어 있으면 `Clipboard is empty.` 안내만 하고 칸은 그대로.

## [01.42] - 2026-12-13

- **[UI] Copy Names — Path Tree 를 끝까지 좁힐 수 있다** (사용자 요청). Path Tree 와 Preview 사이 선을 왼쪽으로 끌면 트리가 일정 폭에서 멈췄다.
  - 원인: `QSplitter` 는 위젯의 `minimumSizeHint` 아래로 줄이지 않는데, 트리 위 컨트롤 줄(경로 · Depth · Filter …) 때문에 그 값이 834px 였다.
  - 수정: 트리에 최소 폭을 명시로 1px 로 건다(0 은 "지정 안 함" 이라 hint 로 돌아간다) + `setChildrenCollapsible(False)`(완전히 접혀 사라지지 않게).
    그보다 좁아지면 트리 내용은 제 폭으로 그려진 채 **오른쪽부터 잘려 Preview 가 덮는** 모양이 된다. 다시 끌면 그대로 돌아온다.
  - 검증: 오프스크린 — 끝까지 끌기 `[1, 747]` · 5px · 다시 넓히기 정상, 기존 GUI 시험 10/10. **GUI 확인 아직.**

## [01.41] - 2026-12-13

- **[기능] `Copy Names` 탭 추가** (사용자 요청). 트리에서 **체크한 폴더들의 이름**으로 원하는 목적지에 **빈 폴더**를 만든다 — 파일은 복사하지 않는다.
  - 좌: 체크 트리(공용 `JUN_mod_fileTree_qt_v01(checkable_folders=True)`, Junction `Tree...` 팝업과 같은 것). 처음 열면 Tree 탭의 경로로 시작.
  - 우: 미리보기 표 `Source | New folder | Status` — 넣은 글자는 초록(A00330 Insert 미리보기와 같은 모양), 더블클릭 = 원본 폴더 열기.
  - **Rules** — A00330_NamingTool Quick Rename 과 같은 규칙, 늘 **Replace → Trim → Insert** 순서:
    - Replace : Search → Replace (글자 그대로, 전부, `Match case`)
    - Trim : `Front n` / `Rear n` 글자 삭제, `-1 Front` · `-1 Rear` 버튼으로 한 글자씩
    - Insert : Text + Position (`0` 맨 앞 · `3` 앞 3 글자 뒤 · `-1` 맨 끝 · `-4` 뒤 3 글자 앞, 이름 밖이면 끝/앞에 붙임 — A00330 `insert_ops` 와 같은 규칙)
    - `Reset Rules`
  - **Destination** : Browse... · Paste · Open. 없는 목적지는 함께 만든다.
  - **Keep hierarchy** : 끄면(기본) 체크한 폴더마다 `<목적지>\<새 이름>`. 켜면 체크한 폴더끼리의 위치 관계를 유지 — 기준은 체크한 폴더 부모들의 공통 조상,
    체크한 폴더는 (바뀐) 위 폴더 안에, 사이에 낀 체크 안 한 폴더는 원래 이름 그대로.
  - 상태: `ready` · `exists`(있으면 건드리지 않음) · `duplicate`(두 폴더가 같은 경로) · `invalid name`(Windows 금지 글자 `<>:"/\|?*` · 끝 공백/점 · 예약 이름) · `empty name` · `no destination`.
    `Create Folders` 는 `ready` 행만 만든다. 로그창 별도.
  - 로직 `app/core/name_copy.py`(UI 비의존), UI `app/ui/name_copy_tab.py`. Tree 탭처럼 바꾼 창 크기를 탭을 오가도 기억한다.
  - 검증: 코어 21/21(규칙 · flat / hierarchy 경로 · 중복 · 금지 이름 · 실제 생성 · 원본 무변경) · 오프스크린 GUI 10/10(탭 · 트리 경로 시드 · 체크 → 미리보기 · 초록 표시 · Create → `Model_v2` `Motion_v2` · exists 전환 · Reset). **GUI 확인 아직.**

## [01.40] - 2026-12-09

- **[버그] Junction > `Tree...` 팝업에서 체크박스 하나에 범위가 통째로 체크되던 것** (사용자 요청으로 확인 — A00210 File Date 와 같은 증상).
  폴더 `a` 를 고르고 체크한 뒤 다른 폴더 `r` 의 체크박스를 누르는 동안 마우스가 1~2px 움직이면 `a` ~ `r` 이 전부 체크됐다.
  - 확인: 수정 전 공용 동작을 끼워 이 팝업에서 그대로 재현(18개 전부 체크, `Checked: 18`) → 지금은 `a` · `r` 만(`Checked: 2`).
  - 원인 · 수정은 공용 `Framework/qt/MOD_checkTree_qt_v01`(체크박스를 누르는 동안의 마우스 이동을 먹는다). **이 툴의 코드는 바뀌지 않았다.**
  - 이 툴에서 체크박스가 있는 곳은 이 팝업뿐이다 — Tree 탭 · Sources / Create In 리스트 · Junctions 표에는 체크박스가 없어 해당 없음.
  - 시험 `Framework/tests/test_check_drag.py` 22/22. **GUI 확인 아직.**

## [01.39] - 2026-12-08

- **[UI] Tree 탭에서 바꾼 창 크기가 유지된다** (사용자 요청). Tree 탭에서 창 크기를 바꾸고 다른 탭을 봤다가 돌아오면,
  전에는 창이 Tree 탭의 기본 높이로 되돌아갔다. 이제 **Tree 에서 마지막으로 쓴 크기(가로 · 세로)** 로 돌아온다.
  - 원인: 탭을 바꿀 때마다 공용 `tabFit` 이 창 높이를 현재 페이지에 다시 맞춘다(v01.31). 트리는 정해진 높이가 없어 사용자가 늘려 쓰는데 그 높이가 지워졌다.
  - 탭을 떠날 때 창 크기가 들어왔을 때와 다르면(= 사용자가 바꿨다) 그 크기를 적고(`_on_tab_changed`), 돌아와 `tabFit` 이 맞춘 직후 그 크기로 되돌린다(`_on_tab_fitted`).
    다른 탭에서 바꾼 폭은 Tree 크기를 덮지 않는다. ShortCut · Junction 은 예전대로 자동 높이.
  - 창을 닫으면 잊는다(실행 중에만 기억). Shrink / 펴기는 그대로.
  - 검증: 오프스크린 9/9 — Tree 700 x 520 → ShortCut(자기 높이) → Tree = 700 x 520, 두 탭을 거쳐도 · 다른 탭에서 크기를 바꿔도 · Shrink 왕복 뒤에도 유지,
    Tree 에서 다시 바꾸면 새 크기, 손대지 않은 탭은 예전과 같은 크기. **GUI 확인 아직.**

## [01.38] - 2026-12-02

- **[UI] 줄인 창 크기를 기억한다** (사용자 요청). Shrink 한 뒤 창 가장자리를 끌어 크기를 바꾸고 펴었다가 다시 Shrink 하면,
  전에는 늘 처음 크기(272 x 155)로 줄었다. 이제 **마지막으로 쓴 줄인 크기**로 줄인다.
  - 줄어든 동안의 `resizeEvent` 가 크기를 기억하고(Shrink 전환 중의 크기 변화는 `_shrink_switching` 으로 제외), 펴기 직전 · 닫을 때 `data/ui_state.json` 의 `shrunk_size` 에 저장 — 다시 켜도 그대로.
  - 펼 때는 예전처럼 줄이기 전 크기. 같은 수정을 A00240 · A00210 · A00220 과 JUN_Memo · JUN_DeathCalendar · JUN_Library 에 함께.
  - 검증: 오프스크린 — 처음 272 x 155 → 300 x 200 으로 바꿈 → 펴면 원래 크기 → 다시 Shrink = 300 x 200 → 줄인 채 닫기 → 새 창도 그 크기(세 툴 24/24).
    기존 애니메이션 검증도 그대로. **GUI 확인 아직.**

## [01.37] - 2026-12-02

- **[UI] Path Search — 그래프가 바뀌어도 탐색이 끊기지 않는다.** 사용자 요청: 그래프 전체가 바뀌는 순간 탐색이 멈춘 것처럼 보임 →
  깊이 1 경로 중 탐색하지 않는 것 하나(또는 일부)만 바꿔서 전체 모양을 바꾸면 되는지 진단 후 반영.
  - **진단**: "그 순간 아무 탐색도 안 지나는 깊이 1 가지" 는 23% 의 순간에만 있고, 바꾸는 1.3초 내내 빈 경우는 11% — DFS 가 막다른 가지를 돌며
    여러 가지를 건드리기 때문. 빈 가지를 기다리는 방식은 교체가 드물다.
  - **해결 — 은퇴(retire)**: 바꿀 가지를 정한 순간부터 새로 출발하는 탐색은 그 가지를 빼고 계획 → 이미 지나던 탐색이 흔적까지 끝나면(가장 빨리 끝나는 가지를 고름)
    잎부터 0.6초에 사라지고 → 같은 자리에 새 가지가 0.7초에 자라며 나머지 노드는 새 배치로 미끄러짐 → 다 자라면 탐색 대상.
    탐색 계획이 바뀌는 가지를 처음부터 피하므로 **구조상 끊기지 않는다.** 교체는 약 3.5초마다 하나(60초에 14 ~ 20번), 바퀴 끝 전체 페이드는 없앴다.
  - 구조: 바퀴마다 새로 만들던 `Scene` → 시각 순으로 Run · 가지 교체를 앞으로 6초분 계획하고 지난 것은 버리는 `World`. 같은 seed 면 언제 물어도 같은 그림
    (1시간을 한 번에 건너뛴 계획 = 0.5초씩 나눈 계획).
- **[UI] 노드 크기 2 배** (드라이브 · 폴더 · 파일 · 별, 상수 `NODE_SCALE`). 잎이 몰린 곳에선 노드끼리 맞닿는다.
- 검증: 150 시드 x 60초 — 탐색 중인 노드가 사라지거나 덜 자란 경우 **0** · 노드 수 늘 24 ~ 36 · 탐색기 0 인 순간 3.8% · 오프스크린 19/19 (되감기 결정성 ·
  1시간 뒤 메모리 정리 포함) · 교체 전후 12 시각 캡처 · 프레임당 약 5 ms. **GUI 확인 아직.**

## [01.36] - 2026-12-02

- **[UI] Path Search — 탐색 3 갈래 동시.** 사용자 튜닝 요청: 한 번에 경로 하나만 탐색하던 것을 **갈래 3 개**로.
  - 한꺼번에 시작하지 않고 **0.5 ~ 1 초 간격**으로 엇갈려 출발. 각 갈래는 목표를 찾으면(별 · 퍼지는 링 · 금색 경로 · 경로 위 빛 한 번)
    곧바로 루트에서 다음 목표를 찾으러 간다 — 앞 탐색의 흔적이 사라지는 동안 다음 탐색이 이미 달린다(쉬지 않는 화면).
  - 갈래마다 색이 다르다: **청록 · 보라 · 민트**(막다른 가지는 각자의 어두운 색으로 식음), 발견 경로는 모두 금색.
    같은 순간 두 갈래가 같은 목표를 노리지 않는다. 갈래마다 자식 순서를 섞어 들어가는 길도 다르다.
  - 그래프 모양은 그대로 **바퀴마다 바뀐다** — 한 바퀴 5.6 → **9초**(① 자라남 0.7초 · 탐색 · 마지막 0.7초 페이드), 바퀴당 탐색 6 ~ 9 번.
  - 장면은 여전히 시각 하나로 계산(`Scene.runs` = 갈래별 `Run` 목록을 미리 계획). 시간 단위를 바퀴 진행값에서 **초**로 바꿨다.
- 검증: 400 시드 — 갈래 출발 간격 0.50 ~ 1.00초 · 같은 목표 겹침 0 · 탐색기가 하나도 없는 순간 3%(셋 다 발견/머무름일 때, 그때도 경로 위 빛이 흐름) ·
  오프스크린 18/18 그대로 · 한 바퀴 12 시각 캡처. **GUI 확인 아직.**

## [01.35] - 2026-12-02

- **[UI] 새 Shrink 애니메이션 "Path Search".** JUN_Memo · JUN_DeathCalendar 처럼 꽉 채운 장면으로 — 계획서
  `docs/plans/A00240_PathTool_shrink_search_anim_plan.md` (8장 전부 추천안 + 사용자 추가 요청 "노드 · 경로를 많이, 복잡해 보이게").
  - 짙은 남색 화면 안에 폴더 트리를 왼쪽 → 오른쪽 그래프로(노드 **24 ~ 36 개**, 깊이 5, 베지어 선 + 옅은 점선 교차선 + 떠다니는 배경 성좌).
  - 한 바퀴 5.6초: ① 선이 자라며 노드가 튐 → ② **DFS 탐색** — 빛 알갱이가 꼬리를 끌며 선을 따라가고 지금 노드는 후광이 숨쉼,
    막다른 가지는 되돌아 나오며 식은 색 → ③ 목표가 **별 + 퍼지는 링**, 경로가 목표 → 루트로 **금색** → ④ 경로만 빛남 → ⑤ 페이드. 바퀴마다 다른 트리 · 목표.
  - 빛은 블러 없이 QPainter 만(방사형 그라데이션 후광 · 가산 합성 · 넓고 옅게 + 좁고 밝게 두 번 그린 선). 외부 에셋 없음.
- **[UI] `View > Shrink Animation`** — `Path Search`(기본) / `File Tree`(기존) 중 선택, `data/ui_state.json` 의 `shrink_anim` 에 기억.
  줄어든 중에 바꿔도 바로 이어 돈다. 고르지 않은 쪽은 멈춘 채.
- 검증: 장면 생성 1000 시드 전부 크기 · 탐색 범위 안 · 오프스크린 PySide6 18항목(메뉴 배타 · 저장/복원 · 줄이기/펴기 · 줄어든 중 교체 ·
  Pin 토글 뒤 재개 · 같은 시각 = 같은 그림 · 창 272 x 155 / 그릴 자리 172 x 133 그대로 · 최소 폭 그대로) · 막별 캡처(yellow_mid · green_mid · dark).
  PySide2 는 이 PC 에 없어 못 돌렸다. **GUI 확인 아직.**

## [01.34] - 2026-11-23

- **[UI] Tree 탭 글자 확대 / 축소.** `A00110_animTool_V02` View > Layers 와 같은 공용 기능(`Framework/qt/MOD_viewZoom_qt_v01`)을 붙였다.
  - **Ctrl + 마우스 휠**(트리 위에서) 또는 Filter 줄 끝 **`[-] 100% [+]`**(퍼센트 글자 클릭 = 100%). 글자 · 행 높이 · 들여쓰기가 함께 커진다.
  - 배율은 기억한다(QSettings `JUN/viewZoom` 의 `A00240_PathTool/tree`). **Expand 창도 같은 배율**로 열린다. 처음은 100%(지금 크기).
  - Framework `JUN_mod_fileTree_qt_v01` 에 `zoom_key` · `zoom_default` 인자(기본 끔)를 더해 A00240 만 켰다 — 같은 위젯을 쓰는 A00210 Maya 탭 · Junction `Tree...` 팝업은 그대로.
  - 시험 `Framework/tests/test_file_tree_zoom.py` 12항목(PySide6 · PySide2 모두): 끈 상태 그대로 · 버튼 자리 · 100% 시작 · 150% 에서 글자 · 행이 커짐 · Expand 같은 배율 · 기억 ·
    200% 에서 체크박스 클릭(체크 트리와 함께) · A00240 이 켜 둠. 기존 viewZoom 32 · treeExpand 19 그대로. **GUI 확인 아직.**

## [01.33] - 2026-11-20

- **[UI] Profile · Create · Color 를 하나로 접는다.** v01.32 는 셋을 따로 접었는데, 사용자 요청으로 접이식 섹션 하나
  (`Option`)에 셋을 원래 상자 모양 그대로 담았다 — 헤더 한 번에 셋이 함께 접히고 펴진다.
  상태 키는 `shortcut_settings_expanded` 하나(v01.32 의 키 3개는 더 읽지 않는다). 접으면 페이지 높이 679 → 460px(오프스크린).
  오프스크린 확인 7항목. **GUI 확인 아직.**

## [01.32] - 2026-11-20

- **[UI] ShortCut 탭의 Profile · Create · Color 를 접을 수 있다.** 세 그룹 상자를 공용 접이식 섹션
  (`JUN_mod_collapsible_qt_v01`)으로 바꿨다 — 헤더를 누르면 접히고 펴진다. 접힘 상태는 `data/ui_state.json` 에 기억되어
  다음 실행에도 그대로다(프로파일과 무관). 접거나 펴면 창 높이를 다시 맞추고, 창이 화면 높이에 걸려 있으면 접어서 생긴 자리는
  경로 버튼 목록으로 간다. 오프스크린 확인 7항목(섹션 3개 · 접으면 본문 숨김 · 상태 저장/복원 · Color Select 동작). **GUI 확인 아직.**

## [01.31] - 2026-10-29

- **[UI] 탭마다 창 높이가 자동으로 맞춰진다.** 탭(중첩 포함)을 바꾸면 창 높이가 지금 보이는 페이지에 맞게 늘거나 줄어
  스크롤 없이 다 보인다. 페이지가 모니터 작업 영역보다 길면 화면 높이에서 멈춘다. 폭은 그대로(처음 여는 크기는 예전 `fit_to_content` 그대로, 그 뒤 높이만 따라간다).
  공용 `JUN_mod_tabFit_qt_v01` — A00275 v01.38 과 같은 방식 (`docs/Framework_MOD_tabFit_qt.md`). **마야 GUI 확인 아직.**

## [01.30] - 2026-10-23
### Changed
- **Buttons follow the window width.** Narrowing the window now narrows the ShortCut buttons with it;
  a label that no longer fits is elided (`...`) and the full name moves to the first line of the tooltip.
  In v01.29 the tab page kept the widest tab's width inside one outer scroll area, so the buttons stayed
  wide and their text was cut off as the window shrank.
  - Every tab page now has **its own** scroll area (instead of one around the whole tab widget), so each
    page follows the window down to its own minimum and only then shows a horizontal scrollbar.
  - All ShortCut buttons (`_ElideButton`: path buttons and the Profile / Create / Color rows) have a small
    minimum width (40 px) instead of their label width, keep full-label size hints so a squeezed row shrinks
    evenly, and elide the label to the current width. The profile combo no longer demands its longest item.
  - Remaining floor of the ShortCut page is the `Color` row (checkbox + two buttons), about 300 px
    offscreen; below that a horizontal scrollbar appears.
- Verified offscreen (PySide6, 21 checks + the 42 v01.28/29 checks): full label when wide, elided label +
  tooltip when narrow, elided text fits, page width follows the window, squeezed rows shrink evenly, rows
  with a stretch keep full labels, hints stay full-label based, drag reorder still works. Not yet checked
  by eye in the running tool.

## [01.29] - 2026-10-23
### Changed
- **The window can be resized freely.** The tabs now sit in a scroll area, so the window is no longer
  held at the widest tab's minimum width (the Junction tab's two side-by-side lists) - drag any edge to
  make it as narrow or short as you like; when it is smaller than the content a scrollbar appears.
  Opening size is unchanged (`fit_to_content`, clipped to the monitor's work area), the same approach
  `A00210_FileManager` v01.36 uses. Shrink / Pin keep working (Shrink hides the scroll area).
- Verified offscreen (PySide6): minimum width 1004 -> 172 px, `resize(300, 400)` / `(250, 300)` stick,
  opening size fits the screen, Shrink 272 x 155 and restore. Not yet checked by eye in the running tool.

## [01.28] - 2026-10-23
### Added
- **Drag a path button to move it.** Press a path button, hold, move and release - inside its category to
  reorder, or onto another category to move it there (same rule as `Change Category`: a button with the
  same name in the target blocks the move). A thin line shows where it will land, the cursor becomes a
  closed hand, and the list auto-scrolls near the top / bottom edge. `Esc` cancels. A press that moves
  less than the drag threshold is still a plain click (opens the path). While `Color Select` is on,
  buttons only check / uncheck - no dragging. `Move Up / Move Down` and `Change Category` remain.
- Implemented with mouse events on a button subclass (`_PathButton`), not native `QDrag`; buttons are
  addressed by (category index, button index), so duplicate names cannot move the wrong one.
- Verified offscreen (PySide6, 33 checks): click vs drag threshold, reorder down / up, drop on own slot,
  cross-category move, name conflict, Esc cancel + swallowed release, Color Select off, auto-scroll,
  profile JSON saved. Not yet checked by eye in the running tool.

## [01.27] - 2026-10-23
### Fixed
- **Toggling `Pin` while shrunk stopped the file-tree animation.** Changing the window flag hides and
  re-shows the window, and the animation widget's hide stopped its timer for good. It now remembers
  that it was running and resumes on show (Shrink off still stops it). Same fix in
  `A00370_ToolLauncher` v01.14 and `A00210_FileManager` v01.38.

## [01.26] - 2026-10-23
### Changed
- **`Pin` turns light red while pinned.** The checkable `Pin` button had only its label change to
  `Pinned`; now the button itself turns **light red** (dark text) while Always on Top is on, in every
  state (hover / pressed stay in the same red family), so the pinned state is visible at a glance.
  Shared rule `Framework/qt/pin_style.py` (`apply_pin_style`), the same color in `A00240_PathTool`,
  `A00220_BackupTool` and `A00370_ToolLauncher`. Only the `:checked` colors are set, so the button's
  size and the theme look are unchanged.

## [01.25] - 2026-10-23
### Changed
- **Shrunk window is narrower: 272 x 155.** While shrunk, `Pin` now sits **under** `Shrunk`
  (the two buttons stack in a small grid) instead of to its right, and the window loses the column
  `Pin` used to take (72 px + 6 px gap: 350 -> 272). Height and the file-tree area are unchanged.
  Restoring puts `Pin` back to the right of `Shrink` on one row. Same shape as `A00370_ToolLauncher`
  v01.12 and `A00220_BackupTool` v01.20. Verified offscreen (PySide6); not yet checked by eye in the
  running tool.

## [01.24] - 2026-10-23
### Added
- **`File > Add to Start Menu`.** Creates a Start menu shortcut for this tool (`JUN Path Tool.lnk` in
  `%APPDATA%\Microsoft\Windows\Start Menu\Programs`) and tries to pin it to Start, the same as
  JUN Video Tool. The shortcut runs `pythonw.exe launch.py` (no console window; the exe itself when
  built with PyInstaller) with the tool icon and the tool's AppUserModelID, so a window started from
  the shortcut shares the taskbar button and icon with one started from a terminal. Click again after
  moving the tool folder to refresh the path. Windows 10 and 11: the shortcut always appears in the
  Start app list and search; where Windows hides the "Pin to Start" verb the dialog explains the
  one right-click to pin it by hand. The result line goes to the Junction tab's Log (the same place
  as `Help > Copy Tool Name`). Shared code: `Framework/core/shell_integration.py`.

## [01.23] - 2026-10-13
### Added
- **Junction > Create: `Tree...` on both lists.** Opens a popup with the **same tree as the Tree tab**
  (Adaptive, Depth, Show files, File Types, Expand, Refresh, Omit, Filter, right-click Reveal) - the one
  difference is a **check box on every folder**. `Add Checked to Sources` / `Add Checked to Create In`
  puts the checked folders in that list (duplicates skipped), clears the checks and closes. Files have no
  check box (a junction links a folder) and are hidden by default (Show files turns them on). The two lists
  share one popup, so the tree you built stays for the next open; the first open starts from the path typed
  in the Tree tab. Uses the shared `JUN_mod_fileTree_qt_v01` with its new `checkable_folders=True`.

## [01.22] - 2026-10-13
### Fixed
- **Junction > Create: sources with the same folder name no longer block each other.** The junction is
  named after the source folder, so in **n -> 1** (and in n -> n when two rows share a *Create In* folder)
  `D:\ProjA\Content` and `D:\ProjB\Content` both became `...\Content` and every row after the first was
  refused with *same junction path as an earlier row*. Now only the colliding rows get the parent folder
  prefixed - `ProjA_Content`, `ProjB_Content` (one more level when that still collides, `_2` as a last
  resort). Sources that do not collide keep their plain name. The same source listed twice is reported as
  *same source as an earlier row* instead of being renamed. `core/junction.unique_names()` holds the rule.

## [01.21] - 2026-10-12
### Added
- **Tree tab: junction-aware Reveal.** Right-clicking a junction (or any path that goes *through*
  a junction) now offers **Reveal in File Explorer (Junction)** - the path as shown in the tree - and
  **Reveal in File Explorer (Origin)** - the real folder the junction points to. Plain paths keep the
  single *Reveal in File Explorer*. Double-click still opens the path as shown (same as *Junction*).
  Lives in the shared `Framework/qt/path_context.py` (`origin_of`, `build_path_menu`), so the Expand
  window and the other tools using that helper get it too.

## [01.20] - 2026-10-12
### Changed
- **Tree tab moved to the shared Framework** as `JUN_mod_fileTree_qt_v01`
  (`Framework/qt/MOD_fileTree_qt_v01.py`, with `Framework/core/tree_scanner.py` and
  `Framework/core/prefetcher.py`). A00480_FileTool's new Maya tab uses the same tree to pick Maya files.
  Nothing changes in this tool: `app/ui/tree_tab.py`, `app/core/tree_scanner.py` and `app/core/prefetcher.py`
  only re-export the shared code (like `path_opener.py` already did).

## [01.19] - 2026-10-12
### Added
- **Junction tab** - `cmd /c mklink /J` from the UI, with **Create** and **Remove** sub-tabs.
  - **Create**: a *Sources* list (original folders) and a *Create In* list (folders to create the
    junctions in). Fill them with **Add...**, **Paste** (paths on the clipboard, one per line) or by
    **dragging folders from File Explorer**. **n -> 1** puts a junction for every source inside the
    first *Create In* folder; **n -> n** pairs the rows by order. The junction is named after the
    source folder; in n -> n, *Target row is the junction path* lets each row name the junction
    itself (like mklink's `<Link>`). A preview table shows every row with a reason when it cannot be
    made (source is a file, target folder missing, already exists, would loop inside its own
    source...). **Create Junctions** makes the `ready` rows and lists them in the Remove tab.
  - **Remove**: a *Junction | Target* table. Add rows the same ways, or **Scan** a folder (optionally
    recursive) for junctions. **Remove Junctions** deletes **only the links** - the original folders
    and their contents are never touched. A row that is not a junction is shown in red and skipped,
    and a confirmation says how many will be removed.
- **Tree tab: junctions are drawn in light red** (folder icon and name) with the target path in the
  tooltip. The non-Adaptive walk no longer follows a junction that points at its own ancestor
  (a loop), so Depth `All` finishes.

## [01.18] - 2026-10-12
### Added
- **Tree tab: Omit** - skip the first N levels under the root and show them as one `...` row.
  With `A/B/C/D/E` and Omit `2` the tree shows `A / ... / D / E`; with `3` it shows
  `A / ... / E`. Check **Omit** (on the Refresh row) and set the number (2 or more).
  Useful when a project always starts with the same fixed folders.
- The `...` row is one row even when the root has several branches - everything at the
  first shown level is gathered under it, and each item's tooltip shows where it came from
  (`B/C/D`). Branches and files that end inside the skipped levels are not shown.
- With Adaptive on, the skipped levels are read right away (they cannot be opened), and the
  folders under `...` are read ahead as usual. Refresh, Filter, Show files and File Types
  work on the omitted tree; `...` itself cannot be opened or copied.

## [01.17] - 2026-10-02
### Added
- **Tree tab: read ahead in the background** (Adaptive). Folders that are on screen but not
  read yet are read one level in the background, so opening them is instant. Only one level
  ahead - opening a folder starts reading its own subfolders. Up to 2000 subfolders per folder
  are read ahead; the rest are read when opened.
- **Empty folders lose their arrow before you open them** - including folders whose files are
  all hidden by *Show files* / *File Types*.
- Folders read ahead are also searched by **Filter**.

## [01.16] - 2026-10-02
### Added
- **Tree tab: Adaptive** (on by default). Build reads only the first level under the path, and a
  folder is read the first time you open it - one level at a time. A big or deep folder now shows
  right away instead of waiting for everything down to Depth. **Shift + open** still reads
  everything below that folder. Depth is used only when Adaptive is off.
- Folders not read yet show an open arrow; it disappears if the folder turns out empty.
  Extensions found while opening folders are added to **File Types** (checked).
- **Tree tab: double-click a path to open it in File Explorer** (same as *Reveal in File Explorer*:
  a folder opens, a file is selected in its folder). Double-click no longer opens/closes the
  folder in the tree - use the arrow or the Left/Right keys.
### Changed
- With Adaptive on, **Filter** searches only folders read so far, and **Refresh** re-reads only
  folders already read.
- Refresh now also adds newly found extensions to File Types.

## [01.15] - 2026-10-02
### Added
- **Button colors** (same feature as A00340_SelectionTool). Right-click a path button ->
  **Set Color...** opens a color palette (its *Pick Screen Color* is an eyedropper); **Reset Color**
  goes back to the theme color.
- **Color Select** in the new `Color` group: turn it on, click buttons in any category to check them
  (blue border), then **Apply...** paints them all with one color or **Clear** removes their color.
  While it is on, clicking a button does not open its path.
- The text color switches to black or white for readability. Colors are saved per button in the
  profile JSON and move with the button to another category or profile.

## [01.14] - 2026-10-01
### Added
- **Change Profile - move a category to another profile.** Left-click a category (its header or
  the empty space between its buttons) and a small menu shows **Change Profile**; it is also in the
  right-click menu. Pick one of the other profiles and the category moves there with every path
  button in it. Clicking a path button still just opens its path.
- If the target profile already has a category with the same name, the buttons are added to the
  end of that category. If any button name is already taken there, nothing moves and the
  clashing names are listed.
- The target profile is saved first, then the current one - if saving fails half way, the buttons
  end up in both profiles rather than in neither.

## [01.13] - 2026-09-18
### Changed
- **Shrink is now as tall as A00220_BackupTool's shrink: 350 x 155** (was 350 x 78 - too small).
  The file tree grows with it (icons 20 x 24, lines 4 px) and the window keeps its normal
  inner margin - the 2 px margin was only there to fit the tree into 78 px.

## [01.12] - 2026-09-18
### Changed
- **Shrink animation loops forever.** Each stage stays on screen 0.5 s - only the top file,
  then with its two children, then the full tree - and it starts over, one round every 1.5 s.
  It no longer stops when the tree is complete. Nothing is redrawn during the 0.5 s holds.
- **The bottom pair of files is gone** - the tree is now 5 rows: the top file, two children,
  one grandchild under each.
- **Thicker lines** - the branch lines and the file icon outline are 2 px instead of 1 px
  (the icon is now 10 x 12). With 5 rows each row is about 15 px, so it still fits the 350 x 78 window.

## [01.11] - 2026-09-18
### Added
- **Shrink: a small file tree grows next to the buttons.** Only the top file icon shows at first;
  0.5 s later three files unfold out of it, and 0.5 s after that each of them unfolds one more
  file below it. Each step takes 0.25 s - the new icon slides from its parent to its row while
  the branch line grows with it and it fades in. When the tree is complete the animation stops
  (no timer keeps running while the window sits shrunk), and it plays again from the start every
  time Shrink is turned on.
- The icons are drawn in code (a 7 x 9 pixel file with a folded corner) in the theme's text
  colour, like the dino in A00220_BackupTool.
- While shrunk the window's inner margin is 2 px instead of 11 px so the seven rows fit in the
  same 350 x 78 window (about 10 px per row).

## [01.10] - 2026-09-18
### Added
- **Menu bar with `Help`** - the shared menu bar every tool uses, so `Help > Copy Tool Name`
  (and any common item added later) works here too.
- **Shrink toggle**, next to `Pin`. Hides the tabs and the menu bar and makes the window
  350 x 78 px - the width of A00220_BackupTool when it is shrunk, and half its height.
  Press again to go back to the size it had before. The empty space left of the buttons is
  where a small file tree animation will play (planned for v01.11).

## [01.09] - 2026-09-17
### Changed
- **Tree tab: the Filter no longer expands the tree.** Before, every folder on the way to a
  match was opened - and since a folder name (`charA`) matches every path below it, searching
  for a folder expanded the whole subtree. Now the filter only hides what does not match; the
  tree keeps its current expanded/collapsed state and you open what you need (Shift + expand
  still opens everything below).
- Clearing the filter no longer folds the tree back to the default - folders you opened while
  searching stay open. `Build`, `Depth` and `Show files` still start folded as before.

## [01.08] - 2026-09-16
### Added
- **Tree tab: `Refresh`.** Reads the folders again and updates the tree **without losing the
  view** - what is expanded stays expanded, the selection and the scroll position are kept,
  and only what actually changed on disk moves (new / removed / renamed entries).
  - **`Selected`** (on by default) - refresh only the folder(s) selected in the tree; a
    selected file means its folder. Off = the whole tree from the root path.
  - **`Recursive`** - also refresh everything below. Off = that folder's own contents only,
    and whatever is already known deeper is kept as it is.
  - The refresh never scans past the `Depth` setting, and `Show files` / `File Types` /
    `Filter` stay applied afterwards.
  - With `Selected` on and nothing selected, nothing happens and the tool says what to do -
    quietly re-reading the whole tree would be worse.

## [01.07] - 2026-09-16
### Added
- **Pin (always on top).** A `Pin` toggle sits at the top-right of the window. Turning
  it on keeps Path Tool above other windows (the label becomes `Pinned`).
- **Tree tab: Filter.** Find items by **name or path** - matching is done against the
  full path, so a file name (`skin_color`), a folder name (`tex`) or a path fragment
  (`charA/tex`) all work. Several words are **AND**. Separators `/` and `\` are treated
  the same. Matches keep their parent folders visible and the tree opens down to the
  hit; `N match(es)` is shown next to the box. Clearing the filter folds the tree back.
- **Tree tab: Copy file path.** The right-click menu now has `Copy file path` next to
  `Reveal in File Explorer`. It puts the item's **absolute path** on the clipboard
  (folder or file), in OS-native form so it can be pasted into Explorer or a file dialog.

### Changed
- **Tree tab: the tree no longer opens fully expanded.** Build (and a Depth change) now
  leaves **only the root expanded** - every folder under it is folded.
  - plain expand -> one level
  - **Shift + expand** -> everything below, down to the leaves
  - **Shift + collapse** -> everything below folds
  - after a Shift-collapse, a plain expand opens **one level** again
  Qt remembers a child's expanded state when you fold a parent, so a plain fold/unfold
  re-opens what was open; **Shift + collapse is how that memory is cleared**. The rule
  applies at every depth.
- **App / taskbar icon is now yellow**, matching the `yellow_mid` UI theme (it was
  purple, left over from an earlier theme). Same artwork, recoloured from the qss
  palette (`#c8b86f` / `#e6d68f` / `#a09150`); `.svg` -> `.png` + multi-size `.ico`
  (16-256 px) rebuilt.

## [01.06] - 2026-07-03
### Added
- **App / taskbar icon.** Added a purple folder-tree icon
  (`icon/A00240_PathTool.svg` → `.png` + multi-size `.ico` 16–256px) matching the
  purple_dark theme. `launch.py` now sets it as the application/window icon and — on
  Windows — sets an explicit **AppUserModelID** (`Dnable.JUN.A00240.PathTool`) so the
  taskbar shows this icon instead of the generic `python.exe` icon when run from a
  terminal. Path resolves in dev and PyInstaller builds (`app/config/app_meta.py`);
  `build_exe.bat` embeds/bundles the icon. (Method: `docs/taskbar_icon_guide.md`.)

## [01.05] - 2026-06-26
### Added
- **ShortCut** tab — reorder path buttons inside a category. A path button's
  right-click menu now has **Move Up** / **Move Down** (disabled at the ends),
  mirroring the category reordering; the new order is saved to the profile JSON.

## [01.03] - 2026-06-19
### Added
- **ShortCut** tab — a path button's right-click menu now has **Change Category**:
  pick another category to move the button into (blocked if a button with the same
  name already exists there). The button (path included) is moved to the end of the
  target category and saved to the profile JSON.

## [01.02] - 2026-06-19
### Added
- **Tree** tab — show an input folder as a tree view. Options: **Depth** (how many
  levels deep; 0 = All), **Show files** (off = folders only), **File Types**
  checkable dropdown (show only chosen extensions, found after Build), **Expand**
  (open the tree in a larger window), and **right-click → Reveal in File Explorer**
  (folder opens; file is selected). Folders and files are distinguished by
  folder/file icons. Build scans the path (cached); Show files / File Types
  re-filter instantly without a re-scan. New `core/tree_scanner.py`.

## [01.01] - 2026-06-19
### Added
- **ShortCut** tab — reorder categories. The category right-click menu now has
  **Move Up** / **Move Down** (disabled at the ends), so categories no longer
  stay stuck in creation order; the new order is saved to the profile JSON.

## [01.00] - 2026-06-19
### Added
- Initial release. Standalone (Maya-independent) PySide6 Windows app.
- **ShortCut** tab — build your own categorized path launcher:
  - **Profile** group — keep separate path sets per environment (e.g. Home vs
    Work), each stored as its own JSON. Switch via the combo; manage with
    **New / Rename / Delete**. At least one profile always remains.
  - **Create** group with **Category** and **Path** buttons.
    - **Category** creates a new category (shown as its own `QGroupBox`).
    - **Path** opens a single dialog to set **category** (which one to add into),
      **button name**, and **path** (with Browse) all at once; the new button
      appears inside the chosen category.
  - Clicking a path button **opens that path in the file explorer** (folder is
    opened; a file is revealed/selected in its folder). Windows-first with
    macOS/Linux fallbacks.
  - **Edit / delete via right-click context menu** (keeps the view clean and
    scales as items grow):
    - Category header → **Rename Category** / **Delete Category**.
    - Path button → **Rename** / **Change Path** / **Delete**.
  - Categories are scrollable so the list can keep growing.
- Tabbed window (`QTabWidget`) designed for more tabs later — currently just
  **ShortCut**.
- Config stored **inside the tool folder** at `data/profiles/<name>.json`
  (+ `data/active.json`). When run as a one-file exe, it is saved next to the
  `.exe` instead of the temp extraction dir, so it persists. (`data/` is
  git-ignored.) Legacy `~/.jun_pathtool/shortcuts.json` auto-migrates to a
  `Default` profile on first run.
- PyInstaller build (`build_exe.bat`, `launch.spec`).
