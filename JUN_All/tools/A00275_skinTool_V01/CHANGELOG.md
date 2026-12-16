# Changelog — A00275_skinTool_V01

## v01.60 (2026-12-16)

- **[Fix] Weights > Transfer — 버텍스를 고르면 그 버텍스만 계산한다** (사용자 보고: 부위만 골라 전이해도 타겟 메시의 모든 버텍스를 다시 계산하는 것 같다).
  - 사실이었다. 결과는 선택 버텍스만 바뀌었지만(선택 밖은 원래 값), 안에서는 `copySkinWeights` 를 **메시 전체**에 돌리고
    전체 웨이트를 전 · 후 두 번 읽은 뒤 선택 밖을 되돌려 썼다. 그래서 선택이 작아도 메시 전체만큼 걸렸다.
  - 원인: "copySkinWeights 는 컴포넌트 제한을 지원하지 않는다" 는 전제가 틀렸다. mayapy 실측 — 대상에 **버텍스 컴포넌트**를
    선택해 주면 그 버텍스만 계산하고 쓴다(undo · redo, 소스 여럿일 때 버텍스별 가까운 소스 선택도 그대로).
  - 수정(Native 엔진, `Scene selection` + Classic `Meshes to Meshes` 의 부분 전이):
    - 하드 선택 · Blend 1 — 선택 버텍스에 `copySkinWeights` 한 번. 읽기 · 섞기 · 쓰기 단계가 없다.
    - 소프트 셀렉션 / Blend < 1 — falloff 가 닿는 버텍스의 행만 읽어 섞는다. falloff 0 인 버텍스는 계산에서 뺀다.
    - `Vertex Index` — 소스 · 타겟 모두 옮길 버텍스의 행만 읽는다(예전엔 두 메시 전체).
  - 결과 웨이트 · Ctrl+Z 한 번 · 로그는 그대로. 진행률 팝업은 하드 선택에서 `copying weights to N selected vertices` 한 단계.
  - 실측(mayapy, 160,801 버텍스 평면, 100 개 선택 + Blend 0.5): 메시 전체 5.9s, 선택 100 개 0.27s.
- 시험 `tests/test_transfer_partial_scope.py` **21 항목**(mayapy) — 선택 밖 불변 · copySkinWeights 대상 = 선택 버텍스만 · 읽는 행 수 ·
  undo / redo · 소프트(falloff 0 제외, 실제 소프트 셀렉션) · 소스 여럿 · skinCluster 없는 타겟 · Vertex Index · 메시 전체는 예전 경로 · 속도.
  transfer_progress 22 → 23(하드 선택 단계), transfer_blend 42 · vertex_index 14 · vertex_count 25 · classic_ui 12 · migrate 23 · 19 그대로.
  **마야 GUI 확인 아직.**

## v01.59 (2026-12-15)

- **[Change] Weights > Migrate A -> B — 로그를 줄마다 나눠 색으로** (사용자 피드백).
  - v01.58 은 못 옮긴 쌍이 하나라도 있으면 빨간 `[Error] Only 89 of 116 joint pair(s) could be moved` 한 줄만 찍었다.
    89 쌍은 정상으로 옮겨졌는데 로그만 보면 실패로 읽혔다.
  - 이제 **초록** `[OK] [native] mesh_a -> mesh_b : weights of 89 / 116 joint pair(s) moved to Joints B.` 가 먼저 나오고,
    세부 줄(표식 없음), 그리고 건너뛴 쌍이 있으면 **노랑** `[Warning] 27 joint pair(s) skipped - the From joint is not an influence of mesh_a (no weights to move): ...`
    (이름은 10 개까지, 나머지는 `(+N more)`). 하나도 못 옮긴 경우만 `[Error]`.
  - 건너뛰는 쌍은 **`Strict joint check` 를 껐을 때만** 생긴다 — Joints A 에 mesh_a 에 바인드되지 않은 본이 있으면 옮길 웨이트가 없다.
    Strict 를 켜면 예전처럼 시작 전에 그 본들을 짚고 멈춘다.
- **[Fix] 건너뛴 쌍이 있으면 `Remove unused influences` 가 돌지 않던 것** — v01.58 의 에러가 정리 단계 앞에서 빠져나갔다.
  웨이트가 0 이 된 A 본이 mesh_b 의 skinCluster 에 남았다. 이제 건너뛴 쌍과 무관하게 정리까지 간다.
- **[New] `Transfer` 버튼에 진행률 팝업** (사용자 요청, 공용 `JUN_mod_progress_qt_v01` — Transfer 탭과 같은 것).
  바인드 → 웨이트 복사 → B 본 추가(`adding joint jnt (3/116)`) → 이동(`moving jnt (3/116)`) → 쓰기 → 정리 순서로 게이지가 오르고,
  끝나면 `Migrate took 1.2s.` 로그. `copySkinWeights` 한 번 안의 진행은 마야가 주지 않아 그동안은 `copying weights` 글자가 떠 있다.
  Kangaroo 엔진은 단계가 플러그인 호출 하나씩이라 글자만 바뀐다. core `migrate(progress=)` — 안 넘기면 예전 그대로.
- 시험 `tests/test_migrate_progress.py` **19 항목**(mayapy 오프스크린) — 일부만 옮긴 경우의 줄 구성 · Remove unused 실행 · 웨이트 일치 ·
  전부 / 하나도 못 옮긴 경우 · 이름 10 개 제한 · Strict · 진행 보고(뒤로 안 감 · 본마다) · 창(팝업 · 줄마다 로그 · 로그창 색).
  migrate_same_name 23 · transfer_classic_ui 12 · transfer_progress 22 · move_ui 37 그대로. **마야 GUI 확인 아직.**

## v01.58 (2026-12-15)

- **[Fix] Weights > Migrate A -> B (Native) — A 본과 B 본의 끝 이름이 같으면 mesh_b 가 A 본에 남던 것** (사용자 보고).
  - 증상: Joints A / Joints B 를 채우고 Transfer 를 누르면 로그는 성공인데 mesh_b 가 Joints A 에 바인드돼 있다.
  - 원인: Native 엔진이 본을 **끝 이름**(경로 · 네임스페이스를 뗀 이름)으로 구별했다. 다른 그룹 아래의 같은 이름
    (`|rig_a|jnt_01` / `|rig_b|jnt_01`)이나 네임스페이스만 다른 이름(`A:jnt_01` / `B:jnt_01`)이면 B 본이 "이미 인플루언스" 로 읽혀
    skinCluster 에 추가되지 않고, 컬럼 이동도 같은 컬럼끼리라 아무것도 옮기지 않았다. 옮긴 쌍 수는 그대로 세어 성공 로그가 찍혔다.
  - 수정: 인플루언스 확인 · 컬럼 찾기 · Strict 검사를 전부 **풀패스**로. 이름이 서로 다른 본의 결과는 예전과 같다.
  - 옮기지 못한 쌍이 하나라도 있으면 성공 대신 `[Error] Only N of M joint pair(s) could be moved` (전체가 undo 한 묶음 안).
  - Joints A 와 Joints B 의 같은 행에 **같은 조인트**가 있으면 시작 전에 경고하고 아무것도 바꾸지 않는다.
  - `Transfer > Target mode = Classic > Joints to Joints` 의 Native 엔진도 같은 함수라 함께 고쳐진다. Kangaroo 엔진은 건드리지 않았다.
- 시험 `tests/test_migrate_same_name.py` **23 항목**(mayapy) — 이름이 다른 본 · 다른 그룹의 같은 이름 · 네임스페이스만 다른 이름에서
  mesh_b 가 Joints B 에만 묶이고 웨이트가 A 와 같은지 · mesh_a 불변 · Remove unused 끔 · 같은 조인트 거절 · Classic Joints to Joints.
  예전 코드에서는 같은 이름 두 케이스가 실패한다. transfer_classic_ui 12 · transfer_progress 22 · move_ui 37 · transfer_vertex_count 25 그대로. **마야 GUI 확인 아직.**

## v01.57 (2026-12-14)

- **[New] Weights > Transfer — `Blend` (0 ~ 1, 기본 1)** (사용자 요청). Options 의 `Respect soft selection falloff` 아래 실수 칸.
  **얼마나 전이할지**를 정한다 — `새 웨이트 = (1 - Blend) x 원래 웨이트 + Blend x 전이된 웨이트`.
  - `1.0` 예전 동작 그대로(전부 덮어씀) · `0.5` 원래 웨이트와 반반 · `0.0` 아무것도 전이하지 않는다(로그 경고만, 새 skinCluster 도 안 만든다).
  - 소프트 셀렉션 falloff 와는 **곱**이다(버텍스 비율 = falloff x Blend). 합이 1 인 두 행을 섞으므로 정규화가 깨지지 않는다.
  - Engine `Native` / `Kangaroo`(`transferSkinCluster(fBlend=)`), Mode `Closest Point` / `Vertex Index`,
    Target mode `Scene selection` / `Target list (1:1)` 모두에 적용. `Classic` 은 쓰지 않는다(옵션 상자째 숨는다).
  - Blend 가 1 보다 작으면 로그에 `blend 0.500` 이 붙는다.
- **[Fix] Native 부분 전이(선택 버텍스 · 소프트)의 redo** — 섞은 결과를 bulk `setWeights` 로 써서 undo 는 됐지만 redo 가
  **섞기 전(메시 전체 전이) 상태**로 갔다. Blend 와 같은 경로라 함께 구간 `setAttr` 로 바꿨다 — undo · redo 모두 맞다.
  `Classic > Meshes to Meshes` 의 Native 부분 전이도 같은 함수라 함께 고쳐진다.
- 시험 `tests/test_transfer_blend.py` **46 항목**(mayapy) — 두 Mode x (메시 전체 · undo · redo · 기본 1 · 범위 밖 클램프 · 0 · 선택 버텍스 ·
  소프트 x Blend · 1:1 · skinCluster 없는 타겟) + Kangaroo 두 Mode(`JUN_KANGAROO_DIR` 있을 때) + 창 8.
  기존 transfer_vertex_index 14 · transfer_classic_ui 12 · transfer_progress 22 · transfer_vertex_count 25 · tab_fit_ui 34 · move_ui 37 그대로. **마야 GUI 확인 아직.**

## v01.56 (2026-12-14)

- **[Fix] Weights > Copy Weights — `PASTE` 뒤 Ctrl+Z 가 되돌아가지 않던 것** (사용자 보고).
  - 원인: Paste 는 `MFnSkinCluster.setWeights` 로 웨이트를 썼다. 이 API 쓰기는 **undo 기록에 남지 않는다** — UI 가 `undo_chunk()` 로
    묶고 있었지만 묶을 명령이 없어 Ctrl+Z 가 그 앞의 동작(선택 등)만 되돌렸다.
  - 수정: Smooth · Move · Flood · Transfer 와 같은 **구간 `setAttr`**(`skin_weights_common._write_weights`,
    `weightList[v].weights[lo:hi]`)로 쓴다. **Ctrl+Z 한 번**에 붙여넣기 전 웨이트로 돌아가고 redo 도 된다.
  - 쓰는 값은 예전과 같다 — 소스 행 그대로(정규화 없음, `normalizeWeights` 가 켜져 있어도 마야가 다시 정규화하지 않는다) · Blend 식 그대로.
    Blend 0 은 바뀌는 게 없어 아무것도 쓰지 않는다(빈 undo 스텝을 만들지 않는다).
