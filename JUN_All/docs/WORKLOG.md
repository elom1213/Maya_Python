---
title: 작업 일지 (WORKLOG)
aliases: [WORKLOG, 작업일지, devlog]
tags: [worklog, maya-python]
updated: 2026-12-17
---

# 작업 일지 (WORKLOG)

git 커밋 기록을 근거로 하루 작업을 요약한다. 최신 날짜가 위.

**이 파일은 현재 월을 담는다.** 지난 달은 [`worklog/`](worklog/) 로 내려간다 —
파일 자체는 늘 이 경로에 있으므로 이 문서를 가리키는 링크는 깨지지 않는다.
트리거와 절차는 [`worklog/README.md`](worklog/README.md).

> [!info] 보기
> Obsidian 에서 `JUN_All/docs` 를 vault(또는 폴더)로 열면 속성/태그/링크가 동작한다.
> 굵게/링크가 별표째 보이면 소스 모드이므로 `Ctrl+E` 로 읽기/라이브 프리뷰 전환.

---

## 지난 달 보관

| 월 | 파일 | 작업일 |
|----|------|--------|
| 2026-11 | [`worklog/2026-11.md`](worklog/2026-11.md) | 18일 |
| 2026-10 | [`worklog/2026-10.md`](worklog/2026-10.md) | 14일 |
| 2026-09 | [`worklog/2026-09.md`](worklog/2026-09.md) | 16일 |
| 2026-08 | [`worklog/2026-08.md`](worklog/2026-08.md) | 18일 |
| 2026-07 | [`worklog/2026-07.md`](worklog/2026-07.md) | 18일 |
| 2026-06 | [`worklog/2026-06.md`](worklog/2026-06.md) | 12일 |

---


## 2026-12-17 (오늘)

> [!summary] **`A00210_FileManager` v01.70 — Path Structure: 체크 해제한 경로는 저장 안 함 + `Skip junction contents`** `#A00210_FileManager` `#path-structure` `#junction`
- 보고: Capture → Preview 에서 저장하지 않을 경로의 체크를 풀고 Save 했는데, 푼 경로까지 Saved Structures 에 저장됐다. + 요청: 스캔한 경로에 정션이 있으면 그 하위는 저장하지 않는 옵션.
- 원인: Preview 체크 상태(`_excluded`)가 Recreate 에만 쓰이고 `on_save` 는 캡처한 `folders` / `files` 를 그대로 저장했다.
- 수정: `on_save` 가 Recreate 와 같은 `prune_excluded` 로 뺀 뒤 저장(해제한 폴더의 하위 전부 포함). 캡처 뒤 다른 구조를 눌러 봐도 해제를 기억(`_pending_excluded`), 덮어쓰기 취소 시 캡처는 그대로. 로그 `N unchecked item(s) were not saved`.
- 기능: Save Structure 에 `Skip junction contents`(기본 끔, PC 단위 설정 `skip_junctions`) — 정션 폴더 자신만 기록하고 아래는 기록 안 함. `core.path_structure.is_junction`(리파스 태그 MOUNT_POINT · 심볼릭 링크) + `capture(skip_junctions=, junctions_out=)`.
- 검증: `tests/test_path_structure_save_checks.py` 27/27(실제 정션, 오프스크린) + path_structure_prune 11 · structure_library 51 · recreate_paste 17 · ui_paths 29 · data_folders 43 그대로. **GUI 확인 아직.**

## 2026-12-16

> [!summary] **`A00275_skinTool_V01` v01.60 — Transfer 가 고른 버텍스만 계산** `#A00275_skinTool_V01` `#transfer` `#performance`
- 보고: Weights > Transfer 에서 메시의 부위만 버텍스로 골라 전이해도 타겟 메시의 모든 버텍스를 다시 계산하는 것 같다 → 사실이면 고른 버텍스(소프트 셀렉션이 닿는 버텍스)만 계산하게.
- 진단: 사실. 결과는 선택 버텍스만 바뀌지만 안에서는 `copySkinWeights` 를 메시 전체에 돌리고 전체 웨이트를 두 번 읽어 선택 밖을 되돌려 썼다. "copySkinWeights 는 컴포넌트 제한을 지원하지 않는다" 는 머리말 전제가 틀렸다 — mayapy 실측으로 대상에 버텍스 컴포넌트를 주면 그 버텍스만 계산한다.
- 수정: `weight_transfer_manager._transfer_one_native` — 하드 선택 · Blend 1 은 선택 버텍스에 복사 한 번, 소프트 / Blend < 1 은 다룰 버텍스의 행만 읽어 섞는다(`_get_rows` · `_vertex_components`, falloff 0 제외). Vertex Index 도 옮길 행만. 전체 읽기 헬퍼(`_get_all_weights` 등) 삭제. Classic `Meshes to Meshes` 부분 전이도 같은 함수.
- 검증: `tests/test_transfer_partial_scope.py` 21/21(16 만 버텍스 · 100 개 선택 + Blend 0.5 : 5.9s → 0.27s) + transfer_progress 23 · transfer_blend 42 · vertex_index 14 · vertex_count 25 · classic_ui 12 · migrate_same_name 23 · migrate_progress 19(mayapy). **GUI 확인 아직.**

## 2026-12-15

> [!summary] **`A00275_skinTool_V01` v01.59 — Migrate A -> B 로그 `[OK]` / `[Warning]` 분리 + 진행률 팝업** `#A00275_skinTool_V01` `#migrate` `#progress`
- 피드백: v01.58 이 기대대로 동작하는데 빨간 `[Error] Only 89 of 116 joint pair(s) could be moved` 만 떠서 실패로 읽힌다(Strict · Select result 끔, Remove unused 켬) → 옮겨진 쌍 수를 초록으로. Transfer 에 공용 진행률 팝업.
- 원인: Strict 를 끄면 A 에 바인드 안 된 From 본은 건너뛰는 게 정상인데 v01.58 이 그걸 에러로 던졌다. 그 예외로 `Remove unused influences` 도 건너뛰고 있었다.
- 한 일: 메시지를 줄로 나눔 — `[OK] ... 89 / 116 moved` · 세부 · `[Warning] 27 skipped ...`(이름 10 개까지), 하나도 못 옮기면 `[Error]`. 정리 단계는 항상 실행. `migrate(progress=)` + `on_transfer` 가 `_run_with_progress` 로 팝업(본마다 게이지) + `Migrate took` 로그.
- 검증: `tests/test_migrate_progress.py` 19/19 + migrate_same_name 23 · transfer_classic_ui 12 · transfer_progress 22 · move_ui 37 그대로(mayapy). **GUI 확인 아직.**

> [!summary] **`A00275_skinTool_V01` v01.58 — Migrate A -> B (Native) 끝 이름이 같은 본** `#A00275_skinTool_V01` `#migrate`
- 보고: mesh_a(Joints A 에 바인드) → mesh_b 를 Joints B 로 옮기려고 Native · Closest Point 로 Transfer 를 눌렀더니 mesh_b 가 Joints A 에 바인드됨.
- 진단: 사용법은 맞다. mayapy 로 재현 — 이름이 서로 다른 본은 정상, **A 본과 B 본의 끝 이름이 같으면**(다른 그룹의 같은 이름 · 네임스페이스만 다른 이름) 재현. Native 엔진이 본을 끝 이름으로 구별해 B 본을 "이미 인플루언스" 로 읽고 추가하지 않았고, 컬럼 이동도 제자리였는데 성공 로그가 찍혔다.
- 수정: `skin_migrate_manager` 의 인플루언스 확인 · 컬럼 찾기 · Strict 검사를 풀패스로. 못 옮긴 쌍이 있으면 `[Error]`, 양쪽에 같은 조인트면 시작 전 경고. Classic > Joints to Joints (Native) 도 같은 함수.
- 검증: `tests/test_migrate_same_name.py` 23/23(mayapy, 예전 코드는 같은 이름 케이스 실패) + transfer_classic_ui 12 · transfer_progress 22 · move_ui 37 · transfer_vertex_count 25 그대로. **GUI 확인 아직.**

## 2026-12-14

> [!summary] **`A00275_skinTool_V01` v01.57 — Weights > Transfer `Blend` (0 ~ 1)** `#A00275_skinTool_V01` `#transfer`
- 요청: Transfer 에 [0, 1] 실수 `Blend` 를 추가해 얼마나 전이할지 정하기, 기본 1.
- 한 일: 코어 `transfer_to_mesh` · `transfer_pairs` 에 `blend=` — `새 = (1 - blend) x 원래 + blend x 전이`, 소프트 falloff 와 곱, 0 이면 아무것도 안 함. Native(Closest Point = copySkinWeights 전 · 후를 읽어 섞기, Vertex Index = lerp 비율에 곱) · Kangaroo(`fBlend`). UI Options 에 `Blend` 스핀박스(Copy Weights 와 같은 모양).
- 함께 고친 것: 마스킹 경로 쓰기를 bulk `setWeights` → 구간 `setAttr` — 부분 전이의 redo 가 섞기 전(전체 전이) 상태로 가던 것.
- 검증: `tests/test_transfer_blend.py` 46/46(mayapy, Kangaroo 두 Mode 포함) + 기존 transfer · tab_fit · move 시험 그대로. **GUI 확인 아직.**

> [!summary] **`A00275_skinTool_V01` v01.56 — Copy Weights `PASTE` 뒤 Ctrl+Z** `#A00275_skinTool_V01` `#undo`
- 요청: Weights > Copy Weights 에서 Paste 를 누르고 Ctrl+Z 를 하면 되돌아가지 않음 → 되돌아가게.
- 원인 · 수정: Paste 가 `MFnSkinCluster.setWeights` 로 썼다 — API 쓰기는 undo 기록에 안 남는다(`undo_chunk()` 로 묶어도 묶을 명령이 없다). Smooth · Move · Flood 와 같은 구간 `setAttr`(`skin_weights_common._write_weights`)로 교체. 값은 그대로(정규화 없음 · Blend 식), Blend 0 은 안 쓴다.
- 검증: `tests/test_weight_copy_undo.py` 20/20(mayapy — undo 한 번 정확 복원 · redo · Blend · 듬성한 인플루언스 인덱스). **GUI 확인 아직.**

> [!summary] **`A00240_PathTool` v01.44 — `Copy Names` → `Copy Folders` 탭, Structure `Same as source`** `#A00240_PathTool` `#folders`
- 요청: `Content\JUN` 하위를 전부 체크해 `D__1030_Project_JUN_Src` 에 만들었더니 일부만 생기고 `duplicate` 인 이름은 목적지 바로 아래 생김 → 체크한 경로를 원본과 똑같이 만드는 기능. 탭 이름도 기능에 맞게.
- 원인: 평면(Flat)에서는 전부 목적지 바로 아래라 여러 폴더 안의 같은 이름(`Animation` x3 등)이 겹쳐 첫 폴더만 생긴다(22 개 중 7 개 `duplicate`). `Keep hierarchy` 는 있었지만 꺼져 있었고 겹침을 알려 주는 안내가 없었다.
- 한 일: `Keep hierarchy` 체크박스 → **`Structure` 콤보**(Flat / Keep hierarchy / **Same as source** = 트리 루트 기준 상대 경로 그대로, 루트 행 = 목적지 자신). Flat 에서 겹치면 요약 줄 경고 + `Create Folders` 때 묻기(`Same as Source` / `Create Flat` / `Cancel`). 코어 `plan(structure=, root=)`(옛 `keep_hierarchy=` 호환), 공용 fileTree `root_path()`. 가이드 문서에 12장 추가.
- 검증: 실제 `Content\JUN`(읽기만) + 임시 목적지 28/28 — 만든 트리 == 원본 트리. **GUI 확인 아직.**

