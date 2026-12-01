---
title: A00650_Segments — 평면(plane)으로 메시를 잘라 바인딩하는 툴 계획서 (Kangaroo Segments 재구현)
aliases: [A00650, Segments, SegmentSkin, 세그먼트 스킨, plane bind, Kangaroo Segments]
tags: [plan, maya-python, rigging, skincluster, kangaroo, A00650]
updated: 2026-12-01
---

# A00650_Segments — 평면으로 메시를 잘라 바인딩하는 툴 계획서

> 작성 2026-12-01 · 상태: **계획 (구현 전)** · 아키텍처 (B) Maya 내 PySide 툴
>
> 요청 (2026-12-01):
> - `0020_maya_plugin/0010_kangaroo` 를 분석한다. 특히 **Segments 탭의 Create · Mirror · SkinCluster**.
> - 같은 기능의 새 툴을 만든다. 단 원본의 조건(조인트가 `skeleton` 그룹 안 + `jnt_m/l/r` 접두사)
>   **없이 원하는 조인트만 리스트업**해서 plane 을 만들 수 있는지, 그러려면 무엇이 더 필요한지 답한다.
> - SkinCluster 바인딩에 필요한 **다른 탭의 기능**, 알면 유용한 기능을 구현 목록에 넣는다.
> - 원본의 **에러 · 리팩토링 · 최적화** 거리를 구현 작업으로 기록한다.
> - 경로는 `A00650_Segments`. 더 좋은 이름이 있으면 추천한다.
>
> 원본은 **읽기 전용 참고**다 ([[kangaroo-plugin-external-readonly]]). 원본 헤더에 따르면 코드 추출 · 재배포는 금지이고
> skinCluster 툴은 사내 사용에도 라이선스가 필요하다(라이선스 인보이스는 같은 폴더에 있다).
> → **코드를 복사하지 않고 알고리즘을 우리 코드로 다시 쓴다.** 툴은 사내용으로만 쓴다(A00275 의 Kangaroo 이식과 같은 방식).

---

## 0. 요약 (답)

**① 조건 없이 고른 조인트만으로 plane 을 만들 수 있나? → 된다.**
원본에서 `skeleton` 그룹과 `jnt_` 접두사는 알고리즘에 필요해서가 아니다. 다음 네 가지 **연결 정보를 이름으로 대신 저장**하려고 쓴 것이다.

| 원본이 이름/그룹으로 하던 일 | 새 툴에서 대신 쓸 것 |
|---|---|
| plane ↔ 조인트 짝 (`plane_X` ↔ `jnt_X`) | plane 의 **message 어트리뷰트 연결**(`segJoint`) — 이름 무관, 네임스페이스 · 같은 이름도 안전 |
| plane 계층 (`skeleton` 아래 조상 조인트 순회) | **리스트에 있는 가장 가까운 조상 조인트**의 plane 밑으로. 조상이 리스트에 없으면 루트 |
| 법선 방향 (`_r_` 이면 `reverseSurface`) | **조인트 → 자식 방향**(aim)으로 법선을 맞추는 오프셋 행렬. 이름과 조인트 축 방향 모두 무관 |
| 미러 짝 / 좌우 판정 (`getSide` · `getMirrorName`) | 공용 `Framework.core.mirror_tokens`(경계 매칭) → 안 되면 **월드 위치 대칭 매칭**(허용 오차) |

추가로 필요한 것: plane 을 찾을 **마커 어트리뷰트**(이름 `_planes` 고정 대신), **priority · 스킨 조인트 오버라이드를 plane 어트리뷰트에 저장**(원본은 Kangaroo 빌더가 조인트에 써 두던 `segmentsData` 에서 읽었다).

**② 이름 추천 — `A00650_SegmentSkin`** (차선 `A00650_PlaneBind`).
툴의 목적은 "세그먼트"가 아니라 **plane 으로 나눈 세그먼트를 스킨으로 만드는 것**이다. `Segments` 만으로는 무엇을 하는 툴인지 드러나지 않는다.
지금 `A00650_Segments` 폴더는 비어 있고 git 에도 없어서, 이름을 바꿔도 비용이 없다. **결정은 사용자에게 맡긴다**(§11).

**③ 구현 목록**은 §4 에 있다(P0 = 첫 버전, P1 = 바로 다음, P2 = 선택).
**④ 원본 에러 · 리팩토링 · 최적화**는 §5 에 정리했다. 그중 **SkinCluster 에 메시를 2개 이상 고르면 죽는 버그는 실측으로 재현했다**(mayapy numpy 2.2.6).

---

## 1. 원본 분석 — `kangarooTabTools/segments.py` (1079줄)

UI 는 `@uiSettings.addToUI(sTab='Segments', sModuleButton=..., sRunButton=...)` 데코레이터로 함수 하나가 버튼 하나가 된다.

