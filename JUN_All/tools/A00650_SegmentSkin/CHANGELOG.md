# Changelog — A00650_SegmentSkin

조인트마다 plane 을 두고 메시를 나눠 바인딩하는 툴(Kangaroo Segments 재구현).
계획서 `docs/plans/A00650_SegmentSkin_plan.md` — 단계 진행표 · 재개 방법이 맨 위에 있다.

## v01.09 (2026-12-01) — S9 Proxy Cut at planes · 계획 완료

- **Proxy `Cut at planes`**: 조각이 plane 위에서 정확히 끝나게 메시를 먼저 자른다.
  - `app/core/proxy_cut.py`: 주인이 다른 두 버텍스를 잇는 에지 → 자를 위치 t = 두 주인이 부모 · 자식이면 **자식 plane 과의 교점**(부호 거리 비율),
    Between 짝 체인이면 그 판, 그 밖(가까운 뼈 경계)이나 plane 이 그 에지를 실제로 가르지 않으면 가운데. `polySubdivideEdge` 로 점 하나씩 → 그 자리로 이동 →
    `polyConnectComponents` 로 같은 면의 새 점끼리 이어 면을 가른다. 새 점은 면 주인 투표에서 뺀다. 기존 버텍스 번호가 바뀌면(검사) 면 단위로 돌아가고 경고.
  - 원본 GeoCut 처럼 plane 마다 복제 · polySplit 하지 않고, 휜 plane 도 컴파일 플러그인 없이(§5-2 판정).
  - undo 기록 밖에서 하고 S8 의 `segRecordCreated` 로 등록 — undo / redo 됨.
- Proxy 탭 `Cut at planes` 사용 가능.
- 시험 `test_proxy.py` 22/22(+Cut: 허벅지 조각이 무릎 plane 에서 끝남(최대 거리 0) · 정강이는 거기서 시작 · 경계 링이 plane 위 · 넓이 보존 · 원본 그대로 · undo/redo),
  `test_tbm_scene.py` 39/39(+Body Cut: 1,977 에지, 넓이 보존, 63 조각 5.5 s), UI 61/61. **전체 279/279.** 계획서 S0~S9 완료.

## v01.08 (2026-12-01) — S8 Proxy Meshes (면 나누기)

- **Proxy 탭**: `Meshes` · `Mode` · `Split`(`Faces (no cut)` — `Cut at planes` 는 S9) · **`Make Proxies`** · `Delete Proxies`.
- `app/core/proxy.py`
  - 분할(Skin 과 같은 classify) → **면의 주인 = 그 면 버텍스의 다수결**(동률은 면 중심의 분할 결과) → 스킨 조인트마다 원본 복제본에서 다른 면을 지운 조각 → 메시가 여럿이면 같은 조인트 조각을 `polyUnite`.
  - `segProxy_GRP`(마커 `segProxyGroup`) 밑 `<조인트>_proxy`, `segProxyJoint` 연결. **유틸 노드 없이 따라간다**: `joint.worldMatrix → offsetParentMatrix`, 로컬 행렬 = 만들 때 조인트 월드의 역 → 만들 때 제자리.
  - `current_proxies()`(연결로 찾기) · `delete_proxies()`.
- **undo / redo**: 마야는 한 undo 묶음 안에서 복제 + 면 지우기를 두 번 이상 하면 **redo 를 재현하지 못한다**(실측: 그룹만 남음). → 만들기는 undo 기록 밖에서,
  결과 최상위 노드만 새 명령 `segRecordCreated`(`app/plugin/jun_seg_record_created.py`)로 등록 — `MDagModifier.deleteNode`(DAG 는 즉시 지운다 → 바로 undoIt 으로 되살려 둠) 로 undo = 지움, redo = 연결까지 되살림. 그룹이 이미 있으면 새 프록시만.
- 시험 `test_proxy.py` 14/14(면 수 보존 · 제자리 · 원본 그대로 · undo/redo · 따라감 · 두 메시 합치기 · 두 번째 실행 undo · Skin Joint · 다수결),
  `test_tbm_scene.py` 38/38(+T11: Body 프록시 63개 4.2 s, 면 수 합 = 원본, upperarm 이 따라감), UI 59/59. 전체 268/268.

## v01.07 (2026-12-01) — S7 Place Between Chains