> [!summary] **`A00210_FileManager` v01.69 — Profile 콤보에서 공유 프로파일이 맨 위** `#A00210_FileManager` `#profiles`
- 요청: `JUN [Shared]` 같은 공유 프로파일이 Profile 목록 맨 위에 보이게.
- 한 일: `prefs.list_all_profiles` 순서를 로컬 → 공유에서 **공유 → 로컬**로(각각 이름순). 콤보가 이 순서를 그대로 쓴다. 활성 프로파일이 사라졌을 때 대신 고르는 첫 항목도 공유가 된다.
- 검증: `test_shared_profiles` 47/47(순서 기대값 2곳 갱신). **GUI 확인 아직.**

## 2026-12-13

> [!summary] **`A00210_FileManager` v01.68 — 공유 프로파일 (Local / Shared)** `#A00210_FileManager` `#profiles`
- 요청: 정션으로 하위 경로를 맞춘 `C:/JUN` 을 Project Root 로 쓰는 프로파일처럼, 모든 PC 에서 세팅이 같아야 하는 프로파일을 이 PC 만 쓰는 프로파일과 나눠 쓰고 싶다. 생성 · 삭제 · 공유로 · 개인으로 전환. A00340_SelectionTool 참고.
- 판단: A00340 의 (scope, 이름) 모델 그대로 + 두 가지 보완 — 공유 파일은 툴 폴더가 아니라 **데이터 저장소 `shared_profiles/`**(이미 Pull / Push 하고 v01.67 알림에 잡힌다), **PC 전용 값**(Store Repo · mayapy · Sync 경로 · 화면 상태)은 `~/.jun_filemanager/shared_local/` 로 따로.
- 한 일: `core/prefs` scope 인자(기본 local - 옛 호출 그대로), `share_profile` · `make_local_profile`(Move / Copy), 공유 저장소 설정 · 자동 찾기, 내용 같으면 안 쓰기. `GitSync(extra_rels)` 로 Push 가 `shared_profiles` 도. UI 콤보 `[Shared]` · New 대화상자(종류) · Make Shared / Make Local · File 메뉴 두 개. 바꾼 값 없으면 저장 안 함 + Pull 뒤 다시 읽기(받은 값 보호). 저장 때 mayapy · Export 값 보존(예전엔 빠졌다).
- 검증: `test_shared_profiles` 47/47(PC 두 대 흉내) + 기존 시험 7종 그대로. 실제 프로파일 10개 Local 로 읽힘(읽기만). **GUI 확인 아직.**

> [!summary] **`A00210_FileManager` v01.67 — Pull / Push 알림** `#A00210_FileManager` `#git`
- 요청: Pull 해야 할 때 · Push 해야 할 때를 알려 주는 UI. `E:/101_20_JUN_DeathCalendar` 참고.
- 한 일: `GitSync.remote_status` — 백그라운드 `git fetch` 후 behind(원격에만 있는 커밋) · ahead · pending(이 데이터 폴더의 미커밋 파일). Git 그룹에 `Pull ●`(파랑) / `Push ●`(주황) · 상태 글자 · 알림 줄(`Pull now` / `Push now` / `Later`). 시작 · 20 초 로컬, 5 분 · 창 활성화(1 분+) fetch, QThread(`ui/git_check.py`).
- 검증: `test_git_status` 36/36(bare 저장소 + 클론 둘, 오프스크린 UI). **GUI 확인 아직.**

> [!summary] **`A00240_PathTool` v01.41 — `Copy Names` 탭: 체크한 폴더 이름으로 빈 폴더 만들기** `#A00240_PathTool` `#naming`
- 요청: 체크박스로 고른 경로들의 이름을 복사해 원하는 목적지에 빈 폴더로 만들기. 이름은 그대로가 아니라 A00330_NamingTool 처럼 원하는 위치에 Insert · 앞/뒤 글자 하나씩 삭제 · Replace 로 바꿀 수 있게, 탭으로.
- 한 일: 코어 `app/core/name_copy.py` — 규칙을 **Replace → Trim → Insert** 순서로 적용(`apply_rules`, Position 규칙은 A00330 `insert_ops` 와 같음), `plan()` 이 행마다 목적지 경로 · 상태(ready / exists / duplicate / invalid name / empty name / no destination)를 계산, `create_folders()` 는 ready 행만 `os.makedirs`. Windows 금지 글자 · 끝 공백/점 · 예약 이름 검사. `Keep hierarchy` 옵션(체크한 폴더끼리의 위치 관계 유지).
- UI `app/ui/name_copy_tab.py` — 좌 체크 트리(공용 fileTree, Tree 탭 경로로 시작) · 우 미리보기 표(넣은 글자 초록) · Rules(Replace · Trim `-1 Front` / `-1 Rear` · Insert + Position) · Destination(Browse / Paste / Open) · `Create Folders` · 로그. Tree 탭처럼 바꾼 창 크기 기억.
- 검증: 코어 21/21 · 오프스크린 GUI 10/10. **GUI 확인 아직.**

> [!summary] **`A00240_PathTool` v01.42 — Copy Names 의 Path Tree 를 끝까지 좁히기** `#A00240_PathTool` `#ui`
- 요청: Path Tree 와 Preview 사이 선을 끌어도 트리가 일정 폭에서 멈춤 → Preview 가 트리를 덮으며 더 왼쪽까지 끌리게.
- 원인 · 수정: `QSplitter` 가 트리의 `minimumSizeHint`(컨트롤 줄 때문에 834px) 아래로 안 줄였다. 트리에 최소 폭 1px 명시 + 접힘 끔 — 좁아지면 트리 내용이 오른쪽부터 잘려 Preview 가 덮는다.
- 검증: 오프스크린 `[1, 747]` 까지 줄고 다시 넓혀짐, GUI 시험 10/10. **GUI 확인 아직.**

---

## 2026-12-10

> [!summary] **`A00400_CurveTool` v01.33 — Shape Edit 에 Shape Visibility (Show / Hide / Toggle)** `#A00400_CurveTool` `#display`
- 요청: Display > Shape Edit 의 Curves 목록에 담긴 커브의 셰이프를 보이기 / 숨기기 / 토글. 목록의 항목이 커브면 그 아래 **모든 커브 셰이프**의 visibility 를 켜고 끈 것과 같아야 한다.
- 한 일: 코어 `curve_manager.set_shape_visibility(curves, state)` — nurbsCurve 셰이프마다 `visibility` 를 쓴다(트랜스폼 visibility · 메시 셰이프 · intermediate 는 그대로, Toggle 은 셰이프마다 반대로, 이미 그 값이면 건너뜀, 잠김 · 연결은 사유와 함께 건너뜀). 탭에 `Shape Visibility` 상자(Show / Hide / Toggle), 한 번 = undo 한 스텝.
  상자를 아래로 쌓으면 탭 최소 높이가 60px 쯤 늘어(오프스크린 934 → 1010) `Always Draw On Top` 상자와 **한 줄에 나란히** 두었다 — 창 크기는 전과 같다(1176 × 1128, 오프스크린).
- 검증: `tests/test_shape_visibility.py` 40/40 (mayapy 2024 — 셰이프 둘인 컨트롤, 커브 + 메시 셰이프, 자식 컨트롤, 잠김 · 연결, intermediate, 레퍼런스 커브 저장 → 재열기, UI undo 한 스텝). `test_draw_on_top.py` 30/30. 마야 GUI 확인은 사람 대기.

> [!summary] **`A00110_animTool_V02` v02.68 — Graph Focus `Range` 기본값 = Current frame +/- margin** `#A00110_animTool` `#graph-editor`
- 요청: View > Graph Focus 의 `Range` 가 기본으로 `Current frame +/- margin` 이 되게.
- 한 일: `graph_view_manager.DEFAULT_RANGE_MODE` 를 `playback` → `current` 로(콤보 초기값 · 매니저 폴백이 이 상수 하나를 따른다). 콤보 순서도 기본이 첫 줄에 오게 Current / Playback. 두 모드의 동작은 그대로.
- 검증: `tests/test_graph_focus_range.py` 22/22 (mayapy 2024, 기본값 · 폴백 · 콤보 첫 줄 · Frame margin 칸 켜짐). 마야 GUI 확인은 사람 대기.

> [!summary] **`B00010_License_Test` v01.00 — 릴리즈본의 라이선스 차단을 개발 PC 에서 확인하는 시험 툴** `#B00010_License_Test` `#licensing`
- 요청: 라이선스를 해지하고 해지 저장소를 푸시했는데 릴리즈본 `A00330_NamingTool` 은 마야에서 계속 열린다(`A00240_PathTool` 은 막힘). 릴리즈 전용 시험 툴을 만들 것.
- 원인: 이 PC 의 `userSetup.py` 가 dev `JUN_All` 을 경로 앞에 올려, 릴리즈 셸프 버튼의 `import tools.A00330_NamingTool` 이 **검사 블록이 없는 dev 사본**을 부른다. 해지 자체는 정상(릴리즈 로직 판정 `REVOKED`).
- 한 일: `launch.py` 하나짜리 툴. 셸프 버튼이 `import tools.` 대신 **드롭한 폴더의 launch.py 를 경로로** 부른다. 유효하면 창(`LICENSE CHECK PASSED`), 아니면 차단 안내창. 창이 실행된 사본 · 검사 블록 유무를 보여 준다. 아이콘 포함.
- 검증: `tests/test_release_block.py` 16/16 (python · mayapy 2024, dev 트리를 경로 앞에 둔 조건). 실제 V02 빌드 + 이 PC 의 해지된 라이선스 → `REVOKED` 로 차단 확인. 마야 GUI 확인은 사람 대기. V02 에 빌드해 로컬 커밋.

> [!summary] **`B00000_License_Checker` v01.02 — 라이선스 등록 (드래그 & 드롭)** `#B00000_License_Checker` `#licensing`
- 요청: V02 를 시험해 보니 검사기에서 Browse 로 고른 `.jlic` 은 유효로 나오는데 PathTool 은 안 열렸다. `Documents\maya\JUN_License` 에 파일을 넣어야 열렸다 → 검사기에 드롭 한 번으로 등록되게.
- 원인: Browse 는 그 자리의 파일을 **검사만** 하고, 릴리즈 툴의 guard 는 라이선스 폴더만 본다.
- 한 일: 창에 파일을 드롭하면 검사 후 통과한 것만 기본 라이선스 폴더로 복사(`app/core/register.py`). `Register` 버튼 · `Registered` 열 · 등록 전 유효 파일은 띠가 `VALID - NOT REGISTERED`.
  유효하지 않은 파일은 복사하지 않고 이유만. 같은 이름 · 다른 내용은 덮어쓴다. 입력 칸 · 로그창이 드롭을 가로채지 않게 자식 위젯의 드롭을 끔. `Framework/license` 는 그대로(매니저 vendor 사본과 어긋나지 않게).
- 검증: UI 시험 37/37 (임시 폴더 · 임시 키). 실제 탐색기에서 끌어다 놓는 것은 사람 확인 대기. V02 의 검사기만 다시 빌드(로컬 커밋).