| 모듈 버튼 | 실행 버튼 | 함수 |
|---|---|---|
| **Create** | Create for All Joints / Create for Selected Joints | `createPlanes` / `createPlanesSelected` |
| Select | Select Joints | `selectJointsForSkinCluster` |
| Rebuild | Rebuild Selected | `rebuildPlane` |
| **Mirror** | Mirror Selected Planes / Mirror All Planes | `mirrorSelectedPlanes` / `mirrorAllPlanes` |
| **SkinCluster** | Selected Polys all Planes | `createSkinCluster` |
| Export / Import | Export Planes / Import | `exportPlanes` / `importPlanes` (.ma) |
| GeoCut · Proxy · GeoReduce | 메시를 plane 으로 실제로 자르기 · 조각별 프록시 · polyReduce | `cutGeo` · `makeProxyMeshes` · `reduceGeo` |

> 요청의 "SkinCluster 의 Create for …" 는 원본 UI 에서 **Create 의 `Create for …` 버튼으로 plane 을 만들고 → SkinCluster 의
> `Selected Polys all Planes` 로 바인딩**하는 흐름으로 이해했다. SkinCluster 모듈 안에는 `Create for` 버튼이 없다.

### 1-1. Create — plane 만들기

- `createPlanes`: `_planes` 그룹을 만든다. `listRelatives('skeleton', ad=True, typ='joint')` 로 조인트를 모으고,
  `_getChildDict` 로 부모(조인트 또는 `skeleton`) → 자식 맵을 만든 뒤 루트부터 `_createPlaneREC` 재귀를 돈다.
- `_createPlaneREC` 규칙
  - **자식이 있는 조인트만** plane 을 받는다. 끝(leaf) 조인트는 받지 않고 웨이트가 부모 plane 쪽으로 간다.
  - `jnt_` 로 시작하지 않으면 **그 아래 서브트리 전체를 건너뛴다**(`return`). 사용자가 겪은 제약의 직접 원인이다.
  - 이름은 `jnt_` → `plane_`. `cmds.nurbsPlane(w=fSize, u=U-3, v=V-3)` 의 **기본 법선은 +X 다**(실측: 법선 `[1,0,0]`).
    `matrixParentConstraint(joint, plane)` 이므로 **법선 = 조인트 로컬 +X(보통 자식 방향)** 이다.
  - 이름에 `_r_` 가 있으면 `reverseSurface` 를 한다(실측: 법선이 `[-1,0,0]` 으로 뒤집힘). 행동 미러 조인트는 오른쪽 X 가
    반대로 향하므로, **이름으로 "자식 방향"을 맞추는 장치**다.
  - plane 을 **부모 조인트의 plane 밑에 parent** 한다. 아웃라이너의 plane 계층이 곧 **자르는 순서(계층)**다.
  - 조인트의 `segmentsData` 문자열 어트리뷰트(`eval`)에서 `iPriority` · `bDisable` · `bIsRoot` · `sSearchReplace` ·
    `sCrossHierarchy` 를 읽는다. Kangaroo 빌더가 리그를 만들 때 써 두는 값이라 **일반 스켈레톤에는 없다** → 전부 기본값.
  - 크기 `fSize = 조인트 bbox 대각선 × 0.015`(키 180 이면 약 2.7 — 너무 작다). t/r/s 는 잠근다.
- `createPlanesSelected`: 선택 조인트마다 plane 을 만든다(크기 = `radius × 10`). **`_planes` 계층에 넣지 않는다**(§5 B4).

### 1-2. SkinCluster — 핵심 알고리즘 (`createSkinCluster`)

**계층형 반공간 분할**이다. 각 plane 은 법선 쪽(= "앞", above)을 자기 조인트 몫으로 가져간다.

```
REC(front, plane):                       # front = 아직 이 가지에서 다룰 버텍스
    if plane 이 루트 그룹: mine = front
    else:
        above, below = split(front, plane)   # 법선 쪽 / 반대쪽
        above 전부 → plane 의 조인트 웨이트 1.0
        mine = above
    for child in plane 의 자식 plane (priority 내림차순):
        back, _ = REC(copy(mine), child)     # 자식이 mine 중 자기 앞쪽을 가져가고(덮어쓰기)
        mine = back                          # 자식 뒤쪽만 다음 형제에게 넘어간다
    return below, mine
```

- 결과: 버텍스는 **자기가 앞쪽에 있는 가장 깊은 plane 의 조인트**에 웨이트 1.0. 형제끼리는 priority 높은 쪽이 먼저 가져간다.
- 어느 plane 도 안 가져간 나머지(leftover)는 **priority 가 가장 낮은 루트 plane** 에 몰아준다.
- `split`(`splitSkinClusterWeights`)
  - plane 을 복제해 freeze 한 "clean plane" 을 만든다.
  - CV 가 한 평면 위면(`arePointsOnPlane`) **무한 평면 하나로 판정**한다(점 하나 + 법선 하나, numpy).
    → **평평한 plane 은 크기가 결과에 영향이 없다**(보기용일 뿐).
  - 휘었으면 버텍스마다 Python 루프로 `MFnNurbsSurface.closestPoint` + `normal(u,v)` 를 구해 `dot(p - closest, normal) >= 0` 으로 판정한다.
    휜 plane 은 가장자리에서 closestPoint 가 경계에 걸리므로 **크기가 결과에 영향을 준다.**
