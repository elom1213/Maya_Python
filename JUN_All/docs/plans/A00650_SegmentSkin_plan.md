---
title: A00650_SegmentSkin — 조인트마다 plane 을 두고 메시를 나눠 바인딩하는 툴 계획서 (Kangaroo Segments 재구현)
aliases: [A00650, SegmentSkin, Segments, 세그먼트 스킨, plane bind, Kangaroo Segments]
tags: [plan, maya-python, rigging, skincluster, kangaroo, A00650]
updated: 2026-12-01
---

# A00650_SegmentSkin — 조인트마다 plane 을 두고 메시를 나눠 바인딩하는 툴 계획서

> 작성 2026-12-01 · 상태: **S0~S9 구현 완료 (v01.09, 시험 279/279) — 마야 GUI 확인 대기** · 아키텍처 (B) Maya 내 PySide 툴 · 경로 `JUN_All/tools/A00650_SegmentSkin/`
> 원본: `C:\Users\USER\Desktop\JP\0020_maya_plugin\0010_kangaroo\scripts\kangarooTabTools\segments.py` — **읽기 전용 참고**.
> 원본 헤더상 코드 추출 · 재배포 금지 → **코드를 복사하지 않고 알고리즘을 우리 코드로 다시 쓴다.** 사내 사용만.

---

## ★ 재개 방법 (컴퓨터가 꺼졌다 켜졌을 때 — 먼저 읽을 것)

1. 이 문서 **§0 진행표**에서 마지막 ✅ 다음 단계를 찾는다. ⏳(진행 중)이 있으면 그 단계부터.
2. `git log --oneline -15 -- JUN_All/tools/A00650_SegmentSkin JUN_All/docs/plans/A00650_SegmentSkin_plan.md`
   — 단계마다 커밋 제목이 `feat(A00650_SegmentSkin): S<번호> …` 라서 어디까지 커밋됐는지 바로 보인다.
3. `git status --short JUN_All/tools/A00650_SegmentSkin` — 커밋 안 된 파일 = 하던 단계의 미완성분. diff 를 보고 이어 쓴다.
4. 시험 전체 실행: `"C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u JUN_All\tools\A00650_SegmentSkin\tests\run_all.py`
   (없으면 S0 전). 실패한 시험 = 하던 곳.
5. **규칙**: 단계 하나를 끝내면 ① 그 단계 시험 통과 ② §0 진행표에 ✅ · 날짜 · 한 줄 결과 ③ version.py · CHANGELOG ④ 로컬 커밋.
   단계 중간에도 30분 넘게 걸리면 `wip(A00650_SegmentSkin): S<번호> …` 로 커밋해 둔다(푸시는 사용자가 그 턴에 요청할 때만).
6. 테스트 씬(§4)은 **절대 저장하지 않는다.** 시험은 열기만 하고 끝에 `cmds.file(new=True, force=True)`.

## 0. 진행표

| 단계 | 내용 | 상태 | 날짜 · 결과 |
|---|---|---|---|
| P | 계획 · 테스트 씬 실측 · 설계 스파이크 | ✅ | 2026-12-01 · Auto 분할 62/68, 좌우 교차 0, 0.12 s (§4) |
| S0 | 툴 뼈대(창 · 탭 · 드롭 · 아이콘 · version) | ✅ | 2026-12-01 · v01.00, 빈 탭 4개 · 로그 · tabFit · `SegSkin` 셸프 · 아이콘, `test_ui_offscreen` 13/13 |
| S1 | core: plane 데이터 · Create · Add · Exclude Joints · 그룹 | ✅ | 2026-12-01 · v01.01 `segment_data` · `plane_builder`, test_planes 48/48 · test_tbm_scene 20/20 (TBM plane 67 / 0.18 s). 메모: CV 4+ = 3차 · 3 = 2차 · 2 = 1차, 같은 부모 밑 plane 이름은 마야가 번호를 붙인다(링크는 message), `PlaneInfo` 의 법선 · 샘플은 S3 에서 더한다 |
| S2 | Planes 탭 UI | ✅ | 2026-12-01 · v01.02 Planes 탭(`planes_tab` · `joint_lists` · `settings`), test_ui_offscreen 36/36, 전체 104/104. 버그 잡음: 그룹이 새로 생기는 Create 에서 그룹 다시 읽기가 창의 Exclude 목록을 빈 그룹 값으로 덮었다 → 먼저 저장 |
| S3 | core: 분할(Auto · Kangaroo, 평면 · 휜 plane) + 골든 | ✅ | 2026-12-01 · v01.03 `segment_classify` (Auto · Kangaroo · 휜 plane 근사+정밀), test_classify 15/15 · **골든 7/7 (원본과 모든 버텍스 같음)** · TBM T4 분할 62/67 · 0.13 s, 전체 130/130. Auto 법선 보완(plane 받는 자식이 없으면 실제 자식 조인트). 원본 B15 발견(§8) |
| S4 | core+UI: Skin(새 바인드 · 덮기 · 스무딩 · max inf · 바인드 포즈) | ✅ | 2026-12-01 · v01.04 Skin 탭 + `skin_writer` · `bind_pose` · 웨이트 명령 플러그인. **§7-6 7 결정**: setAttr 5.62 s > 3 s → `segSkinSetWeights`(setWeights + undo) 1.02 s. 전체 174/174 |
| S5 | core+UI: Mirror | ✅ | 2026-12-01 · v01.05 Mirror 탭 + `plane_mirror`, test_mirror 22/22 · TBM T8 · UI 53/53, 전체 204/204. 메모: 공용 토큰은 `armL` 같은 camelCase 끝 L 을 사이드로 보지 않는다 → 위치 매칭이 잡는다 |
| S6 | P1: Preview · Export/Import · Skin Joint · 빈 plane 선택 · 문서 · 런처 | ✅ | 2026-12-01 · v01.06 Preview · Export/Import · Skin Joint · Select Unassigned · 문서 · 런처(RIG `Skin & Motion`) · README, test_p1 21/21, 전체 225/225 |
| S7 | P2: Place Between Chains | ✅ | 2026-12-01 · v01.07 `between` + 분할 연동(Auto = 판 반대편만 상대 체인 Auto 재판정, Kangaroo = 판이 B plane) · Mirror · Export/Import, test_between 19/19 · TBM T10(152 vtx 이동, 다른 조인트 0), 전체 249/249 |
| S8 | P2: Proxy Meshes (면 나누기) | ✅ | 2026-12-01 · v01.08 Proxy 탭 + `proxy`(면 다수결 · 합치기 · opm 직결) + undo/redo 명령 `segRecordCreated`(마야 redo 한계 실측 → 기록 밖 생성 + MDagModifier 등록), test_proxy 14/14 · TBM T11 63 proxies 4.2 s, 전체 268/268 |
| S9 | P2: Proxy Meshes (plane 으로 자르기, 선택) | ✅ | 2026-12-01 · v01.09 `proxy_cut`(자식 plane · Between 판 교점에서 자르기, polySubdivideEdge + polyConnectComponents), test_proxy 22/22 · TBM Body Cut 1,977 에지 넓이 보존 5.5 s, **전체 279/279 — 계획 완료** |