- 시험 `tests/test_weight_copy_undo.py` **20 항목**(mayapy) — 붙여넣은 행 == 소스 행 · 목표 밖 불변 · undo 한 번에 정확히 복원 · redo ·
  API 로 다시 읽은 값 일치 · Blend 0.5 / 0 · Surface 117 버텍스 undo · 합이 1 이 아닌 행 그대로 · 인플루언스 인덱스가 듬성한 skinCluster. **마야 GUI 확인 아직.**

## v01.50 (2026-12-07)

- **[New] Weights > Transfer — Mode 에 `Vertex Index`**(사용자 요청). 예전엔 `Closest Point` 하나뿐(콤보 비활성)이었다.
  - 타겟 버텍스마다 **같은 번호의 소스 버텍스** 웨이트를 그대로 옮긴다 — 토폴로지가 같은 메시끼리(모양이 다르거나 떨어져 있어도 된다).
  - 인플루언스는 이름으로 맞추고, 타겟에 없는 소스 인플루언스는 웨이트 0 으로 추가한다.
  - 소스는 **첫 번째 하나만**(여럿이면 로그 경고 — Kangaroo 와 같은 규칙). 버텍스 수가 다르면 겹치는 번호만 옮기고 나머지는 그대로(로그에 개수).
  - 선택 버텍스 · 소프트 falloff · `Target list (1:1)` · Kangaroo 엔진(`iMode=0`) 모두 같은 Mode 를 따른다.
  - Native 는 바뀐 버텍스만 구간 `setAttr` 로 쓴다 — `MFnSkinCluster.setWeights` 는 undo 기록에 남지 않아서. **Ctrl+Z 한 번**에 되돌아간다.
- 시험 `tests/test_transfer_vertex_index.py` **14 항목**(메시 전체 · undo 한 번 · Closest Point 와 다름 · 선택 버텍스 · 소프트 lerp · 버텍스 수 다름 ·
  소스 여럿 = 첫 번째 · skinCluster 없는 타겟 · 1:1 모드 · 창 콤보 · 버튼). transfer_classic_ui 12 · flood_ui 57 · tab_fit_ui 34 · move_ui 15 그대로 통과. **마야 GUI 확인 아직.**

## v01.49 (2026-11-26)

- **[UI] Weights > Flood — `Add Influence` 한 조인트가 리스트에서 선택된다.** 새로 붙인 조인트와 이미 바인드돼 있던
  조인트(둘 다 리스트에 붙는 것)를 리스트에서 골라 두고, 이전 리스트 선택은 지운다 → 이어서 `Flood` 하면 그 조인트만
  (버튼에 `N selected joint(s)`). 같은 이름 조인트도 풀패스로 구별. 조인트를 안 골랐으면 리스트 선택은 그대로.
  시험 `tests/test_flood_ui.py` 57/57. **마야 GUI 확인 아직.**

## v01.47 (2026-11-19)

- **[UI] Move · Smooth 탭 슬라이더도 보인다.** Flood(v01.45)와 같은 이유(테마에 `QSlider` 규칙이 없어 손잡이만 보임)로
  같은 공용 위젯 `JUN_mod_sliderStyle_qt_v01` 을 한 줄씩 붙였다 — Move 의 Smooth Steps · Blend, Smooth 의 슬라이더 3개.
  시험 `tests/test_flood_ui.py` 39 (테마를 입힌 창에서 탭마다 칠해짐 + 홈 픽셀). **마야 GUI 확인 아직.**

## v01.46 (2026-11-19)

- **[UI] Transfer 의 Target mode 를 바꿔도 라디오 버튼이 제자리에 있다.** 예전엔 Classic 을 고르면 맨 위 설명이 숨고 Classic 패널의 설명이
  버튼 아래에 생겨서 라디오 버튼 줄이 60px 올라갔다. 이제 설명은 **라디오 버튼 위 한 자리**에 늘 있고 모드에 따라 **글만** 바뀐다
  (두 글 모두 4줄, 높이는 큰 쪽으로 고정). 시험 `tests/test_transfer_classic_ui.py` 12 (세 모드에서 버튼 위치 같음 - 예전 코드는 실패 확인).
  **마야 GUI 확인 아직.**

## v01.45 (2026-11-19)

- **[UI] Flood 의 Options 슬라이더가 보인다.** 테마 qss 에 `QSlider` 규칙이 없어 어두운 배경에서 홈(groove)이 묻히고
  손잡이(세로 막대)만 보였다. 이제 값이 찬 쪽은 테마 초록, 나머지 홈은 초록 테두리, 손잡이는 밝게 그린다(비활성은 회색).
  새 공용 위젯 `Framework/qt/MOD_sliderStyle_qt_v01` (`JUN_mod_sliderStyle_qt_v01(self)` 한 줄, 테마 qss 에서 색을 읽는다)의 첫 적용.
  시험 `tests/test_flood_ui.py` 35 · `Framework/tests/test_slider_style.py` 12. **마야 GUI 확인 아직.**

## v01.44 (2026-11-19)

- **[UI] 리스트 이름을 아웃라이너처럼.** 씬에 같은 이름 노드가 있어도 리스트에 `A|dup` 대신 **`dup`** 이 보인다.
  같은 이름 줄은 **마우스를 올리면 전체 경로**(`|A|dup`) 툴팁으로 구별한다(리네임 · 리페어런트 뒤에도 지금 경로).
  리스트 **우클릭 `Show Names` → Outliner Name / Full Path** 로 바꾸고, 모든 리스트에 함께 적용 · 다음 실행에도 기억한다(기본 Outliner Name).
  Sort 는 보이는 이름 순, By Weight 의 이름 필터도 보이는 이름으로 거른다. **툴이 쓰는 이름(풀패스 · UUID)은 그대로**라 동작은 바뀌지 않는다.
  공용 TSL 의 새 옵션 `name_display` 를 리스트 11개에 켰다 — 이 툴이 첫 적용(나중에 전 툴). 시험 `tests/test_flood_ui.py` 33 ·
  `Framework/tests/test_tsl_name_display.py` 28. **마야 GUI 확인 아직.**

## v01.43 (2026-11-19)

- **[UI] `Weights > Classic` 하위 탭을 없애고 `Weights > Transfer` 로 옮겼다.** Transfer 의 `Target mode` 에 **`Classic`** 이 생겼고,
  고르면 예전 Classic 탭(Engine Kangaroo/Native · Transfer Mode · From/To 리스트 · `Joints to Joints (single mesh)` / `Meshes to Meshes`)이
  그 자리에 보이고 소스 전이 위젯(Source Meshes · Options · TRANSFER 버튼)은 숨는다. 위젯 · 핸들러 · 동작은 그대로.
  모드를 바꾸면 창 높이를 다시 맞춘다(공용 tabFit). Weights 하위 탭은 8 -> 7, 첫 페이지는 Transfer.
  시험 `tests/test_transfer_classic_ui.py` 9 (모드별 표시 · Native 두 버튼 실제 실행 · 창 높이). **마야 GUI 확인 아직.**

## v01.42 (2026-11-19)

- **[Flood] `Add Influence` 버튼** (Get Bound Joints 옆). Get Bound Joints 로 읽은 메시를 기억하고(리스트 위 `Mesh :` 에 표시),
  씬에서 고른 조인트를 그 메시 skinCluster 에 **웨이트 0** 인플루언스로 추가한 뒤 리스트에 붙인다 — 마야 `Skin > Add Influence` 와 같다.
  메시는 그때 선택돼 있지 않아도 된다. 이미 바인드된 조인트는 건너뛰고 `[Info]`. 같은 이름 조인트도 풀패스로. 한 번 = undo 한 스텝.
  시험 `test_flood_ui.py` 29. **마야 GUI 확인 아직.**

## v01.41 (2026-11-19)

- **[Flood] `Get Bound Joints` 버튼** (Joints 리스트 버튼 줄 맨 앞). 메시를 고르고 누르면 그 메시 skinCluster 에 바인드된
  조인트 전부로, 버텍스 · 엣지 · 페이스를 고르면 **그 버텍스에 웨이트가 있는 조인트만**으로 리스트를 교체한다.
  메시 여러 개면 합친다. 같은 이름 조인트는 `A|dup` 처럼 부분 경로로 담겨 구별된다. 시험 `test_flood_ui.py` 21. **마야 GUI 확인 아직.**

## v01.40 (2026-11-19)

- **[Feature] `Weights > Flood` 신규** — 리스트의 조인트(들)에 웨이트 채우기, Kangaroo `SkinCluster > Flood` 이식(플러그인 무의존).
  Replace/Add Closest · Replace/Add All · Scale All · Distribute, Value · Smooth Steps · Blend · Joint Lines · Joint Locks · Border Edges · 소프트 셀렉션.
- **[Fix vs Kangaroo] 같은 이름 조인트.** 원본은 인플루언스를 짧은 이름으로 다뤄 `More than one object matches name` 으로 죽는다 →
  조인트(UUID → 풀패스) · 인플루언스 열 · 최근접 계산 · 인플루언스 추가 · `skinParent` 를 전부 풀패스로.
- **[Fix vs Kangaroo]** Blend 가 Distribute 외에는 무시되던 것 · Scale All 이 `Value / 조인트 수` 를 곱하던 것.
- **[Move]** 같은 이름 대비 — 애매한 조인트 이름은 건너뛰고 알림, `skinParent` 는 풀패스 하나로 풀릴 때만. 결과 불변(회귀 45/45).
- 시험 `tests/test_weight_flood.py` 51 · `tests/test_flood_ui.py` 16. (자세한 내용은 `docs/A00275_skinTool_V01.md` Weights > Flood 절) **마야 GUI 확인 아직.**

## v01.39 (2026-11-05)

- **[UI] 트리 펼치기 규칙.** 화살표(더블클릭 · `→` 키)로 펼치면 **한 단계만** 보인다 — 접었다 다시 펼쳐도
  예전에 열어 둔 아래 단계가 한꺼번에 열리지 않는다. **Shift + 펼치기 = 아래 전부 펼침, Shift + 접기 = 아래 전부 접음**
  (`*` 키 = 아래 전부). 툴이 처음 펼쳐 보여 주는 동작은 그대로. 적용: Layer 탭 트리 · Lock 트리.
  공용 `JUN_mod_treeExpand_qt_v01` (`docs/Framework_MOD_treeExpand_qt.md`). **마야 GUI 확인 아직.**

## v01.38 (2026-10-29)

