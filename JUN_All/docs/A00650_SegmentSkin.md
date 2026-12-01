---
title: A00650_SegmentSkin 사용법
aliases: [SegmentSkin, A00650, 세그먼트 스킨, plane bind, Kangaroo Segments]
tags: [maya-python, tool-guide, rigging, skincluster, kangaroo]
updated: 2026-12-01
---

# A00650_SegmentSkin 사용법

조인트마다 **plane(판)** 을 두고, 그 plane 들로 메시를 조인트별 구역으로 나눠 **바인딩**하는 in-Maya PySide 툴(arch B).
Kangaroo Builder 의 **Segments 탭(Create · Mirror · SkinCluster)** 아이디어를 원본 코드 없이 다시 구현했다.

원본과 가장 큰 차이 — **조건이 없다.** 원본은 조인트가 `skeleton` 그룹 안에 있고 이름이 `jnt_m_/jnt_l_/jnt_r_` 로 시작해야 했다.
이 툴은 **리스트에 넣은 아무 조인트**에 plane 을 만들고, 같은 이름 조인트가 여러 계층에 있어도(예: `Root_Body` / `Root_Hair`) 맞는 쪽을 쓴다.

- **버전**: `app/config/version.py` · 변경 이력 `tools/A00650_SegmentSkin/CHANGELOG.md`
- **설치**: `__dragDrop_A00650.py` 를 Maya 뷰포트로 드래그&드롭 → 셸프 버튼 **SegSkin** → `tools.A00650_SegmentSkin.run(True)`
  (ToolLauncher `RIG` 프로파일 `Skin & Motion` 칸)
- **계획서**: [`plans/A00650_SegmentSkin_plan.md`](plans/A00650_SegmentSkin_plan.md) — 원본 분석 · 테스트 씬 실측 · 진행표

## 1. 작업 흐름

```
Planes 탭   조인트 리스트업 (Add Hierarchy) + Exclude Joints (예: auxJnt 세트) → Create Planes
            필요하면 plane 모양 · Normal · Priority 손보기, 원하는 조인트에 Add Planes to Selected, 지울 plane 은 Delete 키
Mirror 탭   한쪽만 다듬고 Mirror Selected / Mirror All
Skin 탭     Meshes 리스트업 → Preview 로 색 확인 → Bind (New 또는 Existing skinCluster)
바인딩 뒤   다듬기는 A00275_skinTool_V01 (Smooth · Move · Transfer · Flood)
```

**바인드 포즈에서 한다.** 분할 · 미러는 지금 포즈의 월드 좌표로 계산한다(원본과 같다). Skin 탭의 `Check` / `Go to Bind Pose` 로 확인한다.

## 2. Planes 탭

| 위젯 | 설명 |
|---|---|
| `Plane Group` | plane 이 들어갈 그룹. 씬의 plane 그룹 목록, 새 이름이면 Create 때 만든다. 스켈레톤마다 그룹을 따로 둘 수 있다 |
| `Joints` | plane 을 받을 조인트. `Set Selected` / `Add` / `Del` / `Clear` + **`Add Hierarchy`**(고른 조인트 + 자손, Exclude 제외) |
| **`Exclude Joints`** | plane 을 만들지 않을 조인트. **세트를 고르고 Add** 하면 세트의 조인트 멤버(세트 안의 세트까지)가 들어간다 — `auxJnt` 세트 클릭 + Add 한 번. 목록은 plane 그룹에 저장된다 |
| `Skip origin root` | 리스트 맨 위 조인트가 월드 원점에 있으면(바닥 root) plane 을 만들지 않는다. 켜 두는 것을 권한다 — 바닥 root 는 다리를 가져간다 |
| `Recreate existing` | 이미 plane 이 있는 조인트도 새 평평한 plane 으로 |
| `U` · `V` · `Size` · `Normal` | CV 수 · 크기(뼈 길이 비율, 평평한 plane 은 보기용) · 법선(`Auto` = 자식 조인트 쪽, `+X`…`-Z` = 조인트 로컬 축) |
| **`Create Planes`** | 리스트 조인트마다 plane |
| **`Add Planes to Selected`** | 마야에서 고른 조인트에 plane 추가(리스트 · Exclude 무관) — 예: `auxJnt` 의 twist 조인트에 따로 |
| 트리 | plane 계층(조인트 계층 기준) · `Priority` · `Normal`(바꾸면 그 방향으로 다시 돌림) · `CV` · `Verts`(Bind / Preview 결과, 0 = 회색) · `Skin Joint` |
| `Rebuild` · `Reset Shape` · `Flip Normal` | CV 수 바꾸기(모양 유지) · 평평하게 · 법선 뒤집기 |
| `Select Empty Planes` | 버텍스를 못 받은 plane 선택 → Delete |
| `Set Skin Joint` / `Clear Skin Joint` | 그 plane 의 버텍스를 다른 조인트에 바인딩(예: plane 은 FK 조인트에, 스킨은 바인드 조인트에) |
| `Export...` / `Import...` | plane 세트를 JSON 으로(CV 는 조인트 공간). 다른 씬 · 네임스페이스로 들어온 같은 스켈레톤에 다시 쓴다 |
| **`Place Between Chains`** | 마야에서 체인 루트 두 개를 **A, B 순서로** 고른다(예: `index_01_l` → `middle_01_l`). B 의 plane 이 두 체인 사이의 휜 판(체인 길이 × 3 CV, 최대 5 조인트)이 된다. 판을 한쪽으로 옮기면 손가락 사이 살이 그쪽으로 넘어간다 |
| `Clear Between` | Between 짝을 지운다(모양은 그대로 - `Reset Shape` 로 평평하게) |