- 쓰기: 0 인 인플루언스 열을 뺀 뒤 `patch.setSkinClusterWeights`(없으면 skinCluster 생성, 빠진 인플루언스는 씬에서 추가,
  Joint Locks 옵션). 그 뒤 `weights.smoothSkinWeights(iIterations=2)` — 이웃 평균 스무딩이다.
- 스킨 조인트 = plane 이름 `plane_` → `jnt_`, `searchReplace` 어트리뷰트가 있으면 치환한다(예: FK plane → 바인드 조인트).
- 기존 skinCluster 는 **이름 `skinCluster__<mesh>`** 로만 고른다.

### 1-3. Mirror

- `mirrorSelectedPlanes` = `geometry.meshMirrorNoBase(bReverseNurbs=True, bWorld=True)`
  - 사이드 plane: `getMirrorName` 으로 반대편 plane 을 찾는다. 월드 CV 의 X 를 뒤집고, **V 방향 CV 순서를 뒤집어**(반사로 뒤집힌 법선 복구)
    반대편 plane 에 **월드 좌표로** 쓴다(`matchTopology` 로 CV 수부터 맞춘다). 반대편이 없으면 `duplicate` 로 만든다(§5 B6).
  - 가운데 plane(이름이 미러돼도 같음): `meshMirrorMiddle(iMode=vertexIds)` — CV 미러 테이블로 한쪽을 다른 쪽에 복사한다.
- `mirrorAllPlanes`: 씬의 `plane_*` 전부를 `getSide` 로 좌/중/우로 나눠 한 방향으로 미러하고, **priority 도 복사**한다.
- 좌우 판정은 전부 **이름**(`LFT/RGT`, `l_`, `_l_`, `_L`, `Left` …)이다.

### 1-4. 다른 탭에서 끌어 쓰는 것

| 출처 | 쓰임 | 새 툴에서 |
|---|---|---|
| `geometry.meshMirrorNoBase` / `meshMirrorMiddle` (Geometry 탭) | Mirror 의 본체 | 자체 구현(§6-4) |
| `weights.smoothSkinWeights` (Weights 탭) | SkinCluster 뒤 스무딩 2회 | 자체 numpy 스무딩(§6-5) |
| `patch.setSkinClusterWeights` + `kt_cmdUndo` 플러그인 | 웨이트 쓰기 · undo | 공용 undo 쓰기(§6-5) |
| `patch.JointLocks` | 기존 스킨 위에 덮을 때 잠금 존중 | A00275 와 같은 4모드 값 |
| `kt_findClosestPoints`(컴파일 플러그인, GeoCut 만) | 휜 plane 메시 자르기 | P2 에서 numpy 로 대체 |

---

## 2. 조건 없이 동작시키는 데 필요한 것 (질문 ①의 상세)

1. **조인트 리스트 UI** — 공용 TSL(`MOD_tsl_qt_v01`). `Add Selected` · `Add Hierarchy`(고른 조인트 + 자손 조인트 전부) · `Remove`.
   리스트 = **plane 대상**이자 **스킨 인플루언스 후보**다. 순서는 의미가 없다(계층은 DAG 에서 계산). 풀패스 · UUID 로 다룬다(같은 이름 안전).
2. **plane ↔ 조인트 링크** — plane 트랜스폼에 `segJoint`(message) ← `joint.message`. 이름은 보기용 `<조인트짧은이름>_segPlane`.
3. **plane 계층** — 리스트 안에서 **가장 가까운 조상**의 plane 밑으로 parent. 중간 조인트가 리스트에 없어도 건너뛴다(원본 `bDisable` 과 같은 효과).
   조상이 없으면 루트. 루트가 여럿이어도 된다(스켈레톤 2개 · 소품). **만든 뒤 아웃라이너에서 plane 을 다른 plane 밑으로 옮기면
   그대로 계층이 바뀐다** — 원본과 같은 성질이고, 그러려면 구속이 `parentInverseMatrix` 를 따라야 한다(§6-2).
4. **법선 방향** — 이름 대신 **기하**로 정한다. 기본 `Auto`: 조인트 → (리스트에 있는) 자식 조인트 방향(자식이 여럿이면 평균,
   거의 0 이면 첫 자식). leaf 조인트는 부모 → 조인트 방향. 옵션 `+X/-X/+Y/-Y/+Z/-Z`(조인트 로컬 축 고정 — 원본과 같게 하려면 `+X`).
   조인트 축 방향(Y-down 체인, Z aim 등)과 무관해진다.
5. **leaf 조인트** — 원본은 plane 을 안 만든다. 새 툴은 리스트에 넣으면 만든다. 끝 조인트(`_end` 등)는 보통 리스트에서 빼면 된다.
   옵션 `Skip leaf joints`(기본 켬)로 원본과 같은 동작을 고를 수 있다.