---

## 1. 결정 (사용자, 2026-12-01)

| 질문 | 답 |
|---|---|
| 툴 이름 | **`A00650_SegmentSkin`** (폴더 생성됨) |
| leftover 기본 | **Nearest plane joint** — Auto 모드는 구조상 leftover 가 없다(가까운 뼈가 항상 있다). Kangaroo 모드의 leftover 는 가까운 뼈의 조인트로 |
| P2 | **Place Between Chains · Proxy Meshes 둘 다 포함** |
| plane 추가 · 삭제 | 원하는 조인트에 plane 추가 기능 필요. 삭제는 **Delete 키로 충분하면 별도 기능 없음** → 실측으로 충분함을 확인(§4-3) |
| 같은 이름 조인트 | 씬에 같은 이름 조인트가 있어도 동작해야 한다(테스트 씬 `Root_Body` / `Root_Hair`) |
| 제외 | `Root_Body` 하위 중 **`auxJnt` 세트의 조인트는 plane 을 만들지 않는다** |
| 제외 방식 (2026-12-01 추가) | 세트 이름 칸(`Exclude Sets`)이 아니라 **`Exclude Joints` 리스트** — 제외할 조인트를 리스트업 · 추가 · 삭제(더 유연). 세트를 골라 Add 하면 그 멤버 조인트가 펼쳐져 들어간다(auxJnt 는 한 번에) |

---

## 2. 요약

- **원본 조건(`skeleton` 그룹 · `jnt_m/l/r` 접두사) 없이 동작한다.** 원본이 이름으로 하던 네 가지를 이렇게 대신한다.

| 원본이 이름으로 하던 일 | 새 툴 |
|---|---|
| plane ↔ 조인트 짝 (`plane_X` ↔ `jnt_X`) | plane 의 `segJoint` message ← `joint.message` (풀패스 · 같은 이름 안전) |
| plane 계층 (`skeleton` 아래 순회 + 아웃라이너 중첩) | **plane 이 있는 가장 가까운 조상 조인트**를 그때그때 계산(씬에 저장 안 함 → plane 추가 · 삭제가 자동 반영) |
| 법선 방향 (`_r_` 면 `reverseSurface`) | 조인트 → 자식 방향(aim)을 조인트 로컬로 바꿔 **CV 에 구워 넣는다** |
| 미러 짝 · 좌우 (`getSide` · `getMirrorName`) | 경로의 각 이름 조각에 `Framework.core.mirror_tokens` → 없으면 위치 대칭 매칭 |

- **분할 알고리즘을 두 가지로 둔다.** 테스트 씬 실측(§4-4)에서 원본 방식은 손보지 않은 plane 으로 **68 조인트 중 17개만** 웨이트를 받고
  좌우가 섞였다(왼 허벅지 plane 이 양쪽 다리를 가져감, A 포즈 팔이 척추 plane 뒤로 빠짐). 원본은 사용자가 plane 을 하나하나 다듬는 전제다.
  - **Auto (기본)**: 각 버텍스를 **가장 가까운 뼈 선분**의 조인트에 주고, 그 뒤 **각 조인트의 plane 으로 관절 경계만 정확히** 다시 가른다.
    실측 **62/68 조인트, 좌우 교차 0, 0.12 초**(19,709 버텍스). 0 인 6개는 `_end` 3개 · 목 2개(목은 Face 메시 쪽) · `root`(플레인 없음 처리 전).
  - **Kangaroo**: 원본과 같은 중첩 반공간. 원본 대조(골든) 시험과, plane 을 직접 다듬어 쓰는 사람용.
- **plane 은 유틸 노드 없이 조인트를 따라간다**: `joint.worldMatrix[0] → plane.offsetParentMatrix` 직결, 모양은 조인트 로컬 CV.
  **Delete 키로 지우면 남는 노드 0개**(실측) → 삭제 기능은 만들지 않는다.

---

## 3. 원본 분석 (요약 — 근거 라인은 `segments.py`)

| 모듈 버튼 | 실행 버튼 | 함수 |
|---|---|---|
| Create | Create for All Joints / Create for Selected Joints | `createPlanes` / `createPlanesSelected` |
| Select | Select Joints | `selectJointsForSkinCluster` |
| Rebuild | Rebuild Selected | `rebuildPlane` |
| Mirror | Mirror Selected Planes / Mirror All Planes | `mirrorSelectedPlanes` / `mirrorAllPlanes` |
| SkinCluster | Selected Polys all Planes | `createSkinCluster` |
| Export / Import | Export Planes / Import (.ma) | `exportPlanes` / `importPlanes` |
| GeoCut · Proxy · GeoReduce | 메시 자르기 · 조각 프록시 · polyReduce | `cutGeo` · `makeProxyMeshes` · `reduceGeo` |

- **Create**(`_createPlaneREC`): 자식이 있는 `jnt_*` 조인트마다 `nurbsPlane`(**기본 법선 +X, 실측**) → `matrixParentConstraint` → 부모 조인트 plane 밑에 parent.
  `_r_` 면 `reverseSurface`(실측: 법선 `[-1,0,0]`). `jnt_` 가 아니면 **서브트리 전체 건너뜀**. 조인트 `segmentsData`(eval 문자열: `iPriority` ·
  `bDisable` · `bIsRoot` · `sSearchReplace` · `sCrossHierarchy`)는 Kangaroo 빌더가 쓰는 값이라 일반 스켈레톤엔 없다. 크기 = 조인트 bbox × 0.015.
- **SkinCluster**: 루트부터 재귀. plane 의 법선 쪽 버텍스를 그 조인트에 1.0 → 자식 plane 이(priority 내림차순) 그 안에서 다시 가져감 → 나머지는
  최저 priority 루트 plane. 평평한 plane 은 **무한 평면** 판정(크기 무관), 휜 plane 은 버텍스마다 Python `closestPoint`. 끝에 이웃 평균 스무딩 2회.