- **Place Between Chains** (Planes 탭): 마야에서 체인 루트 A, B 를 순서대로 고르고 누른다 → B 의 plane 이 두 체인 사이의 휜 판.
  - `app/core/between.py`: 체인 = 루트에서 첫 자식(plane 있는 자식 우선) 최대 5 조인트, 짧은 쪽 길이 n(>= 2). CV U = n, V = 3 —
    원본 `_placePlaneBetweenHierarchies` 공식(중점 ± (A − 중점) × (다음 중점 − 중점)). 판 폭은 **행마다** 0.25 × 체인 거리(원본은 행렬 전체 노름이라 체인이 길수록 넓어졌다).
    법선 = B 쪽. `segBetween` ← A.message. `Clear Between`.
  - 분할: **Auto** = 두 체인 버텍스 중 판의 반대편에 있는 것만 상대 체인으로, 상대 체인 안에서 같은 Auto 절차(가까운 뼈 + 관절 plane)로 주인을 정한다 — 체인 안 관절 경계 유지.
    B 와 부모 사이 경계는 조인트 자리의 가상 평면(Auto 법선). **Kangaroo** = 원본처럼 판이 B 의 plane 그 자체.
  - Mirror 가 짝도 미러(idx_l → idx_r), Export / Import 에 짝 저장. 트리에 `(between A)` 표시.
- 시험 `test_between.py` 19/19(CV 위치 · 폭 · 법선 · 판을 옮기면 가까운 뼈보다 판이 우선 · 체인 안 관절 경계 · B 관절 경계 · Kangaroo · Clear · Export/Import · undo · 미러),
  `test_tbm_scene.py` 36/36(+T10: index_01_l / middle_01_l, 판을 검지 쪽으로 30% 옮기면 152 vtx 가 중지로, 다른 조인트 변화 0), UI 56/56. 전체 249/249.

## v01.06 (2026-12-01) — S6 Preview · Export/Import · Skin Joint · Select Unassigned · 문서 · 런처

- **Preview** (Skin 탭 토글): 스킨 없이 분할을 버텍스 색으로. 원본 메시는 건드리지 않는다 — 메시마다 임시 복제본(`segPreview_GRP`)에 조인트별 색, 원본은 잠시 숨김.
  undo 큐에 넣지 않는다. **저장 · 새 씬 · 열기 · 창 닫기 전에 저절로 꺼진다**(씬에 남지 않음 — 저장 파일에 없음을 시험으로 확인). 결과 수는 Planes 트리 `Verts` 로.
- **Export... / Import...** (Planes 탭): plane 세트를 JSON 으로(`CV` = 조인트 공간, priority · Normal · Skin Joint). 불러올 때 조인트 찾기 = 풀패스 → 네임스페이스 뗀 경로 →
  씬에서 유일한 짧은 이름, 못 찾거나 짧은 이름이 겹치면 **건너뛰고 알림**(엉뚱한 쪽에 붙이지 않는다). 이미 있으면 모양만 덮는다. 원본 Export(.ma)의 B9 대체.
- **Set Skin Joint / Clear Skin Joint** (Planes 탭, 트리 `Skin Joint` 열): plane 의 버텍스를 다른 조인트에 바인딩(원본 `sSearchReplace` 대체, `segSkinJoint` message).
- **Select Unassigned** (Skin 탭): Kangaroo 모드에서 어느 plane 도 안 가져간 버텍스 선택. `classify(..., return_leftover=True)`.
- 툴 문서 `JUN_All/docs/A00650_SegmentSkin.md` · ToolLauncher `RIG` 프로파일 `Skin & Motion` 칸에 `SegmentSkin` · 루트 README 리깅 목록 · 툴 수 79 / 현행 64.
- 시험 `test_p1.py` 21/21(Preview 잔여 0 · undo 큐 밖 · 저장 전 꺼짐 · Skin Joint 바인드 · Export/Import 왕복 · 네임스페이스 · 겹치는 짧은 이름 건너뜀 · leftover · UI). 전체 225/225.

## v01.05 (2026-12-01) — S5 Mirror 탭

- **Mirror 탭**: 짝 표(Source · Target · By = Name / Position / Middle / Manual, 못 찾으면 빨강) · `Refresh Pairs` · `Set Target`(행 + 마야에서 고른 조인트, 창이 열린 동안) · `Clear Manual` ·
  `Axis` X/Y/Z · `Direction` L -> R / R -> L · `Create missing planes` · **`Mirror Selected`**(마야에서 고른 plane / 조인트, 없으면 표의 행) · **`Mirror All`**. 설정은 optionVar.