- **[UI] 탭마다 창 높이가 자동으로 맞춰진다.** 상위(카테고리) · 하위(기능) 어느 탭을 눌러도 창 높이가 **지금 보이는 페이지**에
  맞게 늘거나 줄어, 스크롤 없이 페이지 전체가 보인다(예전에는 710px 고정에 긴 페이지는 스크롤).
  - 공용 `Framework/qt/MOD_tabFit_qt_v01.JUN_mod_tabFit_qt_v01(self, self.tabs)` 한 줄 — 이 툴이 첫 적용. 안 보이는 페이지의
    세로 size policy 를 `Ignored` 로 두어 탭 위젯 sizeHint 가 현재 페이지만 따르게 하고, 탭 전환 다음 이벤트 루프에서 `resize`.
  - 페이지가 모니터 작업 영역보다 길면 화면 높이에서 멈추고 그 페이지만 스크롤된다. 창 아래가 화면 밖이면 위로 올린다.
  - 창을 손으로 줄이면 예전처럼 스크롤이 생긴다(최소 높이는 늘리지 않았다). 폭은 건드리지 않는다.
  - 검증: mayapy 오프스크린 — 하위 탭 12개 전부 창 높이 = 내용 높이(스크롤바 없음), 긴 → 짧은 탭 전환 때 줄어듦,
    화면 제한 경로, 손으로 줄인 뒤 스크롤. **마야 GUI 확인 아직.**

## v01.37 (2026-10-27)

- **[Feature] `Weights > Move` 신규** — 조인트 n 개(From) → k 개(To) 웨이트 이동, Kangaroo `SkinCluster > Move` 이식(플러그인 무의존).
  버텍스마다 최근접 To(뼈 선분) + 경계 스무딩 + Blend · 소프트 · Joint Locks · Border Edges, Respect selection.
  Smooth 의 공용 함수를 `core/skin_weights_common.py` 로 옮김. (자세한 내용은 `docs/A00275_skinTool_V01.md` Weights > Move 절)

## v01.36 (2026-10-16)

- **[Feature] `Weights > Classic` 의 Native 엔진이 선택 버텍스만 처리한다.** Kangaroo 엔진은 그대로.
  - `Joints to Joints (single mesh)` — 메시를 통째 선택하면 전체(예전), **버텍스 · 엣지 · 페이스를 선택하면 그 버텍스만**
    From 본 → To 본으로 옮긴다. 선택 버텍스만 읽고 써서 나머지는 손대지 않는다. 소프트 셀렉션이면 falloff 비율만큼만 옮긴다.
  - `Meshes to Meshes` — **To 메시에 버텍스를 고르면 그 버텍스만** 전이하고 To 의 skinCluster 는 지운 뒤 다시 바인드하지 않고 유지한다
    (From 본은 weight 0 으로 추가). 통째 선택한 To 는 전체 전이, 선택하지 않은 To 는 건너뛰고 로그에 `Skipped` 로 남긴다.
    어느 To 에도 컴포넌트 선택이 없으면 예전처럼 모든 쌍 전체 전이. 버텍스를 골랐지만 To 에 skinCluster 가 없으면 전체 전이로 바인드.
    `Transfer Mode` 의 surfaceAssociation 을 그대로 쓴다. 끝나면 원래 선택을 되돌린다.
  - 선택 파싱 · 부분 전이는 `Weights > Transfer` 와 같은 코드(`weight_transfer_manager.parse_target_selections` /
    `_transfer_one_native`, 후자에 `surface_association` 인자 추가 - Transfer 탭은 기본 closestPoint 그대로).
  - 검증(mayapy 2024) 20 항목: 버텍스/페이스/오브젝트 선택별 이동 범위 · 부분 전이 범위 · skinCluster 유지 · 미선택 쌍 건너뜀 ·
    오브젝트+버텍스 섞은 선택 · 선택 없음 = 예전 동작 · From 메시 버텍스만 선택 = 전체 모드 · 선택 복원. 마야 GUI · 소프트 셀렉션은 미확인.

## v01.35 (2026-09-29)

- **[Feature] `Select > By Weight` 의 Bound Joints 리스트에 조인트 이름 필터** (공용 `JUN_mod_filter_qt_v01`).
  - 리스트 바로 아래 `Filter` 칸 — 부분 일치 · 대소문자 무시 · 공백으로 나눈 여러 단어 AND. `Clear` 로 전부 보기.
  - 리스트 머리의 `Number` 가 `보이는 수 / 전체 수` 로 바뀐다.
  - `Check All` / `Uncheck All` / 고른 행 체크 전파는 **보이는 행에만** 걸린다.
  - **가려진 조인트의 체크는 그대로 유지되고 `Select Vertices` 에도 들어간다** — 필터로 찾아 체크하고 다른
    이름으로 또 찾아 체크하는 식으로 모으기 위해서다. 그런 조인트가 있으면 로그에 `[INFO]` 로 수를 알린다.
  - 메시를 다시 불러와도 입력한 필터가 새 목록에 바로 걸린다.
  - 검증(오프스크린 Qt, mayapy): 필터 중 Check All 이 보이는 행만 체크, 필터 해제 후 체크 유지, Number 표시.

## v01.34 (2026-09-28)

- **[Feature] `UPDATE BIND POSE` 가 진행률 팝업을 띄운다** (공용 `JUN_mod_progress_qt_v01`, Transfer 와 같은 창).
  - skinCluster 하나마다 7 단계가 차례로 보인다 — `Reading the skin` · `Measuring the skin for blendShape
    targets` · `Setting bind matrices` · `Baking the current shape` · `Re-baking locked normals` ·
    `Updating blendShape targets` · `Rebuilding the bindPose node`. 문구 앞에 skinCluster 이름이 붙는다.
  - 무거운 두 단계(스킨 측정 3 회 · 타겟 항목마다)는 **그 안에서도** 게이지가 오른다.
  - 코어는 위젯을 모른다 - `update_bind_pose(..., progress=None)` 콜백 하나만 받는다(없으면 예전 그대로).
  - 에러가 나도 팝업은 닫히고 로그로 남는다. 끝 줄에 걸린 시간(`in 0.9s`)이 붙는다.
  - 검증(mayapy 2024) 17 항목: 보고 값이 줄지 않고 100% 에서 끝남 · 단계 문구 · skinCluster 2 개 ·
    blendShape 없는 메시는 타겟 단계가 없음 · 콜백 없이도 동작 · 팝업이 떴다가 100 까지 차고 닫힘 ·
    걸린 시간 로그. 기존 25 항목 회귀 통과.

## v01.33 (2026-09-28)

- **[Feature] `Bind > Bind Pose` 에 `Update blendShape targets` (기본 켬, `Keep current shape` 전용).**
  스킨 **앞**에 있는 blendShape 의 타겟도 새 바인드 포즈에 맞게 돌린다.
  - 문제: 조인트를 **회전 · 스케일**한 뒤 갱신하면, 타겟이 만들던 이동량이 예전 방향 그대로 남아
    타겟을 켠 모양이 틀어졌다(실측: 이동량 0.54 짜리 타겟에서 오차 0.40~0.52, 이동만 했으면 0).
  - 원리: 스킨은 버텍스마다 아핀 변형 `f(p) = A p + t` 라 `f(orig + d) = f(orig) + A d`.
    **각 타겟 이동량 d 를 A d 로** 바꾸면 "그 포즈에서 타겟을 켠 모양" 과 같다.
    같은 웨이트를 입힌 타겟 메시를 같은 포즈로 변형한 것과 결과가 같다(실측 차이 0).
  - A 는 헤드 셰이프에 x / y / z 단위 오프셋을 넣어 스킨 출력 변화를 읽어 얻는다 -
    **타겟 수와 상관없이 스킨 평가 3 번**(19,740 버텍스 · 타겟 20 개 0.9 초).
  - **저장된 타겟**(타겟 메시를 지운 것)은 blendShape 노드 값을 다시 쓴다 - **in-between · 일부 버텍스만
    가진 타겟** 포함. **라이브 타겟**(메시가 연결된 것)은 **타겟 메시를 직접 고친다**(origin world 도).
  - blendShape envelope 를 잠깐 0 으로 내려 **중립에서** 잰다 - 이제 **갱신할 때 weight 가 켜져 있어도
    결과가 맞는다**(예전 "라이브 타겟 weight 가 0 이 아니면 상쇄" 경고의 원인도 사라졌다).
  - 스킨 **뒤** blendShape 는 건드리지 않는다(이미 변형 뒤에 더해진다). blendShape 와 스킨 사이에
    lattice · wrap · bend 같은 다른 디포머가 있으면 근사라고 경고한다. envelope 가 잠겨 있으면
    현재 weight 로 재고 경고한다.
  - 검증(mayapy 2024) 25항목: linear / DQ / blended · 타겟 3 개 + 갱신 시 weight 켜짐 · in-between ·
    일부 버텍스 · 라이브 origin local / world(옮긴 타겟) · 옵션 끄면 예전 동작 · 스킨 뒤 blendShape 불변 ·
    비선형 디포머 경고 · envelope 잠김 경고 · envelope 복원 · undo 한 번에 메시 · 타겟 메시 · bindPreMatrix ·
    헤드 pnts 원래 값 · UI(기본 켬, Snap 모드에서 비활성).

## v01.32 (2026-09-22)

- **[Feature] `Weights > Transfer` 에 `Target mode` — 소스와 타겟을 리스트로 1:1 짝짓는 모드.**
  기존 동작은 **그대로 기본값**(`Scene selection`)이고, 라디오로 모드를 바꾼다.
  - **`Target list (1:1)`** 을 고르면 `Source Meshes` **우측에 `Target Meshes` 리스트**가 생긴다.
    버튼을 누르면 `Source[i] -> Target[i]` 로 **행 순서대로** 전이된다.
  - **개수가 다르면 적은 쪽만큼** 돈다(요청 규칙). 몇 개만 돌았는지 로그에 적는다.
  - 메시가 아닌 항목(지워진 노드 등)은 **짝을 맺기 전에** 빠진다 - 그러지 않으면 그 뒤가
    한 칸씩 밀려 엉뚱한 메시에 전이된다.
  - 짝은 **메시 전체**가 대상이다(씬 선택을 보지 않는다). 부분 전이·소프트 falloff 가
    필요하면 `Scene selection` 모드를 쓴다 - 그래서 1:1 모드에서는 soft 체크가 꺼진다.
  - 소스에 skinCluster 가 없거나 자기 자신과 짝이 된 항목은 **사유와 함께 건너뛰고** 나머지는
    계속한다. 전체가 **한 번의 undo**.
  - Kangaroo 엔진도 같은 모드로 돈다(`transferSkinCluster(_pSelection=<타겟 이름>)` -
    kangaroo 가 문자열을 patch 로 바꿔 주므로 씬 선택을 건드리지 않는다).