6. **미러 짝** — `mirror_tokens.opposite_name`(공용 규칙 파일, 경계 매칭) → 그 이름의 조인트가 **리스트 안에** 있으면 짝.
   없으면 **위치 매칭**: 미러 축으로 뒤집은 월드 위치에서 허용 오차(기본 = 스켈레톤 bbox 대각선 × 0.001) 안의 리스트 조인트.
   |x| < 허용 오차면 가운데. 매칭 결과는 Mirror 탭 표에 보여 주고 사용자가 고칠 수 있게 한다.
7. **plane 그룹 찾기** — 이름 `_planes` 가 아니라 마커 어트리뷰트 `segPlanesRoot`(bool)로 찾는다. 없으면 `segPlanes_GRP` 를 만든다.
8. **원본이 `segmentsData` 에서 읽던 값** — plane 어트리뷰트로 옮겨 UI 에서 편집한다.
   `segPriority`(int) · `segSkinJoint`(message, 스킨할 다른 조인트 — 원본 `sSearchReplace`) · `segNormalMode`(enum).

---

## 3. 툴 이름

| 후보 | 장점 | 단점 |
|---|---|---|
| **`A00650_SegmentSkin`** (추천) | 결과물(스킨)과 수단(세그먼트)이 다 드러난다. 다른 스킨 툴(A00270 · A00275) 옆에서 구분된다 | — |
| `A00650_PlaneBind` | 동작이 가장 직접적이다 | GeoCut · Proxy(P2)까지 가면 "Bind" 가 좁다 |
| `A00650_Segments` (요청 원안) | Kangaroo 사용자에게 익숙하다 | 이름만으로 용도를 모른다 |

---

## 4. 구현 기능 목록

### P0 — 첫 버전 (Create · Mirror · Skin)

| # | 탭 | 기능 | 원본 대응 |
|---|---|---|---|
| C1 | Planes | 조인트 리스트(TSL) · `Add Hierarchy` · `Skip leaf joints` | (skeleton 그룹 대체) |
| C2 | Planes | `Create Planes` — 리스트 조인트마다 plane, 계층 · 법선 · 크기 자동. 있는 plane 은 건너뛴다(`Recreate` 체크 시 다시) | Create for All / Selected |
| C3 | Planes | plane 트리(아웃라이너 계층 그대로) + 열: Joint · Priority(편집) · Skin Joint · Normal · CV | (segmentsData 대체) |
| C4 | Planes | `Rebuild`(U/V CV 수) · `Reset Shape`(평평하게, 중간 노드 안 남김) · `Flip Normal` · `Delete Planes` | Rebuild |
| C5 | Planes | `Size` 슬라이더(본 길이 비율) · 그룹 uniform scale | (fSize 0.015 대체) |
| C6 | Planes | 행 클릭 = plane 선택, `Select Joint` / `Select Plane` | Select Joints |
| M1 | Mirror | 짝 표(Left · Right · 방법: Name / Position / Manual), 가운데 목록 | (getSide 대체) |
| M2 | Mirror | `Mirror Selected` / `Mirror All` · 방향 L→R / R→L · 미러 축 X(기본)/Y/Z · priority 복사 | Mirror Selected / All |
| M3 | Mirror | 반대편 plane 이 없으면 **Create 규칙으로 만든 뒤** 모양 복사 | (B6 수정) |
| M4 | Mirror | 가운데 plane: 한쪽 절반을 다른 쪽에 대칭(위치 기반 CV 짝) | meshMirrorMiddle |
| S1 | Skin | Meshes 리스트(TSL) · 컴포넌트 선택이면 그 버텍스만 | Selected Polys |
| S2 | Skin | `Bind` — 계층형 반공간 분할 → 새 skinCluster 또는 기존 skinCluster 에 덮기 | createSkinCluster |
| S3 | Skin | `Smooth Iterations`(기본 2) · Joint Locks 4모드(기존 스킨에 덮을 때) · Blend | smoothSkinWeights · JointLocks |
| S4 | Skin | Leftover 처리: `Lowest-priority root`(원본) / `Nearest plane joint`(추천 기본) | leftover |
| S5 | Skin | **바인드 포즈 검사** — 리스트 조인트가 dagPose 와 다르면 경고, `Go to Bind Pose` 버튼 | (없음, 아래 설명) |
| S6 | Skin | `Max Influences`(0 = 제한 없음, 스무딩 뒤 적용) | (없음) |
| X1 | 공통 | 결과 로그(공용 log 위젯), 버튼 하나 = undo 한 번, 진행 표시(공용 progress) | report |

> S5 가 필요한 이유: 원본은 **지금 포즈의 월드 좌표**로 분할하고 미러한다. 포즈를 잡은 상태에서 누르면 분할과 미러가 조용히 틀린다.

### P1 — 바인딩 품질 · 반복 작업

