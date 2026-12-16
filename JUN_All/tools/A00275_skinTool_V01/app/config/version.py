# Skin Tool
# 01.31  Weights > Smooth  - Kangaroo SkinCluster > Smooth 이식. 선택 버텍스의 웨이트를
#                           이웃과 평균(Iterations / Blend / Rigid / Keep Value One /
#                           Joint Locks 4모드 / Border Edges 3모드 + Mask Steps /
#                           Loop Curve / 소프트 셀렉션). 플러그인 무의존
#                           (core/weight_smooth_manager.py, ui/smooth_tab.py)

# 01.32  Weights > Transfer  - Target mode 추가. `Target list (1:1)` 을 고르면 Source
#                           Meshes 우측에 Target Meshes 리스트가 생기고, 행 순서로
#                           1:1 짝지어 전이한다(개수가 다르면 적은 쪽만큼).
#                           TRANSFER 버튼은 두 모드 모두 **진행률 팝업**을 띄운다
#                           (JUN_mod_progress_qt_v01, 메시/짝 하나마다 게이지)

# 01.33  Bind > Bind Pose  - `Update blendShape targets` (기본 켬, Keep current shape 전용).
#                           스킨 **앞** blendShape 의 타겟도 새 바인드 포즈에 맞게 돌린다 -
#                           조인트를 회전 · 스케일해도 타겟을 켠 모양이 유지된다. 저장된 타겟
#                           (in-between 포함)은 노드 값을, 라이브 타겟은 타겟 메시를 고친다.
#                           중립(envelope 0)에서 재므로 갱신할 때 weight 가 켜져 있어도 된다

# 01.34  Bind > Bind Pose  - UPDATE BIND POSE 가 진행률 팝업을 띄운다 (공용 JUN_mod_progress_qt_v01).
#                           skinCluster 마다 읽기 · 스킨 측정 · 행렬 · 굽기 · 노멀 · 타겟 · bindPose
#                           단계가 보이고, 스킨 측정과 타겟 갱신은 그 안에서도 게이지가 오른다

# 01.35  Select > By Weight - Bound Joints 리스트 아래에 조인트 이름 필터 (공용 JUN_mod_filter_qt).
#                           Number 가 `보이는 수 / 전체 수`. Check All / Uncheck All 은 보이는 행만.
#                           가려진 조인트의 체크는 유지되고 Select Vertices 에도 들어간다

# 01.36  Weights > Classic - Native 엔진에서 **선택 버텍스만**. Joints to Joints 는 선택 메시의
#                           버텍스(엣지/페이스 변환)만 본 컬럼 이동, Meshes to Meshes 는 To 메시에
#                           고른 버텍스만 전이하고 skinCluster 는 유지(고르지 않은 To 는 건너뜀).
#                           소프트 셀렉션은 falloff 비율. 컴포넌트 선택이 없으면 예전 그대로

# 01.37  Weights > Move 신규 - 조인트 n 개(From) -> k 개(To) 웨이트 이동, Kangaroo SkinCluster > Move 이식(플러그인 무의존,
#        Kangaroo 엔진도 선택). 버텍스마다 최근접 To(조인트 -> 자식 뼈 선분) + To 경계 스무딩(선택 안 이웃, 합 보존)
#        + Blend · 소프트 · Joint Locks · Border Edges. Respect selection(선택 버텍스만 / 메시 전체), 섬 검사, To 자동 추가.
#        Kangaroo 와 대조 시험(17 케이스 중 15 는 차이 0 ~ 2e-16, Border 2 는 Kangaroo 가 numpy 2 에서 죽어 성질로 확인).
#        Smooth 의 공용 함수를 core/skin_weights_common.py 로 옮김(동작 불변, 회귀 시험).

# 01.38  창 높이 자동 맞춤 - 탭을 바꿀 때마다(상위 · 하위) 창 높이를 지금 보이는 페이지에 맞춘다.
#        스크롤 없이 페이지 전체가 보이고, 짧은 페이지로 가면 창이 줄어든다. 페이지가 화면보다 길면
#        화면 높이에서 멈추고 스크롤. 공용 Framework/qt/MOD_tabFit_qt_v01 (첫 적용 툴, 잘 되면 전 툴로).