- **Mirror**: 월드 CV 의 X 를 뒤집고 V 순서를 뒤집어 반대편 plane 에 월드로 쓴다. 가운데 plane 은 CV 미러 테이블. 좌우 판정 · 짝은 전부 이름.
- `_placePlaneBetweenHierarchies`(Between Chains 의 원형): 두 체인(최대 5 조인트)의 중점 줄을 따라 U = 조인트 수, V = 3 인 휜 plane 을 만든다.
  V 행 0/1/2 = 중점 + cross / 중점 / 중점 − cross, `cross = (A − 중점) × (다음 중점 − 중점)`, 길이 = 0.25 × |B − A|.
- `cutGeo` + `makeProxyMeshes`: plane 계층대로 메시를 실제로 자르고(`polySplit`, 휜 plane 은 컴파일 플러그인 `kt_findClosestPoints`) 조인트별로 합쳐 프록시.

---

## 4. 테스트 씬 실측 (2026-12-01, mayapy 2024)

파일 `D:\D__02.Art\D__Asset\D__Character\D__TBM\D__Rig\D__Revision\JP__TBM_Basic_1050.mb` (열기 4.5 초, cm, Y-up, 레퍼런스 없음).
시험은 환경 변수 `JUN_A00650_TBM` 로 경로를 받고, 없으면 위 경로, 파일이 없으면 **건너뛴다**. **저장 금지.**

### 4-1. 구조

| 항목 | 값 |
|---|---|
| `|TBM_n_All_xx_grp|Root_Body` | 조인트 118 (최상위 `root`, UE 마네킹식 이름 `pelvis` · `spine_01~05` · `thigh_l` · `upperarm_r` …) |
| `|TBM_n_All_xx_grp|Root_Hair` | 조인트 403 — **바디 조인트와 같은 이름 84개**(`root|pelvis|thigh_l|…` 경로까지 같고 최상위 그룹만 다름) |
| 세트 `auxJnt` | 조인트 50, **전부 `Root_Body` 아래**(corrective · bicep · scap · **twist** 조인트 등). 하위 세트 없음 |
| `Root_Body` − `auxJnt` | **68 조인트** = plane 대상 |
| 축 | 왼쪽 +X 가 자식 방향, 오른쪽 −X(behavior 미러), `root` 는 +Y. `clavicle_*` 의 부모는 `spine_04` |
| 메시 | `TBM_n_Body_xx_geo` 19,709 vtx (skinCluster `skinCluster__TBM_Body1`, 인플루언스 92) · Face 21,537 · Hair 64,949 · 블렌드셰이프 타겟 다수 |
| dagPose | `bindPose1 … bindPose90` 다수 → 바인드 포즈 판정은 dagPose 가 아니라 **skinCluster `bindPreMatrix`** 로(§7-6) |

### 4-2. 같은 이름

`cmds.ls('thigh_l')` 은 2개를 돌려준다. **짧은 이름을 쓰는 순간 틀리거나 죽는다** → 툴 전체가 **풀패스(+ UUID 보관)** 로만 다룬다.
미러 짝도 짧은 이름 검색 금지 — 경로 조각별로 미러해 **같은 최상위 그룹 안의 경로**를 만든다(§7-5).

### 4-3. plane 구속 · Delete 키 (실측)

- `nurbsPlane(ch=False)` 를 그룹(항등) 밑에 두고 `calf_l.worldMatrix[0] → plane.offsetParentMatrix` 직결 → plane 월드 행렬 = 조인트 월드 행렬(오차 1e-5 이하).
- `cmds.delete(plane)` 후 **새로 생긴 노드 중 남은 것 0개**. multMatrix · decompose 가 없으니 고아 노드가 생길 수 없다.
- → **삭제 = Delete 키.** 계층을 씬에 저장하지 않으므로(§2) 지운 plane 의 영역은 다음 Bind 때 자동으로 부모 쪽으로 합쳐진다.

### 4-4. 분할 스파이크 (`tests/spike_tbm_auto_classify.py`, Body 메시, 조인트 위치 · 버텍스 월드 좌표, 평평한 plane)

| 방식 | 웨이트 받은 조인트 | 좌우 교차 버텍스 | 시간 |
|---|---|---|---|
| 원본(Kangaroo) 중첩 반공간, 손보지 않은 plane | 17 / 68 | 280 | 0.01 s |
| + Branch Gate(형제 가지를 가까운 뼈 영역으로 제한) | 17 / 68 | 0 | 0.15 s |
| + 허브(자식이 plane 옆 · 뒤로 갈라지는 조인트는 plane 으로 자르지 않음) | 20 / 68 | 0 | 0.16 s — **A 포즈 팔이 척추 plane 뒤로 빠져 손 · 아래팔 0** |
| **Auto: 가까운 뼈 + plane 경계** | 63 / 68 | 0 | 0.12 s — `root` 가 바닥에서 563 vtx 가져감 |
| **Auto + `root` plane 없음** | **62 / 68** | **0** | **0.12 s** |

예 (Auto + root 없음): pelvis 539 · spine_01 509 · clavicle_l 205 · upperarm_l 821 · lowerarm_l 557 · hand_l 344 · index_01_l 187 · thumb_01_l 56 ·
thigh_l 810 · calf_l 604 · foot_l 394 · ball_l 1238. 0: `ball_l_end` · `ball_r_end` · `head_end` · `neck_01` · `neck_02`(목은 Face 메시) · `root`.
plane 경계로 바뀐 버텍스 1,242개(관절 근처를 정확히 가른 몫).

→ 결론: **Auto 를 기본**으로. 원본 방식은 `Kangaroo` 모드로 남긴다. **원점의 최상위 조인트(`root`)는 기본으로 plane 을 만들지 않는다**(`Skip origin root`).

---

## 5. 분할 알고리즘 (core `segment_classify.py` — numpy 만, 씬을 바꾸지 않음)

### 5-1. 입력