| # | 기능 | 이유 |
|---|---|---|
| P1-1 | **Preview Segments** — 스킨 없이 메시 버텍스 색으로 세그먼트를 미리 본다(임시 color set, 끄면 지움) | plane 을 고치며 바로 확인. 바인딩 → 확인 → undo 반복을 없앤다 |
| P1-2 | **Export / Import Planes (JSON)** — CV 를 조인트 로컬 공간으로, 짝은 조인트 이름(+미러 토큰 · 네임스페이스 무시) | 스켈레톤이 바뀌거나 다른 캐릭터에 같은 plane 세트를 재사용. 원본 .ma 는 이름 규칙 · 잠금 문제(§5 B9) |
| P1-3 | Skin Joint 오버라이드 UI(plane 은 FK 에, 스킨은 바인드 조인트에) | 원본 `sSearchReplace` |
| P1-4 | `Select Unassigned` — leftover 버텍스 선택 | plane 이 빠진 곳을 찾는다 |
| P1-5 | A00370 런처 버튼 · 아이콘 · `__dragDrop_A00650.py` · 툴 문서 | 새 툴 공통 규칙 |

### P2 — 선택

| # | 기능 | 비고 |
|---|---|---|
| P2-1 | **Place Between Chains** — 두 체인(손가락 · 발가락) 사이에 휜 plane 배치 | 원본 `_placePlaneBetweenHierarchies`(데이터가 있어야만 동작, §5 B3) |
| P2-2 | **Proxy Meshes** — 세그먼트별로 면을 뽑아 조인트에 구속한 프록시 | 원본 GeoCut + Proxy. 실제 자르기(polySplit)는 `kt_findClosestPoints` 플러그인 의존 → 먼저 "면 단위로 나누기"(자르지 않음)만 |
| P2-3 | GeoReduce | `polyReduce` 한 줄이라 가치 낮음 — 넣지 않는 것을 추천 |

> 바인딩 **뒤** 다듬기(Smooth · Move · Transfer · Flood)는 이미 `A00275_skinTool_V01` 에 있다. 이 툴에 다시 넣지 않고 문서에서 안내한다.

---

## 5. 원본 에러 · 리팩토링 · 최적화

**확인 방법**: "실측" = mayapy 로 재현, "코드" = 소스 읽기로 확정, "추정" = 이식 시 골든 시험(§9)으로 확인.

### 5-1. 버그

| # | 위치 | 문제 | 근거 | 새 툴 |
|---|---|---|---|---|
| B1 | `createSkinCluster` `_skinClusterHierarchyREC` `np.copy(xNewFrontIds)` | 메시마다 길이가 다른 배열 리스트를 `np.copy` → numpy ≥ 1.24 에서 **ValueError**. 메시를 2개 이상 고르면 첫 분할 뒤 길이가 달라져 **죽는다** | **실측**: Maya 2024 mayapy numpy 2.2.6, `np.copy([arange(3), arange(5)])` → `inhomogeneous shape` | 메시별 리스트를 `[a.copy() for a in ...]` 로 |
| B2 | `getTagAttrData` | 어트리뷰트가 있는데 값이 빈 문자열이면 `dValue` 미정의 → `UnboundLocalError`. 값 읽기에 `eval` | 코드 | 데이터를 plane 어트리뷰트로(문자열 eval 없음) |
| B3 | `_createPlaneREC` | 자식 루프에서 `sCrossHierarchy` 를 계산만 하고 **넘기지 않는다**(죽은 코드). 기본 인자 `dChildren={}` (가변) | 코드 | P2-1 에서 명시적 기능으로 |
| B4 | `createPlanesSelected` | plane 을 `_planes` 계층에 넣지 않는다 → **SkinCluster 가 이 plane 을 무시**한다. 크기(radius×10) · 잠금(s 만) · `_r_` 뒤집기 규칙도 Create for All 과 다르다 | 코드 | Create 하나로 통일 |
| B5 | `createPlanes` | `_planes` 가 이미 있으면 `createNode` 가 `_planes1` 을 만들고, 다른 함수는 전부 `'_planes'` 리터럴을 본다 → **두 번째 실행 결과가 조용히 버려진다** | 코드 | 마커 어트리뷰트로 찾기 · 재사용 |
| B6 | Mirror → `meshMirrorNoBase` (반대편 plane 없음) | 왼쪽 plane 을 `duplicate` → **왼쪽 부모 plane 밑에 남고, 조인트 구속 연결이 복제되지 않아 고정**된다. 스킨 계층에서 왼쪽 가지 안에서만 자르게 된다 | 추정(코드상 명확, 골든 시험으로 확인) | Create 규칙으로 만든 뒤 모양만 복사 |
| B7 | `mirrorSelectedPlanes` | priority 를 복사하지 않는다(`mirrorAllPlanes` 만 복사) | 코드 | 둘 다 복사 |
| B8 | `rebuildPlane(bResetShape=True)` | rebuild 를 두 번 하고, 임시 `deletemeplane` + blendShape 를 **씬에 남긴다** | 코드 | CV 를 직접 평평하게 쓰기, 히스토리 없음 |
| B9 | `exportPlanes` | t/r/s 잠금을 풀고 **다시 잠그지 않는다**. 이름 규칙(`plane`→`jnt`) 의존 | 코드 | P1-2 JSON |
| B10 | `createSkinCluster` | 기존 skinCluster 를 이름 `skinCluster__<mesh>` 로만 고른다. 다른 이름이면 새로 만들거나 엉뚱한 것을 쓴다 | 코드 | 히스토리에서 찾기(A00275 `skin_clusters`) |
| B11 | `_getChildDict` · 전역 | 짧은 이름으로 `listRelatives` — **같은 이름 조인트가 있으면 죽는다** | 코드(메모 [[kangaroo-headless-golden-test]] 와 같은 성질) | 풀패스 · UUID |
| B12 | `arePointsOnPlane` | 바깥 `for p in aPoints` 가 같은 계산을 N 번 반복한다. CV 가 일직선이면 법선이 0 벡터 | 코드 | numpy SVD 한 번(최소 특이값 ≈ 0 이면 평면) |
| B13 | 전체 | 지금 포즈 기준 분할 · 미러(바인드 포즈 검사 없음) | 코드 | S5 |