# 01.39  트리 펼치기 - 화살표로 펼치면 한 단계만, Shift + 펼치기/접기 = 아래 전부 (Layer 탭 트리 · Lock 트리).
#        공용 Framework/qt/MOD_treeExpand_qt_v01

# 01.40  Weights > Flood 신규 - Kangaroo SkinCluster > Flood 이식(플러그인 무의존). 고른 조인트(들)에 웨이트 채우기 :
#        Replace/Add Closest · Replace/Add All · Scale All · Distribute, Smooth Steps · Blend · 소프트 · Joint Lines ·
#        Joint Locks · Border Edges. **씬에 같은 이름 조인트가 있어도 동작** - 원본은 인플루언스를 짧은 이름으로
#        다뤄 "More than one object matches name" 으로 죽는다 -> 조인트 · 인플루언스 · skinParent 를 전부 풀패스로.
#        원본 버그 둘 수정 : Blend 무시(Distribute 외) · Scale All 이 Value / 조인트 수로 곱함.
#        Kangaroo 와 대조 시험 19 케이스 차이 0 ~ 1e-16 (tests/test_weight_flood.py).
#        Move 도 같은 이름 대비 : 애매한 조인트 이름은 건너뛰고 알림, skinParent 는 풀패스로 풀릴 때만.

# 01.41  Weights > Flood - Joints 리스트에 `Get Bound Joints` 버튼. 메시를 고르면 그 skinCluster 의 조인트 전부,
#        버텍스 · 엣지 · 페이스를 고르면 거기에 웨이트가 있는 조인트만으로 리스트를 교체(같은 이름도 구별).

# 01.42  Weights > Flood - `Add Influence` 버튼. Get Bound Joints 로 읽은 메시를 기억해 두고(UUID, 리스트 위 `Mesh :`),
#        씬에서 고른 조인트를 그 skinCluster 에 웨이트 0 으로 추가 + 리스트에 붙인다(마야 Skin > Add Influence 와 같다).
#        이미 바인드된 것은 건너뛰고 알림, 같은 이름 조인트도 풀패스로, 한 번 = undo 한 스텝.

# 01.43  Weights > Classic 하위 탭 제거 -> Weights > Transfer 의 Target mode 에 `Classic` 추가. 고르면 예전 Classic 탭
#        (Engine Kangaroo/Native · Transfer Mode · From/To · Joints to Joints / Meshes to Meshes) 이 그 자리에 보이고
#        소스 전이 위젯은 숨는다. 위젯 · 핸들러 · 동작은 그대로, 모드를 바꾸면 창 높이를 다시 맞춘다.

# 01.44  리스트 이름이 아웃라이너처럼 - 같은 이름 노드가 있어도 `A|dup` 대신 `dup` 으로 보이고, 마우스를 올리면
#        전체 경로 툴팁. 리스트 우클릭 `Show Names` 로 Outliner Name / Full Path (전역, 기억). 툴이 쓰는 이름은 그대로.
#        공용 TSL 의 `name_display` 옵션을 이 툴의 리스트 11개에 켰다(첫 적용, 계획서 Framework_MOD_tsl_qt_name_display_plan).

# 01.45  Weights > Flood - Options 슬라이더(Value · Smooth Steps · Blend)가 보이게. 테마 qss 에 QSlider 규칙이 없어 어두운
#        배경에서 홈이 묻히고 손잡이만 보였다 -> 공용 JUN_mod_sliderStyle_qt_v01 이 보일 때 테마 색(green_dark)으로 칠한다.

# 01.46  Weights > Transfer - Target mode 를 바꿔도 라디오 버튼 줄이 움직이지 않는다. 예전엔 Classic 에서 위 설명을 숨기고
#        Classic 패널 설명이 버튼 아래에 생겨 줄이 60px 올라갔다 -> 설명은 위 한 자리에서 글만 바뀌고(같은 4줄) 높이도 고정.