- `app/core/plane_mirror.py`
  - 짝: ① 풀패스를 조각마다 공용 `mirror_tokens.opposite_name`(경계 매칭) → 그 경로가 있으면 Name — **같은 이름의 다른 계층(Root_Hair)으로 새지 않는다**.
    ② 같은 **루트 조인트** 아래에서 미러 위치(허용 오차 = bbox × 0.002)의 가장 가까운 조인트 = Position. ③ 축 위 = Middle. 수동 지정이 먼저.
  - 사이드: 월드 CV → 축 반전 → **V 방향 CV 순서 반전**(반사로 뒤집힌 법선 복구) → 대상 조인트 로컬로 쓰기. CV 수가 다르면 대상을 원본 수로. 법선 안전장치(반대면 Flip).
  - 대상 plane 이 없으면 **Create 규칙으로 만든 뒤** 모양 복사 — 원본 B6(duplicate 라 구속 없이 왼쪽 부모 밑에 남음) 수정. priority · Normal 모드 복사 — 원본 B7.
  - 가운데: CV 마다 미러 위치에 가장 가까운 CV 를 짝으로, Direction 쪽 절반을 반대쪽에, 축 위 CV 는 0.
  - Mirror All: Direction 쪽 사이드만 원본. 전체가 undo 한 번.
- 시험 `test_mirror.py` 22/22(짝 4종 · 같은 이름 복제본 · 사이드 CV/법선/priority · CV 수 맞춤 · 없는 plane 생성 · Create missing 끔 · 가운데 대칭 · All L→R / R→L · undo),
  `test_tbm_scene.py` 34/34(+T8: upperarm_r plane 지우고 Mirror All → Root_Body 쪽에 다시 생성, CV 미러 1e-4, 모든 짝이 Root_Body 안), `test_ui_offscreen.py` 53/53. 전체 204/204.

## v01.04 (2026-12-01) — S4 Skin 탭 · Bind (새 · 기존 skinCluster)

- **Skin 탭**: `Meshes` 리스트(메시 한 줄, 컴포넌트를 고르고 Add/Set 하면 그 버텍스만 — 전체가 이긴다) · `Mode` Auto / Kangaroo · `Original leftover`(Kangaroo) ·
  `Smooth`(기본 2) · `Max Influences`(0 = 제한 없음) · `Target` New / Existing(+ `Joint Locks` 4모드 · `Blend`) · 바인드 포즈 줄(`Check` · `Go to Bind Pose`) · **`Bind`**.
  plane 그룹은 Planes 탭 것(라벨). Bind 뒤 조인트별 버텍스 수를 Planes 트리 `Verts` 열로 → `Select Empty Planes`.
- `app/core/skin_writer.py`
  - New: 메시에 skinCluster 가 있으면 거절. **실제로 쓰인 조인트만** 인플루언스(풀패스 - 같은 이름 안전). 메시 전체.
  - Existing: 히스토리의 첫 skinCluster, 빠진 인플루언스는 웨이트 0 으로 추가, 고른 버텍스만. Joint Locks(A00275 · Kangaroo 와 같은 공식) · Blend.
  - 스무딩 = 이웃 평균(자기 포함) n 회, numpy CSR 이웃. Max Influences = 큰 순 n 개 + 재정규화.
  - 메시 여러 개(정점 수 달라도) 한 번에 — 원본 B1 해결. 전체가 undo 한 번.
  - **웨이트 쓰기 = 새 명령 `segSkinSetWeights`**(`app/plugin/jun_seg_skin_weights.py` + `core/weights_bridge.py`): `MFnSkinCluster.setWeights` + 옛 값 보관 → undo / redo 됨.
    계획서 §7-6 7 기준(3 s) 을 버텍스별 setAttr 가 넘어서(실씬 5.62 s) 바꿨다 → **1.02 s**. 플러그인을 못 읽으면 setAttr 로.
    마야가 새 skinCluster 에 넣는 초기 웨이트 칸까지 덮는다(안 그러면 합이 1 을 넘는다 — 시험이 잡았다).