> [!summary] **`A00510_release_builder` v01.06 — 개인 데이터를 릴리즈에서 제외 + V02 의 PathTool 프로파일 삭제** `#A00510_release_builder` `#A00240_PathTool`
- 요청: V02 릴리즈본(`0030_maya_python_Release_v02`)의 PathTool 프로파일을 모두 지울 것.
- 원인: 빌더가 툴 폴더를 통째로 복사해 개발 PC 의 `A00240_PathTool/data/`(프로파일 6개 · `active.json` · `ui_state.json`)와 절대 경로 `.lnk` 가 실렸다.
- 한 일: `TOOL_TOP_EXCLUDES` — 툴 폴더 **맨 위에서만** 빼는 항목(PathTool 의 `data` · `*.lnk`). `Framework` · `app` 안은 그대로. dev 원본의 프로파일은 건드리지 않는다.
  V02 에서는 `data/` · `.lnk` 삭제 + `.gitignore` 에 `tools/A00240_PathTool/data/`. 프로파일이 없으면 툴이 첫 실행 때 빈 Default 를 만든다.
- 검증: 빌더 시험 62/62. 작업 중 PC 가 꺼져 재개 — 두 저장소 `git fsck` 이상 없음, 당일 수정 파일 깨진 것 없음.

> [!summary] **`A00510_release_builder` v01.05 — 집행 빌드 guard 를 fail-closed 로 + V02 집행 빌드** `#A00510_release_builder` `#licensing`
- 요청: V02 릴리즈본이 개발자가 발급한 라이선스 없이는 안 열리는지 확인 → 관찰 모드(`ENFORCE = False`)라 그대로 열렸다. 집행 모드로 다시 빌드.
- 한 일: 집행 빌드의 주입 블록이 `guard(tool, enforce=True)` 를 부르고 **검사를 못 돌리면 막는다**(예전 `except Exception: pass` 는
  `Framework/license` 폴더만 지우면 통과). 관찰 빌드 블록은 그대로. `NO_GUARD_TOOLS` 로 검사기(B00000)는 guard 제외 — 막히면 Machine ID 를 볼 수 없다.
  LICENSE 연락처 채움. V02(`0030_maya_python_Release_v02`)를 집행으로 재빌드 + README 의 MIT 표기를 독점 라이선스 · 발급 순서로.
- mayapy 실측(릴리즈본 실제 진입 함수, 5툴): 라이선스 없음 → 차단 · 유효 → 통과. 해지 · 다른 PC · 만료 · 신뢰 목록 밖 키 서명 · 검사 모듈 삭제 → 전부 차단.
  실제 해지 목록 URL 로도 유효 라이선스 통과. 빌더 시험 58/58. 마야 GUI 확인 아직. V02 는 로컬 커밋만(push 는 요청 시).

> [!summary] **`A00600_SceneCleanup` v01.02 — 항목 `Delete all keyframes on joints`** `#A00600_SceneCleanup`
- 요청: 씬의 모든 조인트 중 키프레임이 1프레임이라도 있는 조인트가 있으면 그 키프레임을 지우는 규칙.
- 한 일: 공용 `maya_cleanup.delete_joint_keys()` + `cleanup_items.JointKeysItem`(ITEMS 한 줄, UI 수정 없음). 조인트를 움직이는 시간 키 커브를
  연결로 거슬러 찾아(애니 레이어 blend · pairBlend 뒤까지) 지운다. 조인트는 지금 자세로 남는다.
- 남기는 것: 드리븐 키 · 조인트가 아닌 노드의 키 · 레퍼런스 파일 안의 커브(경고).
- 검증: `tests/test_scene_cleanup.py` 58/58. 마야 GUI 확인 아직.

> [!summary] **`A00480_FileTool` v01.24 — Reference > Default `Replace...` 가 마야 파일이 아닌 것으로도** `#A00480_FileTool`
- 요청: 레퍼런스가 마야 파일이 아니면 replace 가 안 되는 것 같다 — 사실인지 확인하고, 사실이면 다른 파일로도 되게.
- 확인: 사실. `replace_references` 가 새 파일 확장자가 `.ma / .mb` 가 아니면 `Not a Maya file` 로 막았다(v01.21 부터).
- 한 일: 확장자 차단을 풀고 **마야 번역기가 읽는 형식이면 전부**(FBX · OBJ · Alembic · USD) 교체. 파일 창 필터 `Reference Files`.
  그 형식의 플러그인을 교체 전에 올리고(`ensure_reader_plugin`), 못 읽는 형식은 미리 막고(`readable_extensions`), 에러면 원래 파일로 되돌린다.
- mayapy 실측: 플러그인 없이 FBX 로 부르면 레퍼런스가 깨진 채 남는다(타입 `Unknown`, 저장 후 다시 열면 사라짐) · 언로드 레퍼런스는
  `.txt` 로 불러도 에러가 없다 · 깨진 `.fbx / .obj / .abc` 는 임포터가 에러 없이 노드 0개(깨진 `.ma` 는 에러) → 경고 로그.
- 검증: `test_reference_replace.py` 36 · `test_reference.py` 47 · `test_reference_import.py` 20. 마야 GUI 확인 아직.

## 2026-12-09

> [!summary] **`A00275_skinTool_V01` v01.55 — Weights > Move 에 진행률 팝업** `#A00275_skinTool_V01`
- 요청: Weights > Move 의 `Move weights` 버튼을 누르면 게이지 팝업으로 진행도를 알 수 있게.
- 한 일: core `move_weights(progress=)` 가 메시마다 읽기 · 최근접 · **From 조인트마다 분배** · 섞기 · 쓰기 단계를 알리고(`메시 번호 + 안쪽 단계`), Move 탭이 공용 `JUN_mod_progress_qt_v01` 을 띄운다 + `Move took N s.` 로그. Kangaroo 엔진은 호출 하나라 팝업 + 글자만.
- 챙긴 것: 섬 검사 질문창을 팝업을 부모로(ApplicationModal 팝업 뒤에 깔리지 않게) · 예외여도 팝업이 닫힘 · `progress` 를 안 넘기는 Flood > Distribute 는 예전 그대로.
- From 이 하나뿐인 큰 메시에서도 게이지가 멈춰 있지 않게, From 하나 안쪽(모으기 → `smoothing seams` → `adding to the To joints`)도 알린다.
- 검증: `test_move_ui` 25 → 37, `test_weight_move` 29 · `test_weight_flood` 31 · `test_flood_ui` 57 · `test_transfer_progress` 22 그대로, 결과 웨이트 · undo 한 스텝 불변. GUI 확인 아직.

> [!summary] **`A00275_skinTool_V01` v01.54 — Vertex Index 전이 전 버텍스 수 경고창** `#A00275_skinTool_V01`
- 요청: Weights > Transfer 에서 Vertex Index 로 전이할 때 소스와 타겟의 버텍스 수가 다르면 먼저 경고창, 진행 / 취소 선택.
- 한 일: core `vertex_count_mismatches`(실제 전이와 같은 짝 규칙, 씬 불변) + UI 경고창 `Continue` / `Cancel`(기본 · Esc = Cancel). Cancel = 아무것도 안 바뀜 + 로그. Scene selection · Target list · 두 엔진 · Classic `Meshes to Meshes`(Vertex Index) 모두.
- 함정: mayapy 오프스크린은 `QMessageBox` 를 **띄우는 순간 죽는다**(빈 것도, `QDialog` 는 정상) → 경고창을 만들기(`vertex_count_box`) · 띄우기(`ask_vertex_count`)로 나눠 버튼 · 글자만 시험.
- 검증: `test_transfer_vertex_count` 25/25(신규), A00275 나머지 9개 시험 그대로. GUI 에서 실제 창 확인은 아직.

> [!summary] **`A00275_skinTool_V01` v01.53 — Weights > Transfer 진행률 팝업이 메시 안쪽 단계까지** `#A00275_skinTool_V01` `#Framework`
- 요청: Transfer 버튼을 누르면 게이지 팝업으로 진행도를 알 수 있게(공용 위젯 사용).
- 진단: `TRANSFER` 에는 v01.32 부터 팝업이 있었지만 게이지가 **메시 하나가 끝날 때만** 올라, 대상이 하나면 0% 인 채 닫혔다. Classic 모드의 `Meshes to Meshes` · `Joints to Joints` 는 팝업이 없었다.
- 한 일: core 가 메시 안쪽 단계(준비 · 복사 · 섞기 · 쓰기)를 알림(`_stage`), Vertex Index 는 버텍스 쓰는 동안 계속. Classic 두 버튼에 같은 팝업 + 걸린 시간 로그. 공용 `JUN_mod_progress_qt_v01` 에 `callback(force=True)`(긴 호출 직전 보고를 바로 그림, 기본은 그대로).
- 한계: `copySkinWeights` 한 번 안의 진행은 마야가 주지 않는다 — 그동안은 `copying weights` 글자가 떠 있다.
- 검증: `test_transfer_progress` 22/22(신규), A00275 나머지 8개 시험 · `test_progress_cancel` 21/21 그대로, 결과 웨이트 불변. GUI 확인 아직.

> [!summary] **`A00275_skinTool_V01` v01.51 — Weights > Move 에 `Swap` 버튼** `#A00275_skinTool_V01`
- 요청: Weights / Move 탭에 swap 버튼.
- 한 일(`move_tab`): From 과 To 리스트 사이에 `Swap` — 두 리스트를 통째로 맞바꾼다(행 순서 · UUID 그대로, 씬은 안 건드림). 둘 다 비면 꺼짐.
- 검증: mayapy 오프스크린 `test_move_ui` 23/23(신규 8 — 교환 · 버튼 글자 · 리네임 뒤 UUID · 두 번 = 원래 · 한쪽만), `tab_fit_ui` 34 · `flood_ui` 57 그대로. GUI 확인 아직.
- v01.52: 요청으로 `Swap` 을 두 리스트 사이에서 **Sort 버튼 밑**(두 리스트 폭에 걸친 한 줄)으로. 동작 그대로, `test_move_ui` 25/25.

> [!summary] **`A00210_FileManager` v01.65 — File Date 최상위 탭 + `.uasset`** `#A00210_FileManager`
- 요청: 언리얼 리그 폴더의 `.uasset` 도 FBX 처럼 수정한 날짜를 바꿀 수 있는지 진단하고, 되면 기능을 넣고 File Date 를 Maya 탭 밖 최상위 탭으로.
- 진단: 된다. 수정한 날짜는 파일 시스템 값이라 같은 `os.utime`. 사본으로 시험 — SHA-256 · 크기 · 만든 날짜 동일, 읽기 전용 · 읽기로 잡힌 파일도 통과,
  임시 SVN 저장소에서 `svn status` 에 수정됨으로 안 잡힘. 실제 폴더는 읽기만 했다.
- 한 일: 대상 확장자에 `.uasset`, 트리 File Types 기본에 `uasset`. 탭 순서 `… Maya · File Date · Sync`. 파일을 `app/maya/` 에서 `app/core` · `app/ui` 로 `git mv`.
- 검증: `test_file_date` 41/41, 나머지 기존 시험 그대로. 남은 것 = GUI 확인, 에디터가 떠 있는 동안의 반응.