- **[Feature] `TRANSFER` 버튼이 진행률 팝업을 띄운다** (공용 `JUN_mod_progress_qt_v01`).
  **메시 하나(짝 하나)가 끝날 때마다** 게이지가 오르고 지금 처리 중인 이름이 보인다 -
  `copySkinWeights` 는 메시 안쪽 진행을 주지 않으므로 그보다 잘게 알릴 방법이 없다.
  팝업은 예외가 나도 `finally` 에서 닫고, 뚫고 올라온 예외는 `[Error]` 로그로 남긴다
  (모달 창이 뜬 채 트레이스백만 나오면 멈춘 것으로 보인다). 끝나면 걸린 시간을 로그에.
- 검증: mayapy 2024 + 오프스크린 Qt **58항목 통과**.

## v01.31 (2026-09-22)

- **[Feature] `Weights > Smooth` 신규 — Kangaroo `SkinCluster > Smooth` 를 플러그인 없이 이식했다.**
  선택한 버텍스마다 `new = (자기 + 이웃들) / (1 + 이웃 수)` 를 `Iterations` 번 돌린다.
  **이웃은 선택 밖에 있어도 읽되 값은 바뀌지 않는다**(원본 규칙) — 선택 덩어리의 가장자리가
  튀지 않는 이유다. 한 iteration 안에서는 전부 옛 값으로 계산해(Jacobi) 버텍스 순서가
  결과를 바꾸지 않는다.
  - 옮긴 옵션(원본 인자와 1:1) : `Iterations`(`iIterations`) · `Blend`(`fBlend`) ·
    `Rigid`(`fRigid`) · `Keep Value One`(`bKeepValueOne`) · `Joint Locks` 4모드
    (`iJointLocks`) · `Border Edges` 3모드 + `Border Mask Steps`(`iBorderEdges` ·
    `iSmoothBorderMask`) · `Loop Curve`(`sLoopCurve`) · `SkinCluster`
    (`sChooseSkinCluster`) · 소프트 셀렉션 falloff.
  - **옮기지 않은 것** : `bBarycentricWeighted`(원본이 실험 중이라고 적어 둔 경로) ·
    `xDistanceMeshes` · `sSphereMasks` · `xClosestToCurve`(SkinCluster 탭 전체가 쓰는
    마스크로 Smooth 만의 것이 아니고, kangaroo 의 `kt_findClosestPoints` 명령을 쓴다).
  - **웨이트 쓰기는 구간 `setAttr`** — `MFnSkinCluster.setWeights` 는 undo 에 안 남는다.
    스무딩은 눌러 보고 Ctrl+Z 하는 기능이라 undo 가 없으면 못 쓴다. 바뀌는 버텍스만 쓴다.
  - numpy 가 있으면 numpy, 없으면 같은 식의 순수 파이썬 경로(두 경로 결과 일치를 테스트로 고정).
    14,641 버텍스 x 3 인플루언스 x 4 iteration = **0.4초**.
  - 검증: mayapy 2024 **코어 53항목 + UI 38항목 통과**.

## v01.30 (2026-09-21)

- **[Fix] Bind > Bind Pose — `Update Bind Pose` 가 마야를 내리던 것을 고쳤다.**
  v01.29 에서 넣은 **노멀 재굽기가 face-vertex 마다 컴포넌트 명령(`polyNormalPerVertex`)을
  쓰던 것**이 원인이다. 실측:

  | face-vertex 359,400 장 메시 하나 | v01.29 | v01.30 |
  |---|---|---|
  | 시간 | 6.3 초 | **1.8 초** |
  | 마야 메모리 | **+1.2 GB** | +114 MB |
  | 참조된 리그(89,700 face-vertex)의 레퍼런스 편집 | **+131,698** | **+145** |

  undo 레코드가 face-vertex 하나에 3 KB 넘게 붙는다. 캐릭터 한 벌이면 수 GB 다.
  **참조(reference)된 리그**는 더 나쁘다 — 마야가 참조 메시의 노멀 변경을 face-vertex 마다
  레퍼런스 편집으로 보존하므로 편집이 13만 개 생기고, 그 목록은 이후 모든 조작과 저장에서
  다시 훑인다.

- **수정 내용**
  - 쓰기를 **`MFnMesh.setVertexNormals` / `setFaceVertexNormals` 한두 번**으로. 한 버텍스의
    face-vertex 가 전부 같은 값이면 버텍스 단위로 써서 **공유된 노멀을 쪼개지 않는다**(28 -> 56 방지).
  - ★ **`cmds.dgdirty` 로 하류를 깨운다.** API 로 쓰면 노멀 분리가 **skinCluster 출력까지 가지
    않아** 출력이 옛 공유 구조를 들고 값이 이웃과 뒤섞인다(40 개 중 26 개가 틀렸다 — 실측).
  - ★ **undo 를 되살렸다.** 쓸 버텍스 범위(`vtx[a:b]`)에만 `polyNormalPerVertex -freezeNormal` 을
    **먼저 한 번** 걸어 노멀 값 스냅샷을 undo 큐에 남긴다(이미 잠긴 노멀에는 값이 안 바뀌는
    no-op). 그 뒤 API 로 쓰면 Ctrl+Z 가 옛 노멀을 통째로 복구한다(실측 1,560/1,560).
  - ★ **참조된 셰이프에는 쓰지 않는다.** 편집 폭발은 API 로 써도 같으므로, 개수를 적은
    경고를 남기고 건너뛴다 — "리그 파일에서 작업하거나 레퍼런스를 임포트하고 다시 실행".
  - 디포머 출력을 당기는 횟수를 v01.29 의 **4 회 -> 1 회**(v01.28 과 같음)로. 포인트와 노멀을
    같은 데이터에서 한 번에 읽고, 갱신 뒤 재확인은 헤드 셰이프만 본다.
  - ★ `getNormals()` 가 준 배열은 **그 메시 데이터가 살아 있는 동안만** 유효하다. 데이터를
    놓고 나면 뒤이은 `setAttr` 이 버퍼를 재활용해 **값이 이웃으로 밀린다** — 데이터를 함께
    붙들도록 고쳤다([[mplug-asmobject-lifetime]] 과 같은 뿌리).
- **[Add] `Keep locked vertex normals` 체크박스**(기본 ON). 끄면 노멀을 안 굽는다 —
  아주 무거운 메시에서 이 단계를 건너뛰고 싶을 때.
- **검증**(mayapy 2024): 잠김/안 잠김/부분 잠김(잠긴 개수 10/28 유지) · undo(위치 · 노멀 ·
  bindPreMatrix 전부 복귀) · `Snap mesh to rest` · blendShape 가 스킨 앞 · 평가 매니저 parallel +
  skinCluster 2개 · 359,400 face-vertex 시간/메모리 · 참조 리그 편집 수 · 오프스크린 UI.
  마야 GUI 에서는 아직 안 눌러 봄.

## v01.29 (2026-09-21)

- **[Fix] Bind > Bind Pose — `Update Bind Pose` 이 버텍스 노멀을 바꿔 버리던 것을 고쳤다.**
  조인트를 돌려 변형된 상태에서 `Keep current shape` 로 갱신하면 **위치는 그대로인데
  셰이딩만 바뀌던** 증상이다.
  - 원인: `skinCluster.deformUserNormals`(기본 ON)가 **잠긴(user) 노멀을 스킨 행렬로 같이
    회전**시킨다. `bindPreMatrix` 를 현재 포즈로 바꿔 스킨 변형이 항등이 되는 순간
    그 회전이 사라져 노멀이 Orig 셰이프의 rest 값으로 돌아간다(mayapy 확인).
  - 수정: 갱신 전 **스킨 출력의 face-vertex 노멀**을 잡아 둔 뒤, 갱신 후 값이 실제로
    달라진 **잠긴 노멀만** 체인 헤드(Orig) 셰이프에 다시 굽는다(`polyNormalPerVertex`,
    undo 가능 · face-vertex 6,400개에 0.05초). 쓰고 나서 되읽어 확인하고, 남아 있으면 경고.
  - 잠기지 않은 노멀은 위치에서 계산되므로 **건드리지 않는다** — 전부 써버리면 그 자리에서
    잠겨, 이후 디폼에도 노멀이 따라 돌지 않는 메시가 된다. `Snap mesh to rest shape` 모드는 무관.
- **[Add] Diagnose 에 `locked norms : N / M (deformUserNormals = ...)` 줄.** 잠긴 노멀이 몇 개인지,
  스킨이 그걸 돌리고 있는지 바로 보인다.
- **[Fix] 내부** — `MPlug.asMObject()` 로 얻은 메시 데이터를 지역 변수에만 두고 반환하던 곳을
  고쳤다. MObject 가 먼저 풀리면 **쓰레기 값을 읽을 수 있다**(실제로 겪음).

## v01.28 (2026-09-18)

- **[Change] Select > By Weight 의 다중 체크 처리를 Framework 공용 동작으로 옮겼다.** 이 탭이 들고 있던
  eventFilter · 체크 전파 코드(56줄)가 `Framework/qt/MOD_checkList_qt_v01` 의 원본이다. 조작은 같다
  (고른 행 체크박스 = 고른 행 전부, 선택 유지). 달라진 점: `Space` 도 고른 행 전부를 바꾸고,
  필터에 가려진 행은 바꾸지 않는다.

## v01.21 (2026-09-09)

**[Add] Falloff curve 에 탄젠트(Bezier) — 포인트 사이를 곡선으로.**

`Interpolation` 에 **Bezier** 가 생겼다. 고르면 포인트마다 탄젠트 핸들이 붙어 구간이 곡선이 되고,
핸들은 드래그로도 `Tangent` 줄의 **각도 / 길이** 숫자로도 조절한다. **`Break`** 로 좌우 핸들을
독립시키고(끄면 한 직선), **`Auto`** 로 자동 탄젠트로 되돌린다.

- 기존 보간(None/Linear/Smooth/Spline)은 탄젠트를 아예 보지 않으므로 **예전 커브는 그대로**다.
- `expand_bind()` 가 `curve_tangents=` 를 받아 바인드 계산에도 같은 곡선이 쓰인다 — 화면 모양과
  실제 웨이트가 어긋나지 않는다.
- 내부적으로 (포인트, 보간, 탄젠트) 를 **콜러블 하나**로 묶어 넘긴다(`_curve_fn`). 커브를 이루는
  값이 셋이 되면서 내부 함수마다 인자를 셋씩 나르던 것을 한 군데로 모았다.
- 공용 위젯([Framework_MOD_falloffCurve_qt](../../docs/Framework_MOD_falloffCurve_qt.md))의
  기능이라 `A00410_SecondaryMotion` 의 커브 팝업도 같이 얻었다.

**비용**: 베지어 평가는 x 로 t 를 되찾느라 이분법을 돈다 — 25,000회에 0.29s(linear 0.05s).
정점마다 부르는 Expand Bind 에서도 체감되지 않지만 다른 보간보다 6배쯤 비싸다.

## v01.20 (2026-09-09)