- `app/core/bind_pose.py`: 바인드 포즈 = skinCluster `bindPreMatrix` 의 역행렬(dagPose 가 여러 개인 씬 대비). `moved_joints` · `go_to_bind_pose`(부모 먼저, 잠김 · 연결 채널은 건너뛰고 알림, undo 한 번).
- 시험 `test_skin.py` 25/25(메시 2개 · 원-핫 = 분할 · 스무딩 · Max · 거절 · 컴포넌트 · Locks · Blend · undo/redo · 바인드 포즈 · 16k vtx 0.24 s),
  `test_tbm_scene.py` 31/31(+T4 바인드 1.02 s · T7 Hair 그룹 공존 같은 결과 · T12 원본 Body skinCluster 92 인플루언스에 Existing),
  `test_ui_offscreen.py` 48/48(+Skin 탭). 전체 174/174.

## v01.03 (2026-12-01) — S3 분할 코어 (Auto · Kangaroo) + 원본 대조

- `app/core/segment_classify.py` (씬을 바꾸지 않는다)
  - `read_planes(group)` → `PlaneGeo`(월드 중심 · 법선 · 계층 · priority). CV 가 한 평면(SVD)이면 무한 평면, 휘었으면 샘플 격자(CV 당 8).
  - `side(points, geo)` — 휜 plane 은 가장 가까운 샘플로 근사 → |d| < 2 × 샘플 간격 인 점만 `closestPoint` 정밀(원본 O1). plane 을 복제하지 않는다(원본 O2).
  - `classify(points, geos, mode)`
    - **Auto**(기본): 가까운 뼈 선분의 조인트 → 조인트를 깊이 순으로 plane 경계 재판정(관절을 넘은 부모 뼈 쪽 = 자식, 관절 안쪽으로 들어온 자식 뼈 쪽 = 부모). Between Chains 훅(S7).
    - **Kangaroo**: 원본 중첩 반공간 그대로(형제 = priority 내림차순, 안정 정렬). leftover = 가까운 뼈의 조인트(사용자 결정) / `original_leftover` = 최저 priority 루트.
    - 메시별 배열 리스트를 `np.copy` 하지 않는다(원본 B1).
  - `mesh_points` · `counts`(0 인 plane 포함 — Select Empty Planes).
- **Auto 법선 보완**: plane 을 받는 자식이 없으면 실제 자식 조인트 방향(무릎 plane 이 끝 조인트 쪽을 본다). 원본 규칙(+X, `_r_` 뒤집기)과 같은 방향임을 골든 시험으로 확인.
- 시험 `test_classify.py` 15/15(뼈 가운데 · 관절 경계 · 좌우 · Delete 후 부모로 · Kangaroo 체인 · leftover 두 방식 · 형제 priority · 휜 plane = 전수 closestPoint),
  `test_golden_kangaroo.py` 7/7(**원본 createSkinCluster 와 모든 버텍스 같음**, 이름 전부 바꾸고 skeleton 그룹 없애도 같음),
  `test_tbm_scene.py` 24/24(+T4 분할: Body 62/67 plane, 좌우 교차 0, 0.13 s). 전체 130/130.
- 원본 발견 B15: 원본 `_createCleanPlane` 은 구속된 plane 을 duplicate → freeze 하는데, plane 의 t/r/s 가 아직 평가되지 않았으면 복제본이 0 값을 받아 원점 plane(법선 +X)으로 판정한다. 헤드리스에서만 재현(GUI 는 뷰포트가 평가). 골든 시험은 원본 실행 전 plane 행렬을 한 번 읽는다.

## v01.02 (2026-12-01) — S2 Planes 탭 UI

- **Planes 탭**
  - `Plane Group` 콤보(편집 가능, 씬의 마커 그룹 목록 · 새 이름이면 Create 때 생성) · `Reload`.
  - `Joints` 리스트(공용 TSL, 조인트만 풀패스로) + `Add Hierarchy`(고른 조인트 + 자손, Exclude Joints 제외).
  - **`Exclude Joints` 리스트** — Set / Add / Del / Clear. **세트를 골라 Add 하면 멤버 조인트**(세트 안의 세트까지), 조인트 아닌 것은 로그 후 건너뜀.
    목록은 plane 그룹(`segExclude[]`)에 저장, 그룹을 바꾸면 다시 읽는다. 그룹이 새로 생기는 Create 에서는 창 목록을 먼저 저장한다.
  - 옵션 `Skip origin root` · `Recreate existing` · `U` · `V` · `Size` · `Normal` — optionVar `JUN_A00650_*` 에 저장.
  - `Create Planes` / `Add Planes to Selected`(마야에서 고른 조인트, 리스트 무관). 건너뛴 이유별로 로그.
  - plane 트리: 조인트 계층대로 중첩(아웃라이너는 평평), 열 Plane · Joint(툴팁 풀패스) · Priority(스핀 → segPriority) · Normal(콤보 → Re-aim) · CV · Verts(Bind/Preview 결과, 0 은 회색).
    행 클릭 = plane 선택. 버튼 Select Joint · Select Plane · Rebuild · Reset Shape · Flip Normal · Select Empty Planes · Refresh. 트리 펼치기 공용 treeExpand.
  - **삭제 버튼 없음 — Delete 키.** plane 노드 삭제 콜백 · 새 씬/열기 콜백으로 트리를 다시 읽는다(창 닫을 때 해제).