> [!summary] **공용 `checkTree` / `checkList` — 체크 하나에 범위가 체크되던 것 수정 (`A00210_FileManager` v01.66)** `#Framework` `#A00210_FileManager`
- 보고: File Date 에서 `a` 를 고르고 체크한 뒤 `r` 을 체크하면 가끔 `a` ~ `r` 이 전부 체크된다.
- 원인: 체크박스 누르기는 eventFilter 가 먹는데 이동은 뷰로 넘어가, 뷰가 지난번 누른 자리부터 드래그 선택 → 놓을 때 고른 행 전부 체크. 누르는 동안 1~2px 움직이면 생긴다.
- 수정: 누르는 동안의 `MouseMove` 를 먹는다(트리 · 리스트 판 둘 다). 시험 `Framework/tests/test_check_drag.py` 22/22(수정 전 5/22). GUI 확인 아직.
- `A00240_PathTool` v01.40: 같은 증상이 Junction > `Tree...` 팝업(폴더 체크)에 있었음을 확인(수정 전 동작으로 재현 18개 → 지금 2개). 공용 수정으로 함께 고쳐져 툴 코드는 그대로, 기록만.
- `A00630_MotionPathEditor` v01.34: Paths 리스트의 **눈 아이콘**은 공용 모듈이 아닌 툴 자체 필터라 따로 남아 있었다. mayapy 로 재현(0행 선택 → 6행 눈 → 0~7 전체 선택 → 다음 눈 클릭에 8개 전부 숨김) → 누르는 동안의 이동 · 놓기를 먹게 수정. `test_path_eye_drag` 19/19(수정 전 8/19).

## 2026-12-08

> [!summary] **`A00240_PathTool` v01.39 — Tree 탭에서 바꾼 창 크기 유지** `#A00240_PathTool`
- 요청: Tree 탭에서 창 크기를 바꾸고 다른 탭을 봤다가 돌아오면 크기가 바뀐다 → 그대로이게.
- 원인: 탭을 바꿀 때마다 공용 `tabFit` 이 창 높이를 현재 페이지에 다시 맞춘다(v01.31). 재현 = Tree 700 x 520 → ShortCut → Tree 가 700 x 507.
- 수정(`main_window`): 탭을 떠날 때 들어왔을 때와 크기가 다르면 적고(`_on_tab_changed`), 돌아와 `tabFit.fitted` 직후 그 크기로(`_on_tab_fitted`). Tree 만(`_keep_size_tabs`), 실행 중에만 기억. 공용 tabFit 은 손대지 않음.
- 검증: 오프스크린 9/9(수정 전 3/9). tabFit 전수 시험(mayapy)에서 A00240 실패 없음 — 다른 툴 6건 실패(A00540 · A00620 · A00650)는 이 수정과 무관, 손대지 않음.

> [!summary] **`B00000_License_Checker` v01.01 — 온라인 해지 검사 추가 (해지한 라이선스가 VALID 로 보이던 문제)** `#B00000_License_Checker`
- 증상: 매니저에서 `JLIC-20261208-DCD9` 를 해지하고 해지 저장소를 푸시했는데 검사기는 계속 `VALID`. 원격 `revocation.json` 에는 정상 게시돼 있었다.
- 원인: 검사기가 오프라인 검사 `evaluate_file` 만 불렀다. 해지 대조 `evaluate_online` 은 `guard()` 안에서만 호출 → 릴리즈 툴은 `REVOKED`, 검사기만 `OK`.
- 수정: `main_window._apply_online` — 오프라인 통과분에 `evaluate_online` 을 더함(guard 와 같은 순서). 해지 목록은 `Search` 한 번에 한 번, 통과 파일이 없으면 네트워크 안 씀. 새 표시 `REVOKED` · `OFFLINE_STALE` · `VALID (OFFLINE)`.
- 검증: UI 시험 20 → 24(해지 · 오프라인 · 기록 없음 · 복귀, 온라인은 주입), 실제 해지된 파일로 창을 띄워 `NOT VALID [REVOKED]` 확인.

> [!summary] **라이선스 방식 C 전면 구현 — `Framework/license` 온라인 해지 · 릴리즈 빌더 guard 주입 · 매니저/해지/V02 세 저장소** `#licensing`
- 계획서: `JUN_Tool_Licensing_plan`(결정 D1~D12 확정) + 신규 `JUN_License_C_Rollout_plan`(계획서만으로 구현 가능한 상세판). 두 문서 Dnable_repo/dev 푸시(`eb2f0b1b`).
- S2 `Framework/license`: `online.py`(서명된 `revocation.json` GET·검증, urllib) + `guard`/`ENFORCE`(관찰 모드) + `evaluate_online`(서버시각 만료 교정 · 오프라인 7일 · 시계 되돌림 방어) + `state.json`. 시험 22 신규(+기존 66 회귀 없음).
- S5 `A00510_release_builder`: 진입 함수(run/main)에 guard 자동 주입(도크스트링 보존·멱등) + `enforce_license`(복사본만 `ENFORCE=True`) + LICENSE 작성. 실제 6툴 compile 포함 시험 43.
- 세 저장소 로컬 구성(외부 push 는 그 턴 요청 시만): 매니저 `0031_JUN_License_Manager`(issue/revoke CLI · vendored 검사 로직 · 대장 · 골든 시험, 개인키는 repo 밖) · 해지 `0031_maya_python_Release_Revocation`(초기 빈 `revocation.json` 서명) · V02 `0030_maya_python_Release_v02`(5툴+검사기, guard 관찰 주입, MIT→독점 LICENSE, 설치 스크립트 V02 리타깃).
- 집행 = **관찰(`ENFORCE=False`) 시작** → 기존 사용자 안 막힘(라이선스 배포는 사용자 요청으로 보류). 기본 만료 90일 · 유예 7일 · 오프라인 7일.
- 남음: 매니저 PySide 발급 창(P2 꾸밈 — CLI 로는 동작), 외부 3저장소 push(요청 시), 준비되면 `enforce` 전환 빌드.

> [!summary] **`B00000_License_Checker` v01.00 — 라이선스 파일 검사기 + `Framework/license/` 검사 로직 (라이선싱 계획 P1)** `#B00000_License_Checker`
- 요청: `JUN_Tool_Licensing_plan` 맥락에서 라이선스 파일을 PC 에서 찾아 유효한지 알려 주는 간단한 UI. 작업 전 타당성 판단 → 스탠드얼론 가능 여부 질문 → **진입점 두 개(마야 셸프 + 윈도우 스탠드얼론)** 로 결정, 계획서 먼저 작성.
- 검사 로직은 툴이 아니라 `Framework/license/` 에 (`ed25519` · `machine_id` · `jun_license`) — 릴리즈 툴이 부를 `check(tool_name)` 와 같은 코드. 순서 = 서명 → PC 지문 → 만료(+유예) → 툴 범위, 서명이 틀린 파일의 내용은 싣지 않는다.
- 결정(계획서 3장): 서명 검증 = **순수 파이썬 Ed25519**(마야에 `cryptography` 없음, RFC 8032 벡터로 고정) · PC 지문 = `MachineGuid` + 볼륨 시리얼 해시(MAC 은 VPN · 가상 어댑터로 흔들림) · 폴더 = `<Documents>/maya/JUN_License`(윈도우 API 로 구해 마야 안팎이 같은 곳) · 개인키는 저장소 밖 `~/.jun_license`.
- 발급 CLI `dev/license_issuer/issue_license.py`(keygen · pubkey · issue + 발급 대장 jsonl), 키쌍 생성 후 공개키를 `jun_license.TRUSTED_PUBLIC_KEYS` 에(작업 중 계획서에 추가된 3-4 · D8 = 공개키 신뢰 목록을 반영, 개인키 암호화 D9 는 미정).
- 창: Machine ID + Copy · Tool 칸 · Search / Browse / Open License Folder · 파일 목록 · 결과 띠(초록 / 노랑 / 빨강) · Details · 로그. 경로 라벨이 창 최소 폭을 658 로 밀던 것 → 읽기 전용 입력 칸(321).
- 시험: 순수 66/66(python 3.11 · mayapy 3.10) · 오프스크린 UI 20/20 · 실제 키 발급 → `check()` 통과 · `mayapy` 스탠드얼론 실행(maya 미import) · 마야 `run(True)` 리로드 경로. **마야 GUI · bat 더블클릭 · 다른 PC 지문 확인 대기.** 배포(릴리즈 빌드)는 하지 않음.
- 문서 `docs/B00000_License_Checker.md` · 계획서 `docs/plans/B00000_License_Checker_plan.md`.

## 2026-12-07

> [!summary] **`A00009_JUN_Tools_Loader` v01.01 — 안 연 탭이 빈 셸프로 저장되던 버그 · 다른 PC 경로 아이콘 동봉** `#A00009_JUN_Tools_Loader`
- 사용자 질문(아이콘이 2 개뿐인데 정상인가)으로 실제 프로파일을 보니 `JUN_01_Def_02` 는 정상(JUN 툴 아이콘 42 = `{{JUN_ALL}}` 경로, 동봉 2, 내장 1)이지만
  `JUN_01_Def_01`(버튼 50)이 **0 개로 저장**돼 있었다. 원인 = '로드됨' 판정에 optionVar `shelfLoad<i>` 를 썼는데 prefs 에 지난 세션 값이 남는다.
- 수정: 실제 버튼 수만 보고, 얻은 셸프가 비었는데 파일에 버튼이 있으면 파일을 저장. 다른 PC 절대 경로 아이콘은 같은 이름을 이 PC `prefs/icons` 에서 찾아 동봉.
- 시험: 순수 30/30(새 R0~R3, 옛 코드로 돌려 R1b · R3 실패 확인) · git 13/13 · 드롭 4/4 · UI 17/17.

> [!summary] **`A00009_JUN_Tools_Loader` v01.00 — 셸프 프로파일 저장 · 불러오기 · Pull/Push (계획서대로 구현)** `#A00009_JUN_Tools_Loader`
- 사용자 결정: 저장소 `~/Documents/maya/JUN_Tools_Loader/repo` 고정 + 탐색기로 여는 `Open Folder` 버튼, 원격 = `elom1213/JUN_Tools_Loader_repo` (계획서에 기록, 툴 기본값), 나머지 결정은 기본값.
- 체크한 셸프 → 프로파일 저장(스냅샷 교체 + New/Updated/Removed 확인), 프로파일 New/Rename/Delete, 읽기 전용 Default(공장 셸프, Shelf1/2 제외),
  Load 는 셸프마다 Overwrite/Create 팝업(Cancel = 그 셸프만, Apply to the remaining). 덮어쓰기 = 탭 비우고 제자리 source(탭 위치 유지).
- 마야 소스 추가 확인: 안 연 탭은 `loadShelf <i>` 로 먼저 만든다(Custom 파일은 `shelf_Shelf1` 일 수 있어 프로시저 이름을 탭 이름에 맞춤), `saveShelf` 는 확장자 없이.
- 아이콘 동봉(절대 경로 · prefs/icons) + `{{JUN_ALL}}` 토큰(구분자 표기 유지). git 은 `profiles/` 만, utf-8 출력, 충돌이면 rebase --abort, 빈 원격 클론(`symbolic-ref`).
- 시험: 순수 25/25 · git 13/13(bare 원격 + 클론 = PC 두 대, 한글 이름, 신원 없음) · 드롭 4/4 · mayapy 오프스크린 UI 17/17. 문법 3.9 호환 확인. **마야 GUI 확인 대기**(2024 · 2023).

