---
title: 작업 일지 (WORKLOG)
aliases: [WORKLOG, 작업일지, devlog]
tags: [worklog, maya-python]
updated: 2026-11-30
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
| 2026-10 | [`worklog/2026-10.md`](worklog/2026-10.md) | 14일 |
| 2026-09 | [`worklog/2026-09.md`](worklog/2026-09.md) | 16일 |
| 2026-08 | [`worklog/2026-08.md`](worklog/2026-08.md) | 18일 |
| 2026-07 | [`worklog/2026-07.md`](worklog/2026-07.md) | 18일 |
| 2026-06 | [`worklog/2026-06.md`](worklog/2026-06.md) | 12일 |

---

## 2026-11-30 (오늘)

> [!summary] **`A00110_animTool_V02` v02.66 — View > Graph Focus `Range`: 재생 구간으로 보기 · 값 맞추기** `#A00110_animTool_V02`
- 요청: 애니메이션 구간 [0, 100] · 재생 구간 [10, 20] 일 때 Graph Focus 가 재생 구간 밖 값까지 Value margin 계산에 넣음 → 재생 구간만 대상으로.
- 원인: 가로 구간이 현재 프레임 ± Frame margin(기본 30) 이라 재생 구간과 무관했다(세로 값 범위도 같은 구간에서 잼).
- `Range` 콤보 추가 — **Playback range**(기본, `playbackOptions -minTime ~ -maxTime`, margin 칸 꺼짐) / Current frame +/- margin(예전).
  Playback 모드에서 Auto-Focus 가 켜져 있으면 재생 구간 변경(`playbackRangeChanged`)에도 다시 프레이밍.
- 시험 `tests/test_graph_focus_range.py` 21/21(재생 구간 [10, 20] 의 값 범위에 50f 의 100 키가 안 들어감 · 매니저 전달 · 구간 변경 경로 · UI) · 기존 graph_focus_layers 37/37 · hold_layer_blend_ui 21/21 · fix_viewport 35/35. 마야 GUI 확인 대기.

> [!summary] **`A00210_FileManager` v01.61 — Path Structure 'Recreate To' Paste 버튼 · Create files 기본 끔** `#A00210_FileManager`
- 요청: Recreate To 에 Browse 뿐 아니라 클립보드 경로 Paste 버튼, Create files 체크 기본 해제.
- `core/paths.path_from_text`(첫 줄 · 따옴표 · 역슬래시 → 슬래시 · `file:///` · UNC) + 탭 `Paste`(파일 경로면 그 폴더, 없는 폴더도 넣되 경고, PC 단위 설정에 저장). Create files 기본 끔.
- 시험 `tests/test_recreate_paste.py` 17/17(설정 파일은 임시 경로 - 실제 PC 설정 안 건드림), 기존 prune 시험은 Create files 를 직접 켜도록. 마야 GUI 확인 아직.

> [!summary] **`A00110_animTool_V02` v02.65 — Force Refresh (Fix Viewport): 뷰포트 실시간 반영 끊김 진단 + 복구** `#A00110_animTool_V02`
- 사용자 제보: 어느 순간부터 그래프 에디터 커브를 끌어도 뷰포트가 안 따라오고, 프레임을 옮겨야 보임. 예전 Force Refresh(suspend 해제)로 안 풀림.
- 계획서 `docs/plans/A00110_animTool_V02_viewport_live_update_plan.md` — 후보 C1 EM 평가 그래프 낡음 > C2 레이어 blend > C4 DG 컨텍스트 > C5 suspend · Pause.
  사용자 답(Parallel · 캐시 끔 · Mirror Key / Euler 주로 · A00630 동시 사용) 반영: 캐시 제외, Mirror / Euler 는 일반 cmds 라 가능성 낮음, **A00630 의 API 커브 편집이 유력 출처**(§9).
- F1 구현: 공용 `Framework/core/maya_refresh.py` 에 `diagnose_viewport` · `fix_viewport` · `format_viewport_report`(기존 `force_refresh` 불변).
  버튼 클릭 = 진단 → suspend · Pause 해제 → 컨텍스트 normal → 상류 커브 · blend dgdirty → EM invalidate → (캐시 flush) → 옆 프레임 갔다 와 재평가 → 재진단 로그. Shift+Click = 진단만, undo 기록 끔.
- 시험 `tests/test_fix_viewport.py` 35/35 (EM off / serial / parallel, 프레임 · 선택 · EM 모드 · Ctrl+Z 불변, 컨텍스트 누수 복구, UI 클릭 · Shift+클릭). 마야 GUI 확인 대기.

> [!summary] **`A00630_MotionPathEditor` v01.16 — 위쪽 컨트롤러 키 편집에 경로가 따라온다 (바뀐 프레임만 부분 굽기)** `#A00630_MotionPathEditor`
- 요청: Vivian 공격 씬 `knifEnd_loc` 처럼 **다른 컨트롤러가 움직이는** 오브젝트는 그 컨트롤 키를 고쳐도 경로가 안 따라옴 → 실시간 갱신 가능한지 진단 + 계획 + L1 구현. 조건 = 마야 Editable Motion Trail 보다 훨씬 빠를 것.
- 원인: 부모 공간(parentMatrix)을 한 번만 굽고 갱신 때 자기 translate 커브만 다시 평가. 전부 다시 굽기 = 마야 Motion Trail 재계산과 같은 0.80 s(캐릭터 손목 계산이 거의 전부).
- 계획서 `docs/plans/A00630_MotionPathEditor_live_upstream_plan.md` — L1 부분 굽기 · **L2 체인 분할**(시제품 1 ms · 오차 0.0) · L3 컨스트레인트 직접 계산, §7 **재개 진행표**(세부 단계 = 커밋 하나 `[G1-n]`, 스크래치 프로브를 `tests/bench_upstream.py` 로).
- 구현(G1): `core/upstream.py`(DAG 부모 + 입력 연결 걷기, 메시지 · 레이어 멤버 연결 제외, 커브 샘플 지문 → 값이 달라진 행), `PathCache` 부분 굽기, `Watcher` 가 바뀐 커브 목록 전달(undo / redo = 전부 비교), 창 `Follow upstream edits`.
- 실측(실제 씬): 가중치 키 → 28 프레임 0.34 s, translate 키 → 0.014 s, undo 식 비교 0.015 s, 모두 마야 값과 일치. 시험 `test_upstream_follow.py` 32/32 + 기존 전부(534/534). 마야 GUI 확인 대기.
- v01.16 푸시 후 사용자 GUI 확인: 이동 = 따라옴 · **Ctrl+Z 뒤 안 따라옴(Refresh 하면 맞음)** · 키는 끄는 동안 갱신 안 됨, 놓으면 갱신.
- **v01.17** Ctrl+Z 수정 — 헤드리스로는 재현 안 됨 → undo 직후 시간 문맥 평가가 낡는 것으로 보고 idle 한 번 더 · 바뀐 커브 dgdirty · 현재 프레임 다시 구워 확인(어긋나면 전부 굽기 + `[WARN]`). undo 시험은 evalDeferred 를 큐로 바꿔 GUI 순서로(`test_undo_upstream.py`). 일반 문맥과 비교하던 첫 판은 키 없이 옮겨 둔 컨트롤마다 헛경고 → 시간 문맥 비교로.
- **v01.18** 체인 분할(G2) — 키로만 움직이는 조상은 커브로 직접 합성, 경계(컨스트레인트 등) worldMatrix 만 굽기. 골든 `test_local_chain.py` 18/18(마야와 5e-15). 실제 씬 `spear_xx_ctl` translate 키 = 굽기 0 · **0.002 s**(마야 Motion Trail 0.88 s). 끄는 중 실시간은 G3 계획에 추가.
- 사용자 GUI: spear_xx_ctl Ctrl+Z 됨(v01.17~18). 보기 전용(View) 모드 제안 → 계획서 §9 검토(감지는 넓어지고 현재 점은 즉시, 다시 계산 비용은 그대로). 정정: 팔 컨트롤 편집은 따라오고 **Ctrl+Z 만** 안 됨 → §10: undo 뒤 시간 문맥 굽기가 낡는 것으로 좁힘(굽지 않는 체인 경로는 됨).
- **v01.19** 진단 메뉴 `Debug > Undo probe (log)` (U0) — undo 뒤 tool · ctx · 시간 이동 · 뷰포트 값을 idle · +100 · +500 ms · dgdirty 뒤에 비교해 로그. 시험 `test_undo_probe.py` 14/14. 사용자 GUI 로그를 받아 U1 방법을 정한다.
- 첫 GUI 로그: undo 뒤 시간 문맥 평가만 8.71 cm 낡음, 기다림 · 상류 dgdirty 로 안 풀림, 캐시 재생은 꺼져 있었음. **v01.20** 진단 보강(독립 정답 move · getAttr · ctx2 · 이웃 프레임 · EM 상태). 두 번째 로그 대기.
- 두 번째 GUI 로그로 원인 확정: undo 직후 MDGContext 첫 값만 낡고(28.4 cm) 같은 순간 `getAttr -time` 은 맞음, 이웃 프레임 정상. **v01.21** undo / redo 직후 다시 굽는 행 · 안전판을 `getAttr -time` 으로(U1 · U2). 사용자 GUI 확인 대기.
- v01.21 GUI 로그: getattr 로 구웠는데도 낡음 → 읽은 순서로 다시 보니 **방법과 무관하게 바로 전에 평가된 시간을 다시 읽으면 낡고, 다른 시간을 한 번 평가하면 풀림**. **v01.22** undo / redo 직후 굽기 전에 다른 시간 한 번 평가(prime), 굽기는 다시 MDGContext. **사용자 GUI 확인: Ctrl+Z 뒤 경로 복구됨**(로그 idle 부터 오차 1e-12).
- v01.16 ~ v01.22 푸시(`ae8b136b`, 다른 세션 A00110 계획서 커밋 2개 포함 - 사용자 확인).
- **v01.23** 보기 전용(View) 모드(V1) — 경로마다 View / Edit(`Mode` 줄, 기울임 표시, `New paths: View`). 작업 중 발견: **자기 translate 가 구동되는 대상의 경로가 틀렸다**(translate 를 현재 값 상수로, pointConstraint 대상 6.42) → translate 를 같은 평가 루프에서 굽고 상류에 넣음, 이런 대상은 늘 View. 시험 `test_view_mode.py` 21/21 · `test_ui.py` 50/50.
- **v01.24** 사용자 요청: 새 경로 기본 View(창 기본값), View / Edit 를 토글로 - 지금 대상 모드가 연한 빨강(pin_style), 섞이면 둘 다 끔. 창 시험 4개는 편집을 보므로 새 경로 = Edit 를 명시.
- v01.23 ~ v01.24 푸시(`5fb61837`).
- **v01.25** 키가 아닌 수정 감지(V2) — 대상 + DAG 조상 dirty 콜백 → idle 에 현재 점 비교 → 먼 프레임 3개 확인 → 영구면 다시 굽기, 포즈면 View 현재 점만. 실측: 조상 정적 값 변경은 자식 콜백이 안 온다 · 확인을 체인으로 하면 낡은 상수로 오판. 시험 `test_live_detect.py` 19/19. **사용자 GUI 확인 OK**(영구 변화 · 포즈 판정 기대대로, 키 없이 끄는 무게 적당).
- v01.25 까지 푸시(`b9e83a41`, 다른 세션 A00110 v02.65 커밋 포함 - 사용자 확인).
- **v01.26** 나눠 굽기(V3) — 가까운 3 행만 바로, 나머지는 idle 에 30 ms 씩 가까운 순, 덜 구운 구간 회색 선, 전부 굽기는 그림자 캐시, 편집 시작 때 먼저 끝냄. 실제 씬 가중치 키: 막는 시간 0.31 → 0.037 s. 시험 `test_progressive.py` 22/22. 사용자 GUI 확인 OK.
- **v01.27** 끄는 동안 따라오기(V4) — 쉬는 틈마다 위쪽 커브를 직접 비교(커브 패스), 체인 컨트롤은 끄는 동안 경로 전체(0.015 s), 스크럽 틱은 건너뜀. 실측: 가중치 속성을 가진 체인 컨트롤의 TRS 커브가 경계 상류로 잡혀 전부 비교 때 28 행을 굽던 것 → 체인 커브는 경계 비교에서 뺀다. 시험 `test_live_drag.py` 12/12. **§9 V1 ~ V4 끝.**

## 2026-11-27

> [!summary] **`A00210_FileManager` v01.60 — Path Structure 라이브러리 독립 (프로파일 무관 · 카테고리 · 탭 전용 Pull/Push)** `#A00210_FileManager`
- 요청: Saved Structures 를 File Manager Profile 과 무관하게 전부 보이게, 그것만 따로 Push / Pull, 사용자 카테고리(생성 · 삭제 · 이름 바꾸기, 역시 Push / Pull).
  원인: 구조가 `profiles/<Data Folder>/path_structures/` 에 있어 `Dnable_CH` 는 Data Folder `Dnable` 프로파일(`Local_CH_D` 등)에서만 보였다.
- 계획서 `docs/plans/A00210_FileManager_structure_library_plan.md`(기본값 D1~D8 그대로 진행).
- 저장 위치 = 저장소 루트 `path_structures/`. 카테고리 하나 = `_categories/<id>.json`, 구조 JSON `category` = id(이름 바꾸기 = 파일 하나, 동시 추가 충돌 없음).
  목록 = 카테고리 트리 + `New Category` · `Rename` · `Delete`(3지선다) · `Move To...`, Save 그룹 `Category` 콤보. 탭 전용 `Pull` / `Push`(`path_structures/` 만 커밋).
  라이브러리 경로 · Recreate To = PC 단위 `~/.jun_filemanager/structure_library.json`(첫 실행 때 활성 프로파일로). 프로파일 전환 때 목록 새로고침 안 함.
- `GitSync`: `scope_rel` + pull --rebase 충돌 시 `rebase --abort`(예전엔 클론이 rebase 중으로 남았다).
- 일회성 이전 `dev/migrate_structure_library.py`(dry-run / `--apply`, git mv, 멱등). 이 PC 데이터 클론에서 20개 · 카테고리 4개(Dnable · JUN · MUE · SA) 로컬 커밋 `0a11b35` — **데이터 저장소 푸시 안 함**.
- 시험 `tests/test_structure_library.py` 51/51 + 기존 전부 통과(mayapy 전용 `test_export_worker` 제외). GUI 실기 확인 대기.

## 2026-11-26

> [!summary] **`A00275_skinTool_V01` v01.49 — Flood : Add Influence 한 조인트를 리스트에서 선택** `#A00275_skinTool_V01`
- 요청: Weights > Flood 에서 `Add Influence` 로 인플루언스를 붙이면 그 조인트들이 TSL 에서 선택되게.
- 새로 붙인 조인트 + 이미 바인드돼 있던 조인트(둘 다 리스트에 붙음)를 공용 TSL `select_by_nodes` 로 선택, 이전 선택은 지움 → 바로 Flood 하면 그 조인트만.
  요약 모드면 먼저 펼침, Flood 버튼 글자 갱신. 조인트를 안 골랐으면 리스트 선택 그대로.
- 시험 `tests/test_flood_ui.py` 57/57 (새 4). 마야 GUI 확인 아직.

> [!summary] **JALI 메타휴먼 혀 조절 더미 `JALI_TONGUE_TUNE` — `0010_sample_0060_JaLiTongue.mb`** `#JALI` `#MetaHuman`
- 요청: Brant 한국어 대사(A00540 로 키)에서 50–65 · 100–160 · 180–260 구간 혀가 너무 올라가 밑면이 보임 → 개선. 방법 = rig 그룹 안 실시간 조절 더미(사용자 선택).
- 관찰(mayapy, 781 프레임): 원인 3개 — A00540 매핑이 `DUMMY_IN_COARTIC.LNTD/GK` 에 음소와 같은 열을 넣어 혀끝 올림 1.61배 · `RRR` 0.63 은 영어 권설음 값 · 입이 열려도 혀끝을 안 내림.
- `|rig|DMY_grp|JALI_TONGUE_TUNE` 키 가능 어트리뷰트 10개(혀 세기 · 동시조음 · RRR · 입 벌림 억제 · 상한) + `jtt_*` 노드 22. 스크립트 `JUN_JALI/examples/build_mh_jali_tongue_tune.py` · `check_…` (37 항목 OK, 중립값 = 0050 과 1e-6 동일).
- Brant 씬 복사본에 레퍼런스 교체: 문제 구간 혀끝 최대 0.561 → 0.211, 입술 · 턱 무변. 계획 · 결과 `docs/plans/JALI_MH_TongueTune_plan.md`. 사용자 GUI 확인 대기.

> [!summary] **`A00540_JaliLipSync` v01.04 — Options 탭 Default / Smooth : 키를 A00110 Filters Smooth 로 다듬어 건다** `#A00540_JaliLipSync`
- 요청: Apply 로 거는 Phonemes · Coartic · JaLi 키가 모든 구간에서 A00110 Curve > Filters > Smooth 를 준 상태로 들어가게, 기본 50 · 정도 조절 가능,
  Options 를 탭 2개로(지금 UI = Default, 새 Smooth 탭).
- A00110 의 Smooth 수식(`gaussian_smooth` · `mix` · `smooth_values`)을 `Framework/core/curve_smooth.py` 로 올림 — 릴리즈본은 툴 간 import 금지라 공용으로,
  A00110 `curve_filter_manager` 는 거기서 import(이름 · 동작 그대로, mayapy 로 같은 값 확인).
- `Framework.jali.keyer.apply_sequence(smooth=...)` — 키 값을 어트리뷰트마다 전 구간(클립 + hold)에서 모은 뒤 한 번 Smooth 하고 건다. None 기본이라 A00560 · A00570 무변.
- Smooth 탭: 켜기(기본 켜짐) · Amount 슬라이더 + 칸(기본 50) · 25/50/75/100 · Iterations 3 · Strength 100 % · Reset. 공용 sliderStyle · tabFit 붙임.
- 시험 `tests/run_all.py` 전부 통과(코어 +8 · UI +11), 창 최소 높이 831 → 868(오프스크린).

## 2026-11-25

> [!summary] **`A00600_SceneCleanup` v01.01 — 항목 `Delete all namespaces`** `#A00600_SceneCleanup`
- 요청: 씬의 모든 네임스페이스 지우기 규칙. 노드는 남기고 루트로 옮긴다(`removeNamespace` + `mergeNamespaceWithRoot`), 창을 열 때 체크.
- mayapy 실측: 부모부터 지우면 자식 네임스페이스가 루트로 올라와 남음 → 깊은 것부터 · 이름 충돌은 마야가 `box1` · 레퍼런스 네임스페이스는 read-only ·
  레퍼런스를 담은 부모를 지우면 레퍼런스 네임스페이스가 루트로 옮겨짐 → 그 부모도 남기고 경고.
- 공용 `Framework/core/maya_cleanup.delete_namespaces` 추가, 실행 순서는 Unused nodes 앞. Done 줄의 `node(s)` 문구 제거(네임스페이스는 노드가 아님).
- 시험 `test_scene_cleanup.py` 42 (새 9).

> [!summary] **`A00210_FileManager` v01.59 — Path Structure : 체크 해제한 폴더는 하위까지 만들지 않음** `#A00210_FileManager`
- 사용자 보고: 상위 경로를 체크 해제해도 하위가 체크돼 있으면 하위(와 상위)가 생성된다. 원인 = Recreate 가 해제한 경로 **자신만** 빼서
  남은 `a/b` 를 makedirs 가 부모째 만들었다(문서에도 "상위 폴더는 자동 생성" 으로 적혀 있던 동작).
- core `prune_excluded` — 해제한 경로와 그 하위 전부를 폴더 · 파일 목록에서 뺀다. 미리보기는 막힌 하위를 회색 + 툴팁, 체크는 유지(상위를 켜면 복귀).
- 시험 `test_path_structure_prune.py` 11 (신규, 실제 Recreate 결과 폴더로 확인), `test_ui_paths.py` 28 그대로.