```python
class PlaneInfo:            # segment_data.collect(group) 이 만든다
    joint: str              # 풀패스
    parent: int             # 같은 그룹에서 plane 있는 가장 가까운 조상의 인덱스, 없으면 -1
    children: list          # 위의 역
    pos: np.ndarray (3,)    # 조인트 월드 위치
    normal: np.ndarray (3,) # plane 법선(월드) — 평평한 plane
    flat: bool              # CV 가 한 평면(SVD 최소 특이값 < 1e-4 × 크기)
    samples / sample_normals# 휜 plane 일 때만: 월드 샘플 점 · 법선 (U×V×8 격자)
    dag: MDagPath           # 휜 plane 정밀 판정용
    priority: int
    between: int            # Between Chains 짝 조인트 plane 인덱스(-1 없음)
    skin_joint: str         # 스킨할 조인트(기본 joint)
```

### 5-2. 부호 거리 `side(points, plane)`

- 평평: `d = (p − pos) · normal`.
- 휜: ① numpy 로 가장 가까운 샘플 점 → `d0 = (p − s) · n_s` ② `|d0| < 2 × 샘플 간격` 인 점만 `MFnNurbsSurface.closestPoint(p, space=kWorld)` +
  `normal(u, v, kWorld)` 로 정확히. **plane 을 복제하지 않는다**(원본 B-O2). 앞 = `d >= 0`(원본과 같은 등호).

### 5-3. Auto (기본)

```
1. 뼈 선분: plane 마다 (자기 → plane 있는 자식) 선분, 소유 = 자기.
   자식이 없으면 (자기 → 자기 + normal × 0.5 × 부모 뼈 길이), 부모도 없으면 길이 = 조인트 bbox 대각선 × 0.05.
2. 버텍스마다 가장 가까운 선분 nseg, owner = 소유(nseg).      # 4096 행씩 잘라 (V, S) 거리 — 메모리 고정
3. plane 경계: 조인트를 깊이 순(위 → 아래)으로, 부모 p 가 있는 plane c 마다
     A: nseg == (p→c) 선분 이고 side(c) >= 0  → owner = c       # 관절을 넘어간 부모 뼈 쪽 버텍스
     B: owner == c 이고 nseg ∈ c 의 선분 이고 side(c) < 0 → owner = p  # 관절 안쪽으로 들어온 자기 뼈 쪽 버텍스
4. Between Chains plane(§7-7)이 있으면: nseg 가 A 체인 ∪ B 체인 선분인 버텍스를 side 로 다시 나눠
   앞 → B 체인 선분 중 가장 가까운 것, 뒤 → A 체인 선분 중 가장 가까운 것.
```

### 5-4. Kangaroo (원본과 같은 의미)

§3 의 중첩 재귀 그대로. 형제 순서 = priority 내림차순(같으면 수집 순서 — 골든 시험 씬은 동률을 피한다).
leftover = **가장 가까운 뼈 선분의 조인트**(§1 결정). `Original leftover` 체크 시 원본처럼 최저 priority 루트.
메시별 배열은 리스트로 다루고 `np.copy(list)` 를 쓰지 않는다(원본 B1).

### 5-5. 출력

`owner: np.ndarray (V,) int` — plane 인덱스. 스킨 쓰기(§7-6) · Preview · Proxy 가 같은 결과를 쓴다.

---

## 6. 씬 데이터

```
segPlanes_GRP                 transform, segPlaneGroup=True(bool, 마커), t/r/s 잠금(항등 유지)
│     .segExclude[]  message ← 제외 조인트.message   (Exclude Joints 리스트, §7-1)
├─ spine_01_segPlane          transform: t/r/s 0 잠금, offsetParentMatrix ← spine_01.worldMatrix[0]
│     shape: nurbsSurface (CV = 조인트 로컬 좌표, 히스토리 없음)
│     .segJoint      message ← spine_01.message      (필수)
│     .segPriority   long   (Create 때 자동값, 사용자 편집)
│     .segNormal     enum   Auto:+X:-X:+Y:-Y:+Z:-Z    (Create 때 쓴 모드 — Re-aim 때 다시 씀)
│     .segBetween    message ← 짝 체인 루트 조인트     (Between Chains, 없으면 비연결)
│     .segSkinJoint  message ← 다른 조인트(선택)        (P1, 비면 segJoint)
└─ ...                         ← plane 은 전부 그룹 바로 밑, 서로 중첩하지 않는다
```

- **그룹은 여러 개 가능**(같은 씬의 Body · Hair 처럼). 이름은 사용자가 정한다(기본 `segPlanes_GRP`). 찾을 때는 이름이 아니라 `segPlaneGroup` 어트리뷰트.
- plane 이름 = `<조인트 짧은 이름>_segPlane`(겹치면 마야가 번호를 붙인다 — 이름은 보기용, 링크는 message).
- 그룹 안에서 **같은 조인트에 plane 이 둘**이면 경고하고 첫 번째만 쓴다.
- 조인트가 지워지면 `segJoint` 가 끊긴다 → 수집 때 건너뛰고 로그 `Plane '…' has no joint - skipped.`

---

## 7. 기능 명세 (UI 문자열은 영어 그대로)

창: `A00650 SegmentSkin vXX.XX`. 탭 `Planes` · `Mirror` · `Skin` · `Proxy`. 아래 공용 로그(`JUN_mod_log_qt_v01`). 탭 높이 공용 `MOD_tabFit_qt_v01`.
뼈대는 `A00630_MotionPathEditor` 의 `launch.py` · `app/ui/main_window.py` 구조를 복제한다(Maya 메인 창 부모, 단일 인스턴스, 닫을 때 콜백 정리).
모든 씬 변경 버튼 = **undo 한 번**(`Framework.core.maya_undo.undo_chunk`). 설정(U · V · Size · Normal · 체크박스 · 마지막 그룹)은 A00630 과 같이 `optionVar`(접두 `JUN_A00650_`)에 저장.

### 7-1. Planes 탭 — 만들기