> [!summary] **`A00009_JUN_Tools_Loader` 계획서 — 셸프 상태를 프로파일로 저장 · 불러오기 · Push/Pull** `#A00009_JUN_Tools_Loader`
- 요청: 이 PC 마야 셸프 중 체크한 것을 프로파일(생성 · 삭제 · 이름 변경, Default 포함)로 저장하고, 다른 PC 에서 골라 불러오기(있으면 덮어쓰기 / 없으면 생성 팝업), 저장소 Push/Pull, Maya 2023+.
- 마야 2024 MEL 소스로 확인: 셸프 = `shelf_X.mel` 의 `global proc` 하나(버튼에 parent 없음) · 안 열어 본 탭은 버튼 0 개(`shelfLoad<i>` = 0) · `loadNewShelf` 는 같은 이름이면 error · `deleteShelfTab` 은 자체 확인창.
- 방식: `.mel` 통째 저장(안 열어 본 탭은 파일 복사), 덮어쓰기 = 기존 탭을 비우고 그 자리에서 `source` (탭 위치 · optionVar 유지), 새 셸프 = `loadNewShelf`. 프로파일은 별도 private git 저장소 클론(`profiles/` 만 스테이징).
- 이 PC `shelf_Custom.mel` 에 이미 **다른 PC 절대 경로 아이콘**(`C:/Users/admin/.../2022/prefs/icons/...`)이 있음 → 아이콘 동봉 + `{{JUN_ALL}}` 경로 토큰.
- 계획서 `docs/plans/A00009_JUN_Tools_Loader_plan.md`. 다음 = P0 마야 GUI 탐침(부록 13-1, Q1~Q5) → P1 순수 core.

> [!summary] **`A00275_skinTool_V01` v01.50 — Weights > Transfer 의 Mode 에 `Vertex Index`** `#A00275_skinTool_V01`
- 요청: Transfer 의 Mode 가 Closest Point 하나뿐(콤보 비활성) → Vertex Index 도.
- 같은 번호 버텍스끼리 웨이트 복사(인플루언스 이름으로 맞춤), 소스는 첫 번째 하나(Kangaroo `TransferMode.vertexIndex` 와 같은 규칙), 버텍스 수가 다르면 겹치는 번호만.
  선택 버텍스 · 소프트 falloff · 1:1 모드 · Kangaroo 엔진(`iMode=0`) 모두 같은 Mode.
- 함정: maya.api `setWeights` 는 undo 가 안 된다(시험 V2 에서 잡힘) → 바뀐 버텍스만 구간 `setAttr`. 또 `copySkinWeights(closestPoint)` 는 트랜스폼만 돌린 소스에선
  같은 번호를 찾아 시험이 의미 없었다 → 소스 버텍스를 메시 안에서 180도 돌려 비교.
- mayapy `tests/test_transfer_vertex_index.py` 14/14 + 창 시험 4 개 그대로. 마야 GUI 확인 대기.

> [!summary] **`A00630_MotionPathEditor` v01.33 — Paths 리스트 눈 아이콘: 오브젝트마다 경로 보이기 / 숨기기 · Show All** `#A00630_MotionPathEditor`
- 요청: 리스트에 담긴 모든 오브젝트의 경로가 늘 그려진다 → 행마다 눈 아이콘으로 토글, 리스트 위 체크 박스로 전부 토글.
- `PathList`(v01.32 잠금 하위 클래스)에 눈 추가: 아이콘 칸 = [눈 | 자물쇠], 눈 자리 클릭은 뷰포트 이벤트 필터가 받아 토글(선택 안 바뀜, 고른 행 위면 고른 행 전부).
  제목 줄 `Show All`(반쯤 체크 = 일부 숨김). 숨김은 UUID 로 기억. `PathManager.hidden_keys` → 그리기 빈 데이터 · 고르기 제외 · 고른 점 버림, 기즈모 · HUD 주인 = 보이는 첫 경로.
- 함정: 눈 자리를 스타일로 구할 때 `initStyleOption` 만으로는 아이콘 크기가 (-2, -1) → 빈 칸. 뷰가 채우는 `decorationSize` · 자리를 직접 넣어야 했다.
- mayapy `tests/test_path_eye.py` 28/28 + 관련 창 시험 8 개 그대로. 마야 GUI 확인 대기.

## 2026-12-03

> [!summary] **`A00670_MoviePlane` 신규 v01.00 — mp4 를 끌어다 놓고 Create 한 번, 마야 프레임마다 영상 한 장** `#A00670_MoviePlane`
- 계획서 사용자 결정: 캐시 = **영상 폴더 아래 `movie_cache/`**, 나머지 기본값(ffmpeg 미동봉 · Half · 현재 카메라 · 트림 없음 · 다른 툴 안 건드림).
- core: ffprobe → 씬 fps 로 리타임한 jpg 시퀀스(+ wav) 추출, 같은 영상 · 옵션이면 재사용(메타 + 장수 검사), 실패 · 취소면 폴더 삭제.
  이미지 플레인은 자동 time 연결을 끊고 `frame` expression(시작 프레임 = `jun_startFrame` 숫자 하나), 소리 · 재생 범위, undo 한 번에 전부 제거.
- UI: Create(드롭 / Browse, 예상 장수 · 용량, Timing 3 모드, 카메라 Current / Selected / New / Free) · Manage(목록, Start · Opacity · Outside, Relink · Rebuild · Delete).
- 새로 실측: 마야는 숫자로 시작하는 노드 이름의 앞 숫자를 뗀다(→ `mov_` 접두사) · `currentTime(36.9999)` 은 37 · fps 를 바꾸면 키는 초 단위를 유지(48 → 59.94).
- 시험: 순수 29/29 · mayapy 22/22 · 오프스크린 UI 16/16. 사용법 `docs/A00670_MoviePlane.md`, 포트폴리오 EN/KR 4-4. **마야 GUI 확인 대기**(계획서 P0 · S1~S4).

> [!summary] **`A00670_MoviePlane` 계획서 — mp4 를 마야 프레임마다 한 장면씩** `#A00670_MoviePlane`
- 요청: `file1.useFrameExtension` 처럼 영상을 프레임마다 보되, 마야 기본 이미지 시퀀스 방식보다 쉽게. 계획서만 보고 구현할 수 있을 정도로.
- 방식: ffmpeg 로 이미지 시퀀스 캐시(재사용) + 이미지 플레인 + expression. mp4 드롭 → `Create` 한 번(소리 · 재생 범위 · fps 리타임 포함).
- mayapy 2024 실측: 이미지 플레인은 `useFrameExtension` 만 켜도 time 이 자동 연결되지만 **그 unitConversion 이 생성 때 fps 로 굳어** 씬 fps 를 바꾸면 틀린 장(37 → 30)을 보인다 → 연결을 끊고 `frame` expression 으로(fps 바꿔도 37). `frameOffset` 은 값에 안 보여 안 씀, `sound` 는 mp4 를 못 읽음 → wav 추출.
- 계획서 `docs/plans/A00670_MoviePlane_plan.md`. 다음 = P0 마야 GUI 탐침(부록 10-1) → P1 순수 core.

> [!summary] **`A00450_manipulatorTool` v01.04 — Move 슬라이더 값이 이동 매니퓰레이터 굵기에 안 들어가던 것** `#A00450_manipulatorTool`
- 요청: Move 슬라이더를 바꿔도 이동 매니퓰레이터 선 굵기가 안 바뀐다.
- 원인: 도구별 굵기는 전역 `manipOptions -lineSize` 하나를 `ToolChanged` scriptJob 에서 갈아 끼우는 방식인데, 알림 순간 `currentCtx()` 가
  아직 **이전 도구**라(A00630 v01.02 에서 GUI 확인한 것과 같은 함정) `W` 로 바꿔도 이전 도구의 굵기를 밀어 넣었다.
- 수정: 판단을 idle 로 미룸(`evalDeferred` lowestPriority, 몰려온 알림은 한 번, 창 닫힌 뒤엔 무시). 비활성 도구 슬라이더를 움직이면 "도구를 켜면 보인다" 로그 한 번.
- mayapy `tests/test_tool_switch.py` 11/11(GUI 순서 흉내: 알림 = 이전 도구 → idle 큐), 오프스크린 UI 로그 확인. 마야 GUI 확인 대기.

> [!summary] **소개 문서 폴더 `docs/intro/` 신설 · `A00630_MotionPathEditor` 소개 문서** `#A00630_MotionPathEditor`
- 처음 쓰는 애니메이터 안내(설치 · 5분 따라하기 · 조작표) + 게임 · 애니메이션 회사 채용 담당자용 강점(마야 Motion Trail 대비 표, 문제 → 한 일 → 결과) + English version.
- portfolio 에 만들었다가 사용자 요청으로 전용 폴더 `docs/intro/` 로 이동, 목록 `docs/intro/README.md`.

> [!summary] **소개 문서를 JUN_Study 로 이주 — `docs/intro/` 폐지** `#docs`
- 툴 소개 문서는 근무지를 따라다닐 커리어 자산이라 개인 학습 저장소 `JUN_Study/PortFolio/` 로 통째로 옮겼다(사용자 결정). 새 번호 대역 `003000~`.
  - `docs/intro/A00630_MotionPathEditor_intro.md` → `PortFolio/003100_A00630_MotionPathEditor_intro.md`
  - `docs/portfolio/JALI_LipSync_notion_intro.md` → `PortFolio/003000_JALI_LipSync_intro.md`
- 이 저장소를 가리키던 상대 링크 · 경로(사용 안내 · 계획서 · 드롭 파일 · `portfolio_KR.md`)는 GitHub URL(`JUN_Dnable` 의 `dev`)로 교체.
- `docs/intro/README.md` 는 지우고 내용은 `PortFolio/README.md` 번호 대역 설명으로 옮김. 앞으로 소개 문서 요청은 JUN_Study 에서 만든다.

---

## 2026-12-02

> [!summary] **`A00030_quickTool_V02` v02.11 — Select Loop 탭: 리스트의 오브젝트를 차례로 선택 → 해제 반복** `#A00030_quickTool_V02`
- 요청: 탭을 하나 만들고, TSL 에 담은 오브젝트를 순서대로 루프를 돌며 선택 · 선택 해제를 반복.
- 창을 탭 두 개로(기존 섹션 = `Quick`, 새 `Select Loop`). Select Time · Deselect Time(0 = 해제 없이 다음) · Repeat · 고른 행부터 시작 ·
  도는 중 시간 · 리스트 변경 즉시 반영 · 지운 항목은 경고 한 번 후 건너뜀 · Stop 은 그 순간 선택 유지 · 창 닫으면 멈춤.
- 선택은 OpenMaya `MGlobal` 로 — `cmds.select` 는 단계마다 undo 가 쌓여 이전 작업 undo 를 밀어낸다. 코어 `app/core/select_loop.py`.
- mayapy 17/17(실제 타이머로 순서 · 경고 · 자동 정지 · undo 큐 불변). 마야 GUI 확인 대기.