**plane 삭제 = Delete 키.** plane 은 유틸 노드 없이 조인트를 따라가서(`joint.worldMatrix → plane.offsetParentMatrix`) 지워도 남는 노드가 없다.
계층은 저장하지 않고 매번 조인트에서 계산하므로, plane 을 지우면 그 구역은 다음 Bind 때 부모 plane 쪽으로 합쳐진다.

## 3. Mirror 탭

| 위젯 | 설명 |
|---|---|
| 짝 표 | Source · Target · By. `Name` = 경로의 좌우 토큰(공용 `Framework/rules/mirror_tokens.json`), `Position` = 같은 루트 조인트 아래 미러 위치, `Middle` = 축 위, `Manual` = 직접 지정 |
| `Set Target` / `Clear Manual` | 행을 고르고 마야에서 대상 조인트를 고른 뒤 — 창이 열린 동안 |
| `Axis` · `Direction` | 미러 축 · `L -> R`(+ 쪽이 원본) / `R -> L` |
| `Create missing planes` | 반대쪽 조인트에 plane 이 없으면 만들고 모양 복사 |
| **`Mirror Selected`** | 고른 plane(또는 조인트, 표의 행)을 반대쪽으로. 가운데 plane 은 대칭으로 |
| **`Mirror All`** | Direction 쪽 사이드 plane 전부 → 반대쪽, 가운데는 대칭 |

## 4. Skin 탭

| 위젯 | 설명 |
|---|---|
| `Meshes` | 바인딩할 메시. 컴포넌트를 고르고 Add 하면 그 버텍스만(Existing 에서) |
| `Mode` | **`Auto (nearest bone + planes)`**(기본) / `Kangaroo (nested planes)` — 아래 5장 |
| `Original leftover` | Kangaroo 모드에서 어느 plane 도 안 가져간 버텍스를 원본처럼 최저 priority 루트에(끄면 가까운 뼈의 조인트) |
| `Smooth` · `Max Influences` | 이웃 평균 횟수(0 = 딱 나뉜 구역) · 버텍스당 조인트 수 제한 |
| `Target` | `New skinCluster`(스킨 없는 메시, 실제로 버텍스를 받은 조인트만 인플루언스) / `Existing skinCluster`(덮어쓰기 + `Joint Locks` · `Blend`) |
| `Check` / `Go to Bind Pose` | 메시 skinCluster 의 바인드 포즈(bindPreMatrix)와 비교 · 되돌리기 |
| **`Preview`** | 스킨 없이 분할 결과를 버텍스 색으로(임시 복제본, 원본은 잠시 숨김). 저장 · 새 씬 · 창 닫기 전에 저절로 꺼진다 |
| `Select Unassigned` | Kangaroo 모드에서 leftover 버텍스 선택 |
| **`Bind`** | undo 한 번 |

## 4-1. Proxy 탭