| 위젯 | 동작 |
|---|---|
| `Plane Group` 콤보(편집 가능) + `New` | 씬의 마커 그룹 목록. 새 이름이면 Create 때 만든다 |
| Joints 리스트 (공용 TSL, Order 꺼짐) | `Add Selected` · `Add Hierarchy`(고른 조인트 + 자손 조인트) · `Remove` · `Clear`. 풀패스 보관, 표시는 짧은 이름(공용 TSL name_display) |
| **`Exclude Joints` 리스트** (공용 TSL, Joints 리스트 옆) | 제외할 조인트. 공용 TSL 의 `Set` · `Add` · `Del` · `Clear`(리스트업 · 추가 · 삭제). 마야에서 **세트를 골라 Add/Set 하면 그 멤버 조인트**(세트 안의 세트까지)를 펼쳐 넣는다 → `auxJnt` 세트 클릭 + Add 한 번. 조인트가 아닌 것은 건너뛰고 로그. **Add Hierarchy · Create 둘 다 적용.** 목록은 **plane 그룹 노드에 저장**(`segExclude` multi message ← joint.message) — 씬과 함께 저장되고 그룹을 고르면 다시 읽힌다. 그룹이 아직 없으면 창에만 들고 있다가 Create 때 같이 쓴다 |
| `Skip origin root` 체크(기본 켬) | 리스트의 최상위 조인트가 월드 원점(거리 < bbox × 0.001)에 있으면 plane 을 만들지 않는다 |
| `U` · `V` 스핀(기본 4 · 4, 2~20) · `Size` 슬라이더(0.2~2.0, 기본 0.6) | CV 수 · 크기(뼈 길이 비율) |
| `Normal` 콤보 `Auto / +X / -X / +Y / -Y / +Z / -Z` | §7-2 |
| **`Create Planes`** | 리스트 조인트(제외 · 원점 루트 뺀 것)마다 plane. 그 그룹에 같은 조인트 plane 이 있으면 건너뜀(`Recreate existing` 체크 시 모양 다시) |
| **`Add Planes to Selected`** | **마야에서 고른 조인트**마다 지금 그룹에 plane 을 추가(리스트 · Exclude Joints 무관 — 사용자 의도 우선). 원하는 조인트에 plane 을 더하는 기능 |
| 삭제 | **Delete 키**(별도 버튼 없음). 툴 트리는 노드 삭제 콜백으로 자동 갱신 |

### 7-2. 법선 · 크기 · 모양 (core `plane_builder.py`)

- `Auto`: 방향 = 조인트 → (같은 그룹에 plane 을 받을 / 받은) 자식 조인트들 방향의 평균(정규화 후). 평균 길이 < 1e-3 이면 첫 자식.
  그런 자식이 없으면 **실제 자식 조인트들**(S3 보완 — 끝 조인트에 plane 이 없어도 무릎 plane 이 발 쪽을 본다, 원본 규칙과 일치).
  자식이 아예 없음 → 부모(plane 대상 조상) → 조인트 방향. 그것도 없으면 조인트 로컬 +X.
- `±X/Y/Z`: 조인트 로컬 축 고정(원본과 같게 하려면 왼쪽 `+X`, 오른쪽은 원본이 뒤집으므로 `Auto` 가 원본과 같다 — §4-1 축 실측).
- 생성: `cmds.nurbsPlane(ax=로컬방향, w=크기, lr=1, u=U-3 (최소 1), v=V-3 (최소 1), d=3, ch=False)` → 그룹 밑으로 → `offsetParentMatrix` 연결.
  `ax` 를 **조인트 로컬 좌표**로 주면 CV 가 바로 조인트 로컬에 놓인다(트랜스폼 항등).
- 크기 = (조인트 → 첫 자식 거리) × Size. 자식 없으면 부모 뼈 길이 × 0.5 × Size. 0 이면 bbox 대각선 × 0.05.
- 자동 priority: 형제(같은 부모 plane) 중 **부모 법선 방향으로 더 멀리 있는 것이 높게**(10 간격). Kangaroo 모드에서 쓰고 Auto 에선 동률 처리에만.

### 7-3. Planes 탭 — 트리

열: `Plane` · `Joint`(짧은 이름, 툴팁 풀패스) · `Priority`(스핀, 바로 setAttr) · `Normal`(콤보, 바꾸면 Re-aim) · `CV`(UxV) · `Verts`(마지막 Bind / Preview 결과, 0 이면 회색).
계층은 §6 규칙으로 계산해 보여 준다(아웃라이너는 평평). 행 클릭 = plane 선택. 버튼:

| 버튼 | 동작 |
|---|---|
| `Select Joint` / `Select Plane` | 행 ↔ 씬 |
| `Rebuild` | 고른 plane 의 CV 수를 U/V 로(지금 모양을 샘플해서 다시 맞춤, `ch=False`) |
| `Reset Shape` | 평평한 기본 모양으로(원본 B8 처럼 임시 노드 남기지 않음) |
| `Re-aim` | Normal 모드대로 법선만 다시(모양은 법선 축 기준 회전) |
| `Flip Normal` | `reverseSurface(d=1, ch=False)` |
| `Select Empty Planes` | `Verts` 0 인 plane 선택 → 사용자가 Delete |
| `Refresh` | 다시 읽기 |

### 7-4. Skin 탭

| 위젯 | 동작 |
|---|---|
| `Plane Group` 콤보 | 이 그룹의 plane 만 쓴다(다른 스켈레톤 plane 과 섞이지 않게) |
| Meshes 리스트(TSL) | 메시 트랜스폼. 컴포넌트를 고르고 Add 하면 그 버텍스만(행에 `(n vtx)`) |
| `Mode` 라디오 `Auto (nearest bone + planes)` (기본) / `Kangaroo (nested planes)` | §5 |
| `Original leftover` 체크 | Kangaroo 모드만 |
| `Smooth` 스핀(기본 2, 0~20) · `Max Influences` 스핀(기본 0 = 제한 없음) | §7-6 |
| `Target` 라디오 `New skinCluster` (기본) / `Existing skinCluster` | Existing: `Joint Locks` 콤보(Ignore / Keep Locked / Only Add / Only Remove) · `Blend` 0~1 |
| 바인드 포즈 줄 | `Bind pose: OK` / `Bind pose: N joints moved` + `Go to Bind Pose` |
| `Preview` 토글 | §7-8 |
| **`Bind`** | §7-6 |

### 7-5. Mirror 탭 (core `plane_mirror.py`)

- 짝 찾기 `mirror_pair(joint)`: ① 풀패스를 `|` 로 쪼개 **조각마다** `mirror_tokens.opposite_name` → 다시 이은 경로가 존재하면 짝
  (`|…|Root_Body|root|pelvis|thigh_l` → `…|Root_Body|root|pelvis|thigh_r`, Root_Hair 로 새지 않는다).
  ② 없으면 **같은 최상위 그룹 아래** 조인트 중 미러 위치(축 뒤집기)에서 허용 오차(bbox × 0.002) 안의 가장 가까운 것.
  ③ 조인트 자신이 미러 위치에 있으면(축 좌표 |x| < 오차) **가운데**.