> [!summary] **`A00480_FileTool` v01.22 — Reference > Default `Import`** `#A00480_FileTool`
- 요청: Reference > Default 에 레퍼런스를 임포트하는 기능. `Import` 버튼 + 우클릭 `Import Objects from Reference` + `Include nested` 체크.
- mayapy 실측: 중첩 레퍼런스는 혼자 임포트 불가(부모 먼저 → 최상위로 올라온 뒤 가능) · 언로드는 임포트 에러(먼저 로드) · undo 안 됨(확인 창) ·
  `file(referenceNode=rn, importReference=True)` 로 복사 번호 무관 · 씬 쪽 컨스트레인트 유지.
- 부모 먼저 처리, 부모 없이 고른 중첩은 건너뛰고 안내, Missing 건너뜀, Include nested 는 아래로 전부.
- 시험 `test_reference_import.py` 20 (신규), `test_reference.py` 47(메뉴 · 버튼 기대값 갱신) · replace 20 · lineage 44 그대로.

> [!summary] **`A00275_skinTool_V01` v01.48 — Flood 리스트 계층 표시 + `Select in List`** `#A00275_skinTool_V01`
- 요청 1: Get Bound Joints 로 담은 뒤 씬에서 고른 조인트를 버튼 하나로 TSL 에서 선택 → 이어서 Flood 하기 쉽게.
  `Select in List` 추가, Flood 는 리스트에서 고른 행이 있으면 그 조인트만(없으면 전부). 같은 이름은 풀패스(UUID)로 구별.
- 요청 2: Flood TSL 의 조인트를 계층 구조로. 아웃라이너 순서 + 리스트 안 조상 수만큼 `└` 들여쓰기(그릴 때만, 글자 불변), Up/Down/Sort 제거.
- 공용 TSL: `select_by_nodes` · `arrange(order, depths)` · `node_at` · `DEPTH_ROLE`(name_display 델리게이트가 들여쓰기) · `btn_add` 보관 — 전부 추가만.
- 시험 `test_flood_ui.py` 53(새 15), TabFit 34 · Move 15 · Classic 12 · `Framework/tests/test_tsl_name_display.py` 28 그대로.

## 2026-11-23

> [!summary] **`A00210_FileManager` v01.58 — Status 탭에도 Scan depth** `#A00210_FileManager`
- Roots 칸과 같은 공유 설정, 서로 맞춰짐. 시험 `test_sync_depth.py` 22.

> [!summary] **`A00210_FileManager` v01.57 — Sync > Status `Preview`** `#A00210_FileManager`
- 스캔 전에 존재만 빠르게: A00240 Tree 와 같은 공용 fileTree 를 비모달 창으로(Adaptive · 정션 빨강), 해시 · 비교 없음 — 200 MB 0.01 s vs 스캔 0.94 s. 시험 `test_sync_preview.py` 11.

> [!summary] **`A00210_FileManager` v01.56 — Sync 스캔 깊이** `#A00210_FileManager`
- Roots 의 `Scan depth`(All · 1 · 2 …) — 루트마다 · 모든 PC 공유(`scan_depth`), 비교도 그 깊이로 걸러 거짓 Missing 없음, 경계 폴더는 빈 폴더로 안 적음, 매니페스트 `depth`.
- 시험 `test_sync_depth.py` 19, 기존 sync 시험 그대로.

> [!summary] **`A00210_FileManager` v01.55 — Sync 가 정션 폴더 · 그 안 파일을 스캔 + 정션 연한 빨강** `#A00210_FileManager`
- 사용자: `C:\JUN` 을 Sync > Status 로 스캔하면 평범한 경로만 나오고 정션은 안 나온다. 원인 = 루트 안 정션을 기본으로 건너뜀(`Follow junctions` 기본 끔).
- 기본으로 따라 들어가고 옵션은 `Skip junctions inside this root`(옛 follow 값은 무시). 실제 폴더 ID 로 순환 · 두 경로 중복을 한 번만, 얕은 경로 · 이름 순(PC 마다 같은 경로).
- Status · Excluded 트리의 정션을 A00240 Tree 와 같은 연한 빨강 + `Junction -> 대상`(Framework `tree_scanner.junction_info` 추가).
- 시험 `test_sync_junctions.py` 19(실제 mklink /J), `test_sync_core` 65 · `test_sync_ui` 108 · Framework tree 시험 그대로.

> [!summary] **`A00240_PathTool` v01.34 — Tree 탭 글자 확대 / 축소** `#A00240_PathTool`
- 요청: Tree 탭에 글자 확대 기능 — A00110 View > Layers 의 것을 참고.
- 공용 `MOD_viewZoom_qt_v01`(A00110 v02.38 에서 만든 것)을 Framework `fileTree` 에 `zoom_key` 옵션으로 붙이고(기본 끔 → A00210 · Junction 팝업 그대로) A00240 만 켰다.
  Ctrl + 휠 · Filter 줄 `[-] 100% [+]`, 배율 기억, Expand 창도 같은 배율.
- 시험 `Framework/tests/test_file_tree_zoom.py` 12 (PySide6 · PySide2). 체크 트리는 setCheckState 로는 기록 안 됨(확대와 무관) → 실제 클릭으로 시험.

## 2026-11-20

> [!summary] **`A00630_MotionPathEditor` v01.15 — Edit 묶음을 Speed 탭으로** `#A00630_MotionPathEditor`
- 사용자 요청: Path 탭 Edit 묶음 전체를 Speed 탭 맨 아래로. Speed 탭 위쪽 Edit Path(v01.12)는 같은 탭 중복이라 숨김(동기화 코드 유지). 전체 497/497.
- 이날 v01.12 ~ v01.14 푸시(`2a09f5b0`), v01.15 도 이어서 푸시.

> [!summary] **`A00630_MotionPathEditor` v01.14 — 매니퓰레이터 호버 (굵게)** `#A00630_MotionPathEditor`
- 버튼 없이 축 · 평면 · 고리 위에 마우스를 올리면 그 부분이 굵어진다. draggerContext 는 버튼 없는 움직임을 안 알려 줘 앱 이벤트 필터가 MouseMove 를 보고(먹지 않음) 활성 3D 뷰 픽셀로 바꿔 고른다. 플러그인 2.0. 전체 495/495.

> [!summary] **`A00630_MotionPathEditor` v01.13 — Path 탭 `Drag in` 줄 숨김** `#A00630_MotionPathEditor`
- 사용자: 필요 없다 → UI 만 숨김(코드 · 설정 그대로, `SHOW_DRAG_IN`). 숨긴 동안 끌기 평면은 View(예전 저장값이 안 보이게 먹지 않도록). 전체 485/485.

> [!summary] **`A00630_MotionPathEditor` v01.12 — Speed 탭 Edit Path · 그래프 폴오프 띠 · 폴오프 범위 위치 Smooth (G4)** `#A00630_MotionPathEditor`
- Speed 탭 Edit Path(Path 탭과 같은 툴, 두 버튼 늘 같은 상태), 끄는 동안 그래프 라이브(이미 manager.preview 로 그리고 있었다), 고른 점의 폴오프 [a, b] 를 그래프 배경 가중치 색 띠로,
  Frames > Falloff, 고른 점이 있으면 Smooth Range = 폴오프 범위만 가중치만큼 위치 스무딩(Speed 브러시면 Shape 로 대신). 기즈모 굵기 1.5 배(사용자 요청).
- 시험 `test_speed_falloff.py` 19, 전체 484/484. 이 앞 v01.08 ~ v01.11 은 이날 Dnable_repo dev 로 푸시함(`f66468f8`).

> [!summary] **`A00630_MotionPathEditor` v01.11 — 이동 · 회전 매니퓰레이터 (G3) + 놓기 4배 빠름** `#A00630_MotionPathEditor`
- 고른 점들의 무게중심에 기즈모(화면 크기 고정, 화면 2D 로 그려 메시에 안 가림): Move 화살표 · 평면 · 가운데(= Drag in), Rotate 축 고리 · 화면 고리,
  폴오프 가중치(회전은 각도 x 가중치), Axes World / Path, 뷰포트 `w` / `e`(이벤트 필터로 마야 툴 전환 막음), Shift/Ctrl 클릭은 점.
- refit 커브 평가 벡터화 — 매 프레임 키 6,000 개 커브 놓기 986 → 240 ms(실제 씬 0.8 초 지적분).
- 시험 `test_gizmo.py` 46, 전체 465/465.

> [!summary] **`A00630_MotionPathEditor` v01.10 — 프레임 점 · 폴오프 끌기 (G2) + 선이 메시에 가려지던 것** `#A00630_MotionPathEditor`
- 사용자 GUI(v01.09): 점 · 반경 숫자 · 소프트 셀렉션 그대로는 OK, **선은 메시에 가려짐** → VP2 x-ray 는 점에만 먹는다(G0 프로브 셋째 줄이 선이 아니라 점이었다 — 판단 근거 오류).
  선을 그릴 때마다 화면 2D 로 투영(`screen_strips`, 7,000 점 6 ms). 플러그인 1.7.
- G2: `StrokeSession` deform 모드 + `set_state`, 프레임 점 · 폴오프 끌기 = 미리보기 → 놓을 때 refit, 경로 여럿 undo 한 번, 키만 + 폴오프 끔 = 예전 끌기.
  끄는 기준을 누른 픽셀의 평면 교점으로(안 움직인 클릭이 키를 쓰던 것).
- 시험 `test_deform_drag.py` 30, 전체 419/419.

> [!summary] **`A00630_MotionPathEditor` v01.09 — 프레임 점 고르기 + 폴오프 (매니퓰레이터 · 폴오프 계획 G0 · G1)** `#A00630_MotionPathEditor`
- G0 실측: 헤드리스 35/35 — 폴오프 이동 · 회전은 기존 `StrokeSession` 에 목표 경로를 넣는 것만으로 된다(오차 ≤ 0.11%, 범위 밖 불변, undo 한 번, 모캡 키 수 불변, 레이어 OK), 기즈모 수학.
  GUI(사용자): 점마다 색 OK, **`mesh(kLineStrip)` 은 x-ray 안 됨** → 색마다 lineStrip, **앱 이벤트 필터로 `b` 핫키 막힘**(소프트 셀렉션 불변).
- G1: Edit Path 에서 프레임 점도 고르기(키 우선 · 박스) · `Falloff` 줄(Radius = 경로를 따라 잰 프레임 · 공용 커브 팝업) · 가중치 색(점 · 굵은 선) ·
  뷰포트 `b` 톡 = 켜기/끄기, `b`(또는 Ctrl+Shift) + 끌기 = 반경. 플러그인 1.6. 끌기(deform)는 G2.
- 시험 `test_falloff.py` 59, 전체 390/390. 가짜 뷰 `tests/_fake_view.py` 로 분리.

> [!summary] **`A00630_MotionPathEditor` 매니퓰레이터 · 폴오프 편집 계획서** `#A00630_MotionPathEditor`
- 요청: Edit Path 에서 고른 점을 이동 · 회전하는 매니퓰레이터, `b`+끌기 폴오프(강도별 색), Speed 탭 Edit Path + 라이브 그래프, 그래프 [a, b] 색 + Smooth Range 위치 스무딩 — 작업 계획서.
- 계획: 프레임 점도 고르기 · 폴오프 = 경로를 따라 잰 프레임 거리(월드 거리는 고리 경로에서 [a, b] 가 깨짐) · 쓰기는 기존 `StrokeSession` 에 `deform` 모드 하나(미리보기 · 차이만 쓰기 · refit · undo 하나 재사용) ·
  기즈모는 플러그인이 직접 그림 · `b` 키는 마야 핫키와 겹쳐 G0 GUI 실측(Qt 이벤트 필터 / 핫키 교체) + 창 칸 · Ctrl+Shift 끌기 안전망 · G1~G4 = v01.09~v01.12.
- 문서: `docs/plans/A00630_MotionPathEditor_manipulator_falloff_plan.md`(신규) · 상위 계획서 하위 계획 목록 · 가이드 링크.

> [!summary] **`A00630_MotionPathEditor` v01.08 — Acceleration 그래프 스무딩 (브러시 Smooth Acceleration)** `#A00630_MotionPathEditor`
- 요청: Speed 의 Acceleration 그래프도 스무딩할 수 있나, 안 되면 되게.
- 진단: 칠하면 브러시는 돌지만 가속도용이 아니었다 — Smooth Speed 는 꺾인 곳을 더 빨리 지나가게 해 최대 가속도 0.057 → **0.197**(악화, 미리보기 단계에서 이미),
  Smooth Shape 는 큰 호를 지키는 Taubin 이라 10% 감소 + refit 위치 오차(0.013 cm)의 2차 차분이 가속도 잡음.
- 수정: `retime.AccelSmoother`(시간 축 가우스 평균 쪽으로 당김, 되밀지 않음) · 세션 `MODE_ACCEL`(refit 허용 오차 1/5) · Brush 콤보 `Smooth Acceleration`,
  Show = Acceleration 이면 저절로 고르고 나오면 그 전 브러시로. 칠한 구간 최대 0.057 → 0.017, 평균 −67%, 브러시 밖 불변.
- 시험 12항목 추가, A00630 전체 331항목 통과. **마야 GUI 확인 아직.**

> [!summary] **`A00630_MotionPathEditor` v01.07 — 키 끌기가 `no attribute 'junMotionPathDirty'` 로 실패하던 것 (마야에 남은 옛 플러그인)** `#A00630_MotionPathEditor`
- 보고: 00010_cleanup_CHOEUN_00130.mb 의 CH_r_knee_xx_ctl_LOC 경로를 고치면 `[FAIL] Drag : module 'maya.cmds' has no attribute 'junMotionPathDirty'`.
- 원인: 씬과 무관. 마야를 켠 채 툴만 새 버전이 되면 처음 읽힌 **v01.00~02 플러그인(1.0)** 이 남는다 — `ensure_plugin` 이 "이미 읽힘" 이면 그대로 뒀고, 그 플러그인에는 v01.03 의 `junMotionPathDirty` 가 없다. 옛 플러그인 사본으로 같은 에러 재현.
- 수정: 플러그인에 `PLUGIN_VERSION` · `COMMANDS`, 툴 창을 열 때 비교해 다르면 그리기 노드 삭제 → 다시 읽기. undo 큐에 옛 명령이 있으면 마야가 "still in use" 로 거부(실측) → 그때만 `flushUndo` 후 재시도, 로그로 알림.
- 시험 `test_plugin_reload.py` + 사용자 씬의 `CH_r_foot_xx_ctl_LOC`(knee LOC 는 저장 파일에 없음 — 세션에서 만든 것)로 끌기 · undo 확인.
- **보충**: 첫 판이 마야 GUI 에서 `Could not load the plugin` + 닫을 때 `'speed_panel'` 에러로 창을 못 열었다. 같은 경로에서 다시 읽으면 새 코드가 도는데도 `pluginInfo -version` 이 처음 값 "1.0" 을 돌려준다(실측 — 헤드리스 시험은 옛 플러그인을 다른 경로에서 읽어 못 잡았다).
  → 읽힌 코드에 묻는 명령 `junMotionPathVersion`(PLUGIN_VERSION 1.5) · closeEvent 방어 · 시험을 같은 경로 시나리오로 바꿈(12항목). A00630 전체 319항목 통과.

> [!summary] **`A00630_MotionPathEditor` v01.06 — Speed 그래프를 [Start, End] 구간만 보기 (Frames > Custom)** `#A00630_MotionPathEditor`
- 요청: Speed 에서 Start, End, Get Sel Range 버튼으로 [Start, End] 구간만 그래프로.
- Frames 라디오에 `Custom` + 공용 `MOD_timeRange_qt_v01`(Path 탭 Range 와 같은 위젯, Custom 일 때만 켜짐). 경로 범위로 자르고, 안 겹치면 그래프 자리에 안내.
  Smooth Range 도 이 구간. 값은 optionVar.
- 시험 8항목(켜고 끔 · 30-80 만 · 기억 · 경로 끝 자르기 · 경로 밖 안내 · Get Sel Range 20-60 · Whole Path 로 복귀). A00630 전체 307항목 통과. **마야 GUI 확인 아직.**

> [!summary] **`A00630_MotionPathEditor` v01.05 — 그래프 조작 뒤 Ctrl+Z 가 그래프를 되돌리지 못하던 것 (스크럽이 undo 큐를 채움)** `#A00630_MotionPathEditor`
- 보고: 속도 그래프 계획서 §1-2 조작(획 · 끌기)을 하고 Ctrl+Z / Z 를 누르면 undo 는 되는데 그래프는 그대로.
- 진단(mayapy 오프스크린): 획 · 곡선 끌기 · 키 선 끌기 · Smooth Range 는 각각 **undo 하나**이고 undo · redo 뒤 그래프도 돌아온다.
  범인은 **빈 곳 스크럽** — `cmds.currentTime` 을 마우스 이동마다 불렀는데 스크립트의 `currentTime` 은 **부를 때마다 undo 하나**가 쌓인다(실측).
  획 뒤에 그래프를 조금만 훑어도 Ctrl+Z 가 시간만 한 프레임씩 되돌렸다(옛 코드 재현: 15 → 14, 획 그대로).
- 수정: 스크럽 = API `MAnimControl.setCurrentTime`(undo 큐 밖, `timeChanged` 는 그대로), 같은 프레임이면 부르지 않음.
- 시험 6항목 추가(획 → 스크럽 → undo 한 번 = 획 사라짐 · 시간 그대로 · 그래프 원래 곡선 · redo = 획 곡선, 옛 코드는 3개 실패).
- 같은 버전에서 **그래프 키 선 끌기(키 시간 이동) 없앰** — 사용자 "필요 없는 조작". 키 선 위 왼쪽 드래그도 스크럽, `move_key_time` 삭제, 계획서 §1-2 · G4 · §10 에 표시.
- A00630 전체 299항목 통과. **마야 GUI 확인 아직.**

> [!summary] **`A00240_PathTool` v01.32~33 — ShortCut 탭의 Profile · Create · Color 를 접이식으로 (v01.33 하나로 함께 접기)** `#A00240_PathTool`
- 요청: ShortCut 의 Profile, Create, Color 를 접을 수 있게. (하위 탭으로 옆에 나열하는 규칙과 달리, 이 셋은 경로 버튼과 **함께 보는** 보조 줄이라 접이식이 맞다.)
- 세 QGroupBox → 공용 `JUN_mod_collapsible_qt_v01`. 접힘 상태 = `data/ui_state.json`(새 `prefs.get_ui_state / set_ui_state`, 프로파일과 무관), 접고 펼 때 `tab_fit.fit_later()`.
- 오프스크린 확인 7항목(섹션 3 · 기본 펼침 · 접으면 본문 숨김 · 상태 저장 · 다시 열면 복원 · Color Select 동작). 사용자 ui_state 는 백업 후 복원, 프로파일은 임시 폴더로.
- 측정: 페이지 높이는 302 → 188px 로 주는데, 버튼이 적으면 창은 거의 안 준다 — 공용 tabFit 이 다른 탭(Tree · Junction) 스크롤 칸 기본 높이(288) 밑으로 줄이지 않음.
  버튼이 많아 화면 높이에 걸린 실제 프로파일에서는 접은 자리가 버튼 목록으로 간다(목적에 맞아 공용 위젯은 그대로). 가이드 3-1 절 · CHANGELOG. **GUI 확인 아직.**
- **v01.33** — 사용자: 따로 접지 말고 셋을 하나로. 접이식 섹션 하나(`Option`) 안에 원래 QGroupBox 셋을 그대로 → 헤더 한 번에 함께 접힘(페이지 679 → 460px).
  상태 키 `shortcut_settings_expanded` 하나. 오프스크린 7항목(섹션 하나에 상자 셋 · 함께 접힘 · 저장/복원 · Color Select). 사용자 GUI 에서 생긴 v01.32 ui_state 는 백업 · 복원 확인.