**[Add] Expand Bind 의 Falloff curve — 포인트 값을 숫자로 입력.**

커브의 포인트를 클릭해 고르면 `Point  [2 / 4]   X [0.250]   Y [0.900]` 줄에서 **가로축·세로축
값을 실수로 직접** 넣을 수 있다. 드래그로 못 맞추던 정확한 값(예: 반경 60% 지점에서 웨이트
비중 0.25)을 그대로 지정한다.

- 범위 규칙은 드래그와 같다 — 양 끝 포인트는 x 고정이라 X 칸이 꺼지고, 가운데는 이웃 사이로
  클램프된다(클램프된 값이 칸에 되돌아온다).
- 공용 위젯([Framework_MOD_falloffCurve_qt](../../docs/Framework_MOD_falloffCurve_qt.md))의
  기능이라 `A00410_SecondaryMotion` 의 커브 팝업도 같이 얻었다.

## v01.19 (2026-09-09)

**[Change] Falloff 커브 UI 를 Framework 공용 위젯으로 승격 — 기능/모양 변화 없음.**

`A00410_SecondaryMotion` 이 같은 커브 UI 를 필요로 해서(파라미터 배수 커브) 이 툴의 것을
공용으로 올렸다. Expand Bind 탭의 커브·Interpolation·Curve presets 는 **보이는 것도 하는 일도
그대로**다.

- `app/core/falloff.py` → **`Framework/core/falloff_curve.py`** (Qt·maya 비의존 모델)
- `app/ui/falloff_curve_widget.py` → **`Framework/qt/MOD_falloffCurve_qt_v01.py`**
- 커브 + `Interpolation` + `Curve presets` 세 줄을 공용 **패널** 하나
  (`JUN_mod_falloffCurvePanel_qt_v01`)로 바꿨다. **프리셋이 보간까지 바꾸므로 콤보를 맞춰 두던
  동기화**(`_sync_eb_interp_combo`)도 위젯이 맡는다 — 툴에서는 사라졌다.
- 문서: [Framework_MOD_falloffCurve_qt](../../docs/Framework_MOD_falloffCurve_qt.md)

검증(mayapy 헤드리스): 창 생성, 기본 커브 `[(0,1),(1,0)]`/`linear`, 프리셋이 보간과 콤보까지
바꾸는 것, `evaluate()` 가 공용 모델과 같은 값인 것 확인.

## v01.18 (2026-09-08)
**[Add] Weights > Copy Weights — `Blend` (0~1): 옮겨지는 웨이트가 목표에 얼마나 실릴지.**

`PASTE` 위에 `Blend` 스핀박스(0~1, 기본 **1.0**)를 두었다.

    새 웨이트 = (1 - Blend) x 원래 웨이트 + Blend x 소스 웨이트

- `1.0` 은 예전 그대로 — 소스 행이 목표 행을 **덮어쓴다**.
- `0.5` 면 **절반만** 실린다(목표가 원래 갖고 있던 웨이트를 절반 유지).
- `0.0` 이면 아무것도 바뀌지 않는다(로그로 알린다).
- **정규화가 깨지지 않는다.** 합이 1 인 두 행의 볼록결합은 다시 합이 1 이라, 둘 다 정규화돼
  있었다면 결과도 정규화돼 있다 — 그래서 `normalize=False` 를 그대로 둔다.
- **Blend 가 1 이면 목표의 원래 웨이트를 읽지 않는다.** 어차피 전부 덮어쓰므로 읽는 비용
  (버텍스 x 인플루언스)이 그대로 낭비다. 기본값 경로는 v01.17 과 **완전히 같은 값·같은 비용**.
- 범위 밖 값은 잘라 낸다(`clamp01`). 닿지 못한 버텍스를 손대지 않는 규칙은 그대로다.

## v01.17 (2026-09-07)
**[Add] Weights > Copy Weights 탭 — 같은 메시 안에서 버텍스 → 버텍스로 웨이트를 그대로 복사.**

복사할 버텍스를 골라 `Copy` 로 저장해 두고(리스트가 아니라 **개수 라벨**만 — 한 덩이가 수천 개인
것이 예사라 리스트를 만들면 창이 느려진다), 나중에 같은 메시의 다른 버텍스를 골라 `PASTE` 하면
그 웨이트가 실린다.

- **목표마다 가장 가까운 소스 버텍스 하나의 웨이트 행 전체를 통째로 베낀다.** 섞거나 보간하지
  않는다 — 인플루언스가 몇 개든, 행의 합이 1 이 아니든 소스와 **완전히 같은 값**이 나온다
  (`normalize=False`; 여기서 다시 정규화하면 그것은 이미 "그대로" 가 아니다).
- 최근접 기준은 **Expand Bind 의 Falloff mode 와 같은 세 가지** — `Surface (edge length)` /
  `Topology (edge count)` / `Volume (straight line)`. 같은 자리에서도 답이 갈린다: 열 간격이
  넓은 격자에서 Surface·Volume 은 가까운 쪽을, **Topology 는 홉 수가 적은 먼 쪽**을 고른다.
- **Surface / Topology 는 메시를 걸어간다** — 선택한 버텍스가 떨어진 조각에 있으면 소스에
  못 닿는다. 그런 버텍스는 **손대지 않고** 개수를 로그에 남기고, 하나도 못 닿으면 아무것도 쓰지
  않은 채 `Volume` 을 쓰라고 알린다(조용히 다른 모드로 넘어가지 않는다).
- 탐색 범위는 **메시 전체**다. Expand Bind 는 인접을 저장한 집합 안으로 가두지만(falloff 가
  영역 밖으로 새면 안 되니까), 여기서는 소스와 목표가 **떨어져 있는 것이 정상**이라 가두면
  아무 데도 못 간다.
- 인플루언스를 새로 넣지 않는다 — 소스와 목표가 **같은 skinCluster** 라 열 구성이 이미 같다.
  그래서 한 메시 안에서만 동작하고, 다른 메시를 고르면 어디서 복사했는지 적어서 거절한다.
- **★ volume 은 전수 비교를 하면 안 된다.** 목표마다 소스를 전부 재면 `목표 × 소스` 다 —
  22,500 정점에서 소스 5,000 / 목표 15,000 이 순수 파이썬으로 **약 20초**다. 소스를 균일 격자에
  담고 목표 주변 셀을 한 겹씩 넓혀 보되 "다음 겹의 가장 가까운 지점보다 이미 찾은 것이 더
  가깝다" 가 되면 멈춘다 — **근사가 아니라 전수 비교와 같은 답**이고(300 샘플 거리 차 `0.0e+00`)
  **1.00초**로 20배 빠르다. 소스가 64개 미만이면 격자 비용이 더 커서 그냥 전수 비교한다.
- `expand_bind_manager._dijkstra_multi` 를 **공개(`dijkstra_multi`)** 로 올려 재사용한다 —
  "여러 시작점에서 퍼뜨려 anchor 를 얻는다" 는 같은 계산이라 두 번 구현하지 않는다.
  Expand Bind 는 동작이 바뀌지 않은 것을 회귀로 확인했다.
- headless(mayapy 2024) **30항목** 검증(값 동일 · 세 모드 분기 · 떨어진 조각 · 격자 vs 전수 ·
  성능 · 방어) + Expand Bind 43항목 회귀.

## v01.16 (2026-09-07)
**[Add] Bind > Expand Bind — `Even distribution` 체크박스. 조인트 간격이나 밴드 폭이
자리마다 달라도 분배 모양이 같아지고, 조인트가 앉은 버텍스는 웨이트 1 이 된다.**

기존 반경 두 개(`Soft Select` / `Across width`)는 **씬 단위 절대 거리**라, 같은 커브를 써도
자리마다 결과가 달랐다. 체크박스 하나로 두 방향 모두 **거리 대신 자리(파라미터)** 로 잰다.

| 방향 | 무엇이 커브의 0~1 이 되나 | 해결되는 문제 |
|---|---|---|
| 루프를 **따라** | 이웃한 **두 조인트 사이 구간** 전체 | 간격이 비균일해도 분배가 같고, **조인트 버텍스는 웨이트 1**(다른 조인트 0) |
| 루프에서 **멀어지며** | 그 자리의 **밴드 폭**(루프 → 밴드 끝) | 좁은 줄과 넓은 줄의 분배가 **똑같아진다** |

**실측 (xy 격자, 조인트 간격 1.0/3.0 비균일, 열 폭 1.0/1.5/3.0).** Linear 커브, 열을 따라 `a → b → c`:

| | `vtx_*_a` | `vtx_*_b` | `vtx_*_c` |
|---|---|---|---|
| off — 폭 1.0 열 | 0.600 | 0.500 | 0.400 |
| off — 폭 3.0 열 | 1.000 | 0.500 | 0.000 |
| **on** — 폭 1.0 열 | **1.000** | **0.500** | **0.000** |
| **on** — 폭 3.0 열 | **1.000** | **0.500** | **0.000** |

끈 상태에서는 `jnt_01` 이 `vtx_02_a` 까지 **0.400** 을 가져갔다. 켜면 커브 값 그대로가 되어
**커브 가로축 왼쪽 = `vtx_*_a`, 오른쪽 = `vtx_*_c`** 로 읽힌다. **열린 루프 · 닫힌 루프 모두** 동일.

- **조인트 버텍스의 웨이트 1 은 커브 모양과 무관하게 못박는다.** 끝값이 1 인 커브(`Solid` 프리셋)
  에서는 정규화만으로 이웃 조인트가 딸려 오기 때문이다. 두 조인트가 같은 버텍스로 스냅했다면
  누구 것인지 정할 수 없으므로 손대지 않고 반반으로 둔다.
- **밴드 폭을 재려면 반경으로 자르면 안 된다** — 이 모드의 바깥 방향 탐색은 반경 없이 밴드 끝까지
  퍼뜨린 뒤 anchor 별 최대 거리로 정규화한다.
- 조인트 사이 분배는 **합이 1 이 되도록 미리 정규화**한다. 그래야 좌우 비대칭 커브
  (`Ease In`/`Ease Out`/`Spike`)에서도 조인트 사이가 덜 덮이지 않는다.
- 열린 루프에서 **조인트가 덮지 않는 양 끝**은 끝 조인트가 그대로 잡는다(감쇠시키면 그 구간이
  아무 조인트에도 안 잡힌다).
- **`Soft Select` · `Across width` · `Fit to Joints` 는 회색으로 꺼진다.** 계산에서 실제로 빠지므로
  값이 화면에 살아 있으면 안 된다. 반경 다섯 조합(`0.0001` ~ `1000`)의 결과가 **완전히 동일**한 것을
  실측했다. 로그에도 반경을 적지 않는다.
- 루프 없이 켜면 **조용히 무시하지 않고 거절한다** — '따라/바깥' 두 방향을 가를 기준이 없다.
- headless(mayapy) **43항목** 검증(요청 1·2, 대조군 회귀, 닫힌 루프 wrap, 반경 무영향,
  seed 스냅, 행 합, 방어).