- 표: `Source` · `Target` · `By`(Name / Position / Middle / —). 행을 고르고 `Set Target`(마야에서 고른 조인트로 수동 지정, 세션 동안 유지).
- `Axis` X(기본)/Y/Z · `Direction` `L -> R` / `R -> L`(가운데 plane 의 어느 절반을 원본으로 할지, 사이드는 "고른 쪽 → 반대쪽").
- `Mirror Selected` / `Mirror All`. `Create missing planes` 체크(기본 켬): 대상 조인트에 plane 이 없으면 §7-2 로 만든 뒤 모양 복사(원본 B6 수정).
- 사이드 모양: 원본 월드 CV → 축 반전 → **V 방향 CV 순서 반전**(반사로 뒤집힌 법선 복구) → 대상 조인트 월드 역행렬로 로컬 → CV 쓰기.
  CV 수가 다르면 대상을 원본 U/V 로 Rebuild 먼저. 쓴 뒤 대상 법선 · 대상 aim 내적이 음수면 `Flip`(안전장치, 로그).
- 가운데: CV 마다 미러 위치에 가장 가까운 CV 를 짝으로, Direction 의 원본 절반을 반대 절반에 복사, 축 위 CV 는 축 좌표 0.
- priority · normal 모드 · segBetween(짝 조인트의 미러) 도 복사.

### 7-6. Bind (core `skin_writer.py`, `bind_pose.py`)

1. 바인드 포즈: 메시에 skinCluster 가 있으면 인플루언스마다 `worldMatrix` 와 `inverse(bindPreMatrix[i])` 비교(1e-3). 없으면 검사 생략.
   어긋나면 경고(진행은 함). `Go to Bind Pose` = `bindPreMatrix` 역행렬로 조인트 월드 행렬 복원(애님 커브가 있으면 경고만).
2. 점: 메시 월드 좌표(`MFnMesh.getPoints(kWorld)`) — 지금 포즈 기준(원본과 같음).
3. `classify` → owner. 스킨 조인트 = plane 의 `segSkinJoint` 또는 `segJoint`.
4. **New**: 메시에 skinCluster 가 있으면 중단(`… already has a skinCluster - use Existing or unbind first.`).
   실제 쓰인 조인트만 인플루언스로 `cmds.skinCluster(joints, mesh, toSelectedBones=True, bindMethod=0, normalizeWeights=1, obeyMaxInfluences=False, name=<mesh 짧은 이름>_segSkin)`
   (조인트 · 메시는 **풀패스로** 넘긴다).
   **Existing**: 히스토리의 첫 skinCluster(A00275 `skin_clusters` 와 같은 규칙). 빠진 인플루언스는 `skinCluster(e, addInfluence, weight=0, lockWeights=False)`.
5. 웨이트 행 = 원-핫(owner) → 스무딩: 이웃 평균 반복(같은 메시 위상, 컴포넌트 선택이면 그 버텍스만 갱신, 이웃은 전체에서 읽음) — numpy.
   Existing 이면 Joint Locks(A00275 의 4모드 공식과 같은 값) · Blend(옛 웨이트와 섞기).
6. Max Influences > 0: 행마다 큰 순 N 개만 남기고 재정규화.
7. 쓰기 (**S4 결정: 플러그인 명령 `segSkinSetWeights` — 실씬 Body 1.02 s, setAttr 는 5.62 s**): 처음 계획은 구간 `setAttr skin.weightList[v].weights[a:b]`(undo 됨, A00275 `skin_weights_common._write_weights` 와 같은 방식, 코드는 이 툴 core 에 둔다 —
   툴끼리 import 금지: 릴리스 빌더가 툴 + Framework 만 복사). **S4 에서 Body 19,709 vtx 쓰기 시간을 잰다. 3 초 넘으면**
   `MFnSkinCluster.setWeights` + 옛 웨이트를 들고 undo 하는 방식(`Framework` 에 undoable 명령 추가)을 S4 안에서 결정 · 기록.
8. 로그: `Bound <mesh>: <n> verts, <k> joints (<sec> s). Empty planes: a, b, c` · 트리 `Verts` 갱신.

### 7-7. Place Between Chains (P2, S7)

- Planes 탭 버튼 `Place Between Chains` — 마야에서 체인 루트 조인트 **A, B 두 개**를 순서대로 고른다(선택 순서는 공용 TSL `maya_selection` 의 Order 규칙).
- 체인 = 루트에서 시작해 plane 대상 자식(첫 번째)을 따라 최대 5개, 두 체인 중 짧은 쪽 길이 n(≥ 2).
- B 의 plane(없으면 만든다)을 **U = n, V = 3 CV** 로 다시 만들고 §3 공식으로 CV 를 놓는다(월드 → B 로컬). `segBetween ← A.message`.
- Auto: §5-3 4단계 규칙. Kangaroo: 원본처럼 이 plane 이 B 의 plane 모양 그 자체.
- 시험 씬: TBM 손가락 `index_01_l` / `middle_01_l`.

### 7-8. Preview (P1, S6)

- `Preview` 켜면 Meshes 의 메시마다 임시 color set `segPreview` 를 만들고 owner 별 색(조인트 인덱스 → HSV 골든 비율)으로 칠한 뒤 표시.
  끄면 color set 삭제 + 원래 current color set · `displayColors` 복원. plane 을 고치고 `Preview` 를 다시 누르면 갱신.
- 씬에 남는 것 없음(끌 때). 창 닫기 · 새 씬 때 자동으로 끈다.

### 7-9. Export / Import (P1, S6)

- JSON: `{"version":1, "group":…, "planes":[{"joint": 풀패스, "joint_short":…, "u":…, "v":…, "cvs":[[x,y,z]…] (조인트 로컬), "priority":…, "normal":…, "between": 풀패스|null}]}`.
- Import 짝 찾기: 풀패스 → (네임스페이스 뺀) 풀패스 → 같은 최상위 그룹 안 짧은 이름 유일 일치 → 없으면 건너뛰고 로그.

### 7-10. Proxy 탭 (P2, S8 · S9)

| 위젯 | 동작 |
|---|---|
| `Plane Group` · Meshes(Skin 탭과 공유하지 않고 따로) · `Mode`(Auto/Kangaroo) | 분할은 §5 와 같다 |
| `Split` 라디오 `Faces (no cut)` (S8, 기본) / `Cut at planes` (S9) | |
| **`Make Proxies`** | 결과 그룹 `segProxy_GRP`(마커 `segProxyGroup`) 밑에 조인트마다 메시 하나 `<조인트>_proxy` |
| `Delete Proxies` | 그 그룹 삭제 |