> [!summary] **`A00660_MayaUITheme` v01.02 — Tint 탭: 마야 원래 UI 의 명도 · 채도 그대로, 색상만** `#A00660_MayaUITheme`
- 요청: qss 대신 기존 마야 UI 와 같은 명도 · 채도로 색만 다른 UI 프리셋을 적용해 보고 싶다.
- 구현: 앱 QPalette 를 HSL 로 변환(qss 아님 → 마야의 켜짐 / 꺼짐 표현 그대로). 마야 회색은 채도 0 이라 색상만으로는 안 바뀌므로 Accent(채도 있는 색 = H 만 교체) + Tint(회색에 0 ~ 30 % 채도, 명도 유지). 프리셋 `data/tint_presets.json` 10 개, 견본 전 / 후, qss 테마와 한 번에 하나, Restore 는 둘 다. 탭 Tint / Theme (qss) + 공용 tabFit.
- 시험 66/66(Purple: `#5285a6` → `#7552a6`, `#444444` → `#433d4b`). 마야 GUI 확인 대기 — 마야 위젯이 실제로 팔레트를 따르는지.

> [!summary] **`A00660_MayaUITheme` v01.01 — 토글 버튼 켜짐 / 꺼짐이 같은 모양이던 문제 · 마야용 qss 폴더 · State Check** `#A00660_MayaUITheme`
- 보고: purple_dark 에서 F1(메시 선택 막기 토글)을 눌러도 아이콘 모양이 같음.
- 원인: 툴 창 qss 22개 모두 버튼 `:checked` 규칙이 없음(`:checked` 는 체크박스 · 라디오 indicator 뿐, QToolButton 규칙 없음) → 앱 전역 `QWidget` 배경이 두 상태를 한 색으로 칠함. 오프스크린 재현: checkable QPushButton 두 상태가 픽셀까지 같음. 비활성 글자도 활성과 같은 색.
- 수정: 새 폴더 `Framework/styles/maya_ui/` 22개(생성기 `app/core/maya_qss.py`, 테마 색에서 checked · hover · pressed · disabled · 선택 행 색 계산, 손 고친 파일은 해시로 감지해 안 덮음). 툴 창 qss 는 그대로.
- State Check: Snapshot → 핫키 → Compare 로 상태가 바뀌었는데 모양이 같은 버튼을 마야 안에서 찾음(그림 비교, 버튼은 안 누름).
- 시험 47/47(22 테마 × 버튼 3종 × 두 모드 구분). 마야 GUI 확인 대기 — 마야 실제 버튼 클래스는 State Check 로 확인.

> [!summary] **`A00660_MayaUITheme` 신규 v01.00 — 마야 전체 UI 테마 적용 · 복구** `#A00660_MayaUITheme`
- 요청: 계획서대로 제작. 결정 = 범위 기본 Whole application · Colors only 기본 켬 · 마야 시작은 늘 기본 UI.
- 구현: `QApplication.setStyleSheet`, 원본은 앱 동적 프로퍼티(리로드 · 바꿔 끼우기에도 유지), 충돌 감지(다른 코드가 시트를 바꿨으면 Restore 가 묻는다), 범위 한 번에 하나, 비상 복구 `t.restore()`, 툴 창은 자기 테마. 런처 UTIL > Scene 에 버튼.
- 발견: Colors only 도 버튼은 줄어든다(border → Qt 가 기본 여백을 버림, 25 / 30 / 19 px). 문서 한계에 기록.
- 시험 `tests/test_maya_ui_theme.py` 34/34 (mayapy 오프스크린). 마야 GUI 확인 대기.

> [!summary] **`A00660_MayaUITheme` 계획서 — 마야 전체 UI 테마 적용 · 복구** `#A00660_MayaUITheme`
- 요청: `Framework/styles` qss 로 마야 전체 UI 색을 바꾸고 원래대로 되돌리는 툴이 가능한지 진단 + 계획.
- 진단: 가능 — A00510 v01.04 사고(`QApplication.setStyleSheet` 가 마야 전체로 번짐)가 실증. 원본 시트 문자열을 `QApplication` 프로퍼티에 보관(리로드에도 유지) → 복원, 마야 재시작 = 자동 원복. 함정 8 개(크기 속성 → `Colors only` 필터, 직접 그리는 위젯 미적용, repolish 비용, 다른 코드와 충돌 등).
- 계획서 `docs/plans/A00660_MayaUITheme_plan.md`. 다음 = P0 마야 GUI 탐침(부록 스니펫) + 사용자 결정 3 개.

> [!summary] **`A00220_BackupTool` v01.25 — Marble 관찰 파형(사인 곡선)** `#A00220_BackupTool`
- 사용자 아이디어: 위아래로 움직이는 빛을 따라 사인 곡선을 만들고 기능에 반응하게 → 눈의 빛이 훑은 자취가 시간 흐름을 따라 곡선(지진계 · 오실로스코프).
- 반응: 레인 교차 = 관찰 점, 저장 = 붉게 튐, 대기 = 남은 대기만큼 빨라짐(최대 x1.9), 백업 = 금빛 펄스가 곡선을 거슬러 달림, 주기 백업 = 절반 빠르기, 정지 = 일직선.
- 처음 0.62 Hz 고정은 Shrink 에서 빗살처럼 촘촘 → 화면 위 파장(레인 폭 30%, 36 ~ 80 px) 기준으로. 평소 부분은 경로 하나로 그려 2.8 ms/프레임. 파형 12/12 · Marble 20/20 · 폭 5/5. GUI 확인 대기.

> [!summary] **`A00220_BackupTool` v01.24 — 줄인 창 넓히면 애니가 끝까지 커짐 · 저장 순간 화면 반짝** `#A00220_BackupTool`
- 보고: 줄인 창을 가로로 늘리면 어느 폭(220px) 뒤로는 애니메이션이 안 커짐 → 헤더 행의 빈 공간(stretch 1)이 남는 폭을 가져가고 애니는 비율 0. 줄어든 동안 애니 1 · 빈 공간 0 으로(A00240 방식).
- 요청: 저장 순간 애니 화면 전체가 살짝 밝게 반짝 → Marble 에 0.45초 민트빛 흰색 덮개 + 밝은 테두리(휘도 47 → 104 → 0.5초에 원래대로).
- 오프스크린: 폭 따라가기 5/5 · Marble 20/20 · 줄인 크기 24/24. GUI 확인 대기.

> [!summary] **줄인 창 크기 기억 — `A00240` v01.38 · `A00210` v01.64 · `A00220` v01.23 (+ JUN_Memo v01.15 · JUN_DeathCalendar v01.18 · JUN_Library v01.06)** `#A00240_PathTool` `#A00210_FileManager` `#A00220_BackupTool`
- 요청: Shrink 한 뒤 줄인 창 크기를 바꾸고 펴었다 다시 Shrink 하면 처음 크기(272 x 155)로 돌아간다 → 최신 크기로. 대상 6툴.
- 구현: 줄어든 동안 `resizeEvent` 가 크기 기억(전환 중은 `_shrink_switching` 으로 제외) → 다음 Shrink 에 그 크기, 펴기 직전 · 닫을 때 설정 파일(`shrunk_size`)에 저장.
- 오프스크린: Maya_Python 3툴 24/24 · 애니 검증 19 · 17 · 20 그대로. 다른 저장소 셋은 각자 시험에 추가(Memo 25/25 — 상태 읽기가 키를 골라 담아 `shrunk_size` 를 버리던 것 수정, DC 새 시험 통과 · 기존 4개 실패는 HEAD 에서도 같음, Library 23/23). GUI 확인 대기.

> [!summary] **`A00220_BackupTool` v01.22 — 상태 애니메이션 "Marble"(옵저버 + 디바운스) · `A00210` v01.63 자두색 · 알고리즘 문서** `#A00220_BackupTool` `#A00210_FileManager`
- 요청: A00220 은 "파일을 관찰하다 저장 이벤트에 반응" 을 표현하면서 기능상으로도 저장 순간 눈에 띄게 → 추천 넷 중 **마블 다이어그램 + 디바운스(ReactiveX)**. A00210 바탕이 A00240 과 같다 → 다른 색. 지금까지 애니가 표현한 알고리즘을 문서로.
- A00220: 파일 레인 · 관찰자 눈 · 저장 구슬(번쩍) · `debounce` 시계 링(재저장 = ✕ 취소 + 리셋) · 백업 금색 별. 공룡과 같은 신호, `View > Status Animation`(Marble 기본), 평소 · Shrink 두 자리. 오프스크린 20/20.
- A00210 v01.63: Log Replay 바탕 짙은 자두색(A00240 남색 · A00220 숲 녹색과 구분). 새 문서 `docs/Shrink_Animations.md` — 툴별 애니메이션 = DFS / 이벤트 소싱 / 옵저버 + 디바운스. GUI 확인 대기.

> [!summary] **`A00210_FileManager` v01.62 — Shrink 애니메이션 "Log Replay" + 선택 메뉴** `#A00210_FileManager`
- 요청: A00240 처럼 예쁘고 복잡한 알고리즘 애니메이션, "파일에 기록된 로그를 보고 미리 이해한다" 강조 → 후보(Merkle 동기화 · Git 그래프 · 역색인 등) 중 **로그 재생(Event Sourcing)** 선택, 끝없이 재생되게.
- 구현: 로그 테이프가 끝없이 흐르고 읽기 선을 지나는 줄마다 빛이 카드로 날아가 썸네일 타일 · 제목 · 작업자 점을 채움 → 금색 ✓ → 기둥으로(위로 흐름). 바퀴 없음, 카드 3.2초.
- `View > Shrink Animation`(Log Replay 기본 / Folder), PC 단위 `ui_state.json`. 오프스크린 17/17 · 기존 시험 51 · 43 · 24 · 캡처. GUI 확인 대기.

> [!summary] **`A00240_PathTool` v01.37 — 가지 하나씩 교체(탐색 안 끊김) · 노드 2 배** `#A00240_PathTool`
- 요청: 그래프 전체가 바뀔 때 탐색이 멈춘 것처럼 보임 → 탐색하지 않는 깊이 1 경로만 바꿔 모양을 바꾸면 끊기지 않는지 진단 후 반영. 노드 크기 2 배.
- 진단: 아무도 안 지나는 깊이 1 가지는 23% 순간에만, 1.3초 내내는 11% → 기다리지 않고 **은퇴**(새 탐색에서 빼고 → 지나던 탐색 끝나면 사라짐 → 새 가지 자람 · 재배치).
- `Scene`(바퀴마다) → `World`(앞으로 6초 계획 · 지난 것 버림). 150 시드 x 60초: 탐색 중 노드 사라짐 0 · 교체 60초에 14 ~ 20번. 오프스크린 19/19. GUI 확인 대기.

> [!summary] **`A00240_PathTool` v01.36 — Path Search 탐색 3 갈래 동시** `#A00240_PathTool`
- 요청(튜닝): 경로 하나씩이던 탐색을 3 개 동시에, 단 한꺼번에가 아니라 0.5 ~ 1초 간격으로 엇갈려 출발해 쉬지 않고 탐색하는 느낌. 바퀴마다 그래프가 바뀌는 것은 유지.
- 구현: 갈래별 `Run`(DFS → 발견 → 머무름 → 흔적 사라짐) 을 바퀴 시작 때 미리 계획, 갈래마다 색(청록 · 보라 · 민트), 같은 순간 같은 목표 피함. 한 바퀴 9초 · 탐색 6 ~ 9 번.
- 400 시드 통계 · 오프스크린 18/18 · 12 시각 캡처. GUI 확인 대기.