## v01.15 (2026-08-24)
**[Change] 탭 재분류 — 평평한 상위 탭 7개를 `카테고리 3 → 기능 7` 의 2단 구조로.**
**상위 탭 = 카테고리, 하위 탭 = 기능** 하나로 통일했다
([계획서](../../docs/plans/A00275_skinTool_V01_tab_reorg_plan.md)).

| 상위 탭 | 뜻 | 하위 탭 |
|---|---|---|
| **Weights** | 이미 있는 웨이트를 다른 곳으로 옮긴다 | `Classic` · `Transfer` · `Migrate A -> B` |
| **Bind** | 바인드를 새로 만들거나 바인드 상태를 갱신한다 | `Bind Pose` · `Expand Bind` |
| **Edit** | 웨이트를 그대로 둔 채 리그를 고친다 (Edit 토글) | `Move Joints` · `Edit Mesh` |

**이동 매핑 — 빠지거나 합쳐지거나 이름이 바뀐 기능은 없다.**

| 기존 | 새 위치 |
|---|---|
| Classic | **Weights > Classic** |
| Transfer | **Weights > Transfer** |
| Migrate A -> B | **Weights > Migrate A -> B** |
| Bind Pose | **Bind > Bind Pose** |
| Expand Bind | **Bind > Expand Bind** |
| Move Joints | **Edit > Move Joints** |
| Edit Mesh | **Edit > Edit Mesh** |

- 상위 순서(Weights → Bind → Edit)는 **기존 왼→오 배치를 가장 적게 흔드는** 순서다.
- 분류는 **`CATEGORIES` 표 하나**가 정한다. 탭을 더할 때 그 표에만 줄을 넣는다.
  기존 `_build_*_tab()` 7개는 **이름도 내용도 바뀌지 않았다** — 묶기만 했다.
- **하위 페이지마다 스크롤 영역**을 씌웠다. 이전에는 창보다 긴 페이지(`Expand Bind` 는
  약 850px)가 그냥 잘렸다. 상위 카테고리 페이지에는 씌우지 않는다(이중 스크롤 방지).
- 하위 탭 바가 한 줄 늘어난 만큼 창 기본 높이를 **680 → 710** 으로.

**[Fix] 재분류가 조용히 깨뜨릴 뻔한 것 — 편집 탭의 씬 상태 재조회**
`_on_tab_changed` 는 **상위 탭 인덱스**로 갈라지고 있었다(`index == self.je_tab_index`).
중첩하면 그 인덱스가 카테고리 인덱스가 되어 영영 일치하지 않고, 그러면 **에러 하나 없이**
`Move Joints` · `Edit Mesh` 가 씬을 다시 읽지 않는다 — 툴을 껐다 켰을 때 편집 중이던 대상을
못 되찾는, 두 탭의 핵심 약속이 깨지는 자리다. 인덱스 비교를 버리고 **위젯 동일성**(상위) +
**`EDIT_PAGES` 순서와 묶인 상수**(하위)로 판단하도록 고쳤고, 상위·하위 두 `currentChanged` 를
같은 슬롯에 연결했다.

- 검증: UI 스모크 **25 → 52항목**(상위/하위 라벨·툴팁·스크롤 래핑·이중 스크롤 없음, 탭마다
  대표 위젯 12개가 스크롤 래핑 뒤에도 접근되는지, **다른 카테고리에 갔다 돌아오기 / 하위 탭만
  전환 / Edit 밖에서는 조회하지 않기** 4종 회귀) + 코어 51항목 그대로 통과.
- 실측: 하위 탭 바 폭 최대 246px(창 620 에 여유), `find_editing_in_scene()` 은 메시 5,000개
  씬에서 205ms — `Edit > Edit Mesh` 가 보이고 대상이 비어 있을 때만 돌므로 그대로 둔다.

## v01.14 (2026-08-24)
**[Add] `Edit Mesh` 탭 — 웨이트를 하나도 건드리지 않고 바인드된 메시를 수정한다.**
Move Joints 와 같은 **Edit 토글** 방식이다. 대상 메시를 고르고 `Load Selection` → `EDIT MESH`
(켜지면 버튼이 빨갛게) → 버텍스/엣지/페이스를 옮기거나 **메시 자체를 옮긴 뒤** → 다시 눌러 확정.
`weightList` 를 읽지도 쓰지도 않으므로 **버텍스별 웨이트 동일성은 정의상 보장**된다.

- **편집 중** : skinCluster `envelope` 를 0 으로 내려 **rest 셰이프**를 보여 주고, 스킨이 잠가 둔
  메시 트랜스폼 t/r/s 9개를 풀어 준다. 그래서 화면에서 끄는 대로 1:1 로 움직인다.
  (리그가 포즈 중이면 rest 로 점프하므로 그 사실을 로그로 알린다.)
- **확정** : 편집 결과를 새 rest 상태로 굳히고 envelope·잠금을 되돌린다.
- **Cancel Edit** : 버텍스 tweak · 트랜스폼 값 · envelope · 잠금을 편집 시작 시점으로 되돌린다.
- 편집 상태는 UI 가 아니라 **씬(메시 셰이프의 `JUN_meshEdit` 어트리뷰트)** 에 있다. 툴을 껐다 켜도,
  씬을 저장했다 열어도 탭을 열면 되찾는다.

**실측으로 잡은 함정 (Maya 2024 mayapy):**
- **뷰포트 버텍스 편집은 `<shape>.pnts` 로 들어가고 그건 스킨 *뒤*에 더해진다.** 두 포즈에서 재
  보면 오프셋이 월드 기준으로 똑같다 — 조인트를 돌려도 따라오지 않는 **상수 오프셋**이다.
  그대로 두면 "고친 메시" 가 아니라 "화면에만 맞는 메시" 가 되므로, 확정할 때 그 델타를
  **체인 헤드(Orig)로 옮기고** 셰이프 tweak 은 원래대로 되돌린다(같은 편집이 헤드에 있으면
  포즈에 따라 제대로 회전한다 — 실측). 체인 앞쪽 `tweak` 노드에 떨어진 편집은 이미 스킨 입력이라
  옮길 것이 없다. 두 경우를 모두 처리한다.
- **skinCluster 는 메시 트랜스폼 t/r/s 를 잠근다.** 안 풀면 "메시 자체의 이동" 이 `The attribute
  'box.translateX' is locked` 로 막힌다. 편집 시작 시점의 잠금 상태를 기억했다가 확정 때 되돌린다.
- **메시 자체를 옮기면 `skinCluster.geomMatrix` 를 따라 갱신해야 한다** (`geomMatrix' = geomMatrix
  * G0^-1 * G1`). 안 하면 옛 자리 기준으로 계산된 변형이 새 자리에 얹혀 어긋난다. 갱신하면
  **처음부터 그 자리에서 바인드한 리그와 결과가 완전히 같다**(실측 오차 0).
- 옮기는 과정에서 형상이 변하지 않았는지 **스스로 검사**해 어긋나면 그 크기를 로그에 적는다
  (헤드와 스킨 사이 디포머가 델타를 그대로 통과시키지 않는 경우).
- 검증: mayapy 헤드리스 코어 51항목(바인드/포즈 상태, 메시 이동 골든 비교, blendShape 체인,
  앞쪽 tweak 노드, Cancel, undo, 다중 메시, 가드) + UI 스모크 25항목 통과.

## v01.12 (2026-08-12)
- **[Fix] 한 트랜스폼에 메시 셰이프가 여럿일 때 엉뚱한 셰이프를 잡던 문제** — `MDagPath.extendToShape()`
  는 **첫 번째 non-intermediate 셰이프**를 고를 뿐이라, blendShape 타겟 셰이프를 같은 트랜스폼에 정리해
  둔 리그·머지/임포트 잔재 씬에서 원하는 셰이프가 아닌 것이 나왔다. 웨이트 API 에 넘기면
  `(kInvalidParameter): Object is incompatible with this method` 로 죽고, 지오메트리 읽기/쓰기는
  **조용히 다른 셰이프**를 만졌다.
- 공용 헬퍼 **`Framework.core.maya_shape`** 로 통일했다 — 셰이프를 추측하지 않고 **디포머가 실제로
  변형하는 셰이프**(`cmds.deformer -q -g`)로 확정한다.
- Transfer / Migrate / Expand Bind 의 웨이트 IO 경로가 모두 이 헬퍼를 쓴다. `copySkinWeights` 에는
  **셰이프를 선택**해 넘긴다(트랜스폼을 넘기면 셰이프가 여럿일 때 `-destinationSkin` 을 요구하며 실패).

## v01.11 (2026-08-12)
**[Fix] Expand Bind 에서 `(kInvalidParameter): Object is incompatible with this method`**
— 한 트랜스폼 아래 **메시 셰이프가 여럿**인 리그(blendShape 타겟 셰이프를 같은 트랜스폼에 정리해 둔
경우, 머지/임포트 잔재 등)에서 바인드가 죽던 문제.

- **원인**: 셰이프를 `MDagPath.extendToShape()` 로 잡았다. 이 함수는 **첫 번째 non-intermediate
  셰이프**를 고를 뿐이라, 스킨이 걸린 셰이프가 첫 번째가 아니면 **엉뚱한 셰이프 경로**가 나온다.
  그 경로로 `MFnSkinCluster.getWeights` 를 부르면 마야가 위 에러로 죽는다(실측 재현).
- **해결**: `shape_of()` 를 두어 **skinCluster 가 실제로 변형하는 셰이프**(`skinCluster -q -geometry`)를
  고른다. 스킨이 없으면 non-intermediate 메시 셰이프 중 첫 번째. 좌표/인접/컴포넌트/웨이트 IO 가 전부
  **같은 셰이프 경로**를 쓴다.
- **[Fix] 같은 상황에서 버텍스 수를 못 세던 문제** — 셰이프가 여럿인 트랜스폼에 `polyEvaluate` 를 걸면
  정수가 아니라 요약 **문자열**이 돌아와 뒤에서 `TypeError` 로 터진다. `vertex_count()` 가 항상 셰이프
  기준으로 센다.
- **[Add] 방어** — 웨이트를 읽기 전에 그 skinCluster 가 이 셰이프를 정말 변형하는지 확인하고, 아니면
  **무엇이 어긋났는지 적힌 에러**를 낸다(원시 API 에러 대신).
- **[Change] 저장 시 셰이프 보존** — 버텍스를 저장할 때 컴포넌트가 셰이프 이름으로 오면(셰이프가 여럿일
  때 마야가 그렇게 준다) **그 셰이프를** 기억한다. 어느 셰이프의 버텍스인지가 곧 어디에 바인드할지다.
- **[Change] 새 skinCluster 도 셰이프에 건다** — 트랜스폼 이름으로 넘기면 마야가 엉뚱한 셰이프에 바인드할
  수 있다.