- Faces: 면의 버텍스 owner 다수결(동률 = 면 중심에서 가까운 뼈)로 면을 나눠 `duplicate` 후 나머지 면 삭제 → 히스토리 삭제.
- **프록시도 유틸 노드 없이 따라가게**: 점을 조인트 월드 역행렬로 로컬화해 쓰고 `joint.worldMatrix[0] → proxy.offsetParentMatrix`(plane 과 같은 방식).
- Cut(S9): 조인트 경계 plane 마다 교차 에지를 찾아 `polySplit`(원본 `splitMesh` 의 수학, 휜 plane 은 §5-2 정밀 판정 — 컴파일 플러그인 없음) 후 Faces 와 같은 처리.

---

## 8. 원본 에러 · 리팩토링 · 최적화 (새 툴에서 처리)

| # | 원본 | 문제 | 근거 | 새 툴 |
|---|---|---|---|---|
| B1 | `createSkinCluster` `np.copy(xNewFrontIds)` | 메시 2개 이상이면 길이 다른 배열 리스트 → **ValueError** | **실측** mayapy numpy 2.2.6 | §5-4 리스트로 |
| B2 | `getTagAttrData` | 빈 문자열이면 `UnboundLocalError`, `eval` | 코드 | plane 어트리뷰트 |
| B3 | `_createPlaneREC` | `sCrossHierarchy` 계산만 하고 안 넘김, 가변 기본 인자 | 코드 | §7-7 |
| B4 | `createPlanesSelected` | `_planes` 계층 밖 → SkinCluster 가 무시. 크기 · 잠금 · `_r_` 규칙 불일치 | 코드 | Create / Add 한 규칙 |
| B5 | `createPlanes` | `_planes` 있으면 `_planes1` 생성, 나머지는 `'_planes'` 리터럴 | 코드 | 마커 그룹 |
| B6 | Mirror(반대편 없음) | `duplicate` → 왼쪽 부모 밑, 구속 없음 | 코드(S5 시험으로 우리 쪽 수정만 확인) | §7-5 Create missing |
| B7 | `mirrorSelectedPlanes` | priority 미복사 | 코드 | 복사 |
| B8 | `rebuildPlane(bResetShape)` | `deletemeplane` + blendShape 잔류 | 코드 | Reset Shape |
| B9 | `exportPlanes` | 잠금 해제 후 복구 안 함, 이름 규칙 의존 | 코드 | §7-9 |
| B10 | `createSkinCluster` | 기존 skinCluster 를 이름으로만 | 코드 | 히스토리 |
| B11 | 전역 | 짧은 이름 → 같은 이름 조인트에서 죽음 | 코드 + §4-2 | 풀패스 |
| B12 | `arePointsOnPlane` | 같은 계산 N 번, 일직선 CV 에서 0 법선 | 코드 | SVD |
| B13 | 전역 | 지금 포즈 기준인데 바인드 포즈 검사 없음 | 코드 | §7-6 1 |
| B14 | 알고리즘 | 손보지 않은 plane 으로는 갈라지는 가지(다리 좌우 · A 포즈 팔)가 틀림 | **실측** §4-4 | Auto 모드 |
| B15 | `_createCleanPlane` | 구속된 plane 을 duplicate → freeze. t/r/s 가 아직 평가 안 됐으면 복제본이 0 → **원점 plane(법선 +X)** 으로 판정. 헤드리스에서만(GUI 는 뷰포트가 평가) | **실측** S3 골든(팔꿈치 8 vtx) | plane 을 복제하지 않는다 |
| R1~R5 | 전역 상태 · 섞인 책임 · 흩어진 이름 규칙 · print · 밀집 행렬 | | 코드 | 순수 `classify` → owner 배열, `segment_data` 한 곳 |
| O1~O6 | 휜 plane 버텍스별 Python · plane 복제 · 메시별 반복 · 매번 refresh · 큰 인덱스 행렬 · 평면 판정 루프 | | 코드 | §5-2 · 메시 이어 붙이기 · refresh 없음 · SVD |

---

## 9. 파일 구조 · API

```
JUN_All/tools/A00650_SegmentSkin/
├── __init__.py                 # from .launch import run
├── launch.py                   # run(reload_module=False) - A00630 과 같은 모양
├── __dragDrop_A00650.py        # 드롭 설치(끝에 sys.modules.pop(__name__))
├── icon/A00650_SegmentSkin.png # 새 툴 아이콘 규칙
├── CHANGELOG.md
├── app/config/version.py       # VERSION, LAST_UPDATE
├── app/core/
│   ├── segment_data.py
│   │     find_groups() -> [group]                         ensure_group(name) -> group
│   │     planes_in(group) -> [plane]                       plane_joint(plane) -> 풀패스|None
│   │     collect(group) -> [PlaneInfo]  (부모/자식 계산, 월드 법선 · 샘플)
│   │     expand_hierarchy(joints) -> [풀패스]              joints_from_selection(items) -> [풀패스]  (세트 = 멤버 조인트로 펼침)
│   │     get_exclude(group) -> [풀패스]                set_exclude(group, joints)  (segExclude multi message)
│   │     origin_root(joints, tol) -> 풀패스|None
│   ├── plane_builder.py
│   │     create_planes(joints, group, u, v, size, normal_mode, recreate=False) -> (made, skipped, messages)
│   │     add_planes(joints, group, ...)   rebuild(planes, u, v)   reset_shape(planes)   reaim(planes, mode)   flip(planes)
│   │     aim_direction(joint, target_joints, mode) -> 월드 벡터
│   ├── plane_mirror.py
│   │     mirror_pair(joint, axis) -> (target, by)   mirror_planes(planes, axis, direction, create_missing) -> messages
│   ├── segment_classify.py     # numpy 만 (MFnNurbsSurface 는 휜 plane 정밀 판정에만)
│   │     classify(points, infos, mode=AUTO, original_leftover=False) -> owner (V,)
│   ├── skin_writer.py
│   │     bind(meshes, group, mode, smooth, max_inf, target, locks, blend) -> messages
│   ├── bind_pose.py            # moved_joints(mesh) -> [..]   go_to_bind_pose(mesh)
│   ├── preview.py              # show(meshes, group, mode) / hide()
│   ├── plane_io.py             # export_planes(group, path) / import_planes(path, group)
│   ├── between.py              # place_between(joint_a, joint_b, group)
│   └── proxy.py                # make_proxies(meshes, group, mode, split) / delete_proxies()
├── app/ui/
│   ├── main_window.py   planes_tab.py   mirror_tab.py   skin_tab.py   proxy_tab.py
└── tests/
    ├── run_all.py               # 아래를 하나씩 mayapy 서브프로세스로, 요약 출력
    ├── scene_builder.py         # 합성 스켈레톤(이름 임의 · Y-down · Z aim · 같은 이름 · 네임스페이스) + 원기둥 메시
    ├── spike_tbm_auto_classify.py   # (있음) §4-4 근거
    ├── test_planes.py   test_classify.py   test_skin.py   test_mirror.py
    ├── test_tbm_scene.py        # §10-2 (JUN_A00650_TBM, 없으면 skip)
    ├── test_golden_kangaroo.py  # §10-3 (JUN_KANGAROO_DIR, 없으면 skip)
    ├── test_ui_offscreen.py   test_between.py   test_proxy.py
```