> [!summary] **`A00240_PathTool` v01.35 — Shrink 애니메이션 "Path Search" + 선택 메뉴** `#A00240_PathTool`
- 요청: JUN_Memo · JUN_DeathCalendar 처럼 꽉 채운 Shrink 애니메이션, 검색 알고리즘 시각화처럼 노드 · 선으로 경로와 하위 경로, 탐색 중은 밝게 빛나게, 노드 · 경로는 많이(복잡하게). 기존 것과 메뉴에서 선택.
- 계획서 `docs/plans/A00240_PathTool_shrink_search_anim_plan.md` 를 쓰고 8장 전부 추천안으로 구현: 짙은 남색 화면 · 노드 24 ~ 36 개 그래프 · DFS(막다른 가지는 식음) · 청록 후광 + 꼬리 달린 빛 알갱이 · 별 + 금색 경로 · 5.6초 바퀴마다 다른 트리.
- `View > Shrink Animation` (Path Search 기본 / File Tree), `data/ui_state.json` 에 기억. 1000 시드 · 오프스크린 18/18 · 캡처 확인. GUI 확인 대기.

> [!summary] **`A00470_MaterialTool` v01.17 — Name Check 머티리얼 자동 리스트업** `#A00470_MaterialTool`
- 요청: Meshes 리스트에 오브젝트를 담으면 `List Materials` 를 안 눌러도 아래 Material 표에 머티리얼이 자동으로.
- 구현: TSL 모델 `rowsInserted / rowsRemoved / modelReset` 을 0ms 싱글샷 타이머로 모아 `on_list_materials` 한 번 (UUID 가 `addItems` 뒤에 붙으므로 바로 부르면 노드를 못 푼다). Select · Add · Remove · Clear · Sort 모두 따라옴, 버튼은 씬 배정 변경 뒤 다시 모으기용으로 남김.
- mayapy 2024 헤드리스: 담기 · 추가 · 정렬(스캔 1 회) · 빼기 · 비우기 모두 표 일치. 마야 GUI 확인 대기.

> [!summary] **`A00630_MotionPathEditor` v01.32 — Paths 리스트 행 잠금** `#A00630_MotionPathEditor`
- 요청: Paths 리스트에서 원하는 오브젝트를 잠가, Set Selected · Add · Del · Up · Down 을 눌러도 제자리에 있게. 행 옆 작은 박스 → 자물쇠 표시.
- 구현: 공용 TSL 하위 클래스 `app/ui/path_list.py` — 체크 박스 + 자물쇠 아이콘, 잠긴 행은 행 번호 고정 · 잠기지 않은 행이 빈 자리를 채움(Up / Down 은 잠긴 행 건너뜀), 다중 체크는 공용 checkList.
- 시험 `tests/test_path_lock.py` 27/27, 창 시험 8 개 그대로 통과. 마야 GUI 확인 대기.

> [!summary] **`A00630_MotionPathEditor` v01.31 — 카메라를 놓을 때마다 메시 고스트를 다시 굽던 문제** `#A00630_MotionPathEditor`
- 보고(Maya 2023 · Win10 · Parallel, Vivian `0020_vivian_attack_0120.mb`): 카메라를 돌리고 놓을 때마다 고스트가 사라졌다 다시 생기며 뷰포트가 느려짐.
- 원인: `DragRelease` 는 카메라 조작에도 온다 → 고스트 캐시 전부 버림 → 다시 굽기. 실측(Maya 2024 mayapy, 메시 3 개 41,766 점): 약 200 ms/프레임 x 6 + 그리기 데이터 0.4 s = 놓을 때마다 약 1.6 s, 구운 프레임만 그려져 하나씩 다시 생김.
- 수정: 놓을 때 현재 프레임 메시 자세를 기준과 비교해 같으면 안 굽기(같은 씬 20 ~ 40 ms) · 다시 굽는 동안 예전 그림(stale) 유지. 시험 `tests/test_ghost_camera_release.py` 12/12 · 기존 41 · 18. 마야 2023 GUI 확인 대기.

## 2026-12-01

> [!summary] **`A00650_SegmentSkin` v01.09 — S9 Proxy Cut at planes · 계획 완료** `#A00650`
- Proxy `Cut at planes`: 주인이 다른 에지를 자식 plane / Between 판 교점에서 잘라(polySubdivideEdge → 이동 → polyConnectComponents) 조각이 plane 위에서 끝남, 넓이 보존.
- TBM Body Cut 1,977 에지 · 63 조각 5.5 s. **계획서 S0~S9 완료, 시험 279/279.** 포트폴리오 EN/KR 3-6 추가. 마야 GUI 확인은 아직.

> [!summary] **`A00650_SegmentSkin` v01.08 — S8 Proxy Meshes (면 나누기)** `#A00650`
- Proxy 탭: 분할 → 면 주인 다수결 → 조인트별 메시(여러 메시 합치기, Skin Joint 따름), 유틸 노드 없이 조인트를 따라감.
- 마야는 한 undo 묶음에서 복제 + 면 지우기를 여러 번 하면 redo 를 재현 못 함(실측) → 기록 밖에서 만들고 `segRecordCreated`(MDagModifier) 로 undo/redo 등록.
- TBM Body 프록시 63개 4.2 s. 시험 268/268.

> [!summary] **`A00650_SegmentSkin` v01.07 — S7 Place Between Chains** `#A00650`
- Place Between Chains: 두 체인 사이 휜 판(원본 공식, 폭은 행별), Auto 에서는 판 반대편 버텍스만 상대 체인으로(체인 안 관절 경계 유지), Kangaroo 에서는 판이 B 의 plane.
- Mirror · Export/Import 에 짝 포함. TBM 검지/중지: 판을 30% 옮기면 152 vtx 이동, 다른 조인트 변화 0. 시험 249/249.

> [!summary] **`A00650_SegmentSkin` v01.06 — S6 Preview · Export/Import · Skin Joint · Select Unassigned · 문서 · 런처** `#A00650`
- Preview(임시 색 복제본, undo 밖, 저장 · 새 씬 · 창 닫기 전 자동 끔) · Export/Import JSON(조인트 공간, 겹치는 짧은 이름은 건너뜀) · Set Skin Joint · Select Unassigned.
- 툴 문서 `docs/A00650_SegmentSkin.md` · 런처 RIG `Skin & Motion` · README 리깅 목록. 시험 225/225.

> [!summary] **`A00650_SegmentSkin` v01.05 — S5 Mirror 탭** `#A00650`
- Mirror 탭: 짝 표(Name / Position / Middle / Manual) · Set Target · Axis · Direction · Create missing · Mirror Selected / All.
- 짝은 경로 조각별 공용 미러 토큰 → 같은 루트 조인트 안 위치(같은 자리의 Root_Hair 로 새지 않음). 사이드 = CV 반전 + V 반전, 없는 plane 은 Create 규칙으로(원본 B6) · priority 복사(B7).
- TBM: upperarm_r plane 지우고 Mirror All → Root_Body 쪽에 다시 생성. 시험 204/204.

> [!summary] **`A00650_SegmentSkin` v01.04 — S4 Skin 탭 · Bind (새 · 기존 skinCluster)** `#A00650`
- Skin 탭: Meshes(컴포넌트 가능) · Auto/Kangaroo · Smooth · Max Influences · New/Existing(Joint Locks · Blend) · 바인드 포즈 Check / Go to Bind Pose · Bind. Bind 뒤 plane 트리 Verts 열.
- 웨이트 쓰기를 undo 되는 플러그인 명령 `segSkinSetWeights` 로(setAttr 5.62 s → 1.02 s, 실씬 Body 19,709 vtx). 원본 B1(메시 여러 개) 해결.
- TBM: Hair plane 그룹이 있어도 Body 결과 동일, 원본 Body skinCluster(92)에 Existing OK. 시험 174/174.

> [!summary] **`A00650_SegmentSkin` v01.03 — S3 분할 코어 (Auto · Kangaroo) + 원본 대조** `#A00650`
- `segment_classify`: Auto(가까운 뼈 + plane 경계) · Kangaroo(원본 중첩) · 휜 plane 근사 + 경계 띠만 closestPoint.
- **원본과 대조**: Kangaroo 모드가 원본 createSkinCluster 와 모든 버텍스 같음, 이름 전부 바꾸고 skeleton 그룹 없애도 같음(조건 제거 증명). Auto 법선 = 원본 +X/`_r_` 규칙.
- 원본 B15 발견: 헤드리스에서 미평가 plane 을 복제하면 원점 plane 으로 판정. TBM Body 분할 62/67 · 0.13 s. 시험 130/130.

> [!summary] **`A00650_SegmentSkin` v01.02 — S2 Planes 탭 UI** `#A00650`
- Planes 탭: Plane Group · Joints(Add Hierarchy) · **Exclude Joints**(세트 Add = 멤버 펼침, 그룹에 저장) · 옵션(optionVar) · Create / Add Planes to Selected · plane 트리(Priority · Normal = Re-aim · CV · Verts) · 고치기 버튼.
- Delete 키로 지우면 노드 삭제 콜백이 트리를 다시 읽는다. 시험 104/104.

> [!summary] **`A00650_SegmentSkin` v01.01 — S1 core: plane 데이터 · Create · Add · Exclude Joints** `#A00650`
- `segment_data`: 마커 그룹 · `segJoint` message 링크(이름 규칙 없음, 같은 이름 안전) · 계층은 매번 계산 · Exclude Joints 를 그룹 `segExclude[]` 에 저장 · 세트 펼치기.
- `plane_builder`: Create / Add(plane = `joint.worldMatrix[0] → offsetParentMatrix` 직결, 조인트 로컬 CV) · Auto/±XYZ 법선 · 크기 · 자동 priority · Rebuild / Reset / Re-aim / Flip.
- TBM 실씬: auxJnt 50 제외 → 68 → plane 67(root 건너뜀) 0.18 s, Root_Hair 로 새지 않음, 오른쪽 −X 축도 법선 = 자식 방향, Delete 후 잔여 0. 시험 81/81.

> [!summary] **`A00650_SegmentSkin` v01.00 — S0 툴 뼈대 + 계획서 `Exclude Joints`** `#A00650`
- 계획서: 제외를 세트 이름 칸(`Exclude Sets`)에서 **`Exclude Joints` 리스트**(리스트업 · 추가 · 삭제, 세트를 골라 Add 하면 멤버 조인트로 펼침, plane 그룹 `segExclude` 에 저장)로 — 사용자 요청.
- S0: 창 · 탭 4개(Planes / Mirror / Skin / Proxy, 빈 페이지) · 로그 · tabFit · `__dragDrop_A00650.py`(셸프 `SegSkin`) · 아이콘 · `tests/run_all.py`. 시험 13/13.

> [!summary] **`A00480_FileTool` v01.23 — Export 때 File name 이 비었으면 경고 팝업** `#A00480_FileTool`
- 요청: Set Name 을 안 눌러 File name 이 비어도 그대로 Export 됨 → 비었으면 경고 팝업, 이름을 세팅하지 않았다고 알리기.
- 원인: `core.export_sets` 가 빈 파일명을 세트 leaf 이름으로 대신해 내보냈다.
- 수정: `ExportTab.on_export` 가 규칙 검사 전에 세트마다 File name 확인 — 비었음 · 모자람 · 빈 칸이면 `File name not set` 경고 창(빠진 세트) + `[WARN]` 로그, 파일 0 개. 시험 `tests/test_export_filename_required.py` 11/11.