- 검증: 셰이프 해석 회귀 15항목 신규(blendShape 앞/뒤, 여분 셰이프가 첫 번째/마지막, 셰이프 직접 입력,
  스킨 없는 다중 셰이프, 어긋난 skinCluster 가드) + 기존 코어 44 · 루프 24 · UI 33 회귀 통과.

## v01.10 (2026-08-12)
**Expand Bind 에 엣지 루프 입력 추가** — 조인트가 앉아 있는 루프를 같이 저장하면 조인트 분배와
루프 바깥 감쇠가 분리되어, 밴드(여러 줄) 어디서나 루프와 같은 비율이 유지된다.

- **[Add] `Store Edge Loop from Selection`** (+ `Select` / `Clear`) — 엣지 루프를 골라도 되고 그
  버텍스를 골라도 된다. 한 줄로 이어지지 않으면(갈래·끊김) 이유를 붙여 거절한다.
  열린 루프 / 닫힌 루프를 자동 판별하고, 닫힌 루프는 **양쪽으로 감아 도는 짧은 거리**로 잰다.
- **[Add] `Across width`** — 루프에서 **멀어지는 방향**의 반경(0 = Soft Select 값과 동일).
  이 방향은 **비율을 바꾸지 않고 amount 만** 줄인다.
- **[Change] `Fit to Joints`** 가 루프가 있으면 **루프 위 간격**으로 잰다(밴드를 가로지르는 지름길에
  속지 않는다).
- **왜 필요했나** — 루프 없이 영역 전체를 한 거리로 재면, 루프에서 멀어질수록 "바깥으로 나간 거리" 가
  반경을 잡아먹어 **먼 조인트의 falloff 가 먼저 0** 이 된다. 그러면 비율이 부드럽게 섞이지 않고
  딱딱하게 갈라진다(격자 11x7 실측, 조인트 2개 · 반경 10):

  | | col 0 | 1 | 2 | 3 | 4 | 5 |
  |---|---|---|---|---|---|---|
  | 루프 줄 | 1.000 | 0.900 | 0.800 | 0.700 | 0.600 | 0.500 |
  | 루프+3 줄 (루프 없이) | 1.000 | 1.000 | 1.000 | **1.000** | 0.750 | 0.500 |
  | 루프+3 줄 (루프 입력) | 1.000 | 0.900 | 0.800 | 0.700 | 0.600 | 0.500 |

- **구현** — 루프 전체를 시작점으로 하는 **다중 소스 Dijkstra 한 번**으로 버텍스마다 "루프에서 떨어진
  거리 + 가장 가까운 루프 버텍스(anchor)" 를 얻고, 조인트 비율은 **anchor 의 루프 호 거리**로만 낸다.
  루프 버텍스가 저장 집합에 빠져 있으면 대상에 끼워 넣고 몇 개인지 보고한다.
- 검증: 루프 전용 24항목 추가(정렬/열림·닫힘 판별/갈래·끊김 거절/밴드 7줄 비율 유지/across 감쇠/
  감아 도는 분배/Fit) + 기존 코어 44 · UI 33항목 회귀 통과.

## v01.09 (2026-08-12)
**Expand Bind 탭 추가** — Kangaroo `SkinCluster > ClosestExpand` 를 대신하는 바인드.
입술·눈처럼 원을 그리는 엣지 루프 위의 조인트들에 바인드할 때 **조인트 사이 웨이트가
엣지 길이에 비례해 고르게** 깔린다.

- **[Add] 저장식 입력** — `Store Vertices from Selection`(엣지/페이스는 버텍스로 변환) +
  조인트 리스트(`Store Joints from Selection`). 버텍스 집합은 **리스트 위젯으로 펼치지 않는다** —
  입술 한 덩이가 수천 개라 리스트가 창을 느리게 만든다. 요약 라벨 + `Select` / `Clear` 로 다룬다.
  선택 복구는 연속 id 를 `vtx[a:b]` 로 묶어 던진다.
- **[Add] Falloff mode** — `Surface (edge length)` 측지 거리(Dijkstra, 기본) /
  `Topology (edge count)` 홉 수 / `Volume (straight line)` 직선 거리. 세 모드 모두 **조인트에
  가장 가까운 버텍스에서부터** 잰다. 탐색은 **저장된 집합 안으로 제한**해 falloff 가 영역 밖으로
  새지 않는다(입술 안/바깥이 붙어버리는 사고 방지).
- **[Add] Falloff curve 위젯** — 마야 Soft Select 의 커브 편집(ref/ref_01.png)을 PySide 로 재현.
  포인트 드래그/더블클릭 추가/우클릭 삭제, `Interpolation`(None/Linear/Smooth/Spline),
  프리셋 6종. 계산과 그리기가 **같은 함수**(`core/falloff.py`)를 쓴다.
- **[Add] Soft Select 반경** + `Fit to Joints` — 각 조인트의 falloff 가 이웃 조인트에 꼭 닿는
  반경을 재서 넣어 준다(현재 falloff mode 척도로).
- **[Add] Blend** — 이미 **다른** 인플루언스를 가진 버텍스에서 이 조인트들이 가져갈 최대 총량.
  실제로는 `Blend × coverage` 만큼 가져가고 나머지는 기존 인플루언스가 비율대로 유지한다
  (coverage = `min(1, 조인트별 커브값 합)` → 조인트 사이는 1, 바깥으로 갈수록 감소).
  다른 인플루언스가 없는 버텍스는 Blend 와 무관하게 1.
- **왜 Kangaroo 가 고르지 않았나** — ClosestExpand 는 조인트 사이를 **토폴로지 등간격**으로 섞고
  바깥은 **루프 개수**로 감쇠시킨다(실제 엣지 길이를 보지 않는다). 엣지 간격이 조금만 불규칙해도
  웨이트가 한쪽으로 쏠린다. 이 탭은 **거리/반경 → 커브 → 조인트 간 정규화** 라, 선형 커브면
  두 조인트 사이가 정확히 `d2/(d1+d2)` 가 된다.
- 검증(mayapy 2024): 코어 44항목 + UI 28항목. 반지름 12 링(24분할)에 조인트 4개 →
  `1.0 / 0.833 / 0.667 / 0.5 / 0.333 / 0.167 / 0` 균등 램프, 루프가 0번 정점을 넘어 이어지는 것까지 확인.
  성능 25,921 버텍스 / 조인트 20개 = **0.60s**(순수 파이썬, numpy 무의존).

## v01.07 (2026-07-24)
Transfer 탭 소프트 셀렉션 관련 버그 수정(컴바인 메시 + Volume falloff).

- **[Fix] `(kInvalidParameter): Object is incompatible with this method` 에러** — 소프트 셀렉션으로
  전이 범위를 잡고 Transfer 하면 나던 에러.
  - `_soft_weights` 가 리치 셀렉션 컴포넌트를 **문자열 경로**로 비교해 combine/rename 메시에서
    매칭이 틀어졌다(리치 셀렉션은 **셰이프 DAG** 를 준다). 이제 컴포넌트의 **셰이프 MObject 노드**와
    대상 셰이프 노드를 직접 비교하고(`_shape_node`), 컴포넌트 접근을 try/except 로 감싼다. 범위를
    벗어난 버텍스 id 도 걸러낸다(방어).
- **[Fix] 방치하고 싶은 부위까지 전이되던 문제** — 여러 조각이 하나로 **combine 된 메시**에서 소프트
  셀렉션 **Volume** falloff 가 붙어 있지 않은 **근접 shell** 까지 범위로 잡아 함께 전이됐다.
  - 이제 소프트 셀렉션을 **하드 선택이 속한 연결 shell(island)로 제한**한다(`_connected_island`).
    떨어진 근접 shell 은 전이 대상에서 제외 → **방치**된다. island 계산은 `MFnMesh.getVertices()`
    **한 번의 벌크 호출**로 면-버텍스 인접을 만들고 파이썬 BFS 로 확장한다(버텍스별 반복 없음 → 빠름).
- **[Change] 부분 전이 방식(빠른 벌크 마스킹)** — 대상 메시에 copySkinWeights(전체) 한 뒤, 선택 전/후
  웨이트를 **maya.api 벌크 read** 로 읽어 선택 버텍스는 `before + (after-before)*f`(f=falloff) 로
  블렌드하고 미선택은 `before` 로 되돌려 **한 번의 벌크 `setWeights`** 로 쓴다. 대용량 메시에서도 빠르다
  (3.1k 버텍스 combine 메시에서 island 0.007s + 전이 0.055s 측정).

## v01.06 (2026-07-23)
- **[Fix] Transfer 탭이 선택한 여러 대상 메시 중 하나에만 전이되던 문제** — 이제 **선택한 모든 메시**에
  전이한다.
  - 원인: 대상 파싱(`parse_target_selection`)이 선택에서 **첫 메시 하나만** 반환했다.
  - 해결: `parse_target_selections`(복수) — 선택을 **대상 메시별로 그룹핑**해, 통째 선택된 메시는 각각
    전체 전이, 버텍스가 선택된 메시는 그 메시만 부분 전이(소프트 falloff 는 메시별). Native 는 대상마다
    copySkinWeights+마스킹을 돌리고 **전체를 한 undo 로** 묶는다. Kangaroo 는 `_pSelection=None` 이
    이미 선택 전체를 처리한다.
  - 소스로 쓰인 메시가 선택에 섞여 있으면 대상에서 제외한다. 이때 **풀 패스로 정규화해 비교**한다
    (TSL 숏네임 vs `ls -l` 풀 패스가 달라 소스를 못 걸러 자기 자신에 전이하려다 실패하던 것도 함께 수정).

## v01.05 (2026-07-23)
- **[Add] Transfer 탭에도 Engine(Kangaroo / Native) 선택** — Classic·Migrate 탭처럼 골라 쓴다.
  - **Native**(기본) — `weight_transfer_manager`(v01.04). 선택 버텍스·소프트 falloff 지원.
  - **Kangaroo** — `transferSkinCluster`(sFrom=소스들, `_pSelection=None`=현재 선택 타겟,
    iMode=Closest Point). 컴포넌트/부분 전이는 Kangaroo 로직을 따른다. 타겟에 skinCluster 가
    없으면 새로 만들고(`bAutoCreateNewSkinCluster`), 있으면 기존 것을 쓴다.
  - Kangaroo 를 고르면 **soft falloff 옵션은 Native 전용**이라 UI 에서 비활성된다.
  - 라우팅은 headless 로 확인(모듈이 있어도 플러그인 런타임 미초기화면 crash 없이 `[Error]` 반환;
    실제 Maya 에서 Kangaroo Builder 로드 시 동작).

## v01.04 (2026-07-23)
- **[Add] Classic 탭에 Engine(Kangaroo / Native) 선택** — 예전엔 Classic 의 두 버튼이 Kangaroo
  전용이었다. 이제 Migrate 탭처럼 **Native**(플러그인 무의존)를 골라 쓸 수 있다.
  - `Joints to Joints` native = 선택 메시 skinCluster 에서 From 본 컬럼을 To 본 컬럼으로 이동(maya.api).
  - `Meshes to Meshes` native = rebind + `cmds.copySkinWeights`(closestPoint).