# 01.47  Weights > Move · Smooth 슬라이더도 보이게 - Flood(v01.45)와 같은 공용 JUN_mod_sliderStyle_qt_v01 한 줄씩.

# 01.48  Weights > Flood - Joints 리스트가 계층으로 : 아웃라이너 순서(깊이 우선) + 리스트 안 조상 수만큼 들여쓰기(`└`).
#        글자는 그대로(그릴 때만), 순서를 손으로 바꾸는 Up/Down/Sort 는 뺐다(Flood 결과는 순서와 무관).
#        `Select in List` 버튼 - 씬에서 고른 조인트를 리스트에서 골라 준다(같은 이름도 구별, 씬 선택은 그대로).
#        Flood 는 리스트에서 고른 행이 있으면 **그 조인트만**, 없으면 전부(버튼에 `N selected joint(s)`).
#        공용 TSL 에 select_by_nodes · arrange(depths) · node_at · DEPTH_ROLE · btn_add 추가(기존 동작 그대로).

# 01.49  Weights > Flood - `Add Influence` 뒤 그 조인트들(새로 붙인 것 + 이미 바인드돼 있던 것)이 리스트에서 **선택**된다
#        (이전 리스트 선택은 지움) -> 바로 Flood 하면 그 조인트만. 조인트를 안 골랐으면 리스트 선택은 그대로.

# 01.50  Weights > Transfer - Mode 콤보에 `Vertex Index` 추가 (사용자 요청, 예전엔 Closest Point 고정 · 비활성).
#        같은 번호의 소스 버텍스 웨이트를 그대로 - 토폴로지가 같은 메시끼리(모양 · 위치 무관). 인플루언스는 이름으로 맞춤.
#        소스는 첫 번째 하나만(여럿이면 경고, Kangaroo 와 같은 규칙), 버텍스 수가 다르면 겹치는 번호만.
#        선택 버텍스 · 소프트 falloff · Target list (1:1) · Kangaroo 엔진(iMode 0) 모두 같은 Mode.
#        Native 쓰기 = 바뀐 버텍스만 구간 setAttr (MFnSkinCluster.setWeights 는 undo 가 안 된다) -> Ctrl+Z 한 번.
#        시험 tests/test_transfer_vertex_index.py 14/14, transfer_classic_ui 12 · flood_ui 57 · tab_fit_ui 34 · move_ui 15 그대로.

# 01.51  Weights > Move - From 과 To 리스트 사이에 `Swap` 버튼 (사용자 요청). 두 리스트를 통째로 맞바꾼다 - 행 순서 그대로,
#        담은 뒤 리네임된 조인트도 UUID 째로 옮겨져 그대로 풀린다. 씬은 건드리지 않는다(리스트만, undo 대상 아님).
#        둘 다 비면 꺼짐, 한쪽만 있어도 됨. 시험 tests/test_move_ui.py 15 -> 23, tab_fit_ui 34 · flood_ui 57 그대로.

# 01.52  Weights > Move - `Swap` 버튼을 두 리스트 사이에서 **Sort 버튼 밑**으로 (사용자 요청). 두 리스트 폭에 걸친 한 줄.
#        동작은 그대로. 시험 tests/test_move_ui.py 23 -> 25(위치 2).

# 01.53  Weights > Transfer - 진행률 팝업이 **메시 안쪽 단계**도 보여 준다 (사용자 요청). 예전엔 메시(짝) 하나가 끝날 때만
#        게이지가 올라, 대상이 하나면 0% 에 멈춰 있다 닫혔다 -> 준비 · 복사 · 섞기 · 쓰기 단계마다 오르고 지금 하는 일이
#        글자로 뜬다. Vertex Index 는 버텍스를 쓰는 동안 게이지가 따라간다. `copySkinWeights` 한 번 안의 진행은 마야가
#        주지 않아 그동안은 `copying weights` 글자가 떠 있다.
#        Target mode = Classic 의 `Meshes to Meshes` · `Joints to Joints` 에도 같은 팝업(예전엔 없음) + 걸린 시간 로그.
#        공용 JUN_mod_progress_qt_v01 : `callback(force=True)` · `step(force=)` - 보고 직후 긴 호출이 오면 바로 그린다
#        (기본은 예전 그대로). 결과 웨이트는 불변. 시험 tests/test_transfer_progress.py 22/22, 나머지 그대로.