> [!summary] **`A00650_SegmentSkin` 계획서 확정 — 테스트 씬 실측 · Auto 분할 · 재개 절차** `#A00650`
- 결정: 이름 `A00650_SegmentSkin` · leftover = 가까운 뼈 조인트 · P2(Between Chains · Proxy) 포함 · 삭제는 Delete 키.
- 테스트 씬 `JP__TBM_Basic_1050.mb` 실측: Root_Body 118 조인트 − auxJnt 50 = 68, Root_Hair 와 같은 이름 84 → 풀패스 전용.
- plane 구속 = `joint.worldMatrix[0] → offsetParentMatrix` 직결, CV 는 조인트 로컬 → **Delete 후 잔여 노드 0**(실측).
- 원본 중첩 방식은 손보지 않은 plane 으로 17/68 조인트 · 좌우 교차 280 → **Auto(가까운 뼈 + plane 경계) 62/68 · 교차 0 · 0.12 s** 를 기본으로, 원본은 Kangaroo 모드로.
- 계획서 [plans/A00650_SegmentSkin_plan.md](plans/A00650_SegmentSkin_plan.md) (진행표 · 재개 방법 맨 위), 스파이크 `tools/A00650_SegmentSkin/tests/spike_tbm_auto_classify.py`.

> [!summary] **`A00650_Segments` 계획서 — Kangaroo Segments(Create · Mirror · SkinCluster) 재구현** `#A00650`
- 요청: Kangaroo Segments 탭 분석 + 같은 기능의 새 툴. 원본 조건(`skeleton` 그룹 + `jnt_m/l/r` 접두사) 없이 고른 조인트만으로.
- 결론: 된다 — 이름이 하던 일 4가지(plane↔조인트 짝 · 계층 · 법선 방향 · 미러 짝)를 message 연결 · DAG 조상 · aim 방향 · mirror_tokens/위치 매칭으로 대신.
- 원본 버그 13 · 리팩토링 5 · 최적화 6 기록. **B1 실측**: SkinCluster 에 메시 2개 이상이면 `np.copy`(길이 다른 배열 리스트)가 numpy 2.2.6 에서 ValueError.
- 이름 추천 `A00650_SegmentSkin`. 계획서 [plans/A00650_SegmentSkin_plan.md](plans/A00650_SegmentSkin_plan.md)(이름 변경). 구현 전, 이름 · leftover 기본 · P2 결정 대기.

> [!summary] **`A00440_SetTool` v01.08 — Add Objects to Sets 에 Mode `n -> n` / `1 -> n`** `#A00440_SetTool`
- 요청: Edit > Add Objects to Sets 가 n -> n 만 된다 → 1 -> n 도 고를 수 있게.
- `n -> n  (row order)`(기본, 원래 규칙 - 행 순서 1:1, 세트가 하나면 전부 그 하나에) / `1 -> n  (every set)`(Objects 의 오브젝트 전부를 Sets 의 모든 세트에). core `pair_objects_with_sets(mode)` · `run_add_objects_to_sets(mode)`, 전체 undo 한 스텝 그대로.
- 시험 `tests/test_add_objects_mode.py` 10/10 (규칙 · 씬 · undo · 오프스크린 UI).

> [!summary] **`A00060_jointTool_V03` v03.17 — Select / Add Start End 가 찍은 순서대로** `#A00060_jointTool_V03`
- 보고: Create > Divide 에서 버텍스 vtx_01 → vtx_02 순서로 찍고 Select Start End 를 누르면 Start / End 가 뒤바뀌어 조인트가 반대로 생기는 경우가 있다.
- 원인: `cmds.ls(sl=True)` 는 컴포넌트를 인덱스 순서로 준다(큰 인덱스를 먼저 찍으면 뒤바뀜, 이웃 인덱스는 `vtx[5:6]` 로 합쳐짐).
- 수정: Divide · Orient · Chain 의 Start 리스트가 Track Selection Order 를 켜 두고(창을 닫으면 원래대로) `ls(orderedSelection, flatten)` 로 읽는다. Select / Add Start End · Add with Pole 7 곳. 시험 `tests/test_startend_order.py` 11/11.

> [!summary] **`A00630_MotionPathEditor` v01.30 — 탭을 바꿔도 Paths 리스트 높이 그대로** `#A00630_MotionPathEditor`
- 보고: Path / Speed / Ghost 탭을 누를 때마다 맨 위 Paths 리스트 세로 길이가 바뀜.
- 원인: 공용 tabFit 이 탭마다 창 높이를 그 탭에 맞추고(화면보다 길면 작업 영역으로 자름), Paths 리스트가 레이아웃 stretch 1 이라 차이를 나눠 가짐(194 / 240 / 210 px). 오프스크린 기본 화면이 작아 모든 탭이 최소로 눌려 처음엔 재현 안 됨 → 화면 높이를 흉내 내 재현.
- 수정: 리스트 세로 정책 Fixed + stretch 0 (214 px 고정), 차이는 탭 영역 · 로그창이. 시험 `tests/test_tab_heights.py` 6/6 · test_ui 58 · speed_graph_ui 60 · mesh_ghost_ui 18 · view_mode 21 · speed_falloff 21 · undo_probe 17.

> [!summary] **`A00630_MotionPathEditor` v01.29 — 메시 고스트(어니언 스킨) · Show 경로/고스트 · 페이스 부분 고스트** `#A00630_MotionPathEditor`
- 요청: 계획서대로 구현. 사용자 답 1 = **경로와 메시 고스트는 서로 독립, 서로의 성능에 영향 없게**(From Paths 버튼 없음), 2~5 = 계획대로.
- Ghost 탭: Before / After / Step · Clip to Range · Style Shaded(반투명 앞 파랑 / 뒤 주황) / Wireframe (template)(T 레이어 회색, Tint) · Opacity · Hide while playing · Refresh. 페이스(버텍스 · 엣지)를 골라 Set Selected / Add = 그 부분만(메시당 한 줄, `GhostMeshList` 가 공용 TSL 의 펼치기를 막음), Whole Mesh · Select Faces. 탭 밖 Show 줄(Paths + Ghosts / Paths only / Ghosts only - Edit Path 막힘).
- 독립: 고스트 전용 감시 `core/ghost_watcher.py`(커브 편집 · undo + prime · DragRelease · timeChanged · 재생 · 저장) · 캐시 · idle 30 ms 나눠 굽기, 경로 코드는 고스트를 부르지 않는다. `PathManager.clear()` 가 고스트 노드까지 지우던 것 → `draw_nodes.delete_all(keep=)`. 경로 드래그 중엔 고스트 굽기를 미룬다(busy 읽기만).
- 굽기 = `MDGContext` 로 `outMesh` + `worldMatrix` (정답 대비 오차 0), 위상은 numpy 한 번(모서리 = `getVertices` 쌍 → unique, `getEdgeVertices` 루프와 같음). 플러그인 2.1 `_draw_mesh_ghost`(kTriangles + kShaded / kLines, x-ray 안 씀).
- 시험 `test_mesh_ghost` **41/41** · `test_mesh_ghost_ui` **18/18** · 기존 A00630 시험 전부 통과(`test_speed_graph_ui` 탭 목록 기대값만 Ghost 추가). **마야 GUI 확인 OK**(사용자 "다 잘 된다", `tests/g0_ghost_gui_probe.py` 항목 전부).
- 시험 씬 함정: `skinCluster(j0, mesh, tsb=True)` 는 j0 하나만 영향 → 자식 조인트 키가 메시를 안 움직여 undo 시험이 헛돌았다.

> [!summary] **`A00630_MotionPathEditor` — 메시 고스트(어니언 스킨) 작업 계획서** `#A00630_MotionPathEditor`
- 요청: 현재 프레임 앞 · 뒤 메시를 고스트로 · 경로만 / 고스트만 보기 · Shaded / Wireframe(T 레이어처럼) · (추가) 손 페이스처럼 **메시 일부만** 고스팅.
- 계획서 [`plans/A00630_MotionPathEditor_mesh_ghost_plan.md`](plans/A00630_MotionPathEditor_mesh_ghost_plan.md): 결정 D1~D12, `mesh_ghost.py` · 플러그인 2.1 `_draw_mesh_ghost` · Show 줄(탭 밖) · Ghost 탭 · `GhostMeshList`(페이스를 메시 한 줄로) · 시험 M1~M23 / U1~U11 · G0~G5.
- 사전 mayapy 실측: `MDGContext` 로 `outMesh` + `worldMatrix` = 시간 이동 정답과 오차 0, 3.2 ms/프레임(3,660 정점 스킨), 현재 시간 불변. 코드 변경 없음.

> [!summary] **`A00630_MotionPathEditor` v01.28 — 경로 Range 묶음을 탭 밖으로** `#A00630_MotionPathEditor`
- 요청: Path 탭의 Range(Playback / Scene / Custom + Start · End) 를 탭 밖에 두어 Path · Speed 어느 탭에서든 보이게.
- 모드 줄 아래 · 탭 위로 옮김(동작 · 설정 저장 그대로). Speed 탭 안의 그래프 Range 는 별개라 그대로. 시험 `test_ui.py` 58/58(탭 밖 확인 추가) · `test_speed_graph_ui.py` 60/60. 문서 [`A00630_MotionPathEditor.md`](A00630_MotionPathEditor.md) 화면 그림 갱신.

> [!summary] **`A00110_animTool_V02` v02.67 — Force Refresh: 새어 나간 undo chunk 닫기 · 꺼진 undo 기록 켜기** `#A00110_animTool_V02` `#Framework`
- 보고: 증상(그래프 에디터 키를 끌어도 뷰포트가 안 따라오고 프레임을 옮겨야 보임) 환경에서 v02.65 버튼이 안 들었고, Evaluation mode 를 DG ↔ Parallel 로 번갈아 바꿔도 같았다.
- 판단: 모드 전환 = 평가 그래프 재구축이므로 **EM 그래프 낡음(C1) 탈락**. 버튼 · 프레임 이동은 그 순간만 고치고 다음 드래그부터 다시 끊김 → "편집 뒤 재그리기" 를 끊는 세션 전역 상태로 **열린 채 남은 undo chunk** 를 의심(추정). A00630 `DragSession` 은 누를 때 openChunk · 놓을 때 closeChunk 이고 `cancel()` 은 예외 시 닫기를 건너뛴다.
- 구현: 공용 `Framework/core/maya_refresh.py` `close_leaked_undo_chunks()` — 클릭 첫 단계(R0)에서 `closeChunk` 64 번 + undo 기록이 꺼져 있으면 켜기. 진단 로그에 `[Viewport] Undo recording: ... | open undo chunk: ...` 줄.
- mayapy 실측: `undoInfo -q -chunkName` 은 이름 있는 바깥 chunk 만 보임(이름 없는 건 `""`), 남는 `closeChunk` 는 무해, 닫힌 chunk 는 Ctrl+Z 한 번. 시험 `tests/test_fix_viewport.py` **43/43**(V19~V26 추가). **마야 GUI 확인 대기.**
- 문서: [`A00110_animTool_V02.md`](A00110_animTool_V02.md) · [`plans/A00110_animTool_V02_viewport_live_update_plan.md`](plans/A00110_animTool_V02_viewport_live_update_plan.md) §10.

> [!summary] **WORKLOG 2026-11 롤링** — 11월 18일치를 [`worklog/2026-11.md`](worklog/2026-11.md) 로 이동(본문 그대로, 상대 링크 4건 `../`).

---