- `app/ui/joint_lists.py`(공용 TSL 하위 클래스 — 풀패스 조인트만, Exclude 는 세트 펼침) · `app/ui/settings.py`(optionVar).
- 시험 `test_ui_offscreen.py` 36/36(+23). 전체 104/104.

## v01.01 (2026-12-01) — S1 core: plane 데이터 · Create · Add · Exclude Joints · 그룹

UI 는 아직 없다(S2). 씬 함수만 — 각자 undo 한 번.

- `app/core/segment_data.py`
  - plane 그룹: 마커 어트리뷰트 `segPlaneGroup` 으로 찾는다(이름 `_planes` 고정 아님, 그룹 여러 개 가능). t/r/s 잠금.
  - plane ↔ 조인트: `segJoint` message 링크 — **이름 규칙 없음, 풀패스 · OpenMaya 로 읽어 같은 이름 조인트에도 정확**.
  - 계층은 저장하지 않고 매번 계산(그 그룹에서 plane 이 있는 가장 가까운 조상). plane 추가 · Delete 가 자동 반영.
  - **Exclude Joints** 목록을 그룹의 `segExclude[]`(message)에 저장 · 읽기. 세트를 주면 멤버 조인트(세트 안의 세트까지)로 펼친다.
  - `expand_hierarchy`(Add Hierarchy) · `origin_root`(Skip origin root) · `collect`(PlaneInfo 목록).
- `app/core/plane_builder.py`
  - `create_planes` / `add_planes`: plane = 그룹 밑 transform(t/r/s 0 잠금) + 히스토리 없는 nurbsSurface.
    `joint.worldMatrix[0] → plane.offsetParentMatrix` 직결이라 **Delete 키로 지우면 남는 노드가 없다**.
  - 법선 `Auto`(자식 방향 평균 / leaf = 부모 → 조인트) · `±X/Y/Z`(로컬 축). CV 는 조인트 로컬 좌표.
  - 크기 = 뼈 길이 × Size(기본 0.6). 자동 priority = 형제 중 부모 법선 방향으로 멀수록 높게(10 간격).
  - `rebuild`(CV 수) · `reset_shape` · `reaim` · `flip`. CV 수 4 이상 = 3차, 3 = 2차, 2 = 1차.
- 시험: `test_planes.py` 48/48(합성 씬 — 임의 이름 · X/Y/Z aim 체인 · 같은 이름 복제본 · 네임스페이스 · 원점 root · 중첩 세트 · undo),
  `test_tbm_scene.py` 20/20(TBM: auxJnt 50 → 리스트 68 → plane 67, root 건너뜀, Root_Hair 로 새지 않음, 오른쪽 −X 축도 법선 = 자식 방향,
  Delete 후 잔여 0 · 계층 자동 갱신, twist 조인트에 Add). 전체 81/81.

## v01.00 (2026-12-01) — S0 뼈대

- 창 `A00650 SegmentSkin v01.00` (Maya 메인 창 부모, 같은 창은 하나만), 테마 `green_dark`(A00275 와 같은 스킨 계열 색).
- 탭 `Planes` · `Mirror` · `Skin` · `Proxy` — 아직 빈 페이지(어느 단계에서 채우는지 안내 문구). 탭마다 창 높이 자동(공용 tabFit).
- 공용 로그창 · Help > About · 메뉴 바.
- `__dragDrop_A00650.py`(셸프 버튼 `SegSkin`) · 아이콘 `icon/A00650_SegmentSkin.svg/.png`.
- 시험 `tests/run_all.py` · `tests/test_ui_offscreen.py`.