# 01.54  Weights > Transfer - Mode = `Vertex Index` 에서 소스와 타겟의 **버텍스 수가 다르면 먼저 경고창** (사용자 요청).
#        짝마다 `src (25) -> tgt (81)` 를 보여 주고 `Continue` / `Cancel` (기본 · Esc = Cancel). Cancel 이면 아무것도 바꾸지
#        않고 로그만, Continue 면 예전처럼 겹치는 번호만 옮긴다. 수가 같거나 Closest Point 면 묻지 않는다.
#        Scene selection(첫 소스 vs 고른 메시들) · Target list (1:1) · Native / Kangaroo 엔진 모두, Classic 의
#        `Meshes to Meshes` 도 Transfer Mode = Vertex Index 면 같은 창. 진행률 팝업보다 먼저 뜬다.
#        core `vertex_count_mismatches`(씬 불변). 시험 tests/test_transfer_vertex_count.py 25/25, 나머지 그대로.

# 01.55  Weights > Move - `Move weights` 를 누르면 **진행률 팝업** (사용자 요청, 공용 JUN_mod_progress_qt_v01).
#        메시마다 읽기 -> 최근접 To 찾기 -> **From 조인트마다 분배**(`moving jnt (3/12)`) -> 섞기 -> 쓰기 단계로 게이지가
#        오르고(From 하나 안에서도 스무딩 · 더하기 단계), 메시가 여럿이면 메시 단위로도 오른다. 끝나면 `Move took 1.2s.` 로그. 에러가 나도 팝업은 닫힌다.
#        섬 검사 질문창은 팝업을 부모로 띄운다(팝업 뒤에 깔리지 않게). Kangaroo 엔진은 플러그인 호출 하나라 팝업 + 글자만.
#        core `move_weights(progress=)` · `move_weights_kangaroo(progress=)` - 안 넘기면 예전 그대로(Flood > Distribute).
#        결과 웨이트 · undo 한 스텝은 불변. 시험 tests/test_move_ui.py 25 -> 37, weight_move 29 · flood 31 · flood_ui 57 그대로.

# 01.56  Weights > Copy Weights - `PASTE` 뒤 Ctrl+Z 가 되돌아간다 (사용자 보고: undo 가 안 됨).
#        원인: Paste 가 `MFnSkinCluster.setWeights` 로 썼는데 API 쓰기는 undo 기록에 남지 않는다(undo_chunk 로 묶어도).
#        Smooth · Move · Flood 와 같은 구간 setAttr(`skin_weights_common._write_weights`)로 교체 - Ctrl+Z 한 번, redo 도 된다.
#        쓰는 값은 같다(소스 행 그대로 · 정규화 없음 · Blend 식). Blend 0 은 쓰지 않는다(빈 undo 스텝 없음).
#        시험 tests/test_weight_copy_undo.py 20/20 (mayapy).

# 01.57  Weights > Transfer - Options 에 `Blend` (0 ~ 1 실수, 기본 1, 사용자 요청) - 얼마나 전이할지.
#        새 웨이트 = (1 - Blend) x 원래 + Blend x 전이된 웨이트. 1 = 예전 그대로, 0.5 = 반반, 0 = 아무것도 안 함(skinCluster 도 안 만든다).
#        소프트 falloff 와는 곱. Native / Kangaroo(`fBlend`) · Closest Point / Vertex Index · Scene selection / Target list (1:1) 전부 적용
#        (Classic 은 아님). 마스킹 경로(선택 버텍스 · 소프트 · Blend < 1)의 쓰기를 bulk setWeights -> 구간 setAttr 로 - redo 가
#        섞기 전(메시 전체 전이) 상태로 가던 것도 함께 고쳐짐. 시험 tests/test_transfer_blend.py 46/46, 기존 transfer 시험 그대로.