### 5-2. 리팩토링

| # | 원본 | 새 툴 |
|---|---|---|
| R1 | 전역 `xSplitWeights` · `xAllPoints`(모듈 상태, 재진입 불가) | 분할 결과를 반환값으로(순수 함수 `classify(points, planes) -> owner_index`) |
| R2 | 분할(누가 어느 조인트) + 웨이트 행렬 쓰기 + 선택 표시가 한 재귀에 섞임 | ① **소유자 배열 계산**(core, UI · 씬 쓰기 없음) ② 웨이트 쓰기 ③ 스무딩 — 셋으로 분리. ①은 Preview(P1-1) · Proxy(P2-2)와 공유 |
| R3 | 이름 규칙(`plane_`/`jnt_`/`_r_`/`searchReplace`)이 모든 함수에 흩어짐 | 링크는 `segment_data.py` 한 곳(get/set joint · priority · skin joint) |
| R4 | `print` 디버그 출력 다수 · `except: raise` | 공용 log, `undo_chunk()` 컨텍스트 |
| R5 | 웨이트는 `(V, 전체 plane 수)` 밀집 행렬 | 소유자 배열(int, V 개) → 쓰기 직전에만 행렬 |

### 5-3. 최적화

| # | 원본 비용 | 새 툴 |
|---|---|---|
| O1 | 휜 plane: **버텍스마다 Python `closestPoint`**, plane 수만큼 반복 — 가장 큰 병목 | numpy 로 plane 을 촘촘히 샘플(점 + 법선) → 가장 가까운 샘플로 부호 판정. **|거리| 가 샘플 간격 이하인 버텍스만** 정확한 `closestPoint` 로 다시 판정 |
| O2 | plane × 메시마다 "clean plane" 복제 · freeze · 삭제(노드 생성/삭제 반복) | 원래 plane 의 dagPath 로 `MSpace.kWorld` 직접 질의. 복제 없음 |
| O3 | 메시마다 따로 분할 | 모든 메시 점을 이어 붙여 plane 당 한 번 |
| O4 | `bShowProcess` 와 상관없이 plane 마다 `cmds.refresh()` | 진행 표시만, refresh 없음 |
| O5 | `_assignFullJointWeight` 가 `(ids × 열)` 인덱스 행렬 생성 | 소유자 배열 대입 한 번 |
| O6 | 평평한 plane 판정을 plane 마다 Python 이중 루프 | SVD 한 번 |

목표: Vivian 급 바디(수만 버텍스) × plane 60 개 분할 **1 초 이하**(평평한 plane 기준). 벤치는 §9 B 에 둔다.

---

## 6. 설계

### 6-1. 데이터 (씬에 남는 것)

```
segPlanes_GRP                (transform, segPlanesRoot=True, scaleUF → plane 보기 크기)
└─ spine_01_segPlane         (nurbsSurface, t/r/s 잠금)
   │   .segJoint      ← spine_01.message       plane 이 따라가는 조인트
   │   .segSkinJoint  ← (선택) 다른 조인트       비면 segJoint 에 스킨
   │   .segPriority   int                       형제 사이 순서(높을수록 먼저)
   │   .segNormalMode enum Auto/+X/-X/+Y/-Y/+Z/-Z
   │   .offsetParentMatrix ← multMatrix(오프셋, spine_01.worldMatrix, 자기 .parentInverseMatrix)
   └─ spine_02_segPlane ...
```

- 구속은 `offsetParentMatrix` 한 줄(Maya 2020+; 사내 최저 2023 [[maya-2023-compat]]). decompose 노드가 필요 없고,
  **`parentInverseMatrix` 를 쓰므로 아웃라이너에서 다른 plane 밑으로 옮겨도 자리가 유지된다**(원본과 같은 성질).