공용: `Framework.core.maya_skin`(skin_fn · logical_indices · weight_indices) · `maya_undo.undo_chunk` · `mirror_tokens` ·
`Framework.qt` TSL · log · tabFit · progress · sliderStyle. Qt 는 A00630 과 같은 바인딩(`Framework.qt.qt`).

---

## 10. 시험

### 10-1. 합성 씬 (`scene_builder.py`, 항상 실행)
- 이름 `hipsA`, `legLeft_1` … 같은 임의 이름, 그룹 없음 / 깊은 그룹, Y-down 체인 · Z aim 체인 → 법선이 자식 방향(내적 > 0.99).
- 같은 이름 조인트 두 벌(`grpA|…|arm`, `grpB|…|arm`) — 한쪽 plane 의 `segJoint` 가 정확한 쪽, 미러가 다른 벌로 새지 않음.
- 네임스페이스 조인트.
- Create 두 번 → plane 수 그대로(B5). Delete 한 plane → 다음 Bind 에서 그 영역이 부모로(§4-3).
- 메시 2개(정점 수 다름) Bind OK(B1). undo 한 번에 Create · Bind · Mirror 가 원래 노드 집합으로.

### 10-2. 테스트 씬 TBM (`test_tbm_scene.py`)

| # | 확인 | 기준 (2026-12-01 실측값) |
|---|---|---|
| T1 | `Add Hierarchy`(Root_Body 의 `root`) + `Exclude Joints` 에 `auxJnt` 세트를 골라 Add | 리스트 68, 전부 `|TBM_n_All_xx_grp|Root_Body|` 로 시작 |
| T2 | `Create Planes`(Skip origin root 켬) | plane 67, `root` 없음, 모든 `segJoint` 가 Root_Body 쪽(Root_Hair 0) |
| T3 | plane 이 조인트를 따라감 | plane 월드 행렬 = 조인트(1e-5), 법선 · aim 내적 > 0.99 |
| T4 | Bind Auto — 중복 메시(`duplicate` + 히스토리 삭제한 Body) | 웨이트 받은 조인트 ≥ 60(스파이크 62), 좌우 교차 0, 인플루언스 전부 Root_Body, 분할 < 1 s |
| T5 | Delete 키로 `lowerarm_l` plane 삭제 후 Bind | 잔여 노드 0, 그 영역이 `upperarm_l` 로 |
| T6 | `Add Planes to Selected`: `thigh_twist_01_l`(auxJnt) 선택 | plane 추가, Bind 에서 그 조인트가 허벅지 일부를 받음 |
| T7 | Root_Hair 일부 조인트에 다른 그룹 `segPlanesHair_GRP` | Body Bind(Root_Body 그룹) 결과가 T4 와 동일 |
| T8 | `upperarm_r` plane 지우고 Mirror All L→R | Root_Body 의 `upperarm_r` 에 다시 생성, 월드 CV 가 미러(1e-4), Root_Hair 와 무관 |
| T9 | 각 조작 undo 한 번 | 노드 집합 · 웨이트 원래대로 |
| T10 | Between Chains `index_01_l`/`middle_01_l` | 두 손가락 사이 버텍스가 경계 기준으로 갈림 |
| T11 | Proxy Faces | 조인트별 메시, 면 수 합 = 원본 면 수, 조인트를 돌리면 따라감 |
| T12 | 기존 skinCluster(원본 Body)에 Existing 모드 | 오류 없음, 인플루언스 추가분 기록 |

### 10-3. 원본 대조 (`test_golden_kangaroo.py`, [[kangaroo-headless-golden-test]])
- 원본 로드: `sys.path` 에 `…\0010_kangaroo\scripts`, `kt_cmdUndo` 플러그인, `report.report = Dummy()`.
- 씬: `skeleton` 그룹 + `jnt_m_/l_/r_` 작은 바디 + 메시 **1개**. 원본 `createPlanes` → `createSkinCluster(iSmoothIterations=0)` 웨이트 argmax ↔
  새 툴 `Kangaroo` 모드 owner **전부 같음**. 휜 plane(CV 이동) 케이스도.
- 같은 씬을 임의 이름 + 그룹 없음으로 바꿔도 새 툴 결과 동일(조건 제거의 증명).

### 10-4. UI 오프스크린 (`test_ui_offscreen.py`, QApplication 을 standalone 보다 먼저 [[qapplication-before-maya-standalone]])
탭 4개, 버튼 배선, 트리 priority 편집 → 어트리뷰트, Exclude Joints 리스트(세트 펼침 · 그룹 저장 · 그룹 바꾸면 다시 읽기).

---

## 11. 위험 · 대응

| 위험 | 대응 |
|---|---|
| 웨이트 쓰기 속도(setAttr 행 단위) | S4 에서 측정, 3 초 넘으면 §7-6 7 대안 |
| 자식 많은 조인트(가슴 · 손)의 Auto 법선 | Auto 분할은 법선보다 뼈 거리 비중이 커서 영향 작음(실측 clavicle · finger 정상). 트리에서 Normal 변경 가능 |
| 휜 plane 근사 띠 폭 | 골든 시험에 휜 plane 케이스, 띠 = 샘플 간격 × 2 로 시작 |
| `root` 같은 비변형 조인트 | `Skip origin root` 기본, 그 밖은 `Select Empty Planes` / Delete |
| 목처럼 다른 메시에 있는 부위 | 0 vtx plane 은 로그 · 회색 표시만(오류 아님) |