> [!summary] **`A00640_AttrSlider` v01.00 신규 — 고른 노드의 채널박스 어트리뷰트를 슬라이더로 (blendShape = 타겟 웨이트, FBXASC 이름 풀기)** `#A00640_AttrSlider`
- 요청: A00390 V03 Chain Wave Lite 의 `*_liteDriver` 어트리뷰트(Wind Swing Angle · Wavelength …)를 슬라이더로. 처음엔 A00620 에 탭으로 넣을지 물음 →
  A00620 은 읽기 전용 이름 해독 툴이라 도메인이 다르고 A00145 는 무거워서 **새 툴**로 결정. 조건: 일반 노드 = 채널박스 어트리뷰트, blendShape = 타겟 웨이트, FBXASC(일본어 등) 풀기.
- 계획서 `docs/plans/A00640_AttrSlider_plan.md` 먼저 → 구현. mayapy 실측으로 설계: 시간 커브 · 애님 레이어 = setAttr 되지만 시간 이동 시 복귀(Keyed),
  드리븐 키(`animCurveU*`) = setAttr 가 에러 없이 들어가고 곧 덮어씀(Driven · 비활성), 하드 최소 아래 = 에러(넣기 전 자르기), FBXASC 어트리뷰트는 niceName 도 FBXASC.
- 범위 규칙(`ranges.py`, 마야 비의존): 사용자(어트리뷰트 이름 기준 optionVar) > **소프트** > 하드 > 최소만 > 자동(각도 ±180). 처음엔 하드를 먼저 봤다가
  blendShape weight(하드 -10~10 + 소프트 0~1)가 -10~10 슬라이더가 되는 걸 시험이 잡아 순서를 바꿈.
- UI: 노드마다 섹션(+ 셰이프 · 히스토리 blendShape, View 메뉴), float/int 슬라이더 + 숫자 칸, bool 체크, enum 콤보(항목도 풀어서), 상태 색(분홍 · 노랑 · 회색),
  Auto Key, 드래그 한 번 = undo 한 번, 선택 · 시간 · undo 따라 갱신, Lock List(pin_style), Filter, 행 우클릭 Set Range / Reset Range / Set Key. 공용 sliderStyle · log · menuBar.
- 시험 `tests/test_attr_slider.py` 75항목(liteDriver 와 같은 어트리뷰트 · 범위의 로케이터). 아이콘 · 런처(UTIL > Scene, 처음 ANIM 에 넣었다가 범용 툴이라 옮김) 버튼 · 가이드 `docs/A00640_AttrSlider.md` · 포트폴리오 EN/KR 4-3. **마야 GUI 확인 아직.**

> [!summary] **`A00210_FileManager` v01.54 — Maya > File Date: 체크한 .ma / .mb / .fbx 의 수정한 날짜만 바꾸기 (내용 그대로, 기본 오늘)** `#A00210_FileManager`
- 요청: 경로를 탐색해 파일을 나열 · 체크하고(Maya > Reference 의 트리 재사용 가능), 체크한 파일의 저장 날짜만 바꾸기. 기본 오늘, 지금은 fbx · ma · mb.
- 구현: Maya 탭 세 번째 하위탭 `File Date`. 위 = 공용 `JUN_mod_fileTree_qt_v01`(파일 체크, 기본 ma/mb/fbx) · 가운데 = 체크한 파일 표(지금 · 바뀔 날짜) ·
  아래 = Date(기본 오늘, Today) · Time(각 파일 시각 유지 기본 / 지정) · Set Date(확인 창) · Undo Last.
- 코어 `app/maya/core/file_dates.py`: `os.utime` 으로 수정 시각만(접근 시각 유지, 만든 날짜 안 건드림), 바뀐 값 재확인, 원래 시각 기록 → restore.
- 시험 `tests/test_file_date.py` 24 항목(내용 해시 · 크기 불변, 대문자 `.FBX`, 읽기 전용, 미리보기, Undo, 메인 창 탭) + 기존 Export UI 32 · UI paths 28 · Sync UI 108 · Export core 50 통과.
  `test_sync_ui` 는 cp949 콘솔에서 `—` 출력으로 죽는다(이번 변경 전에도 같음) → `PYTHONIOENCODING=utf-8` 로 돌린다. **GUI 확인 아직.**
- 문서: 가이드 §4-G · CHANGELOG · version, 포트폴리오 EN/KR.

> [!summary] **`A00630_MotionPathEditor` v01.04 — Speed 탭: 속도 그래프 + Smooth 브러시 (속도 그래프 계획서 G0 ~ G5)** `#A00630_MotionPathEditor`
- 요청: 어제 쓴 [`plans/A00630_MotionPathEditor_speed_graph_plan.md`](plans/A00630_MotionPathEditor_speed_graph_plan.md) 대로 진행 (결정 Q1 ~ Q5 = 추천대로).
- **G0 실측**: 마야 커브 = 핸들 (x·fps/3, y/3) Bezier · 비가중은 Hermite — 우리 평가가 `MFnAnimCurve.evaluate` 와 24/30/60 fps · cm/m · 가중/비가중 전부 1e-11 안.
  조밀 경로는 부모 공간 보간으로 충분(회전하는 부모 0.03%, 서브프레임 굽기보다 80배 빠름). dab 0.1 ~ 0.5 ms, 놓기 5 ~ 10 ms(매 프레임 키 1,000 개 146 ms → 칠하는 동안 미리보기, 놓을 때 쓰기).
- **엔진**: `arc_length`(속도 · 가속도) · `retime`(시간 왜곡 = 모양 유지, 정지에서 끊어 보존 → 정지는 같은 자리, 속도 바꾸기, Taubin 모양 Smooth) ·
  `refit`(키 프레임 유지 · 값 = 목표 · 기울기 최소제곱 · 필요한 곳만 키 · 가중 탄젠트 de Casteljau 정확 분할 · 안 바뀐 구간 쪽 탄젠트 원래대로 · 경계 키 재시도) ·
  `speed_session`(원래 경로 기준 목표, 커브에는 차이만 → 흘러가지 않음).
- **설계 변경**: 계획서 "세션 끝에 undo 한 번" → **획 하나 = undo 하나**. 마야 Ctrl+Z 는 뷰포트로 가서 세션 중 누르면 그 전의 다른 작업이 되돌려진다.
- **UI**: 툴 창 Path / Speed 탭(tabFit). Speed / Position / Acceleration, 범위 3종, 오른쪽 드래그 브러시(Smooth Speed / Smooth Shape), 곡선 끌기 = 빠르게 · 느리게(Reach),
  키 선 끌기 = 키 시간 이동(포즈 전체), 스크럽, Whole Pose, Tolerance %, Smooth Range, Pop Out. 칠하는 동안 뷰포트에 원래 경로 회색 점선 + 새 프레임 점.
- 실측으로 고친 것: 고정 0.01 cm 허용 오차(미터 씬 키 25 개 → 경로 크기 0.1%) · 흐림 σ r/3 → r/2 · Taubin 1 → 3 쌍 · 가중 키 넣기 비율 → 정확 분할(0.19 cm 안 줄던 것) ·
  정지 0.02 어긋남 → 1e-14 · 키 둘뿐인 회전 Whole Pose 0.7° → 0.04°.
- 시험: 새 3종 128 항목(`test_speed_engine` 40 · `test_speed_session` 46 · `test_speed_graph_ui` 42) + 기존 8종 170 항목 전부 통과. **마야 GUI 확인 아직.**
- 문서: 가이드 §2-2 · CHANGELOG · 계획서 §9 실측 · §10 바꾼 것, 포트폴리오 EN/KR.

---

## 2026-11-19

> [!summary] **`A00630_MotionPathEditor` — 속도 그래프 · Smooth 진단과 하위 계획서** `#A00630_MotionPathEditor`
- 요청: 원본 블렌더 애드온의 "프레임 구간 [a, b] × 미분값/위치값 2D 그래프 + smooth" 를 그대로 · 더 낫게 만들 수 있는지 진단하고 계획서 작성.
- 원본 MANUAL · API_GUIDE 확인: 그래프 = **Speed Graph**(세로축 = 프레임당 월드 이동 거리), 오른쪽 드래그 Smooth 는 **속도(타이밍)만** 고르게 — 경로 모양 · 키 프레임 유지, 정지 유지. 경로 모양 Smooth 는 별개 도구.
- 판정: 구현 가능(경로 점 · solve · 레이어 β 재사용). 큰 일 = 목표 움직임 → 애님 커브 refit(Hermite 기울기 선형 최소제곱 + 필요한 곳만 키 추가).
- 개선안: 툴 창 Qt 그래프 패널, Speed / Position / Acceleration 모드, Whole Pose 리타임(시간 왜곡을 회전에도), 획 중 미리보기, 범위 버튼 Smooth, refit 오차 보고. 단계 G0~G5(G5 = 경로 모양 Smooth).
- 문서: [`plans/A00630_MotionPathEditor_speed_graph_plan.md`](plans/A00630_MotionPathEditor_speed_graph_plan.md), 상위 계획서 §5 에 링크. 코드 변경 없음.

> [!summary] **`A00410_SecondaryMotion` v01.13 — Physics Asset 이 처음에 크게 튀던 것 수정 (DFTL 속도 보정)** `#A00410_SecondaryMotion`
- 요청: `0001_tmp_01/SecondaryToolEx/test_01.mb`(option.png 설정 = Physics Asset 기본값, 조인트 20본 × 1.13cm, 루트 31° 기울임, 30fps)가 처음에 엄청 튄다 → 원인 분석 · 수정 또는 안내.
- mayapy 로 씬을 열고 툴 코어로 같은 결과를 재현(파일 값과 일치) → 체인 입력을 덤프해 솔버만 반복 실험.
- 원인: 길이 구속이 **Follow-The-Leader**(자식 점만 끌고 부모는 그대로 = 루트 쪽 질량 무한대) + 속도를 위치 차로 다시 재서 구속 변위가 자식 속도가 됨 → 운동량이 팁에 쌓여 **에너지 생성**.
  루트가 가만히 있는데 흔들림 에너지가 놓은 순간의 **52배(Substeps 4) ~ 139배(32)**, 팁이 루트 위 +9.5cm. 감쇠 0 · 한계 Free 에서도 같음, **Substeps 를 올리면 더 심함**, Iterations 는 결과 동일.
- 수정: Müller 2012 **DFTL 속도 보정** `v_i -= s·d_(i+1)/dt`, `s = 1.0`(0.9 는 Substeps 8+, 0.95 는 16+ 에서 여전히 주입 — 실측으로 고름). 대가 = 수치 감쇠, **Substeps 로 조절**(감쇠 0 · 1초 뒤 남는 흔들림: 4 → 3%, 16 → 36%, 32 → 61%).
  질량 가중 PBD 를 앞에 붙이는 안도 쟀지만 비용 대비 개선이 작아 버림.
- 같은 씬 다시 굽기: 팁 최고 -19.3(시작 높이), joint2 프레임 간 최대 변화 51.7° → 11.3°. 결과 `SecondaryToolEx/test_01_v0113.mb`(원본은 그대로).
- 시험: core 23(V3 진자를 **에너지 기준**으로 고침 — 옛 판정은 에너지 주입으로 통과했던 것, V11 = 이 씬 모양 회귀 Substeps 1/4/16/32, 옛 솔버로 6항목 실패 확인) · maya 15 · UI 18.
- 함정: 레이어를 지우면 레이어에만 커브가 있던 자식 조인트가 **지운 프레임의 값을 정적으로 들고 남는다**(툴의 `clear_preview` 도). 154 프레임에서 지우고 다시 구우면 휜 자세에서 출발 → 가이드 4.6 에 안내.
- 가이드 `docs/A00410_SecondaryMotion.md` 4.6 신설(원인 · 전후 비교 · Substeps 표 · 설정 안내). **GUI 확인 아직.**

> [!summary] **`A00630_MotionPathEditor` v01.00 신규 — 모션 경로를 그리고 키를 끌어 애니메이션 수정 (블렌더 Editable Motion Paths 독자 구현)** `#A00630_MotionPathEditor`
- 요청: `D:\D__1020_Blender_PlugIn\0010_Editable_Motion_Paths`(블렌더 애드온) 분석 → 마야 새 툴 계획서 → 계획서대로 제작. 조건: 마야 Editable Motion Trail 보다 훨씬 빠를 것, 우선순위 = 프레임별 위치 경로 + 그것으로 애니메이션 수정.
- 원본은 **GPL-3.0-or-later** → 사용자 결정으로 **독자 구현**(코드 미사용). 계획서 `docs/plans/A00630_MotionPathEditor_plan.md`, 결정 Q1~Q5 추천대로.
- 원본 핵심 설계를 따름: 경로 = 부모 공간 × 자기 채널. **`parentMatrix[0]` plug 만 MDGContext.makeCurrent 로 한 번 굽고**, 자기 translate 는 `MFnAnimCurve.evaluate` → 끌 때 씬 재평가 없음.
- 0단계 실측(1,000 프레임): 만들기 A 0.14~0.17초 ≈ Motion Trail 0.15~0.18초(기준 5배는 못 넘음 - 둘 다 리그 평가 필수), **편집 갱신 0.002초 대 Motion Trail 0.15초(70~90배)**. "시간만 옮겨 plug 읽기" 는 값이 틀려 버림(차이 20).
- 1단계: 경로(선 · 프레임 점 · 키 · 현재 프레임, x-ray) VP2 draw override 플러그인, Edit Path(draggerContext: 클릭 · Shift/Ctrl · 박스 선택 · View/Ground/X/Y/Z 드래그 · 오른쪽 버튼 취소),
  부분 키는 모양 유지하며 채움, **드래그 한 번 = undo 한 번**(누적 MAnimCurveChange 를 `junMotionPathSetKeys` 명령이 넘김 + 키 채움 cmds 를 같은 묶음), 잠금 이유(컨스트레인트 · 레이어 · lock), 감시(커브 편집 · undo · 시간 · 저장 · 새 씬).
- 실측으로 고친 것: 피벗 항은 **상수 rp + rpt**(처음 rp·worldMatrix 는 스케일 ≠ 1 에서 0.43 어긋남) · 마야 `getAttr -time worldMatrix` 는 자기 커브가 바뀌어도 옛 값(시험 기준을 `xform -ws -rp` 로) ·
  doNotWrite 노드도 있으면 파일에 플러그인 `requires` 가 써짐 → 저장 직전에 그리기 노드를 지우고 저장 뒤 다시.
- 시험(mayapy) 106항목: path_math 19 · anim_channels 15 · edit_session 21(드래그 갱신 3.4 ms) · watcher 20 · ui 18 · picking 13. 아이콘 · 런처(ANIM) 버튼 · 가이드 `docs/A00630_MotionPathEditor.md` · 포트폴리오 EN/KR. **뷰포트 그리기 · 마우스 편집 GUI 확인 아직.**
- **v01.01** — GUI 에서 끌면 `[FAIL] Drag : function takes exactly 4 arguments (2 given)`: 마야 2024 API 2.0 `M3dView.viewToWorld(x, y, worldPt, worldVector)` 는 OUT 인자를 채운다 - 2개로 불렀다.
  고침 + `test_edit_context.py` 19(가짜 뷰가 마야와 같은 함수 모양, 누름 → 끌기 → 놓기 · 박스 · Shift/Ctrl · 축 · 취소 전체 흐름). 사용법 질문("박스로 고르고 끈다") → 가이드에 "먼저 고르고, 고른 점 위에서 눌러 끈다" 두 단계로 적음.
  요청: Custom 범위에 A00110 의 Get Current · Get Sel Range → 공용 `JUN_mod_timeRange_qt_v01`(실제 범위가 바뀔 때만 다시 굽기). 요청: Edit Path 켜짐 = 연한 빨강 → 공용 `pin_style`, Q · 다른 툴로 나가면 버튼도 끔(`ToolChanged`). 시험 7종 126항목.
- **v01.02** — 사용자: Edit Path 를 켜면 로그가 나오고 편집도 되는데 버튼이 연한 빨강이 안 된다. 원인: 켜는 순간의 `ToolChanged` 알림 때 `currentCtx()` 가 아직 이전 툴 → v01.01 의 즉시 판단이 방금 켠 버튼을 끔(GUI 순서).
  고침: 알림은 `evalDeferred` 로 미루기만, 컨텍스트 이름은 마야가 붙인 실제 이름으로. `test_ui` 29(GUI 순서 재현, 옛 코드로 실패 확인 · mayapy 의 evalDeferred 는 즉시 실행이라 시험에서 큐 대역).
- **v01.03 애니메이션 레이어** — 요청: 컨트롤이 Base 말고 다른 레이어에도 키가 있을 때, 레이어 목록에서 고른 레이어(예: animLayer_01)의 키만 끌어 고치기. 계획 그대로 구현(더 나은 대안 없음 - 마야 레이어 에디터의 선택 레이어를 전역으로 묻는 명령이 없어 목록 선택이 맞다).
  실측: 레이어마다 `animBlendNodeAdditiveDL`, `output = wA·아래 + wB·레이어`(additive 1/w · override 1−w/w · 뮤트 1/0) → 최종 translate 는 편집 레이어 값에 1차식 → 정확한 역산(오차 1e-16). 가중치는 parentMatrix 와 같이 굽기.
  경로 = 합친 실제 움직임, 키 = 고른 레이어. 잠금: 레이어에 없음 · lock · 효과 없음. override 의 커브 없던 축 = 원래 상수로 커브(마야 기본은 키마다 다른 값 → 0.54 어긋남, 고침).
  **발견한 마야 함정**: 레이어 커브를 만든 편집을 undo 하면 데이터는 정확히 돌아오는데 블렌드 체인 아래가 다시 계산되지 않아 낡은 위치(0.77)가 남음 → 표시 명령 `junMotionPathDirty` 를 묶음 맨 앞에(undo 끝 · redo 끝에 dgdirty). 시험이 커브만 비교해서 처음엔 못 잡음 → 이제 실제 움직임도 비교.
  툴 창 Animation Layer 목록 + Reload Layers. 시험 8종 179항목(`test_layers` 27 · `test_ui` 35).

> [!summary] **`A00380_MeshTool` v01.21 — Quad Patch 탭 (구멍을 쿼드 그리드로)** `#A00380_MeshTool`
- 요청: `.ref/quadPatcher_v1.0.py` 를 분석해 새 탭으로 이식. 원본 헤더가 **복사 · 수정 금지** 라이선스라 사용자 결정으로 **독자 구현**(코드 미사용, 아이디어만), Face · Extrude 모드까지.
- 모드 3종: **Edge Border**(보더 엣지 하나만 골라도 그 구멍 전체) · **Faces**(고른 면을 지우고 원래 면 위에 그리드, UV 도 원래 면에서 읽어 꿰맴) · **Extrude**(보더 일부 사슬에서 `Rows` 줄).
- 방식: 보더 루프를 이웃 감김 반대로 세워 네 변 분할 → **Coons 패치** → numpy 라플라시안 Relax(Faces 는 매 반복 투영). Rotation · Proportion · **Auto Corners**(모서리 각 · 대변 길이 · 칸 비율 점수) · Inset 링 · Smooth Border.
- 미리보기는 API 로 만든 초록 와이어(undo 큐 밖), **Patch It = `polyAppendVertex` 로 원본 메시에 직접** — 트랜스폼 · 셰이프 · UUID 유지, 히스토리 없던 메시는 끝에 굽기, Ctrl+Z 한 번. 원본 스크립트의 `polyUnite` + `DeleteHistory`(노드 · 스킨 소실) · undo 끄고 안 켜기 · 와일드카드 세트 삭제를 피했다.
- 실측으로 버린 길: `outMesh → inMesh` 잇고 끊기는 undo 해도 원래 형상이 안 돌아온다. 확정 뒤 `cmds.select` 는 undo 큐에 들어가 Ctrl+Z 한 번을 깨서 뺐다.
- 시험 `tools/A00380_MeshTool/tests/test_quad_patch.py` 40/40(mayapy · 오프스크린 탭 UI 포함). 9만 버텍스 구 400면 5.7초 → 60면 넘으면 진행 팝업. GUI 확인 아직. 가이드 §3-7, 포트폴리오 EN/KR.