- 오프셋 = 법선(+X)을 조인트 로컬 aim 방향으로 돌리는 회전. Normal 모드를 바꾸면 오프셋만 다시 쓴다.

### 6-2. Create

1. 리스트 → 풀패스 · 중복 제거. `Skip leaf joints` 면 리스트 안에 자손이 없는 조인트를 뺀다.
2. 부모 plane = 리스트 안에서 가장 가까운 조상의 plane, 없으면 그룹.
3. 같은 조인트의 plane 이 이미 있으면 건너뛴다(`Recreate` 면 모양만 초기화).
4. `nurbsPlane(ax=(1,0,0), w=size, u, v, ch=False)` → 오프셋 계산 → 연결 → 잠금.
5. 크기: 조인트 → 자식 거리 × `Size`(기본 0.6). leaf · 0 거리면 스켈레톤 bbox × 0.05.
6. 한 버튼 = undo 한 번.

### 6-3. 분할 (core `segment_classify.py`, 씬을 바꾸지 않음)

```python
def classify(points, tree, leftover=LEFTOVER_NEAREST):
    """points (N,3) 월드 → owner (N,) plane 인덱스, -1 = 미할당(leftover 처리 전)"""
```

- 계층 · priority 순회는 §1-2 와 같은 의미(원본과 결과가 같아야 한다 — 골든 시험).
- 평면 plane: `d = (p - c) · n`, 휜 plane: O1 의 근사 + 띠 안 정밀 판정. `d >= 0` = 앞(원본과 같은 등호).
- leftover: 원본 모드 또는 `Nearest` (가장 가까운 plane 의 조인트 — 샘플 거리로).

### 6-4. Mirror

- 짝 표: 이름(mirror_tokens) → 위치 → 수동 순. 리스트에 없는 조인트는 대상이 아니다.
- 사이드: 대상 plane 이 없으면 §6-2 로 만든다. CV 수를 맞춘 뒤(`rebuildSurface` 대신 **CV 그리드를 다시 만들어** 히스토리 없음),
  소스 월드 CV 를 미러 축으로 뒤집고 V 순서를 뒤집어 월드로 쓴다. 쓴 뒤 **대상 법선 · aim 내적이 음수면** 한 번 더 뒤집는다(안전장치).
- 가운데: 각 CV 의 미러 위치에 가장 가까운 CV 를 짝으로(위치 기반, 원본의 vertexIds 테이블 대신) 한쪽을 다른 쪽으로 복사한다.
- priority · normal mode · skin joint(미러 짝 조인트)도 복사한다.

### 6-5. Skin 쓰기 · 스무딩

- **새 바인드**: `cmds.skinCluster(skin_joints, mesh, toSelectedBones=True, maximumInfluences=…, obeyMaxInfluences=False)` →
  소유자 배열로 웨이트를 쓴다. 인플루언스 = 실제로 쓰인 조인트만(원본 `_removeZeroInfluences`).
- **기존 skinCluster 에 덮기**: 히스토리에서 찾고, 빠진 인플루언스는 웨이트 0 으로 추가 → Joint Locks · Blend 적용 후 쓰기.
- 쓰기는 A00275 `skin_weights_common._write_weights` 와 같은 **구간 setAttr(undo 됨)**. 수만 버텍스에서 느리면(측정 기준 3 초 초과)
  `MFnSkinCluster.setWeights` + 이전 값을 들고 있는 undo 방식으로 바꾼다 — 1단계에서 측정해 정한다.
- 스무딩: 이웃 평균 반복(Kangaroo 공식과 같은 꼴, numpy). A00275 의 smooth 를 툴 간 import 하지 않는다 —
  **릴리스 빌더가 툴 + Framework 만 복사**하므로 툴끼리 의존하면 배포본이 깨진다. 공통화가 필요해지면 그때 `Framework/core` 로 올린다.
- 공용 헬퍼 재사용: `Framework.core.maya_skin`(skin_fn · logical_indices) · `maya_undo.undo_chunk` · `mirror_tokens`.

### 6-6. UI (탭 3개, 공용 tabFit)

```
┌ A00650_SegmentSkin ───────────────────────────────┐
│ [Planes] [Mirror] [Skin]                           │
│ Planes                                             │
│  Joints (TSL)          │ Plane tree                │
│  [Add Sel][Add Hier]   │  plane  joint  prio  N  CV │
│  [x] Skip leaf joints  │  ...                       │
│  Size [====] Normal [Auto v] U[4] V[4]             │
│  [ Create Planes ]  [Rebuild] [Reset] [Flip] [Del] │
│ Mirror                                             │
│  pair table (L | R | by)  Axis (X) Dir (L->R)      │
│  [Mirror Selected] [Mirror All]                    │
│ Skin                                               │
│  Meshes (TSL)  Smooth[2] MaxInf[0] Leftover[...]   │
│  Joint Locks (...)  Blend [1.0]                    │
│  [Preview] [ Bind ]   bind pose: OK / [Go to Bind] │
│ log                                                │
└────────────────────────────────────────────────────┘
```