- **[Add] Transfer 탭 신설** — Kangaroo 의 *SkinCluster > Transfer* 를 흉내낸 기능이되 **Kangaroo 없이**
  동작한다. **여러 소스 메시 → 현재 선택한 하나의 메시**로 웨이트를 전이한다(`copySkinWeights`
  closestPoint; 소스가 여럿이면 버텍스별 최근접 소스 자동 선택).
  - **선택 버텍스에만 전이**(필수) — 타겟의 버텍스를 선택하면 그 버텍스만 바뀌고 나머지는 원본 유지.
  - **소프트 셀렉션 falloff 반영** — 소프트 셀렉션이 켜져 있으면 falloff 비율로 before~after 를 블렌드.
  - Mode 는 Closest Point 고정(요구대로 단순화). 구현은 `app/core/weight_transfer_manager.py`.
  - 구현 메모(mayapy 검증): `copySkinWeights` 는 컴포넌트 제한을 지원하지 않아 항상 메시 전체에
    적용된다. 그래서 전체 전이 결과(after)와 원본(before)을 bulk 로 읽어, 선택 버텍스만 falloff
    로 lerp 하고 나머지는 before 로 되돌린 뒤 bulk `setWeights` 로 마스킹한다. 버텍스 선택이
    없으면 전체 전이 결과를 그대로 둔다(undo 깔끔). 다중 소스는 selection-based copySkinWeights 가
    **버텍스별 최근접 소스**를 사용함을 확인해 그대로 활용.

## v01.03 (2026-07-20)
실제 리그(`CHN_Face`, 22,644 verts)의 Diagnose 결과로 원인이 확정된 뒤의 후속 조치.

- **원인 확정** — `shape NOT kept` 은 **`groupParts` 13개가 연속으로 이어진 체인**에서 발생했다.
  `face_BS`(blendShape) → `groupParts246` … `groupParts235` → `CHN_FaceShapeOrig`.
  v01.02 이전에는 첫 `groupParts` 에서 워크가 멈춰 입력 셰이프를 못 찾았다.
  v01.02 의 `inputGeometry` 스칼라 처리로 해결된 것이 실측으로 확인됨.
- **[Add] 라이브 blendShape 타겟 경고에 실제 weight 값을 표시** — 어느 타겟이 얼마인지 보여준다.
  상쇄량이 **weight 에 정비례**함을 실측했기 때문이다(weight 0.25/0.5/0.75/1.0 →
  오차 0.103/0.220/0.352/0.498). 부분 weight 에서는 **조용히 조금만 틀린** 결과가 나오므로
  값을 봐야 심각도를 판단할 수 있다.
- **[Fix] Diagnose 의 체인 출력 깊이 상한 16 → 64** — 실제 리그가 14 단계를 썼다.
  상한이 낮으면 리포트가 잘려 원인을 못 본다.

## v01.02 (2026-07-20)
`shape NOT kept` 이 왜 났는지 알 수 없다는 피드백에 대한 대응. **원인을 스스로 말하게** 만들었다.

- **[Add] 요약 줄에 이유를 함께 출력** — `shape NOT kept: <이유>` 형태.
  이제 로그에서 경고 줄을 따로 찾아 짝지을 필요가 없다. 가능한 이유:
  - `input geometry is nurbsSurface ...` — 폴리곤 메시가 아님 → **Snap 모드로 실행**
  - `could not resolve the input (Orig) shape from the deformer chain` — 히스토리 체인이 특이함
  - `input shape ... has a different vertex count (N vs M)` — 입력 셰이프 버텍스 수 불일치
  - `skin input/output vertex counts differ` — 스킨 입출력 버텍스 수 불일치
- **[Add] Diagnose 버튼** (Bind Pose 탭) — 씬을 건드리지 않는 **읽기 전용 진단**.
  지오/인덱스/인플루언스 수 + **디포머 체인을 실제 연결 그대로** 한 줄씩 출력해, 어느 단계에서
  막혔는지 바로 보인다. `shape NOT kept` 이 뜨면 이 버튼을 눌러 확인한다.
- **[Add] 입력 셰이프 fallback** — 체인 워크가 실패하면 같은 트랜스폼 아래에서
  **버텍스 수가 같은 intermediate 셰이프**를 찾아 재시도한다(수가 다르면 고르지 않으므로
  엉뚱한 셰이프에 굽지 않는다). 성공하면 `[Info] ... resolved by fallback` 로 알린다.
- **[Fix] 체인 워크가 `groupParts` / `tweak` 등에서 끊기던 문제** — 디포머는
  `input[i].inputGeometry` 를, groupParts 류는 `inputGeometry` 스칼라를 쓴다. 후자를 처리하지
  못해 체인을 끝까지 못 올라갔다. 또 `outputGeometry` 가 배열이 아닌 노드에 대고
  `getAttr(node.input, mi=True)` 를 불러 예외가 나던 경로도 함께 수정.
- **[Fix] 입력 셰이프와 스킨 입력의 버텍스 수를 굽기 전에 검사** — 다르면 굽지 않고 이유를 알린다
  (예전엔 그대로 진행해 어긋난 결과가 나올 수 있었다).

## v01.01 (2026-07-20)
실제 리그에서 보고된 3건 수정. 셋 다 단순 테스트 씬에서는 우연히 통과하던 것들이다.

- **[Fix] 더블 트랜스폼** — 다리를 45도 돌리고 Update Bind Pose 하면 90도 돌아간 것처럼 어긋나던 문제.
  `bindPreMatrix` 인덱스를 `enumerate(skinCluster -q -inf)` 로 매긴 게 원인이었다. 인플루언스 목록의
  **순서는 `matrix[]` 논리 인덱스와 다를 수 있고**(인플루언스를 뺐다 넣은 리그는 `[0,1,3,4,5,6]` 처럼
  성겨진다), 그래서 **엉뚱한 조인트 슬롯에 행렬이 들어갔다.**
  이제 `matrix[i]` 연결에서 `{논리 인덱스: 인플루언스}` 매핑을 읽는다(`_influence_index_map`).
- **[Fix] `(kInvalidParameter): Object is incompatible with this method`** — 두 가지 원인을 모두 처리.
  - `input[0]` / `outputGeometry[0]` 인덱스 하드코딩 → 대상 shape 으로 이어지는 실제 논리 인덱스를
    찾아 쓴다(`_geometry_index`). 한 디포머가 여러 지오를 변형할 때 터지던 경로.
  - 지오가 폴리곤 메시가 아닐 때(nurbsSurface/curve/lattice) → 예외로 죽지 않고,
    **"`Snap mesh to rest shape` 로 실행하라"** 는 안내를 로그에 남긴다(그 모드는 지오 타입과 무관하게 동작).
- **[Fix] `bindPoseXXX` 노드가 매번 새로 생기던 문제** — 재생성 시 **원래 노드 이름을 물려준다.**
  루트가 여러 개면 한 포즈에 함께 저장한다.
- **[Add]** `bindPreMatrix` 가 잠기거나 연결된 인플루언스는 건너뛰고 **어떤 조인트가 빠졌는지 로그로 안내**.
- **[Add]** `Keep current shape` 를 요청했지만 굽지 못한 경우 결과 요약에
  `bind matrices only - shape NOT kept` 로 정확히 보고한다(예전엔 그래도 "shape kept" 라고 표시했다).

## v01.00 (2026-07-20)
- 최초 버전. **스킨 관련 범용 툴**로, `A00270_skinMigrate` 의 기능을 그대로 담고 **Bind Pose 탭**을 추가했다.
  (`A00270_skinMigrate` 는 그대로 유지된다.)
- **Tab 1 "Classic"** / **Tab 2 "Migrate A -> B"** — `A00270_skinMigrate` v01.01 기능 이식.
  core `SkinMigrateManager` 는 로직 변경 없이 그대로 사용한다.
- **Tab 3 "Bind Pose" (신규)** — 조인트를 이동·회전한 **현재 상태를 새 바인드 포즈로** 만든다.
  이후 마야의 **Go to Bind Pose** 가 이 상태로 돌아온다.
  - **Keep current shape**(기본) — 지금 보이는 변형된 형상이 그대로 새 rest 가 된다. 메시가 눈에 띄게
    움직이지 않는다.
  - **Snap mesh to rest shape** — bindPreMatrix 만 갱신. 변형이 풀려 메시가 원래 형상으로 돌아간다
    (Move Skinned Joints Tool 로 조인트를 옮긴 것과 같은 결과).
  - **Rebuild bindPose node**(기본 ON) — dagPose 노드를 다시 만들고 `skinCluster.bindPose` 에 재연결.
  - 대상은 **메시를 골라도 되고 조인트를 골라도** 된다. 여러 skinCluster 동시 처리, 전체가 단일 undo.
  - **blendShape 등 다른 히스토리가 있어도 동작**한다(스킨 앞/뒤 무관, 히스토리 보존).
- 아이콘: `icon/A00275_skinTool_V01.png` — 스킨된 표면 안의 조인트 체인 + 갱신 화살표.

### 구현 메모 (mayapy 로 검증한 함정)
- 마야에는 이 동작을 하는 단일 기능이 **없다**:
  `skinCluster -e -recacheBindMatrices` 는 `bindPreMatrix` 를 **전혀 바꾸지 않고**,
  `dagPose -reset` 은 **bindPose 를 갱신하지 못한다**(Go to Bind Pose 가 옛 포즈로 감).
- 그래서 ① `bindPreMatrix[i] = 인플루언스의 현재 worldInverseMatrix`
  ② (Keep 모드) `skinCluster 출력 - 입력` 델타를 **체인 헤드 셰이프**에 굽기
  ③ bindPose 노드 재생성 + 재연결 — 3단계를 직접 수행한다.
- 델타를 굽을 때 **`MFnMesh.setPoints` 를 쓰면 안 된다** — undo 큐에 안 올라가서 Ctrl+Z 시
  bindPreMatrix 만 되돌아가고 구운 형상이 남아 **메시가 어긋난 채 방치**된다. `pnts` 구간 `setAttr` 사용.
- `pnts` 는 반드시 **기존 값에 더해야** 한다. 프리즈한 트랜스폼이 이미 tweak 으로 들어가 있는 경우가
  흔해서(예: `ty=2` 프리즈 → 전 버텍스에 `(0,2,0)`), 덮어쓰면 그 값이 통째로 날아간다.
- 체인 헤드는 **연결을 타고 올라가 찾아야** 한다. 중간(Orig) 셰이프가 여러 개일 수 있어 이름으로 고르면 틀린다.
- 알려진 한계: blendShape **타겟 지오가 아직 라이브로 연결**돼 있고 weight 가 0 이 아니면 델타가
  매 평가마다 재계산돼 우리가 구운 값이 상쇄된다. 이 경우를 감지해 경고한다.