> [!summary] **`A00275_skinTool_V01` v01.40 — Weights > Flood (Kangaroo SkinCluster > Flood 이식, 같은 이름 조인트 대응)** `#A00275_skinTool_V01`
- 요청: Kangaroo 의 `SkinCluster > Flood` 를 그대로 이식하되, **씬에 같은 이름 조인트가 있으면 에러**나는 원본 문제를 고친 버전으로.
- 원인: 원본은 인플루언스를 `fullPathName().split('|')[-1]` 짧은 이름으로 다룬다 → 인플루언스 dict 가 겹치고 `cmds.xform('dup')` 이 `More than one object matches name` (mayapy 에서 원본으로 재현). 인플루언스 검사 · 추가 · `skinParent` 도 짧은 이름.
- 이식: 조인트 리스트는 **UUID 로 푼 풀패스**(`get_all_nodes`), 인플루언스 열 · 최근접 뼈 계산 · 인플루언스 추가 · `skinParent` 전부 풀패스. 이름으로 들어와 애매하면 고르지 않고 `[WARN]`. 리네임 · 리페어런트 후에도 따라간다.
- Operation 6종(Replace/Add Closest · Replace/Add All · Scale All · Distribute) + Value · Smooth Steps · Blend · Joint Lines · Locks · Border · 소프트. Move 탭 공용 함수 재사용, Distribute = Move(From = To).
- 원본 버그 둘도 찾아 고침: **Blend 무시**(`fBlend` 를 `setSkinClusterWeights` 에 안 넘김) · **Scale All 이 `Value / 조인트 수`**(조인트 2 개 Scale 1 = 둘 다 반 + 나머지 0). 남은 몫을 받을 인플루언스가 없는 버텍스의 합 < 1 은 원본과 같게 두고 경고.
- Move 도 같은 이름 대비(`_resolve_joints` 애매 → 건너뜀, `skinParent` 풀패스). 회귀 45/45.
- 시험 `tests/test_weight_flood.py` 51/51(Kangaroo 대조 19 케이스 차이 0 ~ 1.1e-16, 같은 이름 씬에서 원본 실패 · 이식 성공) · `test_flood_ui.py` 16/16 · `test_tab_fit_ui.py` 기대 페이지 수 갱신 35/35. GUI 확인 아직.
- **v01.41** — 요청: 메시를 고르면 바인드된 조인트가 Joints 리스트에 올라와야 한다. → 리스트 버튼 줄 맨 앞에 `Get Bound Joints` : 메시 = skinCluster 조인트 전부, 컴포넌트 = 그 버텍스에 웨이트 있는 조인트만, 같은 이름은 부분 경로로 구별. `test_flood_ui.py` 21/21.
- **v01.42** — 요청: Get Bound Joints 뒤 다른 조인트를 골라 그 메시 skinCluster 에 추가하는 기능(마야 Add Influence). → `Add Influence` 버튼 : Get Bound Joints 가 메시를 UUID 로 기억(`Mesh :` 라벨), 고른 조인트를 웨이트 0 으로 추가 + 리스트에 붙임, 이미 바인드면 건너뜀, 같은 이름 풀패스, undo 한 스텝. `test_flood_ui.py` 29/29.
- **v01.43** — 요청: Weights > Classic 탭을 없애고 Transfer 로 옮겨, Target mode 에 Classic 모드를 추가. → Classic 패널(예전 탭 위젯 · 핸들러 그대로)을 Transfer 안에 두고 Classic 모드에서만 보이게, 소스 전이 위젯은 숨김, 모드 전환 때 tabFit 재맞춤. Weights 하위 탭 8 → 7(첫 페이지 Transfer). 시험 `test_transfer_classic_ui.py` 9/9(모드별 표시 · Native Joints to Joints / Meshes to Meshes 실제 실행 · 창 높이) · `test_move_ui` 15 · `test_tab_fit_ui` 34(숨은 페이지 수 12 → 11) · `test_flood_ui` 29.

> [!summary] **공용 TSL 이름 표시 모드 + `A00275_skinTool_V01` v01.44 — 리스트 이름을 아웃라이너처럼** `#Framework` `#A00275_skinTool_V01`
- 요청: 같은 이름 오브젝트가 리스트에서 `A|dup` 처럼 보인다 → Full Path / Outliner Name 모드. 진단 → 계획서(`docs/plans/Framework_MOD_tsl_qt_name_display_plan.md`) → 구현.
  결정: 같은 이름은 **툴팁만**으로 구별, 1단계는 **A00275 만**, 기본 **Outliner Name**, 나중에 전 툴.
- 핵심: 항목 글자는 그대로(툴들이 글자를 노드 이름으로 씀 - `get_all_items` 44개 파일), **그리는 글자만** 바꾸는 델리게이트(`displayText`) + 툴팁(`helpEvent`, UUID 로 지금 경로).
- TSL 옵션 `name_display`(기본 False = 다른 툴 불변), 전역 모드 QSettings `JUN/tsl`, 우클릭 `Show Names`, Sort 보이는 이름 순. 공용 필터는 보이는 글자로(델리게이트 없는 리스트는 같은 결과).
- 시험 `Framework/tests/test_tsl_name_display.py` 28/28(+ PySide6 확인) · A00275 `test_flood_ui` 33/33(리스트 11개 옵트인 · 같은 이름 표시 · Flood 풀패스) · 회귀 전부 통과. `test_tab_fit_rollout` 의 A00620 3건은 기존 실패(이번 변경 전에도 같음). GUI 확인 아직.

> [!summary] **공용 슬라이더 색 위젯 + `A00275_skinTool_V01` v01.45 — Flood 슬라이더가 보이게** `#Framework` `#A00275_skinTool_V01`
- 요청: Flood Options 슬라이더가 세로 막대(손잡이)밖에 안 보인다 + 앞으로 만드는 슬라이더도 색이 잘 보이게.
- 원인: 테마 qss 25개 어디에도 `QSlider` 규칙이 없다 → 어두운 배경에 기본 홈이 묻힌다. 툴 7곳이 각자 비슷한 스타일을 복사해 쓰던 상태.
- 새 공용 `Framework/qt/MOD_sliderStyle_qt_v01` : `JUN_mod_sliderStyle_qt_v01(self)` 한 줄, **보일 때** 테마 qss 에서 색(버튼 테두리 = 강조, 입력칸 = 홈 바탕)을 읽어 칠한다(launch.py 가 테마를 창 생성 뒤 입히므로). 가로 · 세로 · 비활성, `fill`, 자기 스타일 있는 슬라이더는 그대로, 무채색 `dark` 대응. 가이드 `docs/Framework_MOD_sliderStyle_qt.md`.
- 시험 `Framework/tests/test_slider_style.py` 12/12(PySide6 · mayapy, 실제 픽셀로 홈이 배경과 구별) · A00275 `test_flood_ui` 35/35 · 회귀 통과. 렌더 이미지로 모양 확인. GUI 확인 아직.
- **v01.46** — 요청: Transfer 에서 Classic 모드를 고르면 설명 글 때문에 라디오 버튼 위치가 바뀐다. 원인: Classic 에서 위 설명을 숨기고 패널 설명이 버튼 아래에 생김(버튼 줄 148 → 88px). → 설명을 위 한 자리에 두고 글만 바꿈(두 글 같은 4줄, 최소 높이 = 큰 쪽), 패널 안 설명 제거. `test_transfer_classic_ui` 12/12(세 모드 버튼 y 같음, 예전 코드로는 실패 확인) · 회귀 통과.
- **Dnable 최신화** — `dev` → `Dnable` 병합 · 푸시(`48ed9038..64b518f3`, 11-12 이후 34커밋, 병합 뒤 두 브랜치 내용 동일).
- **v01.47** — 요청: Move · Smooth 탭 슬라이더도 같은 방식으로. → 두 탭에 `JUN_mod_sliderStyle_qt_v01(self)` 한 줄씩(모두 0 부터 한쪽 방향이라 fill 켬). `test_flood_ui` 39/39(탭마다 칠해짐 + 홈 픽셀) · 회귀 통과.

---