# 01.58  Weights > Migrate A -> B - Native 엔진에서 **A 본과 B 본의 끝 이름이 같으면** mesh_b 가 A 본에 남던 것 (사용자 보고).
#        원인: 본을 끝 이름(leaf)으로 구별 -> 다른 그룹 아래의 같은 이름 · 네임스페이스만 다른 이름(`A:jnt` / `B:jnt`)에서
#        B 본이 "이미 인플루언스" 로 읽혀 추가되지 않고 컬럼 이동도 제자리, 그런데 로그는 성공. -> 풀패스로 구별.
#        옮기지 못한 쌍이 있으면 성공 대신 에러, 양쪽 리스트에 같은 조인트가 있으면 시작 전에 경고.
#        Transfer > Classic > Joints to Joints (Native) 도 같은 함수라 함께 고쳐짐. 이름이 서로 다른 본은 결과 불변.
#        시험 tests/test_migrate_same_name.py 23/23 (mayapy).

# 01.59  Weights > Migrate A -> B - 로그를 줄마다 나누고 **진행률 팝업** (사용자 요청, 공용 JUN_mod_progress_qt_v01).
#        v01.58 은 못 옮긴 쌍이 하나라도 있으면 빨간 `[Error] Only 89 of 116 ...` 한 줄만 찍었다 - 89 쌍은 옮겨졌는데도
#        실패로 읽혔고, 그 예외 때문에 `Remove unused influences` 단계도 건너뛰었다.
#        -> 초록 `[OK] ... weights of 89 / 116 joint pair(s) moved to Joints B.` + 세부 줄 + 노랑 `[Warning] 27 joint pair(s)
#        skipped - the From joint is not an influence of mesh_a` (이름 10 개까지). 건너뛴 쌍이 있어도 Remove unused 는 돈다.
#        하나도 못 옮긴 경우만 `[Error]`. 건너뛰는 쌍은 `Strict joint check` 를 껐을 때만 생긴다(A 에 바인드 안 된 From 본).
#        Transfer 버튼 = 팝업(Transfer 탭과 같은 것) : 바인드 -> 웨이트 복사 -> B 본 추가(본마다) -> 이동(본마다) -> 쓰기 -> 정리,
#        끝나면 `Migrate took 1.2s.`. core `migrate(progress=)` - 안 넘기면 보고 없이 그대로. Kangaroo 엔진은 단계 글자만.
#        시험 tests/test_migrate_progress.py 19/19, test_migrate_same_name 23 그대로.

# 01.60  Weights > Transfer - 버텍스를 고르면 **그 버텍스만** 계산한다 (사용자 보고: 부위만 골라도 메시 전체를 다시 계산하는 것 같다).
#        사실이었다 - 결과는 선택 버텍스만 바뀌었지만, 안에서는 copySkinWeights 를 메시 전체에 돌리고 전체 웨이트를 두 번 읽어
#        선택 밖을 되돌려 썼다(선택이 작아도 메시 전체만큼 걸림). copySkinWeights 는 대상에 버텍스 컴포넌트를 주면 그 버텍스만
#        계산한다(mayapy 실측) -> 하드 선택 · Blend 1 은 선택 버텍스에 복사 한 번, 소프트 / Blend < 1 은 다룰 버텍스의 행만 읽어 섞는다.
#        falloff 0 인 버텍스는 계산에서 뺀다. Vertex Index 도 옮길 행만 읽는다. 결과 웨이트 · undo 한 스텝은 불변.
#        16 만 버텍스 메시에서 100 개 선택 + Blend 0.5 : 5.9s -> 0.27s. 시험 tests/test_transfer_partial_scope.py 21/21,
#        transfer_progress 22 -> 23, 나머지 transfer · migrate 시험 그대로.

VERSION = "01.60"
LAST_UPDATE = "2026-12-16"