같은 분할로 **조인트마다 메시 하나**(`<조인트>_proxy`)를 `segProxy_GRP` 밑에 만든다 — 애니메이션용 가벼운 프록시. 원본 메시는 그대로.

| 위젯 | 설명 |
|---|---|
| `Meshes` · `Mode` | Skin 탭과 따로 고른다. 분할은 같다 |
| `Split` | `Faces (no cut)` — 면 단위(면의 주인 = 그 면 버텍스의 다수결). `Cut at planes` — 먼저 plane 경계에서 메시를 잘라 조각 끝이 plane 위에 놓인다 |
| **`Make Proxies`** | 메시가 여럿이면 같은 조인트 조각을 합친다. 스킨 조인트(Skin Joint 지정)를 따른다. undo / redo 한 번 |
| `Delete Proxies` | `segProxy_GRP` 삭제 |

프록시는 유틸 노드 없이 조인트를 따라간다(`joint.worldMatrix → offsetParentMatrix`, 로컬 = 만들 때 조인트 행렬의 역).
마야는 한 undo 묶음에서 복제 + 면 지우기를 여러 번 하면 redo 를 재현하지 못해서, 만들기는 undo 기록 밖에서 하고 결과 노드만 이 툴의 명령
`segRecordCreated` 로 등록한다(undo = 지움, redo = 연결까지 되살림).

## 5. Auto 와 Kangaroo

- **Kangaroo** — 원본과 같은 중첩 반공간: plane 의 법선 쪽을 그 조인트가 가져가고, 자식 plane 이 그 안에서 다시 가져간다(형제는 priority 순).
  원본 결과와 **모든 버텍스가 같다**(골든 시험). 다만 원본은 plane 을 손으로 다듬는 것이 전제다 —
  테스트 씬(TBM)에서 손보지 않은 plane 으로는 68 조인트 중 17개만 웨이트를 받고 좌우가 섞였다(왼 허벅지 plane 이 양쪽 다리를 가져감).
- **Auto** — 버텍스를 **가장 가까운 뼈 선분**의 조인트에 주고, 각 조인트의 plane 으로 **관절 경계만** 다시 가른다.
  손보지 않은 plane 으로 TBM 바디 62/67 조인트, 좌우 섞임 0, 0.13 초. plane 을 다듬으면 그 관절 경계가 그대로 반영된다.
- **Between Chains** — Auto: 두 체인에 속한 버텍스 중 판의 반대편에 있는 것만 상대 체인으로 옮긴다(체인 안 관절 경계는 그대로).
  B 와 부모 사이 관절 경계는 조인트 자리의 평면이 맡는다. Kangaroo: 원본처럼 판이 B 의 plane 그 자체.

## 6. 원본과 다른 점 (고친 것)

| 원본 | 이 툴 |
|---|---|
| `skeleton` 그룹 + `jnt_` 접두사가 있어야 동작 | 아무 조인트나, 같은 이름 조인트도 |
| SkinCluster 에 메시를 2개 이상 고르면 죽는다(numpy 1.24+) | 여러 메시를 한 번에 |
| `Create for Selected Joints` 의 plane 은 SkinCluster 가 무시 | Create / Add 가 같은 규칙 |
| `_planes` 가 있으면 두 번째 Create 결과가 버려짐 | 마커 그룹 재사용 |
| 반대편 plane 이 없으면 미러가 구속 없는 복제본을 왼쪽 부모 밑에 | Create 규칙으로 만든 뒤 모양 복사 |
| 미러가 priority 를 안 옮김(Selected) | 옮긴다 |
| 휜 plane 판정이 버텍스마다 Python + plane 복제 | 근사 + 경계 띠만 정밀, 복제 없음 |
| 헤드리스에서 미평가 plane 을 복제하면 원점 plane 으로 판정 | 복제하지 않는다 |
| 웨이트 쓰기에 컴파일 플러그인(`kt_cmdUndo`) | 이 툴의 Python 명령 `segSkinSetWeights`(undo 됨) |

## 7. 시험

`tests/run_all.py`(mayapy) — 합성 씬 · 원본 Kangaroo 대조(`JUN_KANGAROO_DIR`) · 테스트 씬 TBM(`JUN_A00650_TBM`, 저장 안 함) · 오프스크린 UI.