> [!summary] **`A00210_FileManager` 데이터 저장소 정리 — 옛 클론 3개 · 옛 원격 브랜치 4개 삭제 (11-18 알림)** `#A00210_FileManager`
- 11-07 데이터 폴더 구조 반영(v01.45, `main` + `profiles/<data_folder>/`) 뒤 1~2주 지나 남겨 둔 정리. 알림 날짜(11-18)가 지나 사용자에게 알리고, 사용자 답: 세 건 모두 진행.
- 사전 점검: 옛 브랜치 4개 = `archive/*` 태그와 같은 커밋 · 11-04 뒤 새 커밋 없음, 클론 3개는 미커밋 · 미푸시 · stash 없음.
- 실행: `JUN_FileManager_data_all\` 의 옛 클론 3개 + 폴더 삭제, `git push origin --delete master Dnable SA src_rig` → 원격엔 `main` 만, `archive/*` 태그 5개는 남김.
- **남은 것**: 비공개 저장소 Archive — 이 PC 의 `gh` 가 로그인되어 있지 않다(`gh auth login` 필요). 백업 미러의 MUE · master · private 는 원격과 같은 커밋인 것을 확인해 둠.

## 2026-11-17

> [!summary] **`A00110_animTool_V02` v02.64 — Counter Layer 진행 팝업 항상** `#A00110_animTool_V02`
- 요청: Bake > Counter Layer 에서 Create Counter Layer 를 누르면 팝업창의 게이지로 진행도를 알려 줄 것.
- 팝업은 있었지만 오브젝트 × 프레임 > 2000 일 때만 떴다 → 임계(`PROGRESS_THRESHOLD`) 제거, 늘 공용 progress 팝업. 메시지는 core 그대로(Detecting still spans · Sampling · Keying frame), 로그에 걸린 시간.
- 시험 `tests/test_counter_layer_progress_ui.py` 11/11(작은 작업 2 × 40 프레임에서 Everywhere · Stationary 팝업 1회 · 게이지 100% · 결과 동일 · 빈 목록이면 팝업 없음) · `test_counter_layer.py` 92/92. GUI 확인 아직.

---

## 2026-11-16

> [!summary] **공용 진행 팝업 Cancel = 실행 전으로 자동 되돌리기 · `A00120_FKIK` v01.13** `#Framework` `#A00120_FKIK`
- 요청: 공용 게이지(A00120_FKIK 등)에 Cancel 을 만들어 진행 중인 작업을 멈추고 실행 전으로(Ctrl+Z 또는 자동으로) 되돌릴 수 없나.
- `MOD_progress_qt_v01`: Cancel 뒤 다음 진행 보고가 `ProgressCancelled`(BaseException) 를 던지고, 새 `run_undoable(fn)` 이 작업을 undo 덩어리 하나로 감싸 취소면 `cmds.undo()` + 시간 복원. 빈 덩어리는 마야가 기록하지 않아(실측) 표식 노드를 만들었다 지운다. `bakeResults` 같은 C++ 한 번 호출은 중간에 못 끊는다(콜백 예외를 마야가 삼킴) → 끝난 직후 멈추고 되돌림.
- A00120_FKIK v01.13: Bake IK / Bake FK 팝업에 Cancel. A00110 Bake / Locator 의 시간 콜백이 취소 예외를 마야로 흘리지 않게.
- 시험 `Framework/tests/test_progress_cancel.py` 21/21 · A00110 bake progress 12 · locator UI 39 · locator 25. GUI 확인 아직.

> [!summary] **`A00110_animTool_V02` v02.63 — Bake > Bake 진행 팝업** `#A00110_animTool_V02`
- 요청: Bake 탭의 Bake List 를 누르면 팝업 게이지로 베이크 진행도를 보여 줄 것.
- `BakeManager.bake(progress=)` — 실제로 도는 단계만 `set_phases` 로 넘김(Baking = bakeResults 의 시간 변경 콜백, 레이어 · 구간 블렌드 = 프레임 샘플링 + 키 쓰기, Smart = Simplifying). UI 는 Locator 탭과 같은 공용 progress 팝업, 로그에 걸린 시간.
- 시험 `tests/test_bake_progress_ui.py` 12/12(팝업 1회 · 단계 · 게이지 100% · 결과 동일) · 기존 Bake / Locator 시험 통과. GUI 확인 아직.

> [!summary] **`A00110_animTool_V02` v02.62 — Locator > Constrain 어긋남 수정** `#A00110_animTool_V02`
- 제보: Bake > Locator 에서 Constrain Objects to Locators(Parent) + Blend only in Frame Range 로 구우면, 다른 레이어에도 키가 있고 부모 그룹도 움직이는 컨트롤러가 어떤 경우엔 구간 안에서 원래 월드 위치 · 회전과 달라진다.
- 원인 실측(mayapy, 변형별): 레이어 · 움직이는 부모만으론 0. **Freeze 한 컨트롤러 6.06 · 옮긴 피벗 5.20 · rotateAxis 0.36 · 부모 비균일 스케일 0.47** — 로케이터 -> 오브젝트 컨스트레인트가 `mo=False` 라 회전 피벗을 로케이터에 붙이고 rotateAxis 를 무시했다.
- 수정: Start 로 시간을 옮겨 `maintainOffset=True`(구간 밖에서 실행해도 같음) · 로케이터 위치를 worldMatrix 원점 대신 **회전 피벗**에(Fast 경로 포함, 씬 단위 m 환산). 비균일 스케일 부모는 shear 라 한계로 남김.
- 시험 `test_locator_bake_layers.py` 43/43(+15) · 기존 Locator · Bake 시험 전부 통과. GUI 확인 아직.

> [!summary] **`A00380_MeshTool` v01.20 — LOD 탭 (재생용 저폴리 프록시 메시)** `#A00380_MeshTool`
- 요청: 모션캡처 클린업 중 고폴리 아바타 재생이 가끔 끊기고 저폴리 바인딩 아바타는 안 끊긴다 → LOD 메시(1~5개)를 마야 기본 기능보다 빠르게 만드는 기능. UV 는 대충이어도 되고 바인딩은 필요 없음. 계획서 작성 → 푸시 → 계획서대로 구현.
- 계획서 `docs/plans/A00380_MeshTool_LOD_plan.md` + 실측 스크립트(bench · test).
- 코어 `lod_manager.py`: Fast = numpy 그리드 클러스터링 + 셀마다 QEM 대표점(노멀 6 버킷으로 얇은 부위 보호, 버텍스당 UV, 셰이딩 그룹 순 재배열), Quality = `polyReduce`. 스킨 · 블렌드셰이프 메시는 orig 셰이프(바인드 포즈) 에서. Combine per LOD · Overwrite · Min triangles · 기록 어트리뷰트 `junLodSource`(UUID). 전체 undo 한 번.
- 탭 `lod_tab.py`: Sources(공용 TSL) · Levels · Options · Build · LOD 선택 · Delete · 결과 표, optionVar 기억, 진행률 팝업, Help > LOD Notes.
- 실측: 실제 아바타(CHOEUN, 메시 5개 27.6만 삼각형) LOD 3개 Fast **1.6 s** vs Quality 18.9 s · 구 32만 LOD 5개 2.1 s vs 34.4 s. ★ 해상도 탐색은 중복 삼각형을 뺀 뒤 세야 한다(양면 헤어 카드 LOD3 이 목표의 36% → 93%).
- 시험: mayapy 19/19 · 오프스크린 UI(빌드 · 선택 · 모드 전환 · 삭제, 창 폭 그대로 748). **마야 GUI 실기 · 재바인딩 후 재생 끊김 확인은 아직.**

## 2026-11-13

> [!summary] **`A00590_SwingTwistNative` v01.01 — Convert(원본 노드 → 망) · Restore · Container** `#A00590_SwingTwistNative`
- 요청: 계획서 다음 단계 §9 · §10 진행(작업 중 PC 가 꺼져 다른 세션에서 재개 — 코드 · 시험은 미커밋으로 남아 있었고, 시험 재실행 후 문서 · 커밋).
- 코어 `maya_swing_twist.py`: `read_original` · `convert`(망을 출력 미연결로 만들어 원본과 무작위 포즈 대조 → 1e-6° 넘으면 원래대로) · `restore`(MetaHuman 방식으로 원본 재생성) · `wrap_container` / `unwrap_container` / `set_black_box` · `load/unload_original_plugin`. 전부 undo 한 번.
- 툴: **Convert 탭**(원본 목록 · Convert Selected/All · Verify · Load/Unload Plugin) · Rigs 탭에 Wrap · Unwrap · Black Box · Restore Original · `Container` · `Source` 칸. Build · Convert 의 `Wrap in Container` 기본 켬.
- ★ 실측 함정: 원본에만 연결된 블렌드 animCurve 는 원본 삭제 때 같이 지워진다(→ 삭제 전에 홀더로 이동) · 출력 연결만 끊으면 unitConversion 이 남는다(→ 원본째 삭제) · 지운 원본이 undo 큐에 남아 `unloadPlugin` 거부(→ flushUndo + 확인 창) · 원본은 affects 가 비어 MetaHuman 식 `twists[i]` 0 setAttr 뒤 0 이 남는다(→ Restore 끝 dgdirty).
- 시험: convert 50/50(변환 41 포즈 2e-13° · undo/redo · Restore 왕복 · container · 플러그인 내리고 저장 · 재열기 `requires` 확인 · 레퍼런스 거부) · tool 59/59 · golden 16/16. **GUI · 실제 MetaHuman 씬 · Maya 2023 · 레퍼런스 container 는 아직.**

> [!summary] **`A00590_SwingTwistNative` 신규 v01.00 — MetaHuman `SwingTwistEvaluatorNode` 를 quatNodes 망으로 만들기** `#A00590_SwingTwistNative`
- 요청: 계획서(11-03) 대로 툴 제작. 기존 노드 변환(Convert) · container 로 한 노드처럼 다루기는 "급하지 않음" → 계획서 §9 · §10 에 기록, v1 = 대체 노드망 생성만.
- 번호: `tools/` 에 A00580 다음이 A00600 → 590 은 계획서가 잡아 둔 빈 번호 그대로.
- 코어 공용 `Framework/core/maya_swing_twist.py` — `build()`(MetaHuman `create_swing_twist_evaluator` 와 같은 인자) · 홀더 network(`swingBlend` · `twistBlend[]` · 조인트 message · 멤버 `nodes[]`) · `read_holder` · `delete_rig`, 입력 검사(이미 구동 중 · 잠김 · 순환 · 중복), undo 한 번.
- 툴: Build 탭(Start/End/Swing + Twist 표 + From End) · Rigs 탭(목록 · Select Holder/Nodes/Joints · Load to Build · Delete), 아이콘 · `__dragDrop_A00590` · 문서 `A00590_SwingTwistNative.md`.
- ★ 정정: 계획서 §2 의 "blend 1 = 영향 없음" 은 **twist 만** 맞다 — swing 은 1 에서 **트위스트만 상쇄**(invTwist). UI · 문서 · 계획서 고침.
- 시험: 골든(원본 플러그인과 나란히, 1500 × 6 구성 + 특이 44) 16/16, 최대 오일러 2.1e-13° · 행렬 3.8e-15 · 툴(검사 · 홀더 · undo/redo · 저장 · 재열기 · UI 오프스크린) 46/46. **GUI 확인 아직.**

## 2026-11-12

> [!summary] A00110_animTool_V02 **v02.61 Locator > Constrain 을 레이어 없이 · Bake 탭으로 굽기** `#A00110_animTool_V02`
- 요청: LOC_Constraint 레이어를 만들지 말고, 컨스트레인트 웨이트를 구간만 1 · 밖 0 으로 → Bake 탭으로 구우면 되지 않나. 검증 후 "그대로 구현".
- 검증(mayapy): ① 타깃 웨이트 0 은 rest 자세로 감 ✗ ② pairBlend `blendParent1` 0/1 키 ✓(레이어 유무 무관) ③ 그대로 Bake 탭 → 구간 밖 1~7 f 어긋남 ✗
  (레이어: 커브 없는 override 채널 / 레이어 없음: bakeResults 가 듬성한 auto 탄젠트 커브 모양을 바꿈) ④ edge_keys + pairBlend 뒤 커브 찾기 → 0 f ✓.
- 구현: 레이어 채널도 걸 수 있는 축, blendParent1 / blendPoint1 / blendOrient1 step 키, 키 없는 오브젝트는 지금 값 키 먼저, scale 은 경고.
  Bake 탭은 블렌드 키 있는 오브젝트를 경계 처리 경로로. v02.58 레이어 · v02.59 Bake to Keys 제거.
- 시험 test_locator_bake_layers 28/28(컨스트레인트 → Bake 탭 → 로케이터 삭제 = 전 프레임 같은 움직임) · UI 39 · bake_layers 19 · counter 92 · merge 111. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.60 View > Layers: 고른 오브젝트가 든 레이어 표시** `#A00110_animTool_V02`
- 요청: 씬에서 오브젝트를 고르면 그 오브젝트가 있는 레이어에 라이브로 표시 — 마야 레이어 에디터처럼 주황 타원, 레이어를 선택하면 초록.
- 판정 = `animLayer -q -affectedLayers`(mayapy 실측: **현재 선택 기준만, 오브젝트 인자 불가**, 멤버면 BaseAnimation 도 함께, 셰이프 · 컴포넌트 선택은 None).
- 라이브: SelectionChanged scriptJob(보일 때만, closeEvent 에서 kill) + 기존 1.5 s 폴링에 표시 비교(멤버 변경). 표시 칸 = 논리 열 4 를 `moveSection` 으로 Layer 옆 — Mute/Solo/Lock 열 번호 그대로. 델리게이트가 행 높이 비례로 그려 viewZoom 배율을 따름.
- 시험 test_anim_layers 57/57(렌더 픽셀로 주황 / 초록 확인) · graph_focus_layers 37 · locator_bake_ui 41 · hold_layer_blend_ui 21. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.59 Locator > Bake to Keys** `#A00110_animTool_V02`
- 요청: LOC_Constraint 로 로케이터에 맞춘 움직임을 레이어 없이 컨트롤러 키로만 간직하게. Bake 탭으로 구워도 의도대로 안 됨.
- 원인: Bake 탭은 레이어 오브젝트 키를 "채널을 덮는 맨 위 override 레이어" 에 찍는다 = LOC_Constraint 자신 → 레이어 삭제 시 키도 사라짐(mayapy 재현).
- 해법: `Bake to Keys` 버튼 — 값 샘플 → 컨스트레인트 · LOC_Constraint 정리 → 그 아래 레이어에 역산 키(`bake_layered` 의 before_write). 구간 = 레이어 weight 키. `Delete Locators` 기본 켬.
- ★ addSelectedObjects override 레이어는 커브 없는 채널이 많다 → 구간 안만 키를 찍으면 구간 밖이 바뀜 → edge_keys(Start-1 / End+1 원래 값). Bake 탭엔 끔(컨스트레인트가 남아 경계 값이 섞인다 - 켜면 bake_layers 6개 실패).
- 시험 test_locator_bake_to_keys 18/18 · UI 41/41 · bake_layers 19/19 · counter 92 · merge 111 · Locator 시험 전부. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.58 Locator > Constrain: 애니메이션 레이어 컨트롤러 · Blend only in Frame Range** `#A00110_animTool_V02`
- 요청: Constrain Objects to Locators 를 켜도 BaseAnimation + 다른 레이어에 키가 있는 컨트롤러엔 안 걸림 → 걸리게. 그리고 Start ~ End 만 blend 1(로케이터에 매칭), 나머지는 원래 움직임이 되는 체크박스(기본 켬).
- 원인: 레이어 채널은 animBlendNode 가 구동 → `_blocked_axes` 가 "키가 아닌 구동" 으로 전 축 skip(mayapy 재현: 컨스트레인트 0 개).
- 해법: override 레이어 `LOC_Constraint` 에 축을 넣고 `-layer` 로 건다, weight = 구간만 1(step). 켜면 모든 오브젝트가 레이어 경로, 끄면 레이어 오브젝트만(weight 1) · 나머지 pairBlend 그대로. 레이어 경로에선 키 있는 scale 도 걸린다.
- 시험 test_locator_bake_layers 26/26 · 기존 25 · 34 · 18 · UI 38/38. ★ mayapy 에선 currentTime 도 undo 대기열에 쌓인다(시험 함정). **GUI 확인 아직.**

## 2026-11-11

> [!summary] A00620_NameDecoder **v01.06 Sync 는 조상을 펼치지 않고 옅게 칠함** · 로그 · Raw 칸 기본 접힘 `#A00620_NameDecoder`
- 요청: Sync with Selection 으로 자식을 고르면 최상위 부모부터 전부 펼쳐지던 것 → 마야 아웃라이너처럼 펼치지 않고 조상 행 색만 약하게. 로그 기본 접힘, Raw Column 기본 해제.
- `_reveal_items(expand=False)` + `_mark_out_ancestors`(선택 바뀔 때마다, 트리 클릭 포함) - 팔레트 선택색 알파 60. **★ `scrollToItem` 은 접힌 조상을 펼친다(QTreeView.scrollTo)** → 가장 바깥 접힌 조상으로 스크롤. Raw 기본 끔은 optionVar 키를 바꿔 옛 '켬' 이 덮지 않게. 로그는 공용 `set_shrunk(True)`.
- 시험 128/128, 테마(purple_dark) 오프스크린 렌더에서 조상 행 색 확인(43,43,43 → 44,66,80). **GUI 확인 아직.**

> [!summary] A00620_NameDecoder **v01.05 Outliner Raw Column 토글** `#A00620_NameDecoder`
- 요청: Outliner 의 Raw 칸을 접었다 펴서 안 보이게. 헤더 우클릭 메뉴에만 있던 기능을 아래 줄 `Raw Column` 체크박스로 꺼냄(두 경로 같은 상태, optionVar 기억, 숨기면 Name 칸이 폭을 다 씀).
- 시험 122/122. **GUI 확인 아직.**

> [!summary] A00620_NameDecoder **v01.04 창 가로 크기 자유 조절** `#A00620_NameDecoder`
- 제보: 창 가로를 일정 길이보다 줄일 수 없다. 실측(오프스크린, 테마 적용): 창 최소 폭 1029 = **Outliner 윗줄 985**(v01.02 에서 Names 752 보다 넓어짐) — QTabWidget 최소 폭은 숨은 탭까지 가장 넓은 줄, `Scope` 콤보도 가장 긴 항목 폭 268 을 요구.
- 수정: 탭을 `tabs_scroll`(QScrollArea, NoFrame, 최소 폭 안 걸기)에 담음 → 창 최소 폭 266, 좁히면 가로 스크롤바. 여는 크기는 `fit_to_content` 로 내용 폭(화면까지), tabFit 은 그 뒤에 켬. Scope 콤보 2 개 `AdjustToMinimumContentsLengthWithIcon`.
- 시험 118/118. **GUI 확인 아직.**

> [!summary] A00620_NameDecoder **v01.03 Outliner Alt + 가운데 버튼 드래그** · Framework `MOD_altPan_qt_v01` `#A00620_NameDecoder`
- 요청: 마야 아웃라이너처럼 Alt + 휠 클릭 드래그로 뷰를 위아래로 이동.
- 구현: 공용 `MOD_altPan_qt_v01(view)` 한 줄 - 뷰포트 이벤트 필터, 잡아 끄는 방향(내용이 마우스를 따라감), 항목 단위 스크롤이면 픽셀을 행 높이로 나눔(뷰의 스크롤 모드 · 휠 동작은 그대로), 그 클릭은 뷰에 안 넘겨 선택이 안 바뀜, 드래그 중 Alt 를 떼도 계속.
- 시험 113/113(Alt 드래그 3 개 추가). **GUI 확인 아직**, PySide6(마야 2025+) 경로는 시험 안 함.

> [!summary] A00620_NameDecoder **v01.02 Outliner 탭** · Framework `maya_icons` · `MOD_filter` **tree_recursive** `#A00620_NameDecoder`
- 요청: 풀린 이름을 마야 아웃라이너처럼 아이콘 + 계층으로. 새 탭 vs Names 탭 업데이트 판단 → **새 탭 `Outliner`**(첫 탭) + Names 엔 아이콘 · `Show in Outliner` 만(계획서 `plans/A00620_NameDecoder_outliner_plan.md`).
- 실측: 마야 리소스 `:/out_<type>.png` 는 transform · mesh · joint 등 있음, blendShape · network 없음 → 공용 `Framework/qt/maya_icons.py`(상속 타입 → out_dagNode → out_default 대체, 캐시) + 툴 svg 2 개. `ls -dag -allPaths` 는 인스턴스 셰이프가 조상보다 먼저 나온다 → 경로로 부모 찾기.
- 구현: `app/core/outline.py`(Scope 3 종 · Shapes · Blend Shapes 자식 행 · Encoded branches only · 숨김 상속 · 인스턴스 경로별 행), Refresh 는 UUID 로 펼침 · 선택 유지, Sync scriptJob 은 Names 와 하나 공유, 공용 필터 계층 모드(맞는 행 + 조상, 비우면 필터가 펼친 것만 접기).
- 작업 중 PC 가 꺼져 재개 · 점검: 시험 1 실패는 **mayapy standalone 의 `scriptJob` 이 에러 없이 None** 이라서(시험을 가짜 scriptJob 으로 교체). 점검에서 찾은 결함 2 개 수정 — 필터가 펼친 채 Refresh 하면 비워도 펼침이 남음(`is_auto_expanded`), Sync 켠 채 타겟 행 클릭 시 선택이 부모 blendShape 행으로 튐.
- 시험 110/110(기존 61 포함), 합성 1 만 노드 Refresh 0.41 s. **GUI 확인 아직**(일본어 글꼴 · 아이콘 · 들여쓰기).

> [!summary] A00110_animTool_V02 **v02.57 Copy Key 잠긴 채널** · A00500_reloader **v01.01 옛 클래스 다시 잡기** `#A00110_animTool` `#A00500_reloader`
- 제보: `Transfer > Copy Key` 에서 `AttributeError: type object 'CopyKeyManager' has no attribute 'copies_rotation'`, 잠긴 채널이 있을 때 나는 것 같다.
- 원인 조사: 메서드는 코드에 있다(v02.55). 잠금과 무관 — DEV 리로드가 깊은 모듈부터 돌면서 `app/ui/main_window` 가 `app/core` 패키지보다 먼저 리로드돼 **패키지가 재노출한 옛 클래스**를 잡았다. 마야를 켠 채 코드를 받고 셸프를 처음 누를 때만 나고, 두 번째엔 풀린다. 일반 python 으로 재현.
- 수정 1 (A00500 v01.01): 첫 패스 뒤 교체된 클래스/함수를 가리키는 모듈만 다시 리로드(`stale_refs`, 최대 4번). 시험 5/5(v01.00 은 2 실패), 실제 A00110 패키지로도 mayapy 확인.
- 수정 2 (A00110 v02.57): 잠금 동작을 mayapy 로 재 보니 노드 단위 `pasteKey` 는 **잠긴 채널에 커브가 이미 있으면 잠금을 무시하고 붙여넣고**, 전부 잠겨도 "성공". → Target 에 잠긴 채널이 있으면 채널 단위 경로, 명시 경로도 잠긴 채널 사전 제외, 로그 `Locked on Target (skipped)`, 회전 전부 잠긴 짝은 rotate order 경고 제외. 시험 23/23 · 기존 15/15. **GUI 확인 아직.**

## 2026-11-10

> [!summary] A00110_animTool_V02 **v02.56 Bake > Locator `Fast - parents don't move`** `#A00110_animTool`
- 요청: 그룹 아래 ctl_01 의 월드 움직임을 월드의 로케이터에 옮길 때 O(n) 베이크 대신 키 변환으로 빠르게. 논의 결과: 매 프레임 키면 정수 프레임은 정확(검증 샘플링 불필요), **부모가 안 움직인다는 조건은 사용자가 고른다**(연결이 있어도 안 움직이는 그룹이 있다).
- 구현: 부모 쪽 행렬은 Start 에서 한 번, 프레임마다 자기 `matrix` 만 `getAttr -time` → 분해(closestCut) → 임시 커브 + `copyKey`/`pasteKey`(undo · redo 됨, `ktv` 는 setAttr 불가). 씬 시간을 옮기지 않는다. 움직이는 부모를 프레임마다 읽는 방식은 깊은 계층에서 더 느려 뺐다(0.91 s vs 0.17 s).
- 발견 · 수정: 일반 경로가 원본 **rotateAxis 를 무시**해 로케이터가 매 프레임 23.26° 어긋났다 → 원본 자세에 놓고 `maintainOffset`.
- 측정: 변형 메시 4개 씬 · 컨트롤 5 × 300f 일반 0.87 s / Fast 0.14 s. 시험 fast 18/18 · 기존 25 · 34 · UI 36. **GUI 확인 아직.**

> [!summary] A00410_SecondaryMotion **v01.12 Solver: Physics Asset** `#A00410_SecondaryMotion`
- 요청: KawaiiPhysics(원래 회전값 유지)와 달리 **원래 회전값을 지키지 않는** 언리얼 Physics Asset 움직임 재현 — 계획서 → 추천대로 + 충돌 None / Ground 선택.
- 계획서 `docs/plans/A00410_PhysicsAsset_plan.md`. 구현: 순수 파이썬 `physics_solver`(점 + 노드 월드 회전, 기준 포즈 상대 회전 × 최소 스윙, Swing1/2 타원 콘, 중력 cm/s², 감쇠 1/s, Settled, Ground), 월드 회전 → 로컬 키 `build_rotations_from_world`, UI `Solver` 라디오 + Physics Asset 박스(Kawaii 전용 값은 숨김). 첫 노드 Kinematic 옵션 기본 켬.
- 핵심 판정: 자식 회전 키 유무와 결과 차 **7e-14°**(Kawaii 대조 43°), 정지 체인 매달림. 시험 core 18 · maya 15 · UI 18. 0단계 측정 20본×300f 서브스텝 4 = 0.12 s. **GUI 확인 아직.**

## 2026-11-09

> [!summary] A00110_animTool_V02 **v02.55 Copy Key rotate order 경고** `#A00110_animTool`
- 요청: Copy Key 의 Base / Target 끼리 rotate order 가 다르면 팝업으로 알리고 Continue / Cancel 로 고르게.
- 구현: core `build_pairs`(copy_keys 와 같은 짝) · `rotate_order_mismatches` · `copies_rotation`, UI `_confirm_rotate_order_mismatch`(Cancel 기본 · 로그에도 목록). 회전 채널을 복사할 때만 묻는다.
- 시험 `tests/test_copykey_rotate_order.py` 15/15(mayapy). **GUI 확인 아직.**

> [!summary] A00130_ControlRig_V02 **v02.33 팔 A2 = `-Z` 가 폴 타깃을 향한다** `#A00130_ControlRig`
- 요청: Keep 대신 A2 를 `-Z` → 폴로 바꾸는 안 검토. 사용자 전제: **팔 폴 타깃은 늘 팔 뒤(월드 -Z)**, **다리는 +Z → 폴이 맞다**.
- 실측: 팔 폴이 팔꿈치보다 27 cm 뒤 → 예전 `+Z` → 폴 규칙이 팔을 매번 180° 굴린 게 진짜 원인(v02.32 의 '거의 일자인 팔' 설명 정정). `-Z` → 폴이면 손으로 맞춘 왼팔과 0.006° 이내.
- 구현: json `arm_l` `up` · `expect_up_world` = `-Z`(코드 변경 없음, `basis_matrix` 가 원래 `-Z` 지원). 다리 `+Z` 그대로. Keep 기본값 다시 끔(UI 는 json 기본값을 따름).
- 시험 13/13: 왼팔 재현 · 오른팔 = 미러 · 다리 불변(+Z 0.32°) · Keep 켬/끔 차이 0.0064°. **GUI 확인 아직.**

> [!summary] A00130_ControlRig_V02 **v02.32 Orient & Place `Keep the left arm as it is`** `#A00130_ControlRig`
- 요청: Orient & Place 를 누르면 왼팔은 가만히, 오른팔은 왼팔의 미러가 되길 기대했는데 왼팔이 바뀌고 오른팔은 그대로(`1010_IVI_ctl_AGF_0030_tmp.mb`).
- 진단: A2 `arm_l` 이 왼팔을 폴 타깃 쪽으로 다시 겨누는데 팔이 거의 일자(팔꿈치가 선보다 0.15 cm 뒤)라 **롤이 180° 뒤집힘** → 늦은 미러가 그걸 복사해 오른팔이 원래 값 그대로.
  오른팔 forward 는 원래 로컬 `-X`(X · 자식 방향 = -1.000) - 틀린 건 롤(`+Y` · `+Z` 가 월드 +로, 미러면 -).
- 구현: json `keep_options.left_arm`(기본 켬) + 규칙 태그 `keep_option`(clavicle_l · arm_l · fingers_l) → 켜져 있으면 그 규칙을 건너뛰고 표에 `preserved`. UI 체크박스.
- 시험 `tests/test_orient_keep_left_arm.py` 8/8: 왼팔 로컬 값 불변 · 오른팔 = 왼팔 미러 · 켬/끔 차이는 양팔 6개뿐. **GUI 확인 아직.**

> [!summary] **A00610_PmxImporter v01.01 - 2차 1단계: 부여 본 · IK · 로컬축 · 표시 프레임** `#A00610_PmxImporter`
- 요청: 2차 항목 중 물리를 뺀 13개 진단 → 결정(IK 근사 기본 켬 · 로컬축 기본 켬 · 외곽선/툰/스피어 보류) → 1단계 진행.
- 진단 근거: Miyabi 다리 웨이트가 전부 D 본(`左足D` 등) → v01.00 은 다리를 돌려도 메시가 안 움직였다. UV 모프 · SDEF 정확 디포머 · 재질별 분리는 안 함.
- 구현: 부여 = quatNodes 망 → **rotateAxis**(부여 먼저 · 자기 rotate 나중 = three.js GrantSolver 원문 확인, rotate 는 자유) · IK = ikHandle(RP/SC, IK 본 아래) · 로컬축/고정축 → jointOrient(42개) · 표시 프레임 → 셋 13 + Shape Editor 그룹(eyebrow/eye/mouth) · 엣지 배율 → 컬러 셋.
- 검증: **Blender 2.93 + mmd_tools(CATS zip) headless 를 정답 기준**으로 포즈 메시 대조 — 다리 D 체인 · 허리/어깨 캔슬 ≤ 6.7e-4 cm, IK 평균 0.03 cm. mmd_tools 는 부여를 오일러로 근사(비틀기 0.34 cm)해 그 경우는 MMD 규칙을 직접 검사(같은 축 × 0.25/0.5/0.75 정확).
- 실측 함정: 블렌더에서 IK 만 끄면 무릎 LIMIT_ROTATION 이 남아 레스트가 71 cm 어긋남 · `pose_bone.matrix` 대입은 부여를 두 번 넣음.
- 시험: core 61/61 · mayapy 80/80(+20). **GUI 확인 아직.** 계획서 §15.

> [!summary] **A00290_BSTool_V02 v02.06 · A00620_NameDecoder v01.01** - 타겟 이름 해독 표시 · 게이지 `#A00290_BSTool_V02` `#A00620_NameDecoder`
- A00290 Shape Editor: `Names: Decoded(기본) / Raw (FBXASC)` - FBXASC 타겟을 원래 글자로. 표시만(인덱스 기준), 필터는 두 이름 다. 공용 `fbx_name`. 오프스크린 시험 10/10.
- A00620 Blend Shapes: 게이지를 직접 그림(A00290 WeightSlider 방식) - 채운 길이 = 웨이트 · 줄 배경 번갈아 · 켜진 타겟 이름 굵게. 시험 61/61.
- 마야 GUI 확인 아직.

> [!summary] A00145_RigConnect **v01.70 Constraint Swap + Rules** · Framework **TSL Rules(공용)** `#A00145_RigConnect` `#Framework`
- 요청: Constrain > Constraint 에 Match 의 Swap, Targets / Followers 를 정해진 규칙대로 리스트업(공용 TSL 기능으로). 첫 규칙 = Cage_v002_0130 의 세트 10개, 네임스페이스가 붙어도 대응.
- 공용: TSL `show_rules=True` → `Rules` 메뉴(교체 / Shift 추가 · 세트로 규칙 만들기 · 폴더 열기). 코어 `Framework/core/list_rules.py`, 규칙 json `Framework/rules/list_rules/<Category>/`.
- 세트는 어느 네임스페이스든 찾고 두 군데 이상이면 묻는다. 순서는 **세트 안 원본 순서**(멤버 배열 `dagSetMembers` 인덱스) — `sets -q` 는 열 때마다 순서가 달라진다(실측). 처음엔 이름순으로 했다가 사용자 요청("원본 Cage 세트 안 순서와 똑같이")으로 바꿈, `B03_leg_drv_L` = leg → knee → ankle → foot → toe.
- 시험 `Framework/tests/test_list_rules.py` 47/47(Cage 를 `cage:` 로 레퍼런스해 10개 개수 + 배열 순서 그대로 · 반복 호출에도 같은 순서). tabFit 롤아웃 시험의 A00620 실패는 원래 TSL 로도 같음(무관). **GUI 확인 아직.**

> [!summary] **A00610_PmxImporter v01.00 신규** - PMX(MMD)를 마야에 바로 임포트 (`docs/A00610_PmxImporter.md`) `#A00610_PmxImporter`
- 요청: 계획서대로 구현. 사용자 결정 — 이름은 PMX 고유 이름(못 쓰는 글자는 FBXASC) · 머티리얼 lambert · IK 본 기본 생성 · PMX 의 다른 데이터(물리 등)를 계획서에 정리.
- 구현: 파서(2.0/2.1, 강체 · 조인트까지) · 메시 하나(정점 순서 = PMX, 노멀 잠금, 추가 UV) · lambert + 텍스처(알파 → 투명도) · 조인트 436 · 스킨(SDEF/QDEF → DQ) · 지오메트리 없는 blendShape 52 · 리포트. Miyabi 1.4초.
- 실측으로 바뀐 것: 마야가 cp949 밖 글자 경로(`颜.png`)의 이미지를 못 읽음 → `maya_textures/` 에 FBXASC 이름으로 복사 · `.ma` 저장이 cp949 밖 글자를 `?` 로 깨뜨림 → 문자열 어트리뷰트는 ASCII(FBXASC / JSON 이스케이프) · undo 청크 하나로 임포트 전체가 되돌아감 → `Remove Last Import` 없음 · `getVertexNormal` 은 잠긴 노멀을 무시(시험은 face-vertex 로).
- 시험: core 61/61 · mayapy 60/60 — 기준 mb(CATS → FBX) 대비 위치 2.8e-5 cm · UV 0 · 면 전부 같음 · 모프 51개 1.1e-4 · 웨이트 = PMX · 포즈 변형 7.6e-6 · 저장 왕복. **GUI 확인 아직.**
- 계획서 갱신: §13 결정 기록, **§14 PMX 안의 데이터 전체**(강체 318 · 조인트 442 · 표시 프레임 14 · IK 4 · 부여 30 …), 부여 본 2차 방법.
- 번호: 다른 세션이 같은 A00610 으로 NameDecoder 계획을 먼저 커밋 → 그쪽이 A00620 으로 옮김. ToolLauncher `UTIL` > `File` 에 버튼.

> [!summary] **A00620_NameDecoder v01.00 신규** - FBXASC 이름을 원래 글자로 읽는 툴 (`docs/A00620_NameDecoder.md`) `#A00620_NameDecoder`
- 요청: FBX 로 들어온 일본어 · 중국어 · 띄어쓰기 이름이 `FBXASC227FBXASC129FBXASC130` 처럼 보인다 - 노드 · 블렌드셰이프 타겟 이름을 읽고 싶다. 새 툴 vs 기존 툴 판단 → 새 툴(계획서 §4).
- 실측: 마야는 유니코드 이름을 못 받는다(rename · aliasAttr 에러, OpenMaya setName 은 조용히 무시). **FBX 익스포터는 FBXASC 를 원래 글자로 되돌려 쓴다** → 기본은 읽기 전용, ASCII 이름 바꾸기는 숨긴 선택 기능 + Restore.
- Names(스캔 · 풀린 글자 검색 · 선택 · Sync · 복사 · csv/json) · Blend Shapes(풀린 이름 + 슬라이더) · Rename to ASCII(번역표 → Preview → Apply, 원래 이름은 network 노드에).
- 공용 `Framework/core/fbx_name.py`(인코딩 · 디코딩) · `maya_fbx_names.py`(씬 스캔). **임포터는 맨 앞 숫자도 FBXASC 로 바꾼다**(`1abc` → `FBXASC049abc`, 실측) → `fbx_binary.maya_node_name` 을 공용 인코더로 바꿔 바로잡음(A00480 test_fbx_core 40/40 · test_fbx_exact 25/25).
- 번호: 처음 A00610 으로 계획했으나 다른 세션 `A00610_PmxImporter` 와 겹쳐(드롭 파일 `__dragDrop_A00610.py` 이름 충돌) A00620 으로 옮김.
- 시험 61/61 (예시 `0010_Miyabi_base_02.mb` 노드 149 · 타겟 52 포함). 마야 GUI 확인 아직(일본어 글꼴).

> [!summary] **A00610_PmxImporter 계획서** (`docs/plans/A00610_PmxImporter_plan.md`) `#A00610_PmxImporter`
- 요청: PMX(MMD)를 마야에 바로 임포트 - 스킨 메시 · 본 · 블렌드셰이프 · 머티리얼 · 텍스처까지. 지금은 CATS(블렌더) → FBX → 마야 손질로 하는 중.
- 실측: Miyabi.pmx(정점 27,086 · 재질 23 · 본 436 · 버텍스 모프 52 · 추가 UV 2) 를 기준 mb(`0010_Miyabi_base_02.mb`)와 대조 -
  위치 `(x, y, -z) × 8` 오차 2.8e-5 · UV `(u, 1-v)` 0 · 면 감기 `(c, b, a)` · 모프 델타 6.2e-5. 텍스처 `颜` · `髮` · `内` 는 RGBA(기준 mb 는 투명도 연결 없음).
- 계획: PMX 규격 요약 · 이름 규칙(CATS 호환 본 이름 + 모델별 이름 맵 JSON) · 재질/알파 · 스킨(물리 인덱스 한 번에) · 지오메트리 없는 blendShape 입력 · 골든 대조 G1~G12 · M0~M9.
  IK · 부여(付与) · 물리는 데이터만 보존하고 2차. 프로브 스크립트 3개를 계획서 옆에 둠.

> [!summary] A00400_CurveTool **v01.32 Create > From Hair** `#A00400_CurveTool`
- 요청: Houdini `0010_hairShrink_LUN_01.hip` 의 foreach 루프(헤어 메시 가닥마다 커브)를 마야에서 — A00400 에 추가, 작은 메시 · 짧은 커브 거르기, Houdini 보다 빠르게.
- 분석: hip(ASCII cpio)을 풀고 hython 으로 쿡 — Labs `straight_skeleton_3d`(VDB 수축) 149 가닥 71.5 초, 커브 없음 3 · 조각 2. 입력은 전부 "뿌리 열린 쿼드 튜브 + 끝 팬". 계획서 `plans/A00400_CurveTool_hair_centerline_plan.md`.
- 구현: 열린 끝에서 링 BFS → 링 중심점(cv[0] = 뿌리), 불규칙 · 닫힌 메시는 측지 거리 구간. 필터 2종, Count / Spacing / Per Ring, Degree 1/3, Analyze, Select Skipped, Send to Joints(By parameter = 조인트가 CV 위).
- 실측 함정: 끝에 이웃 아닌 정점 2개 → 거짓 가지(최소 가지 길이로), 엣지만 따라 잰 거리는 둘레 경로를 과대평가 → 닫힌 튜브 끝이 극점 대신 링 정점(면 대각선 이웃으로).
- LUN 149 가닥: 커브 148 + 퇴화 1, 약 1.1 초, Houdini 결과와 편차 중앙값 0.11 cm. 시험 `test_hair_curve.py` 66/66, `test_ribbon.py` 75/75. **GUI 확인 아직.**

> [!summary] A00210_FileManager **v01.53 Sync Status 이름 순** `#A00210_FileManager`
- 요청: Sync / Status 의 경로 · 파일을 이름 순으로. 추적 제외(흐린 색)는 지금처럼 아래에 두되 그 안도 이름 순.
- 원인: 파일 줄은 비교 결과 순서, 폴더 줄은 처음 나온 파일 때 생긴 순서로 붙었다.
- 구현: 다 그린 뒤 `_sort_tree_items` 로 단계마다 정렬 — 추적 폴더 → 추적 파일 → 제외 폴더 → 제외 파일, 이름(대소문자 무시).
- 시험 UI 108/108(+2), core 65/65. **GUI 확인 아직.**

## 2026-11-06

> [!summary] A00480_FileTool **v01.21 Reference > Default `Replace...`** `#A00480_FileTool`
- 요청: Reference > Default 트리에서 고른 레퍼런스를 다른 파일로 교체.
- `Replace...` 버튼 + 우클릭 `Replace Reference...` — 파일 고르기 → 확인(undo 안 됨) → `file -loadReference` → 트리 다시 읽기. 여러 행 = 같은 파일.
- mayapy 실측: 네임스페이스 · 컨스트레인트 유지, 언로드는 `loadReferenceDepth none` 이면 언로드 그대로, **중첩 레퍼런스 교체는 저장 안 됨**(마야 경고) → 막지 않고 확인 창 · 로그로 알림. 부모 + 중첩을 같이 고르면 부모만.
- 시험 `test_reference_replace.py` 20/20, `test_reference.py` 47/47, `test_reference_lineage.py` 44/44. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.54 Match Follow 진행 팝업** `#A00110_animTool`
- 요청: Transfer > Follow 의 Match Follow 를 누르면 팝업으로 진행도를 보여 줄 것.
- 공용 `JUN_mod_progress_qt_v01` 사용. core `FollowMatchManager.match_follow(progress=None)` 콜백 — 단위 = 페어 × 프레임(Blend < 1 이면 원본 읽기까지 ×2), 세부 줄 `Follower k/N : 이름`, 로그에 경과 시간.
- 시험 `test_follow_progress.py` 13/13(총량 · 단조 증가 · 콜백 없이도 같음 · UI 팝업 열림/닫힘), `test_follow_point.py` 14/14. **GUI 확인 아직.**

> [!summary] A00390_WindTool_V03 **v03.06 Chain Wave Lite 에 Tip Follow** `#A00390_WindTool`
- 요청: Flow 의 Tip Follow(체인이 Tip 을 쫓는 기능)를 Chain Wave Lite 에서도 쓸 수 있게 이식.
- Flow 의 Tip 생성 · 따라가기 · 이득 블록을 `flow_manager.make_tip / tip_follow_quat / follow_gain` 으로 떼어 Flow · Lite 가 같은 코드를 쓴다(Flow 회귀 56/56 불변).
- Lite: `_apply_angle(quat_out=True)` 로 노드 회전을 쿼터니언으로 받아 slerp → quatToEuler → rotate. 드라이버 `windTipFollow`, Tip `*_liteTip`(루트의 부모 아래). UI `Tip Follow` 줄(기본 꺼짐).
- 시험 `test_lite_tip_follow.py` 24/24(follow 0 = 예전 Lite 위치 3e-14 · Tip 을 옮기면 끝이 따라감 · 리그 이동 · FK 체인 · 제거 · 굽기 · UI), Flutter 14/14. **GUI 확인 아직.**

> [!summary] A00210_FileManager **v01.52 Sync Status File Types** `#A00210_FileManager`
- 요청: Sync / Status 에도 File Manager 처럼 확장자별로 파일을 보는 기능.
- 구현: `Filter` 줄에 `File Types` 버튼(확장자 · 개수 체크 메뉴, All, 닫히지 않는 메뉴 공용화 `checkable_menu.py`), 끈 확장자 prefs `sync_types_off`.
- 시험: UI 106/106, File Manager 쪽 시험 통과.

> [!summary] A00210_FileManager **v01.51 Sync Status 빈 폴더 표시** `#A00210_FileManager`
- 요청: `1999_=== - 복사본` 같은 빈 폴더가 실제로 있는데 Status 트리에 안 보인다.
- 원인: 매니페스트가 파일만 적어 파일 없는 폴더는 트리에 생기지 않았다.
- 구현: 스캔이 가장 안쪽 빈 폴더를 `empty_dirs` 에 기록 → `sync_compare.empty_dirs` 로 PC 별 있음 / 없음(Empty folder · Missing · Only here), 위 폴더 상태에도 반영. 옛 매니페스트는 모름 처리.
- 실측: JUN_MUE 빈 폴더 181개(복사본 구분 폴더 5개 포함). 시험 core 65/65 · UI 96/96.

> [!summary] A00210_FileManager **v01.50 Sync PC 이름** `#A00210_FileManager`
- 요청: Sync / Status 에 `P4T7MBN` 같은 컴퓨터 이름 대신 직관적인 PC 이름을 붙이고 싶다(기존 기능 없음 → 새로).
- 구현: `PC Names...` 창(PC · 이름 · 스캔한 루트) → `_sync_settings.json` 의 `pc_names`(모든 PC 공유). 화면의 모든 PC 표기가 이름으로, 매니페스트 파일은 컴퓨터 이름 그대로.
- 시험: `test_sync_ui.py` 91/91, `test_sync_core.py` 57/57, 나머지 A00210 시험 통과.

## 2026-11-05

> [!summary] A00390_WindTool_V03 **v03.05 Chain Wave Lite 에 Flutter** `#A00390_WindTool`
- 요청: Flow(Waves Gen)의 Flutter 기능을 Lite 탭으로 이식.
- 구현: Lite 의 월드 각도 파형(차분) 위에, 같은 위상의 사인(노드별 LUT 재사용)을 로컬 회전에 그대로 더해 끝으로 누적 — `windFlutter`(도/뼈, 12뼈 기준) · `windFlutterStiffness`, 노드당 4개.
  기본 0 = 예전 Lite 와 diff 0, 체크 끄면 노드 없음.
- 시험: `test_lite_flutter.py` 14/14, Flow UI 16/16, tabFit 31툴 0 fail.

> [!summary] A00390_WindTool_V03 **v03.04 Flow 탭 — Waves Gen(블렌더) 바람 이식** `#A00390_WindTool`
- 요청: 계획서대로 V03 에, 끝 따라가기까지, Mix 포함(개인용, 블렌더 애드온 실행 허가).
- 블렌더 4.0.2 헤드리스로 애드온을 돌려 기준 데이터(12 경우 × 뼈 12 × 60 f) → 순수 모델 `flow_model` 12/12 → 마야 노드망 12/12(0.013% · 0.09도).
  노드망: sin 은 eulerToQuat(정확), 바람 = 두 축 쿼터니언, 끝 따라가기 = angleBetween 최소 회전 + quatSlerp. 위상 엔진 표현식 1개(키 걸린 speed · Mix · timeScale 을 Simpson 정확 적분, 역행 0).
  프리셋 3 × 옵션 2 → 드라이버 A/B + flowMix(blendTwoAttr, 키 가능), Live Edit, Key Mix, Load From Driver.
- 함정: 뼈 축을 연결 루프 안에서 구하면 앞 뼈 회전이 섞인다(블렌더 대조로 잡음) → 연결 전에 전부.
- 시험: golden 12 · maya 28 · UI 16, tabFit 31툴 0 fail, 재생 30체인 4.8 ms. **GUI 확인 아직.**
- ⚠️ 이 턴 첫 푸시에 다른 세션 커밋 `6aa97fb5`(A00600_SceneCleanup v01.00)가 함께 나갔다(확인 · 푸시를 한 줄로 실행) — 사용자 보고, 메모리 `push-check-outgoing-separately`.

> [!summary] **A00600_SceneCleanup v01.00 새 툴** — 체크한 항목대로 열린 씬 정리 `#A00600_SceneCleanup`
- 요청: 레이어 · 애니메이션 레이어 · 안 쓰는 머티리얼 제거를 체크박스(기본 모두 체크)로, 항목은 계속 늘어남. 기존 툴 대신 새 툴로 판단(A00480 = 파일 입출력, A00470 = 머티리얼만, A00210 = 마야 밖 일괄).
- 결정: 머티리얼 = **Hypershade Delete Unused Nodes 와 같게** → MEL `MLdeleteUnused` 그대로. 애니메이션 레이어 = **BaseAnimation 도 안 보이게** → 루트 삭제(홀로 남은 BaseAnimation 도).
- 구조: 공용 `Framework/core/maya_cleanup.py` + `cleanup_items.ITEMS`(항목 = 클래스 하나) + runner(undo 청크 하나, 항목 실패 격리, Layer Editor 갱신). 계획서 `plans/A00600_SceneCleanup_plan.md`.
- 실측: `MLdeleteUnused` 는 mayapy 에서 source 필요 · undo 한 번 복원 · 레퍼런스 애니메이션 레이어가 있으면 루트를 못 지움(경고).
- 시험 `test_scene_cleanup.py` 33/33(Hypershade 직접 호출과 지운 목록 대조 포함). ToolLauncher UTIL > Scene 에 버튼. **GUI 확인 아직.**

> [!summary] A00390_WindTool **Waves Gen(블렌더) 이식 계획서** (구현 전) `#A00390_WindTool`
- 요청: 무료 블렌더 애드온 Waves Gen(GPL-3.0) 분석 → 장점 · 보완점을 A00390 V02 에 이식, 바람 프리셋 3개를 그대로 옮길 수 있는지, 진폭 · 속도를 실시간으로 바꿀 수 있는지.
- 결론: 숫자만 옮기면 다른 그림(진폭 · 파장 · 속도의 뜻이 다름, 끝 따라가기 Damped Track 이 결과를 깎는 구조). Waves Gen 운동 모델(누적 두 축 회전 + 기울기 + 끝 따라가기)을 새 `Flow` 모드로 노드 구현하면 프리셋을 같은 뜻으로 이식 가능.
  실시간은 노드라 전부 키 가능 — Mix 까지 키로(원본은 UI 콜백). 속도 키 · Mix 키는 위상 적분 필요 → V03 위상 엔진(V02 는 느린 표현식) → V03 권장. 코드 복사 금지(GPL), 수식 독립 구현 + 출처 표기.
- 블렌더 4.0.2 헤드리스 기준 데이터 추출은 외부 코드 실행이라 자동 권한 검사에서 막힘 → 승인 대기(측정 스크립트는 계획서 옆).
- 문서: [`plans/A00390_WindTool_wavesgen_port_plan.md`](plans/A00390_WindTool_wavesgen_port_plan.md)

> [!summary] A00210_FileManager **v01.49 Sync 트리 다듬기** + Framework **tabFit 중첩 탭 보정 수정** `#A00210_FileManager` `#Framework`
- 요청: Status 트리 처음엔 접힘 · `Show` 의 OK · Excluded 기본 체크 · 상위 폴더에서 하위 파일 상태(재귀) · 색(Missing 연한 빨강 / Outdated 노랑 / Conflict 하늘 / OK 초록) · Excluded 에 체크 트리 · Status 창 세로 2.2 배.
- 구현: Status 열을 경로 옆으로, 폴더 줄 = 아래 **모든** 파일 상태(`Missing (1) · Ahead (2)` / `OK`), 펼침 상태 유지 · 필터면 펼침, 트리 힌트 1075(717 → 1600, 2.23 배).
  Excluded 왼쪽에 게으른 체크 트리(공용 checkTree · treeExpand) → `Exclude Checked (All PCs / This PC)`, 폴더 아래 체크는 합침, 제외 · 무시는 회색.
- 덤: tabFit 이 스크롤 칸 안의 **중첩 탭**도 hfw 가 아니라고 봐서 긴 Status 페이지를 두 번 빼 Roots / Excluded 에서 창이 246px — `_hfw_reaches_parent` 로 수정(부모 레이아웃 hfw 면 hfw).
- 시험: sync UI 78/78 · core 53, tabFit 롤아웃 31툴 0 fail(mayapy), A00275 34, treeExpand 19, viewZoom 32, A00210 기존 43 · 32 · 28. **GUI 확인 아직.**

> [!summary] **Framework `MOD_treeExpand_qt_v01` (트리 펼치기 = 한 단계, Shift = 아래 전부)** + 툴 16개 적용 · A00210 **v01.48** `#Framework`
- 요청: A00210 Sync 트리를 접었다 펼치면 아래가 전부 열린다 → 화살표는 한 단계만, Shift + 펼치기/접기 = 아래 전부. 다른 트리도, 앞으로 만들 툴도 공용 코드로.
- 구현: `JUN_mod_treeExpand_qt_v01(tree)` 한 줄 — 사용자 입력 중의 펼침만(코드 expandAll 그대로), Shift 는 이벤트 modifiers, `*` 키 = 전부, 게으른 트리는 너비 우선 + 2000 한도.
  적용: A00010 · A00050 · A00110 · A00130 · A00145 · A00210 · A00211 · A00275 · A00290 / V02 · A00330 · A00340 · A00380 · A00420 · A00470 · A00480(트리 26개, 각 버전 +1). `MOD_fileTree` 는 같은 규칙을 자체로 가져서 제외.
- A00210 v01.48: 덤으로 Sync > Status 가 16px 잘리던 것(줄바꿈 `PCs:` 라벨) 수정 — tabFit 롤아웃 시험에서 발견.
- 시험: `test_tree_expand.py` 19/19(PySide6 · mayapy PySide2), tabFit 롤아웃 31툴 0 fail, A00110 Layers 46 · A00275 34 · 15 · A00480 47 · A00340 51 · A00210 52 · 32. **GUI 손 확인 아직.**
- 문서: `docs/Framework_MOD_treeExpand_qt.md`.

> [!summary] A00210_FileManager **v01.47 Sync 탭 (Sync Tracker 1차)** `#A00210_FileManager`
- 요청: 계획서대로 진행 — PC 간 작업 파일(정션 `C:\JUN\JUN_MUE`)의 최신본 · 빠진 PC 추적.
- 구현: PC 별 매니페스트(경로 · 크기 · 시각 · SHA-256 · 해시 이력 10개) → `<데이터 폴더>/manifests/<root>/<PC>.json`, 공유 설정 `_sync_settings.json`.
  비교 = 해시 + 이력(Missing · Outdated · Ahead · Only here · Conflict, 처음 보는 다른 내용은 시각으로 `?`). 하위 탭 Status · Roots(여러 루트 · PC 별 경로) · Excluded(공유 / 이 PC 만 · 무시 패턴).
  스캔은 QThread(크기 · 시각 같으면 해시 재사용, 저장 중 파일 건너뜀, 루트 안 정션 안 따라감). Push/Pull 은 MainWindow `_ready_git` 검사 재사용.
- 시험: `test_sync_core.py` 53/53 · `test_sync_ui.py` 52/52, 기존 43 · 28 · 50 · 32. 실측 `C:/JUN/JUN_MUE` 320 파일 · 13.9 GB 첫 스캔 10.9 s · 재스캔 0.03 s. **GUI 확인 아직.**
- 문서: 안내 4-F, 계획서 8장, 포트폴리오 EN/KR.

> [!summary] A00210_FileManager **Sync Tracker 계획서** (구현 보류) `#A00210_FileManager`
- 요청: 여러 PC 가 정션 `C:\JUN\JUN_MUE` 로 같은 경로를 쓰는데, 어느 PC 가 최신본이고 어느 PC 에 파일이 없거나 옛것인지 감지하고 싶다(현재 전송 = 구글 드라이브 수동).
- 안: PC 별 매니페스트 json(경로 · 크기 · 시각 · SHA-256 · 해시 이력)을 기존 데이터 저장소 `profiles/MUE/manifests/<루트>/<PC>.json` 으로 주고받아 Missing / Outdated / Ahead / Only here / Conflict 판정. 드라이브 다운로드는 시각을 바꾸므로 판정은 해시.
- 결정: A00210 `Sync` 탭 · 추적 루트 여러 개(PC 별 경로) · 루트별 제외 경로(하위 전부) · PC 열 동적(현재 2대, 늘어남) · **구현 보류**.
- 문서: [`plans/A00210_FileManager_sync_tracker_plan.md`](plans/A00210_FileManager_sync_tracker_plan.md)

> [!summary] A00110_animTool_V02 **v02.52 Shift+A 가 구간 끝 b 에도 레이어 키** `#A00110_animTool`
- 요청: [a, b] 를 고르고 Shift+A 하면 Layer 에 b 에도 키, 값은 a−N · a 를 찍은 뒤 정해진 a 와 같게.
- 구현: `HoldLayerManager.range_end()`(Hold 전에), `run_hold` → `apply(hold_end=b)` — Fix Sliding 대안 D 와 같은 경로(모든 키 찍은 레이어 채널, a out / b in flat).
- 시험: `test_hold_layer_blend.py` 86/86(RB: f50 · f60 · f90, b 값 = a 값 1e-9, [a, b] 상수, undo 한 번, 선택 없으면 b 없음), UI 21/21.
  Fix Sliding 시험 6 의 "순수 Shift+A" 기준을 Lock 켬으로 바꿈(40/40). **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.51 Bake > Bake 구간 밖 키 보존** `#A00110_animTool`
- 보고: 컨스트레인트를 걸고 Bake List 로 [10, 50] 만 구우면 그 밖의 기존 키가 지워진다(오브젝트는 Base + 다른 레이어에 키).
- 실측(mayapy): 레이어 없으면 정상. **레이어 멤버 채널**에서 `bakeResults -time -preserveOutsideKeys` 는 Base 커브를 [s, e] 의 41 키만 남기고 바꾸고
  (구간 밖 f70 tx 8.0 → 1.0), 합성값을 Base 에 써서 구간 안에서 위 레이어를 이중 계산. keep / bake down 둘 다 컨스트레인트는 남김.
- 수정 `BakeManager.bake_layered`: 컨스트레인트 켠 채 샘플 → 채널마다 대상 레이어(덮는 맨 위 override · 없으면 Base) 커브의 [s, e] 만 지우고
  (s-1 / e+1 fixed 모양 보존 — 듬성한 커브 보간 보호) `setKeyframe -animLayer 대상 -value` 역산. additive · override · 뮤트 · 잠김 처리.
- 덤으로 찾은 버그: `bakeResults -smart` 가 레이어 없이도 구간 밖 60 f 값을 바꿈 → dense + 구간 안만 Douglas-Peucker. `filterCurve -simplify` 는 허용오차 무시(실측).
- 한계: 키가 없던 채널은 원래 값이 컨스트레인트 순간 pairBlend 입력 0 → 마야 기본대로.
- 시험: `test_bake_layers.py` 19/19, 회귀 40 · 81 · 111 · 31. **GUI 확인 아직.**

## 2026-11-04

> [!summary] A00110_animTool_V02 **v02.50 Fix Sliding 크래시 수정** `#A00110_animTool`
- 보고: Fix Sliding 실행 중 마야 크래시 2 회(MayaCrashLog261104.1716 / .1749). 사용자 확인 = 두 번째 이후 실행, 디버그 커브가 그래프 에디터에 떠 있던 경우 있음.
- 분석: 버튼 → Python → `processEvents`(진행 팝업) → 그래프 에디터 paint → `AnimUISlice.dll TanimCurveCallbackManager::uiPainter` ACCESS_VIOLATION(0xFFFFFFFF).
  v02.49 `write_debug` 가 **undo 를 끈 채** 디버그 노드를 지우고 다시 만들었다 → 지운 커브가 바로 해제 → 그래프 에디터가 해제된 커브를 그림.
- 수정: ① 디버그 노드 · 커브 재사용(`MFnAnimCurve.remove` 7000 키 0.015 s, 노드 유지 — `cutKey -clear` 는 커브 노드까지 지워서 안 씀) · 옛 노드는 안내만
  ② Applying · Debug 동안 게이지는 단계 끝에만 ③ 그래프 에디터 `setUpdatesEnabled(False)` ④ 키 선택 비우기(`selectKey(clear=True)` 는 대상 없이 실패 → 골라진 커브를 remove).
- 시험: 40/40 · UI 15/15 · 회귀 81 · 21, KANA 두 번 연속 실행 — 노드 2 · 커브 8 재사용(UUID 동일), 33.4 s. 그래프 에디터 크래시 자체는 mayapy 에 GE 가 없어 재현 불가 → **GUI 확인 필요**.

> [!summary] A00110_animTool_V02 **v02.49 Fix Sliding 업데이트** `#A00110_animTool`
- 요청 4건: ① 디버그 노드를 TSL 오브젝트마다 `<이름>_debug_speed`(speed / smooth / threshold / result + source / info, 옛 단일 노드 정리)
  ② 그래프 에디터 커브 색 흰 · 밝은 하늘 · 빨강 · 초록(`animCurve.useCurveColor` + `curveColor`, mayapy 실측) ③ 탭에서 Layer 콤보 + Frames before (N)
  (처음 값 = Hot Key > Main, 펼칠 때 갱신, Hot Key 설정은 안 바뀜 — `run(layer=, offset=)` · `apply(layer=, offset=)`) ④ 공용 Expand 로 별도 창.
- 시험: `test_fix_sliding.py` 36/36 · `_ui` 15/15, 회귀 81 · 21 · 46. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.48 Bake > Fix Sliding** `#A00110_animTool`
- 계획서대로 구현: `core/fix_sliding_manager.py`(순수 함수 speeds · smooth · still_spans · merge_gaps · split_spans · blend_start + currentTime 샘플링 · preview · run · `_debug_speed`),
  `KeyframeManager._hold_curve / hold_range`(Shift+A 동작 불변), `HoldLayerManager.apply(force, ramp_start, hold_end)`, Bake > Fix Sliding 탭(TSL · 구간 · Speed · Spans · Keys · Preview / Fix Sliding · 진행 팝업 · optionVar).
- 정지 구간 [a, b] 마다 Hold + Layer Blend Key, B(Merge gap 4) → A(블렌드 시작 클램프) → D(b 에도 같은 레이어 값). 셋 끄면 순수 Shift+A.
- 시험: `test_fix_sliding.py` 30/30(핵심: 손으로 selectKey + run_hold 한 결과와 1e-9 일치 · 사용자 예시 [0,10]·[12,20] 에 f7 키 없음), UI 11/11,
  회귀 81 · 21 · 46 · 31 · 92 통과. **실측 KANA 씬**(사용자 제공, 저장 안 함): 6830 f 발 IK 둘, 191 구간, 34 s, 구간 안 월드 속도 0.69/0.82 → 0. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **Bake > Fix Sliding 계획서** (`docs/plans/a00110_fix_sliding_plan.md`) `#A00110_animTool`
- 요구: `_SmartLayer` Fix Sliding 처럼 속도(원래 · 스무딩 · Threshold)로 정지 구간 [a, b] 를 찾되, 결과는 **그 구간 T/R 키를 고르고 Layer Blend Key 켠 채 Shift+A** 한 것과 같게.
  길이 > M 인 구간만(사용자 확정), Threshold = 최대 속도의 %, TSL 로 대상 리스트업, `_debug_speed` 4 커브.
- `_SmartLayer` 는 .pyc — 디컴파일 안 함, 툴팁 문구로 원리만 확인. 계획: Hold 커브 단위 리팩터 · `HoldLayerManager` `force` · 새 `FixSlidingManager`(순수 함수 + currentTime 샘플링) ·
  Bake > Fix Sliding 탭, 핵심 시험 = 손으로 selectKey + run_hold 한 결과와 1e-9 대조. 구현은 다음.
- 개정: 이웃 구간 블렌드 침범([0,10] · [12,20], N=5 → f7 키) 대안 A~E 를 §9 에 기록, **B(Merge gap, G 기본 4) → A(블렌드 시작을 앞 구간 끝에서 자름) → D(구간 끝 b 에 레이어 키 + flat)** 순서로 결정.

> [!summary] A00110_animTool_V02 **v02.47 Layer Blend 기준 = 고른 구간의 a** `#A00110_animTool`
- 요구: 현재 프레임 / −N 이 아니라, 그래프 에디터에서 [a, b] 를 고르고 Shift+A 하면 **a 와 a − N** 에 레이어 키.
- 구현: `HoldLayerManager.range_start()`(고른 키 최소 시간, Hold 전에), `run_hold` 가 frame=a 로 capture · apply, 없으면 현재 프레임.
  `values_at()` — a ≠ 현재 시간이면 undo 끈 채 시간 이동해 읽고 복귀.
- ★ 실측: 레이어가 있으면 `getAttr -time` · `MDGContext` 는 Base 값만, `currentTime -update false` 는 옛 값 → 실제 시간 이동만 맞다.
  `setKeyframe -animLayer -v` additive 역산은 키 시간 기준.
- 시험: 81/81(RA: [60,90] 선택 · 현재 100 → f60 · f50, 시간 복귀, undo 한 번, Current = f60 값, 키 없으면 현재 프레임) · UI 21/21. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.46 Current 축 키 누락 수정 + Auto-Focus 기본 ON** `#A00110_animTool`
- 보고: Layer Blend Key 로 AnimLayer1 에 찍힌 키를 보면 Pose Key `Current` 를 켠 축에 키가 없다.
- 원인: 키 축 = 축 체크만, Current 는 그 안에서 값만 바꿈(체크 ∩ Current) → 기본값(체크 rx rz ty / Current ry tx tz)이 안 겹쳐 Current 축이 통째로 빠짐.
- 수정: 키 축 = 체크 ∪ Current (`HoldLayerManager.effective_axes`, `set_pose_keys`, UI 수집, capture). + View > Graph Focus `Auto-Focus on Selection` 을 툴 열 때 ON.
- 시험: 73/73 · UI 21/21, 창 띄우는 기존 시험 5개(46 · 31 · 14 · 68 · 111) 통과. mayapy 는 scriptJob 이 None 이라 Auto-Focus 는 토글 · 설치 호출로 확인. **GUI 확인 아직.**

> [!summary] A00340_SelectionTool **v01.20 Share 덮어쓰기** `#A00340_SelectionTool`
- 보고: Buttons 의 `MUE_BCM` 을 Share 로 공유 쪽에 덮어쓰려 하면 "already exists" 팝업만 뜨고 막힘.
- 원인: `prefs.share_profile()` 이 공유에 같은 이름이 있으면 무조건 ValueError.
- 수정: Share 때 같은 이름이 있으면 **덮어쓸지 묻는다**(기본 No) → Yes 면 `share_profile(name, overwrite=True)` 로 교체 후 공유 것으로 전환.
  네임스페이스 매핑은 로컬에 있으면 그것, 없으면 공유 것 유지. 같은 드라이브는 `os.replace`, 다른 드라이브(NAS)는 복사 후 삭제.
- 시험: `test_shared_profiles.py` 51/51(prefs 덮어쓰기 · 매핑 두 경우 · UI No/Yes), `test_namespace_remap.py` 30/30. **마야 GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.44 Pose Key `Current` 축마다** `#A00110_animTool`
- 요구: `Use current values` 는 어트리뷰트마다 필요한 체크 → 전역 체크박스 대신 Pose Key 행마다 `Current`.
- 구현: `PoseKeyManager.set_pose_keys(current_axes=)`, `HoldLayerManager` 설정 `use_current` → `current_axes`(optionVar JSON, 옛 값은 체크 축 전부로 옮김),
  capture · apply 모두 축마다. 켠 행만 값 칸 비활성, Layer Blend 메시지 `current: tx`.
- 시험: 69/69(축마다 Pose Key · Layer Blend additive/override · 옛 설정 옮기기) · UI 19/19. **GUI 확인 아직.**
- **v02.45** 같은 날 추가 요청: `Current` 기본 켜짐 = rotate Y · translate X · translate Z(`DEFAULT_CURRENT_AXES`, 저장값 없을 때). 70/70 · UI 19/19.

> [!summary] A00110_animTool_V02 **v02.43 Layer Blend Key 보기 게이트** `#A00110_animTool`
- 요구: AnimLayer1 을 보며 그 구간 키를 골라 Shift+A 하면 Layer Blend 가 돌면 안 됨 → 고른 레이어(기본 BaseAnimation)를 볼 때만 동작.
- 구현: `HoldLayerManager.viewed_layers()`(에디터 선택 → preferred → 루트) · `view_gate()` — 보는 레이어가 정확히 그 하나일 때만,
  아니면 Hold 만 하고 `skipped - viewing '...'`. UI `Run only when viewing` 콤보(첫 항목 = 루트, 펼칠 때 갱신, optionVar `view_layer`, "" = 루트).
- 시험: 63/63(AnimLayer1 보며 그 커브 Hold → Layer Blend 건너뜀 · Base 에서 동작 · 둘 보기 · 게이트 반대 · preferred 폴백) · UI 19/19. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.42 Layer Blend Key = 선택한 오브젝트만** `#A00110_animTool`
- 요구: Layer 에 AnimLayer1 이 설정돼 있어도 AnimLayer1 의 모든 오브젝트가 아니라 **마야에서 선택한 오브젝트에만** 레이어 키.
- 조사(mayapy): v02.41 도 선택 오브젝트에만 찍힘 — 선택만 / 레이어 노드 · 세트 · 캐릭터 세트 섞임 / Use current values 켬끔 전부 A 만.
  Hold 쪽도 오브젝트 선택을 바꾸면 그래프 에디터 키 선택이 풀려 새지 않음. **재현 안 됨.**
- 방어: `selected_objects()`(ls -sl -objectsOnly, animLayer · objectSet · character 제외), run_hold 가 선택을 한 번 읽어 capture / apply 공유,
  메시지에 키 찍은 오브젝트 이름. 시험 51/51 · UI 16/16. **GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.41 Pose Key `Use current values`** `#A00110_animTool`
- 요청: Pose Key 에 "선택 컨트롤러의 체크 축에 지금 프레임 값으로 키" 체크박스, 켜져 있으면 Layer Blend Key 의 레이어 키도 같은 방식.
- 구현: `PoseKeyManager.set_pose_keys(use_current=)`(키 찍기 전에 전부 읽기), `HoldLayerManager` `use_current` 설정(optionVar) +
  `capture_current()` — `run_hold` 가 **Hold 전에** 값을 읽어 apply 에 넘김(Hold 가 커브를 바꾸면 움직여 둔 값이 사라지므로). 켜면 값 칸 비활성.
- 시험: 41/41(키 없이 바꾼 값 키 · additive/override 최종값 유지 · Hold 전 값 · undo 한 번) · UI 16/16. **마야 GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.40 Layer Blend Key 버그 수정** `#A00110_animTool`
- 보고: 컨트롤러가 AnimLayer1 에 있는데 Shift+A 가 Hold 만 하고 레이어의 현재 / −N 프레임 키를 안 찍음.
- 원인(mayapy 재현): DEV 리로드가 같은 깊이 모듈을 `sys.modules` 등록 순서로 reload → v02.38 세션에서 다시 열면 `hotkey_manager` 가 먼저 reload 돼
  **옛 `HoldLayerManager`** 를 잡음. UI 는 새 클래스에 설정, 핫키는 옛 클래스(enabled=False) → 메시지 없이 건너뜀.
- 수정: 설정 원본 = optionVar(update 쓰기 · apply 읽기), `run_hold` 는 호출 때 모듈 속성 조회, 예외는 뷰포트 에러 한 줄, `no layer chosen` 경고, 콤보 펼칠 때 레이어 갱신.
- 시험: 33/33(RL1 = 그 리로드 순서 재현 후 run_hold 가 키) · UI 12/12. **마야 GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.39 Shift+A Layer Blend Key** `#A00110_animTool`
- 요청: 계획서 `docs/plans/a00110_hold_layer_blend_plan.md` 대로 — Shift+A 가 Hold 에 더해 고른 레이어에 (현재 − N) 레이어 값 키 + 현재 프레임 Pose Key 키.
- 구현: `core/hold_layer_manager.py`(settings 저장소 + apply), `run_hold` 가 Hold + apply 를 한 undo 청크로, Hot Key > Main 에 `Layer Blend Key` 체크 · Layer 콤보(Refresh, missing) · Frames before,
  Pose Key 행 변경까지 push, optionVar 복원. 멤버 판정 = blend 사슬에 그 레이어 노드가 있는지.
- ★ 실측: additive 레이어에서 `setKeyframe -animLayer -value` 는 **최종값 역산** → −N 키는 커브에 직접(레이어 값 보존), Pose 키는 같은 호출로 **최종값 = Pose**.
  `getAttr -time` 은 레이어 blend 뒤 옛 값이 나올 때가 있다.
- 시험: 새 29/29(Additive · Override · 비멤버 · 없음 · 잠김 · 뮤트 · run_hold undo 한 번) + UI 11/11. **마야 GUI 확인 아직.**

> [!summary] A00210_FileManager **v01.46 화면 경로 표기 통일** `#A00210_FileManager`
- 요청: Store Repo 등에서 같은 경로가 `C:\...` 와 `C:/...` 로 다르게 보임 → 하나로.
- 구현: 슬래시(`/`)로 통일(NAS `//서버/...`). `app/core/paths.py` `ui_path`(normpath + /, UNC 유지) · `ui_text`(로그 안 Windows 경로만).
  프로파일 읽기(경로 키 8개) · 입력 마침 · Browse · `MainWindow.log`(모든 탭) · 툴팁 · 안내창 · Maya 탭(예전 normpath `\`) · `data_dir_of` 결과.
- 시험: 새 28/28(`\` 프로파일과 `/` 프로파일이 같은 글자, 로그, mayapy Browse), 기존 43/43 · 50/50 · 32/32(비교를 표기 무관으로 고침) · 31/31, A00480 44/44.

> [!summary] A00210_FileManager **v01.45 데이터 폴더 구조 (안 A) — 코드 · 리허설 완료, 원격 반영 대기** `#A00210_FileManager`
- 사용자: 안 A 확정 + `JUN_FileManager_data` Private 전환 → 확인(익명 API 404, 자격증명 없는 git 거부, 이 PC 자격증명 OK).
- 코드: Settings `Data Folder`(profiles/ 하위), 데이터 폴더 = `<Store Repo>/profiles/<folder>`(`prefs.data_dir_of`, A00211 공유), Push = 내 폴더만 → rebase → push(거절 재시도),
  클론 브랜치 확인 + `Switch to main`, 옛 프로파일 자동 변환(저장 폴더 이름 우선 → soundAliance=SA), 기본 브랜치 main, 비공개 URL → 공용.
- 시험: 새 43/43, 기존 50/50 · 32/32 · 31/31, A00480 Lineage 44/44. 실제 프로파일 10개 변환 = 계획 표.
- 리허설: `_migrate/`(백업 미러 2 + 클론, push 막힘) Dnable 265 · MUE 128 · SA 11 · src_rig 7 일치 · 기록 보존, 프로파일 10개 읽기 수 불일치 0.
  **다음: 계획서 §5 원격 반영(푸시 요청 턴). 그 전엔 A00210 Pull/Push 쓰지 말 것.**
- **반영(사용자 "푸시해")**: 데이터 저장소 `main` `8bc1d5b` + `archive/*` 태그 5개 푸시(옛 브랜치 유지), 이 PC 클론 `main` 전환(툴 `switch_branch`),
  Rig_Src · soundAliance · MUE store_dir → `JUN_FileManager_data`(프로파일 백업 후). **10개 프로파일 브랜치 OK · 파일 수 옛 클론과 같음.**
  남은 것: GitHub 기본 브랜치 `main`(사용자 — gh 미로그인), 1~2주 뒤 비공개 저장소 Archive · 옛 클론 · 옛 브랜치 정리.

> [!summary] **A00210 데이터 저장소 구조 변경 계획서** (`docs/plans/A00210_FileManager_data_folders_plan.md`) + FileManager 데이터 푸시 `#A00210_FileManager`
- 데이터 푸시: `JUN_FileManager_data` Dnable 미반영 82건(08-24 이후)을 `4690a34` 로 커밋 · 푸시(툴 Push 와 같은 형식). SA · src_rig · MUE 는 이미 원격과 같음.
- 관찰: 프로파일마다 브랜치(Dnable · SA · src_rig, 비공개 MUE) + 브랜치마다 클론, Dnable 한 브랜치에 프로파일 7개 데이터가 이미 섞임,
  **soundAliance 프로파일 branch=Dnable 인데 클론은 SA**(어긋남), master 는 06-19 이후 멈춤.
- 계획: `main` 하나 + `profiles/<data_folder>/`, 비공개는 저장소로 분리. 코드(prefs `data_folder` · `data_dir_of` · GitSync 내 폴더만 add + rebase 재시도 · check_branch · A00211)
  → 리허설 → (푸시 턴) 반영 → PC 전환 → 정리. **리허설 실측: 265=265 · 11=11 · 7=7 blob 차이 0, 기록 보존, 최장 경로 128자.**
- 개정: 비공개 저장소 폐지 요청 → MUE 도 `JUN_FileManager_data/profiles/MUE`. ★ 그 저장소가 **공개**(API 200)라 MUE 가 공개됨 →
  §0-A 결정(A Private 전환 후 기록째 권장 / B 공개 + 스냅숏 / C 공개 + 기록째). 리허설 MUE 128=128 blob 0, 기록째면 비공개 커밋 15 공개. 비공개 저장소는 Archive.

> [!summary] **A00220_BackupTool Save Cache 계획서** (`docs/plans/A00220_BackupTool_save_cache_plan.md`) `#A00220_BackupTool`
- 요청: 마야 저장을 SSD 캐시에 먼저 → 몇 초 뒤 원래 HDD 경로로 복사(덮어쓰기), n 개 파일, 체감 저장 속도 개선 + 저장 보장.
- 실측(이 PC C: NVMe · D: SATA HDD): python 쓰기 300MB 는 HDD 도 0.07s(OS 쓰기 캐시), 1.5GB 부터 1.7s(fsync 10s).
  **마야 실제 저장 426MB .mb · 904MB .ma 는 SSD = HDD (4~6s, 직렬화가 전부)** → 로컬 HDD 는 이득 거의 없음, NAS · 초대형 파일이 후보.
- 계획: 1단계 = 실제 씬 · NAS 실측 게이트(차이 없으면 중단). 진행 시 마야 저장 훅(rename → save → rename) + 파일 큐 + A00220 지연 복사기
  (최신만 · `os.replace` 원자 교체 · 충돌 사본 · 재시도 · 재시작 재개 · 종료/열기 훅). 구현은 사용자 확인 뒤.

> [!summary] **Framework `MOD_viewZoom_qt_v01` (리스트 · 트리 확대 / 축소 공용)** + A00110_animTool_V02 **v02.38 View > Layers 확대** `#Framework` `#A00110_animTool_V02`
- 요청: Layers 목록 행이 낮아 고르기 · Mute 체크가 불편 → 행을 키우거나, 확대 / 축소를 공용 기능으로 만들어 툴마다 공유.
- 공용: 뷰 하나에 붙이면 배율 하나로 글자 · 헤더 · 행 높이 · 체크박스 · 들여쓰기. Ctrl + 휠 · `Zoom [-] 150% [+]` · QSettings 기억 · 체크 칸 전체 클릭(행 선택 안 바뀜).
  ★ 아이템 뷰 체크박스는 스타일이 13px 고정으로 그려 qss 로 못 키움 → 델리게이트가 직접 그림. ★ 테마 qss `QWidget { font-size: 12px }` 가 `setFont` 를 덮음
  → 뷰 자신의 스타일시트에 px 로, 기준 = 부모 글꼴(Show 때 재적용). ★ 오프스크린 `QFontInfo.pixelSize()` 는 -1 → QFont 의 px / pt×DPI.
- A00110: Layers 기본 150%, Expand 창 440x600. 시험: 공용 **32/32 (PySide6 · PySide2)**, A00110 Layers 46/46 · 37/37. 테마 입힌 실화면 캡처 확인(오프스크린). **마야 GUI 확인 아직**.

> [!summary] A00110_animTool_V02 **v02.37 Bake > Locator — `Constrain Objects to Locators`** `#A00110_animTool_V02`
- 요청: LOC + Anim 으로 로케이터를 굽고 나서 각 로케이터가 각 오브젝트에 컨스트레인트를 걸게 — 기본 parent, point · rotate(orient) · scale 도.
- 구현: 체크 그룹(기본 끔) + Parent(기본) / Point / Orient / Scale, Parent ↔ Point·Orient 배타. 코어 `constrain_objects` — `mo=False`(로케이터 = 오브젝트 월드),
  잠긴 축 · 키 아닌 구동 축 skip, **scale 은 pairBlend 가 없어 키 있는 축에 scaleConstraint 가 실패 → 키 있는 축도 skip**(마야 Constrain > Scale 과 같음). 진행 팝업 `Constraining` 단계.
- 시험: 컨스트레인트 **34/34**(오브젝트 월드 오차 1e-15), UI 31/31, 기존 25/25 · 46/46 · 14/14. **마야 GUI 확인 아직**.

## 2026-11-03

> [!summary] **`SwingTwistEvaluatorNode` 대체 검토 + 계획서** (`docs/plans/A00590_SwingTwistNative_plan.md`) `#A00590_SwingTwistNative`
- 요청: MetaHuman for Maya 의 `SwingTwistEvaluatorNode`(Epic 플러그인) 의존 제거 — 마야 노드만으로 완벽 재현 가능한지 검토, 가능하면 계획서.
- 검토: 어트리뷰트 실측(입력 도 단위 · 트위스트 축 X 고정 · XYZ 고정 · jointOrient 무시) + UE RigLogic `TwistSwingJointsEvaluator` 수식과 일치 확인.
  `quatNodes`(Autodesk 동봉) 프로토타입 망 vs 원본 3000 샘플 **행렬 3e-15 · 오일러 3e-13°**, 특이 입력 22 개 오차 0 → **가능**.
- 주의: Pose Editor 의 DNA export 는 원본 노드를 찾으므로 변환 씬은 swing/twist 가 빠짐 → `Restore` 단계 계획. 구현은 사용자 확인(툴 위치 · 테스트 씬) 뒤.

> [!summary] A00210_FileManager **v01.44 Store Repo 칸 읽기 전용** `#A00210_FileManager`
- 요청: File Manager 의 Store Repo 경로가 붙여넣기만으로 바뀌어 실수가 생길 수 있음 → Browse 로만 바꾸게.
- 구현: `ipf_store_dir.setReadOnly(True)`(Remote 의 Store Repo · Local 의 Shared Folder 같은 칸) + 툴팁 안내. 선택 · 복사 · 코드의 setText(Browse · 모드 전환 · 프로파일 · 기본 경로)는 그대로.

> [!summary] A00110_animTool_V02 **v02.36 Bake > Locator — `LOC + Anim`(오브젝트마다 로케이터를 만들어 구간 월드 베이크)** `#A00110_animTool_V02`
- 요청: 마야에서 `_SmartLayer` 패키지로 쓰던 `LOC + Anim`(선택 오브젝트마다 로케이터 → 현재 타임라인 베이크)이 가끔 답답하거나 오류 → Bake 탭 하위 탭으로 새로.
  조건: 대상 오브젝트 TSL · 베이크 중 진행 팝업(게이지) · Start / End UI + `Get Current` · `Get Sel Range`.
- 구현: 새 하위 탭 `Locator`(Bake 다음). 코어 `LocatorBakeManager` — 로케이터 `<이름>_LOC`(월드, 회전 순서 복사) + 임시 parentConstraint(+ scaleConstraint)
  → **`bakeResults` 한 번** → 컨스트레인트 삭제 → 오일러 필터. 게이지는 **`MDGMessage.addTimeChangeCallback`** — simulation 베이크가 프레임마다 부른다(실측 201 회 / 200 프레임).
  구간을 쪼개면 첫 호출이 컨스트레인트를 끊어 안 됨 → 한 번 + 콜백. 실패 시 만든 것 삭제, undo 한 번. 구간 칸은 공용 timeRange + `Get Timeline`.
- 시험: 코어 **25/25**(월드 T/R 오차 1e-13 · 조인트 · 스케일 부모 · 이름 충돌 · 실패 정리 · undo), UI 오프스크린 **20/20**(진행 팝업 3단계 · 100% · 버튼들), 기존 시험 46/46 · 14/14 그대로.
  **마야 GUI 확인 아직**(실제 리그 · 팝업 모양).

> [!summary] A00400_CurveTool **v01.31 Display > Replace 두 리스트에 `Sort` 버튼** `#A00400_CurveTool`
- 요청: "A00400_CurveTool / Display / Replace 의 tsl 두개에 sort 버튼 추가해."
- 공용 TSL 에 이미 있던 Sort(이름순, UUID 유지)를 `show_sort=True` 로 켰다. 짝은 리스트 순서대로라 양쪽을 정렬하면 이름순 짝. **마야 GUI 확인 아직.**

> [!summary] A00510_release_builder **v01.04 마야 UI 테마 오염 수정 + `Run_ReleaseBuilder.bat` · 아이콘 바로가기** `#A00510_release_builder`
- 요청: "__dragDrop_A00510 툴을 마야에서 쓰니 마야의 모든 UI 가 이 툴의 UI 와 유사하게 변한다. 마야 UI 가 변하지 않도록. 그리고 실행 bat 파일과, 그 파일의 아이콘도 평소에 보이도록."
- 원인: `launch.run()` 이 마야 안에서도 `ThemeManager.load_theme_dev(app, ...)` 로 qss 를 **QApplication(=마야)** 에 입혔다. 덤으로 launch import 만으로 AUMID 를 지정해 마야 프로세스의 작업 표시줄 ID 도 바꿨다.
- 수정: 앱 전역(qss · 앱 아이콘 · AUMID)은 이 프로세스가 앱을 만들 때만, 마야 안에서는 `load_theme_to_widget(win)` 로 창에만. 다시 누르면 이전 창을 닫는다.
- bat: `Run_ReleaseBuilder.bat` — PySide6/2 있는 64비트 파이썬을 찾아 pythonw 로 실행(설치 없음). `.bat` 은 아이콘을 못 가지므로 `make_shortcut.py` 가 툴 아이콘 + AUMID 를 박은 `Release Builder.lnk` 를 같은 폴더에 만든다(공용 `shell_integration.create_shortcut`, 절대 경로라 gitignore, 스탬프로 바뀔 때만 재생성).
- 오프스크린 검증: 마야 상황(앱 선존재)에서 앱 qss · 다른 위젯 · AUMID 그대로, 창에만 qss · standalone 은 앱 qss 후 정상 종료 · bat `--no-launch` 로 바로가기 생성 확인. **실제 마야 GUI 확인 아직.**

> [!summary] A00210_FileManager **v01.43 Maya > Reference `Delete Display Layers` · `Delete Anim Layers`(기본 ON) + 탭 스크롤 제거** · Framework tabFit **PySide6 수정** `#A00210_FileManager` `#Framework`
- 요청: "각 탭 세로 길이를 줄이든 UI 에 맞게 조절되든 스크롤로 보지 않게. Maya / Reference 탭에 선택한 씬의 모든 레이어, 애니메이션 레이어를 지우는 체크박스(기본 둘 다 체크)."
- 원인: v01.42 의 탭 높이 자동 맞춤이 **PySide6 에서 한 번도 돌지 않았다** — `MOD_tabFit_qt_v01` 이 `int(QSizePolicy.Policy)` 로 TypeError → 매번 `fit skipped`. `_enum_int()` 로 고침(PySide2 동작 그대로).
  덤으로 `tabs_scroll` 안 탭의 hfw 보정 오차(Export 가 File Manager 높이로 열림)도 고침. 롤아웃 시험 **31 툴 · 134 검사 · 0 실패**.
- 축소: 공용 `MOD_fileTree_qt_v01` 에 `tree_hint_height`(기본 None = 그대로), A00210 의 리스트 · 트리 · 표 sizeHint 를 짧게, File Manager Settings 한 줄 절약.
  실화면 실측(작업 영역 2560x1552) File Manager 1480 → 1348 · Reference 987 · Export 1363, **모든 탭 스크롤바 없음.**
- 레이어: `ref_importer.delete_display_layers` / `delete_animation_layers` — 임포트 · 네임스페이스 뒤, 저장 전. 레퍼런스로 남는 것의 레이어는 건너뜀. 애니 레이어는 루트 삭제(`delete BaseAnimation;` 과 같음).
  mayapy 2024 실측: 디스플레이 3 · 애니 4 삭제, 남은 레퍼런스 레이어 `K:KEEP_LYR` 유지, 오브젝트 · Base 커브(0, 3) 유지. A00210 시험 32/32 · 50/50. **실제 파일 GUI 확인 아직.**

> [!summary] A00130_ControlRig_V02 **v02.30 Match 표 체크박스 — 체크된 행만 Match, 나머지 세트는 그대로** `#A00130_ControlRig_V02`
- 요청: "Match 탭 목록마다 체크박스, 체크된 것만 Match, 안 된 것은 방치. 기본은 전부 체크, 모두 체크 / 모두 해제 버튼."
- 구현(UI 만, `match_manager` 는 그대로): 행 0열 체크박스 + `Check All` · `Uncheck All` · `n / m checked`. `on_match` 가 체크된 행만 `match_manager.apply` 에 넘긴다. 체크 해제는 (조인트, 세트_wanted) 키 집합으로 기억해 표를 다시 그려도 유지. 다중 선택 전파는 공용 `JUN_mod_checkTree_qt_v01`.
- IK 세션은 체크와 무관하게 `D01_IK_handle` 전체 — 해제된 세트가 IK 체인이면 닫을 때 폴 평면 맞춤으로 움직일 수 있다(문서 §4.1e 에 명시).
- mayapy 2024 오프스크린 **13/13** (해제 행 원점 유지 · 체크 행 이동 · 갱신 후 유지 · Uncheck All 무동작 · Check All · 다중 전파). **마야 GUI 확인 아직.**

> [!summary] A00110_animTool_V02 **v02.35 Hot Key > Main `Animation Layers > Delete BaseAnimation` — MEL `delete BaseAnimation;` 과 같은 결과** · A00030_quickTool_V02 v02.10 에서 제거 `#A00110_animTool_V02` `#A00030_quickTool_V02`
- 요청: "delete BaseAnimation 이 mel 명령이 친 것과 같은 결과가 되도록 버튼을 추가." → 처음엔 A00030 v02.09 에 넣었다가 "A00110_animTool_V02 / Hot Key / Main 에 이식하고 A00030 에서 빼" 로 옮겼다. A00030 v02.10 은 코드가 v02.08 과 같다(이력만 남김).
- 구현: `AnimLayerManager.delete_root()` — 루트를 `animLayer -q -root` 로 찾아(이름을 박지 않음) `cmds.delete`. 마야가 자식 레이어 · blend 노드 · 레이어 커브를 지우고 Base 커브를 다시 직접 연결한다. UI 는 Hot Key > Main 의 새 `Animation Layers` 그룹 버튼 + 확인 팝업(기본 No), 지운 뒤 View > Layers 갱신. 되돌릴 수 없어 단축키는 걸지 않았다.
- mayapy 실측: 레이어 3단에서 mel 과 **남은 노드 · 프레임 1/5/10 값 · tx 입력 연결이 같다**. 이 삭제는 **undo 로 레이어가 돌아오지 않아서**(standalone, undo 켠 상태) 팝업을 둔다. 시험 `tests/test_anim_layers.py` **46/46**(D1~D6 추가). **마야 GUI 확인 아직** — 팝업 · GUI 에서의 undo.

---