UI 문자열은 전부 영어, 주석 · 독스트링은 한국어.

---

## 7. 구조

```
JUN_All/tools/A00650_SegmentSkin/       (이름 확정 후)
├── __init__.py · launch.py · __dragDrop_A00650.py · icon
├── app/config/version.py
├── app/core/
│   ├── segment_data.py        # 링크 · 어트리뷰트 · 그룹 찾기 (R3)
│   ├── plane_builder.py       # Create · Rebuild · Reset · Flip · 오프셋 행렬
│   ├── plane_mirror.py        # 짝 찾기 · 사이드/가운데 미러
│   ├── segment_classify.py    # 순수 분할 (numpy, 씬 쓰기 없음)
│   ├── skin_writer.py         # 새 바인드 · 덮기 · 잠금 · 스무딩 · max inf
│   └── bind_pose.py           # 바인드 포즈 검사 · 복귀
├── app/ui/main_window.py · planes_tab.py · mirror_tab.py · skin_tab.py
└── tests/
```

---

## 8. 단계

| 단계 | 내용 | 끝 기준 |
|---|---|---|
| 1 | 툴 뼈대 + Planes 탭(C1~C6) + `segment_data` · `plane_builder` | 임의 이름 · 그룹 없는 스켈레톤에서 계층 · 법선이 맞는 plane. 아웃라이너 재부모 후 자리 유지 |
| 2 | `segment_classify` + Skin 탭(S1~S6) | §9 골든 시험 통과(원본과 소유자 같음), 메시 2개 이상 OK(B1), 벤치 |
| 3 | Mirror 탭(M1~M4) | 이름 짝 · 위치 짝 모두, 반대편 없음(B6) 케이스 |
| 4 | P1 (Preview · Export/Import · Skin Joint · Unassigned · 런처/문서) | |
| 5 | P2 (요청 시) | |

단계마다 version · CHANGELOG · 툴 문서 · WORKLOG 갱신. 푸시는 그 턴에 요청이 있을 때만.

---

## 9. 시험

**A. 원본과 대조(골든)** — [[kangaroo-headless-golden-test]] 방식. `JUN_KANGAROO_DIR` 가 없으면 건너뛴다.
- 대조 씬: `skeleton` 그룹 + `jnt_m_/jnt_l_/jnt_r_` 이름의 작은 바디(척추 3 · 팔 · 다리 · 손가락 2) + 메시 **1개**(B1 회피).
- 원본 `createPlanes` → `createSkinCluster(iSmoothIterations=0)` 의 웨이트 argmax ↔ 새 툴 `classify` 소유자: **전부 같아야** 한다
  (법선 `Auto` = 원본의 X + `_r_` 뒤집기와 같아야 함을 이걸로 고정).
- 휜 plane(CV 를 옮긴 것) 케이스: O1 근사 + 띠 정밀 판정이 원본 Python 루프와 같음.
- 같은 씬의 이름을 전부 임의 이름(`spineA`, `armL_1` …)으로 바꾸고 `skeleton` 그룹을 없앤 뒤 → **같은 결과**(질문 ①의 증명).

**B. 성질 · 회귀**
- 메시 2개(정점 수 다름) 바인드 OK(B1), 같은 이름 조인트 2개, 네임스페이스, Y-down 체인 · Z aim 체인의 법선.
- 미러: 이름 짝 / 위치 짝 / 반대편 없음(B6) / 가운데 대칭 / 미러 후 법선 방향.
- undo 한 번에 Create · Mirror · Bind 가 전부 되돌아감.
- 벤치: 바디 메시 × plane 60, 평면 / 휜 plane.

**C. UI** — 오프스크린(QApplication 을 standalone 보다 먼저 [[qapplication-before-maya-standalone]]): 탭 · 버튼 배선, 트리 priority 편집.

---

## 10. 위험

- **자식이 여럿인 조인트**(골반 · 가슴)의 `Auto` 법선은 자식 평균이라 원하는 방향과 다를 수 있다 → 트리에서 Normal 모드를 바꿀 수 있게 하고, 골든 씬으로 기본값을 고정한다.
- **휜 plane 근사** 띠 폭이 작으면 원본과 다른 버텍스가 나온다 → 골든 시험에 휜 plane 케이스를 넣고 띠 폭을 샘플 간격의 2배로 시작.
- 웨이트 쓰기 속도(§6-5) — 1단계 측정 후 결정.

---

## 11. 결정 필요 (사용자)

1. **툴 이름** — `A00650_SegmentSkin`(추천) / `A00650_PlaneBind` / `A00650_Segments` 유지.
2. **leftover 기본값** — `Nearest plane joint`(추천) / 원본과 같은 `Lowest-priority root`.
3. **P2 포함 여부** — Place Between Chains(손가락) · Proxy Meshes.
