---
title: A00275_skinTool_V01 사용법
aliases: [Skin Tool, SkinTool, A00275, Update Bind Pose, Move Joints, Edit Mesh, Expand Bind, Smooth Weights, Move Weights n to k, Flood Weights]
tags: [maya-python, tool-guide, skin, skincluster, bind-pose, rigging]
updated: 2026-12-16
---

# A00275_skinTool_V01 사용법

스킨 관련 **범용** in-Maya PySide 툴(arch B). `A00270_skinMigrate` 의 기능을 그대로 담고,
**Transfer · Bind Pose 탭**을 추가했다. (`A00270_skinMigrate` 는 그대로 남아 있다.)

- **버전**: `app/config/version.py` (v01.60 — Transfer 가 **고른 버텍스만 계산**(예전엔 메시 전체를 전이한 뒤 선택 밖을 되돌림) · v01.59 — Migrate A -> B **로그 `[OK]` / `[Warning]` 분리 + 진행률 팝업** · v01.58 — Migrate A -> B (Native) **끝 이름이 같은 본**도 B 본으로 옮김 · v01.57 — Transfer **`Blend`**(0 ~ 1, 얼마나 전이할지) · v01.56 — Copy Weights `PASTE` 뒤 Ctrl+Z · v01.55 — Move 의 **`Move weights` 에 진행률 팝업**(메시 · From 조인트 단계마다 게이지) · v01.54 — Transfer 의 Vertex Index 에서 **버텍스 수가 다르면 경고창**(Continue / Cancel) · v01.53 — Transfer **진행률 팝업이 메시 안쪽 단계도** 보여 주고 Classic 두 버튼에도 팝업 · v01.52 — Move 의 **`Swap` 을 Sort 버튼 밑으로** · v01.51 — Move 에 **`Swap`** 버튼(From / To 리스트 맞바꾸기) · v01.50 — Transfer 의 **Mode 에 `Vertex Index`**(같은 번호 버텍스끼리, 토폴로지가 같은 메시) · v01.49 — Flood 의 **`Add Influence` 뒤 그 조인트들이 리스트에서 선택**(바로 Flood 하면 그 조인트만) · v01.48 — Flood 의 Joints 리스트가 **계층으로**(아웃라이너 순서 + 들여쓰기) · **`Select in List`**(씬에서 고른 조인트를 리스트에서 골라 그 조인트만 Flood) · v01.47 — Move · Smooth 탭 **슬라이더도 테마 색으로 보이게** · v01.46 — Transfer 의 Target mode 를 바꿔도 **라디오 버튼이 제자리**(설명은 위 한 자리에서 글만 바뀜) · v01.45 — Flood 의 **슬라이더가 테마 색으로 보이게**(공용 `JUN_mod_sliderStyle_qt_v01`) · v01.44 — **리스트 이름을 아웃라이너처럼**(같은 이름은 툴팁으로 전체 경로, 우클릭 `Show Names`) · v01.43 — **`Weights > Classic` 탭 제거 → `Transfer` 의 `Target mode = Classic`** 으로 이동 · v01.42 — Flood 에 **`Add Influence`**(고른 조인트를 그 메시 skinCluster 에 웨이트 0 으로) · v01.41 — Flood 에 **`Get Bound Joints`**(선택 메시의 바인드 조인트로 리스트 채우기) · v01.40 — **`Weights > Flood`** 신규: 조인트(들)에 웨이트 채우기, Kangaroo `SkinCluster > Flood` 이식 + **같은 이름 조인트가 있어도 동작**(원본은 에러) · v01.37 — **`Weights > Move`** 신규: 조인트 n 개 → k 개 웨이트 이동, Kangaroo `SkinCluster > Move` 이식(플러그인 무의존 · Kangaroo 엔진 선택) + Respect selection · v01.36 — Classic Native 가 **선택 버텍스만** (Joints to Joints · Meshes to Meshes) · v01.35 — By Weight 조인트 리스트에 **이름 필터** · v01.32 — Transfer 에 **`Target mode`**(소스↔타겟 리스트 1:1) + **진행률 팝업** · v01.31 — **`Weights > Smooth`** 신규: Kangaroo `SkinCluster > Smooth` 이식(플러그인 무의존) · v01.30 — Bind Pose 가 **마야를 내리던** 것 수정: 노멀 쓰기를 컴포넌트 명령에서 `MFnMesh` 로 (메모리 +1.2GB -> +114MB, 참조 리그 편집 131,698 -> 145) · v01.29 — Bind Pose 가 **잠긴 버텍스 노멀**을 바꿔 버리던 버그 수정 · v01.28 — By Weight 다중 체크를 Framework 공용 동작으로 · v01.27 — **`Select > By Weight`** 신규: 체크한 조인트의 웨이트가 기준값 이상/이하인 버텍스를 메시 전체 또는 저장한 버텍스 안에서 선택 · v01.23 — Layer 의 lock 이 넘칠 때 **위 레이어부터 잘리도록** 방향 수정
  (v01.22 는 아래 레이어 lock 이 사라졌다) · v01.22 — **`Weights > Layer`** 신규: 버텍스 순서가 같은 메시 N 개의
  웨이트를 메시마다 lock + Blend 로 레이어처럼 합성해 새 메시로 만들거나 기존 메시를 갱신 · v01.15 — **탭 재분류**:
  평평한 탭 7개를 `카테고리 3 → 기능 7` 의 2단 구조로, 아래 표)
- **설치**: `__dragDrop_A00275.py` 를 Maya 뷰포트로 드래그&드롭 → 셸프 버튼 **SkinTool** → `tools.A00275_skinTool_V01.run(True)`

> **탭 구조 (v01.15~)** — **상위 탭 = 카테고리, 하위 탭 = 기능**.
> 상위 3개(`Weights` / `Bind` / `Edit`) 안에 기능 7개가 하위 탭으로 들어 있다.
> 기능·이름·레이아웃은 재분류 전과 **완전히 같다**(빠지거나 합쳐진 기능 없음).

| 상위 탭 | 뜻 | 하위 탭 | 내용 |
|---|---|---|---|
| **Weights** | 이미 있는 웨이트를 다른 곳으로 옮긴다 | **Transfer** (v01.04~) | **여러 소스 메시 → 타겟**으로 웨이트 전이. **Engine(Native/Kangaroo) 선택**(v01.05~). 선택 버텍스에만/소프트 falloff 반영(Native). **v01.32~ `Target mode`** — 씬 선택 대신 **타겟 리스트와 1:1** 로 짝지어 여러 벌을 한 번에. **v01.43~ `Target mode = Classic`** — 예전 **Classic 탭**(레거시 2버튼 UI `Joints to Joints (single mesh)` / `Meshes to Meshes`, Engine Kangaroo/Native, Native 는 선택 버텍스만)이 여기로 들어왔다 |
| 〃 | 〃 | **Migrate A -> B** | 토폴로지가 다른 두 메시 사이 Transfer + Move 통합 마이그레이션 |
| 〃 | 〃 | **Copy Weights** (v01.17~) | **같은 메시 안에서** 버텍스 → 버텍스로 웨이트 복사. 목표마다 가장 가까운 소스 버텍스의 웨이트 행을 베낀다. 최근접 기준은 **Surface / Topology / Volume**, 실리는 정도는 **`Blend` 0~1**(v01.18~) |
| 〃 | 〃 | **Move** (v01.37~) | **조인트 n 개(From) → k 개(To)** 로 웨이트 이동. Kangaroo `SkinCluster > Move` 이식 — 버텍스마다 **최근접 To(뼈 선분)**, To 경계 `Smooth Steps` · `Blend` · `Joint Lines`(3) · `Joint Locks`(4) · `Border Edges`(3) · **`Respect selection`** · 소프트 셀렉션 · 섬 검사. Engine Native / Kangaroo |
| 〃 | 〃 | **Flood** (v01.40~) | 리스트의 조인트(들)에 웨이트 **채우기**. Kangaroo `SkinCluster > Flood` 이식 — Replace/Add Closest · Replace/Add All · Scale All · Distribute, `Value` · `Smooth Steps` · `Blend` · Joint Lines · Locks · Border · 소프트 셀렉션. **같은 이름 조인트가 있어도 동작**(전부 풀패스) |
| 〃 | 〃 | **Smooth** (v01.31~) | 선택 버텍스의 웨이트를 **이웃과 평균**해 매끄럽게. Kangaroo `SkinCluster > Smooth` 이식 — `Iterations` · `Blend` · `Rigid` · `Keep Value One` · `Joint Locks`(4) · `Border Edges`(3) + `Border Mask Steps` · `Loop Curve` · 소프트 셀렉션 falloff |
| **Bind** | 바인드를 새로 만들거나 바인드 상태를 갱신한다 | **Bind Pose** | **조인트를 이동·회전한 현재 상태를 새 바인드 포즈로** |
| 〃 | 〃 | **Expand Bind** (v01.09~) | 저장한 버텍스 집합 → 저장한 조인트들에 바인드. 조인트 사이가 **엣지 길이에 비례해 고르게** 분배 (Kangaroo `ClosestExpand` 대체). **엣지 루프 입력**(v01.10~)으로 밴드 전체가 루프와 같은 비율 유지, **Even distribution**(v01.16~)으로 간격·폭이 제각각이어도 같은 분배 + 조인트 버텍스 웨이트 1 |
| **Edit** | **웨이트를 그대로 둔 채** 리그를 고친다 (Edit 토글) | **Move Joints** (v01.08~) | 켜면 조인트를 옮겨도 메시가 변형되지 않고, 다시 끄면 그 자리에서 재바인드. **웨이트 불변** |
| 〃 | 〃 | **Edit Mesh** (v01.14~) | 켜면 rest 셰이프가 보이고 **버텍스/엣지/페이스도 메시 자체도** 자유롭게 옮길 수 있으며, 끄면 그 형상이 새 rest 가 된다. **웨이트 불변** |
| **Select** (v01.27~) | 스킨 웨이트로 버텍스를 고른다 (**선택 말고는 씬이 바뀌지 않는다**) | **By Weight** | 메시(전체) 또는 그 버텍스 일부를 불러오면 바인드된 조인트가 체크박스와 함께 리스트업된다. 체크한 조인트의 웨이트가 **Value(0~1) 이상 / 이하**인 버텍스를 그 범위 안에서 선택 |

Migrate 탭 사용법은 [[A00270_skinMigrate]] 문서와 동일하다.

> **Migrate A -> B — 같은 이름의 본 (v01.58~)** — Joints A 와 Joints B 의 **끝 이름이 같아도** 된다
> (`|rig_a|jnt_01` → `|rig_b|jnt_01`, `A:jnt_01` → `B:jnt_01`). Native 엔진은 본을 풀패스로 구별한다.
> v01.57 까지는 이 경우 mesh_b 가 Joints A 에 바인드된 채 성공 로그가 찍혔다. 옮기지 못한 쌍이 있으면 이제 `[Error]` 로 알린다.
> **로그 읽는 법 (v01.59~)** — 초록 `[OK] ... weights of 89 / 116 joint pair(s) moved to Joints B.` 가 옮겨진 쌍 수다.
> 노랑 `[Warning] 27 joint pair(s) skipped - the From joint is not an influence of mesh_a` 는 **`Strict joint check` 를 껐을 때** Joints A 에
> mesh_a 에 바인드되지 않은 본이 있었다는 뜻이다 — 옮길 웨이트가 없어 건너뛴 것이고 나머지는 정상이다. 빨강 `[Error]` 는 하나도 못 옮겼을 때만 나온다.
> `Transfer` 를 누르면 진행률 팝업이 뜬다(바인드 → 웨이트 복사 → B 본 추가 → 이동 → 쓰기 → 정리).
> 결과 확인 — mesh_b 를 고르고 `Weights > Flood` 의 `Get Bound Joints` 를 누르면 묶인 조인트가 보인다(이름에 마우스를 올리면 전체 경로).

> **리스트 이름 표시 (v01.44~)** — 이 툴의 리스트는 이름을 **아웃라이너처럼** 보여 준다. 씬에 같은 이름 노드가 있으면 마야가 `A|dup` · `B|dup`
> 처럼 경로를 주지만, 리스트에는 둘 다 **`dup`** 으로 보이고 **마우스를 올리면 전체 경로**(`|A|dup`)가 툴팁으로 뜬다.
> 리스트에서 **우클릭 → `Show Names` → `Full Path`** 를 고르면 예전처럼 `A|dup` 으로 보인다(모든 리스트에 함께, 다음 실행에도 기억).
> 보이는 글자만 바뀌고 툴이 쓰는 이름(풀패스 · UUID)은 그대로다. Sort 는 보이는 이름 순, By Weight 의 이름 필터도 보이는 이름으로 거른다.
> 공용 위젯 문서 [Framework_MOD_tsl_qt.md](Framework_MOD_tsl_qt.md) "이름 표시 모드".

> **Bind Pose 와 Move Joints 의 차이**
> 둘 다 "조인트를 옮기고 다시 바인드" 지만 **순서가 반대**다.
> - **Bind Pose** : 먼저 조인트를 옮긴다(메시가 변형된다) → 버튼을 눌러 **그 결과를 굳힌다**.
> - **Move Joints** : 먼저 Edit 을 켠다 → **메시가 전혀 안 변하는 상태로** 조인트를 옮긴다 → Edit 을 끈다.
>
> 스켈레톤 배치를 손보는 게 목적이면 **Move Joints** 가 맞다. 형상 델타를 굽지 않으므로
> Orig 셰이프도 blendShape 도 건드리지 않는다.

---

## Weights > Transfer > Target mode = Classic — Engine 선택 (v01.04~)

> **v01.43 부터 Classic 은 하위 탭이 아니다.** `Weights > Transfer` 에서 `Target mode` 를 **`Classic`** 으로 고르면
> 아래 UI(Engine · Transfer Mode · From / To · 두 버튼)가 그 자리에 나타나고, Source Meshes · Options · TRANSFER 버튼은 숨는다.
> 다른 모드로 돌아가면 반대로 바뀐다. 위젯 · 동작은 예전 Classic 탭과 같다. 아래 절의 "Classic" 은 이 모드를 말한다.
> 탭 맨 위 설명은 모드에 따라 **글만** 바뀌고 자리와 높이는 그대로라, 모드를 바꿔도 라디오 버튼이 움직이지 않는다(v01.46~).

`Joints to Joints (single mesh)` / `Meshes to Meshes` 두 버튼은 이제 **Engine** 을 고를 수 있다.

- **Kangaroo** — Kangaroo Builder 플러그인 사용(로드돼 있어야 함).
- **Native** — 플러그인 무의존.
  - `Joints to Joints` = 선택 메시 skinCluster 에서 **From 본 컬럼 → To 본 컬럼**으로 이동(`maya.api`).
  - `Meshes to Meshes` = rebind 후 `cmds.copySkinWeights`(Transfer Mode 의 surfaceAssociation).
  - Native 이동은 `setWeights` 를 써서 undo 가 세밀하지 않다(전체가 한 스텝).

### Native — 선택 버텍스만 (v01.36~)

| 버튼 | 선택 | 결과 |
|------|------|------|
| `Joints to Joints` | 메시 통째 | 전체 버텍스 이동 (예전) |
| 〃 | 버텍스 · 엣지 · 페이스 | **그 버텍스만** From 본 → To 본. 소프트 셀렉션이면 falloff 비율만큼 |
| `Meshes to Meshes` | To 메시의 버텍스 | **그 버텍스만** 전이, To 의 skinCluster 는 유지 |
| 〃 | To 메시 통째 | 그 쌍은 전체 전이 (rebind) |
| 〃 | 선택 안 한 To 메시 | 건너뜀 (`Skipped` 로그) — 단, 어느 To 에도 컴포넌트 선택이 없으면 모든 쌍 전체 전이(예전) |

- 부분 전이는 Transfer 탭과 같은 방식 — 전체 `copySkinWeights`(Transfer Mode 의 surfaceAssociation) 후 고르지 않은 버텍스를 원래 값으로 되돌린다.
- 버텍스를 골랐는데 To 에 skinCluster 가 없으면 지킬 웨이트가 없으므로 전체 전이로 바인드한다.
- Kangaroo 엔진은 예전 그대로다.

---

## Weights > Transfer — 소스 메시 → 타겟 (v01.04~)

Kangaroo 의 *SkinCluster > Transfer* 를 흉내낸 기능. 소스 메시들의 스킨 웨이트를
타겟으로 전이한다. **Engine** 을 고를 수 있다(v01.05~):

- **Native**(기본) — 플러그인 무의존. **선택 버텍스에만 전이 + 소프트 falloff** 를 지원한다(아래).
- **Kangaroo** — Kangaroo `transferSkinCluster`(플러그인 필요). 컴포넌트/부분 전이는 Kangaroo 로직을
  따른다. soft falloff 옵션은 Native 전용이라 Kangaroo 를 고르면 비활성된다.

### Target mode — 대상을 어떻게 고를지 (v01.32~)

| 모드 | 대상 | 소스가 여럿일 때 |
|------|------|------------------|
| **Scene selection** (기본, 원래 동작) | **씬에서 선택한** 메시들(또는 그 버텍스) | 소스 전체가 함께 작용해 **버텍스별로 가장 가까운 소스**가 쓰인다 |
| **Target list (1:1)** | `Source Meshes` **우측에 생기는 `Target Meshes` 리스트** | 짝마다 소스가 **하나**다. `Source[i] -> Target[i]`, **행 순서** |
| **Classic** (v01.43~) | 예전 **Weights > Classic 탭** 그대로 — From / To 리스트를 행 순서로 짝지어 `Joints to Joints (single mesh)` / `Meshes to Meshes` | 위 [Classic 절](#weights--transfer--target-mode--classic--engine-선택-v0104) 참고. 이 모드에서는 Source Meshes · Options · TRANSFER 버튼이 숨는다 |

`Target list (1:1)` 규칙:

- **개수가 다르면 적은 쪽만큼** 돈다. 몇 개가 짝지어졌는지 로그에 적힌다.
- 짝은 리스트의 **행 순서**로 맺힌다 — 두 리스트의 `Up` / `Down` 버튼으로 줄을 맞춘다.
- **메시가 아닌 항목**(지워진 노드, 커브 …)은 **짝을 맺기 전에** 빠진다. 그러지 않으면 그
  뒤가 한 칸씩 밀려 **엉뚱한 메시에 전이**된다.
- 짝은 **메시 전체**가 대상이다. 이 모드는 **씬 선택을 보지 않으므로** 부분 전이·소프트
  falloff 는 `Scene selection` 모드에서 쓴다(그래서 1:1 모드에서는 soft 체크가 꺼진다).
- 소스에 skinCluster 가 없거나 **자기 자신과 짝**이 된 항목은 사유와 함께 건너뛰고 나머지는
  계속한다. 전체가 **한 번의 undo** 다.

### 진행률 팝업 (v01.32~, v01.53 부터 메시 안쪽 단계까지)

`TRANSFER` 를 누르면 **게이지 팝업**(공용 `JUN_mod_progress_qt_v01`)이 뜬다. 게이지는 **메시 하나
(짝 하나)가 끝날 때마다**, 그리고 그 **메시 안쪽 단계마다** 차고, 아래 줄에 `tgt : copying weights` 처럼
지금 하는 일이 보인다. 끝나면 걸린 시간이 로그에 남고, 에러가 나도 팝업은 닫힌다.

| 경로 | 게이지가 오르는 단계 |
|------|----------------------|
| Closest Point, 메시 전체 | 준비(`preparing skinCluster`) → 복사(`copying weights`) → 끝 |
| Closest Point, 선택 버텍스 (v01.60~) | 준비 → 복사(`copying weights to N selected vertices`) → 끝 |
| Closest Point, 소프트 셀렉션 / Blend < 1 | 준비 → 읽기 → 복사 → 섞기(`blending N selected vertices`) → 쓰기 |
| Vertex Index | 준비 → 읽기 → **버텍스를 쓰는 동안 계속**(`writing weights 120 / 4000`) |
| Classic `Meshes to Meshes` (v01.53~) | 쌍마다 바인드 → 복사 → 끝. Kangaroo 엔진은 쌍 단위만 |
| Classic `Joints to Joints` (v01.53~) | 팝업만(본 컬럼 이동은 한 번의 호출이라 안쪽 진행이 없다) |

> **한계** : `copySkinWeights` **한 번 안의 진행은 마야가 알려 주지 않는다.** 큰 메시 하나를 Closest Point 로 전이하면
> 대부분의 시간 동안 게이지가 복사 단계 값에 머물고 `copying weights` 글자가 떠 있다 — 멈춘 것이 아니다.
> v01.52 까지는 메시 단위로만 알려서, 대상이 메시 하나면 0% 인 채로 있다가 닫혔다.

### 사용법

1. 소스 메시들을 선택 → **Select Source Meshes** 로 `Source Meshes` 리스트에 담는다(여러 개 가능).
2. 씬에서 **대상 메시(들)를 선택**한다(v01.06~ **여러 개 동시 가능**). 어떤 메시의 **버텍스를 선택하면
   그 메시는 그 버텍스에만** 전이된다. (소프트 셀렉션을 켜면 falloff 까지 반영된다.)
3. **TRANSFER to selected mesh(es)** — 선택한 **모든** 대상 메시에 전이되고, 전체가 **한 번의 undo** 로 묶인다.
   (1:1 모드에서는 타겟을 `Target Meshes` 리스트에 담고 버튼 이름이 **TRANSFER source -> target (1:1)** 로 바뀐다.)

### 동작

- **여러 대상 메시** (v01.06~) — 선택한 메시를 **각각** 전이한다. 소스로 쓴 메시가 선택에 섞여 있으면
  자동으로 대상에서 제외한다.
- **Mode** (v01.50~ 콤보에서 고른다, 기본 `Closest Point`)
  - **`Closest Point`** — 타겟 버텍스마다 소스 표면의 가장 가까운 점의 웨이트. 소스가 여럿이면 **버텍스별로 가장 가까운 소스**를 자동 선택한다.
  - **`Vertex Index`** (v01.50, 사용자 요청) — 타겟 버텍스마다 **같은 번호의 소스 버텍스** 웨이트를 그대로. 토폴로지가 같은 메시끼리
    (모양이 다르거나 떨어져 있어도 된다 - 블렌드셰이프 타겟 · 수정한 메시 사본 등). 인플루언스는 **이름**으로 맞추고 소스 인플루언스는
    타겟에 없으면 웨이트 0 으로 추가한다. **소스는 하나만** 쓴다 - 여럿이면 첫 번째만 쓰고 로그에 경고(Kangaroo 와 같은 규칙).
    버텍스 수가 다르면 겹치는 번호만 옮기고, 소스 버텍스 수를 넘는 타겟 버텍스는 그대로 둔다(로그에 개수).
    - **버텍스 수가 다르면 먼저 묻는다** (v01.54~) — 전이를 시작하기 전에 경고창이 뜬다. 수가 다른 짝을
      `src (25) -> tgt (81)` 처럼 적고(10줄까지, 넘으면 `... and N more`) **`Continue`** / **`Cancel`** 을 고른다.
      `Cancel`(기본 버튼 · Esc · 창 닫기)이면 **아무것도 바뀌지 않고** 로그에 `Transfer cancelled` 가 남는다.
      `Continue` 면 위 규칙대로 겹치는 번호만 옮긴다. 수가 같으면 창 없이 바로 전이한다.
      `Scene selection` 은 첫 번째 소스와 고른 메시들을, `Target list (1:1)` 은 행 순서의 짝을 본다. 엔진(Native / Kangaroo)과 무관.
      `Classic` 의 `Meshes to Meshes` 도 Transfer Mode 가 `Vertex Index` 면 같은 창이 뜬다.
    선택 버텍스 · 소프트 falloff · `Target list (1:1)` · Kangaroo 엔진(`iMode=0`) 모두 같은 Mode 를 따른다. Native 는 Ctrl+Z 한 번에 되돌아간다.
- **선택 버텍스에만 전이** — 타겟의 버텍스를 골라두면 **그 버텍스만** 바뀌고 나머지는 **아예 손대지 않는다**.
- **소프트 셀렉션 falloff** — `Respect soft selection falloff` 가 켜져 있고 소프트 셀렉션이 활성이면,
  falloff 비율 `f` 로 `원본 ↔ 전이결과` 를 블렌드한다(중심 f=1, 가장자리 f→0).
- **Blend — 얼마나 전이할지** (v01.57~) — Options 의 `Blend` 칸(0 ~ 1 실수, 기본 **1**).
  `새 웨이트 = (1 - Blend) x 원래 웨이트 + Blend x 전이된 웨이트`.

  | Blend | 결과 |
  |-------|------|
  | `1.0` (기본) | 전이된 웨이트가 그대로 실린다 — 예전 동작 |
  | `0.5` | 원래 웨이트와 반반 |
  | `0.0` | 아무것도 전이하지 않는다(로그 경고만, skinCluster 없는 타겟에 새로 만들지도 않는다) |

  - 소프트 falloff 와는 **곱**이다 — falloff 0.5 인 버텍스에 Blend 0.5 면 25% 만 실린다.
  - Engine(Native / Kangaroo) · Mode(Closest Point / Vertex Index) · Target mode(Scene selection / Target list (1:1)) 어느 조합에서나 쓴다.
    `Classic` 은 쓰지 않는다. Kangaroo 는 `transferSkinCluster` 의 `fBlend` 로 넘긴다.
  - 합이 1 인 두 행을 섞으므로 정규화가 깨지지 않는다. Ctrl+Z 한 번에 돌아가고 redo 도 섞인 결과로 간다.
  - skinCluster 가 없던 타겟은 새로 바인드된 기본 웨이트가 "원래 웨이트" 다.
- **연결 shell 로 제한** (v01.07~) — 소프트 셀렉션은 **하드 선택이 속한 연결 shell(island)** 로 제한된다.
  여러 조각이 하나로 **combine 된 메시**에서 소프트 셀렉션 **Volume** falloff 가 붙어 있지 않은 근접
  shell 까지 범위로 잡더라도, 그 떨어진 shell 은 **전이 대상에서 제외(방치)** 된다.

### 구현 메모 (mayapy 로 검증)

- 무거운 최근접-점 계산(면 barycentric 샘플링)은 `cmds.copySkinWeights(surfaceAssociation="closestPoint")`
  가 정확히 해 준다. **소스 메시 여러 개를 함께 선택하면 버텍스별 최근접 소스를 알아서 고른다**(검증됨).
- **전체 전이**(버텍스 선택 없음)는 대상에 바로 copySkinWeights 한다(undo 깔끔, 빠름).
- **부분 전이**(버텍스 선택, v01.60~)는 **고른 버텍스만 계산한다.** copySkinWeights 의 대상으로 타겟의
  **버텍스 컴포넌트**를 선택해 주면 마야가 그 버텍스만 계산하고 쓴다(mayapy 실측 — undo · redo, 소스 여럿도 그대로).
  - 하드 선택 · Blend 1 : 복사 한 번으로 끝. 웨이트를 읽지 않는다.
  - 소프트 셀렉션 / Blend < 1 : falloff 가 닿는 버텍스의 전/후 행만 읽어 `before + (after-before)*f`
    (f = falloff x Blend) 로 섞고 구간 `setAttr` 로 쓴다(Ctrl+Z 한 번). falloff 0 인 버텍스는 계산에서 뺀다.
  - v01.59 까지는 copySkinWeights 를 **메시 전체**에 돌리고 전체 웨이트를 두 번 읽어 선택 밖을 되돌려 썼다 —
    결과는 같았지만 선택이 작아도 메시 전체만큼 걸렸다(16 만 버텍스에서 100 개 선택 + Blend 0.5 : 5.9s → 0.27s).
- **소프트 falloff 는 셰이프 MObject 노드로 매칭**한다(v01.07~). 리치 셀렉션 컴포넌트는 셰이프 DAG 를
  주므로 문자열 경로로 비교하면 combine/rename 메시에서 틀어져 `kInvalidParameter` 로 이어졌다.
  이제 컴포넌트의 셰이프 노드와 대상 셰이프 노드를 직접 비교한다(`_shape_node`).
- **1:1 모드는 전이 경로를 새로 만들지 않는다** — 짝마다 `_transfer_one_native()` 를
  소스 하나 · 버텍스 선택 없음으로 부를 뿐이다(`transfer_pairs`). 그래서 전이 결과는
  `Scene selection` 모드로 한 메시씩 전이한 것과 같다.
- 진행률은 core 가 `progress(done, total, message)` 콜백으로 알린다(UI 비의존).
  콜백에서 예외가 나도 전이는 멈추지 않는다 — 게이지는 보조 정보다.
- **연결 shell 은 `MFnMesh.getVertices()` 한 번의 벌크 호출 + 파이썬 BFS**(`_connected_island`)로 구한다.
  하드 선택에서 이어진 버텍스만 남겨, combine 메시의 떨어진 shell 을 소프트 셀렉션에서 걸러낸다
  (버텍스별 반복 없이 빠름 — 3.1k 버텍스에서 0.007s).

### 검증 (v01.32, mayapy 2024 + 오프스크린 Qt, 58항목)

짝 규칙(행 순서 · 개수 불일치 시 적은 쪽 · 메시 아닌 항목이 순서를 밀지 않음) ·
1:1 전이 결과가 교차하지 않음 · **씬 선택을 보지 않음** · 소스 skinCluster 없음/자기 짝
건너뜀 · undo 한 번 · 진행률 콜백(시작 0, 끝 total, 짝 이름, 콜백이 터져도 계속) ·
UI(기본 모드가 옛 동작, 타겟 리스트 숨김→표시, **소스 오른쪽에 위치**, 버튼 글자 변경,
soft 체크 활성 규칙, 실제 클릭으로 1:1 전이, 팝업이 떠 있고 게이지가 오르고 끝나면 닫힘,
예외 시에도 닫히고 `[Error]` 로그, `Scene selection` 모드 회귀).

---

## Weights > Copy Weights — 한 메시 안에서 버텍스 → 버텍스 (v01.17~)

**같은 메시 M** 의 버텍스 집합을 복사해 두고, 나중에 M 의 **다른 버텍스들을 골라** 그 웨이트를
그대로 붙여넣는다. 대칭이 아닌 자리, 루프 한 줄만 다시 칠하고 싶은 자리, 형상을 고친 뒤 그
주변만 되살리고 싶은 자리에 쓴다.

> **Ctrl+Z (v01.56~)** — `PASTE` 는 **Ctrl+Z 한 번**에 붙여넣기 전 웨이트로 돌아간다(redo 도 된다).
> v01.55 까지는 `MFnSkinCluster.setWeights` 로 써서 undo 기록에 남지 않았다 — 지금은 Smooth · Move · Flood 와 같은
> 구간 `setAttr` 로 쓴다. 붙여넣는 값은 같다.

### 사용법

1. **복사할 버텍스를 선택** → `Copy (store vertices from selection)`.
   라벨이 `Copied: 1234 vertices (head_geo)` 로 바뀐다. **이 단계에서는 아무것도 쓰지 않는다.**
2. `Search mode` 를 고른다 (아래).
3. `Blend` 로 **얼마나 실을지** 정한다 (아래, 기본 `1.0` = 전부).
4. **붙여넣을 버텍스를 선택** → `PASTE weights onto selected vertices`.

> 복사한 버텍스도 **리스트 위젯으로 펼치지 않는다** — 개수 라벨 + `Select` / `Clear` 뿐이다.
> 한 덩이가 수천 개인 것이 예사라 그만한 리스트를 만들면 창이 바로 느려진다
> (Expand Bind 와 같은 이유).

### 무엇이 "그대로 복사" 인가

목표 버텍스마다 **가장 가까운 소스 버텍스 하나**를 골라, 그 버텍스의 **웨이트 행 전체**를
통째로 베낀다. **값을 섞거나 보간하지 않는다.**

- 인플루언스가 몇 개든, 행의 합이 1 이 아니든 소스와 **완전히 같은 값**이 나온다
  (`normalize=False` — 여기서 다시 정규화하면 그것은 이미 "그대로" 가 아니다).
- 인플루언스를 새로 넣지 않는다. 소스와 목표가 **같은 skinCluster** 라 열 구성이 이미 같다.
  그래서 이 기능은 **한 메시 안에서만** 동작한다 — 다른 메시를 고르면 어느 메시에서 복사했는지
  적어서 거절한다. 메시 사이 전이는 `Transfer` / `Migrate A -> B` 쪽이다.
- 소스 자신에게 붙여넣으면 자기 자신이 최근접이라 **값이 변하지 않는다**(안전한 no-op).

이것은 `Blend = 1.0`(기본) 일 때의 이야기다. 아래 `Blend` 를 내리면 그만큼만 실린다.

### Blend — 얼마나 실을지 (0~1, v01.18~)

`Blend` 는 목표 버텍스의 **원래 웨이트와 소스 웨이트 사이의 자리**다.

```
새 웨이트 = (1 - Blend) x 원래 웨이트 + Blend x 소스 웨이트
```

| Blend | 결과 |
|-------|------|
| **1.0** (기본) | 소스 행이 목표 행을 **덮어쓴다** — v01.17 과 완전히 같다 |
| **0.5** | **절반만** 실린다. 목표가 원래 갖고 있던 웨이트를 절반 유지 |
| **0.0** | 아무것도 바뀌지 않는다(로그로 알린다) |

예: 목표가 `(0.5, 0.5)`, 소스가 `(0.9999, 0.0001)` 일 때
`Blend 0.5` → `(0.74995, 0.25005)`, `Blend 0.25` → `(0.62498, 0.37503)` (실측).

> [!tip] Blend 는 정규화를 깨지 않는다
> 합이 1 인 두 행의 **볼록결합**은 다시 합이 1 이다. 그래서 소스와 목표가 둘 다 정규화돼
> 있었다면 결과도 정규화돼 있고, `normalize=False` 를 그대로 둘 수 있다
> (여기서 마야에게 다시 정규화를 맡기면 그것은 이미 "그대로" 가 아니다).

- 범위 밖 값은 잘라 낸다(`clamp01`) — `-1` 은 `0`, `2` 는 `1` 로 보고 로그에 실제 값을 적는다.
- **Blend 가 1 이면 목표의 원래 웨이트를 읽지 않는다.** 어차피 전부 덮어쓰므로 읽는 비용
  (버텍스 × 인플루언스)이 그대로 낭비다 — 기본값 경로는 v01.17 과 **같은 값·같은 비용**이다.
- 닿지 못한 버텍스를 손대지 않는 규칙은 Blend 와 무관하게 그대로다.

### Search mode — Expand Bind 의 Falloff mode 와 같은 세 가지

| 모드 | 무엇을 재나 | 쓰는 때 |
|------|-------------|---------|
| **Surface (edge length)** | 메시의 엣지를 따라가는 **측지 거리** | 기본. 표면을 따라 이어진 자리 |
| **Topology (edge count)** | 엣지 **개수**(홉 수) — 길이 무시 | 엣지 간격이 들쭉날쭉해도 "몇 칸 떨어졌나" 로만 세고 싶을 때 |
| **Volume (straight line)** | **직선 거리** — 토폴로지 무시 | 틈 건너편/다른 조각에서 가져와야 할 때 |

같은 자리에서도 답이 갈린다. 열 간격이 넓고 세로 간격이 좁은 격자에서, 목표 하나를 두고:

| 모드 | 고른 소스 | 이유 |
|---|---|---|
| Surface | 가까운 쪽 | 엣지 길이의 합이 짧다 |
| Topology | **먼 쪽** | 길이는 안 보고 홉 수만 센다 — 먼 쪽이 2홉, 가까운 쪽이 3홉 |
| Volume | 가까운 쪽 | 직선 거리 |

- **Surface / Topology 는 메시를 걸어간다.** 그래서 선택한 버텍스가 **떨어진 조각**에 있으면
  소스에 닿지 못한다. 그런 버텍스는 **손대지 않고** 몇 개였는지 로그에 남긴다. 하나도 못 닿으면
  아무것도 쓰지 않고 `Volume` 을 써 보라고 알린다 — 조용히 다른 모드로 넘어가지 않는다.
- **Volume 은 언제나 소스를 찾는다.** 대신 틈 건너편에서 가져올 수 있다.
- 탐색 범위는 **메시 전체**다. Expand Bind 는 저장한 집합 **안으로** 인접을 가두지만
  (falloff 가 영역 밖으로 새면 안 되니까), 여기서는 소스와 목표가 **떨어져 있는 것이 정상**이라
  가둬 두면 아무 데도 못 간다.

### 구현 메모

- surface / topology 는 `expand_bind_manager.dijkstra_multi` 를 그대로 쓴다. 소스 집합 전체를
  시작점으로 **한 번** 퍼뜨리면 버텍스마다 "가장 가까운 소스가 누구인지"(anchor)가 한 번에
  나오므로 소스마다 따로 돌릴 필요가 없다.
- **volume 은 전수 비교를 하면 안 된다.** 목표마다 소스를 전부 재면 `목표 × 소스` 다 —
  22,500 정점 메시에서 소스 5,000 / 목표 15,000 이면 순수 파이썬으로 **약 20초**다. 그래서
  소스를 **균일 격자**에 담고 목표 주변 셀만 겹겹이 넓혀 가며 본다. "다음 겹의 가장 가까운
  지점보다 이미 찾은 것이 더 가깝다" 가 되면 멈춘다 — **근사가 아니라 전수 비교와 같은 답**이고
  (300 샘플에서 거리 차 `0.0e+00` 실측) **1.00초**로 20배 빠르다.
  소스가 64개 미만이면 격자를 만드는 비용이 더 크므로 그냥 전수 비교한다.
- 소스 웨이트는 **실제로 쓰인 것만** 읽는다(소스 1000개를 골라도 목표가 10개면 10행).
- `Blend` 가 1 미만일 때만 목표의 현재 웨이트를 한 번 더 읽어 섞는다. 읽는 컴포넌트는
  쓸 때와 **같은 것**이라 행 순서가 어긋날 여지가 없다.
- 실행 전체가 **undo 한 스텝**으로 묶인다.

---

## Weights > Layer — 여러 메시의 웨이트를 레이어처럼 합성 (v01.22~)

**버텍스 순서가 같은 메시 N 개**(M_01, M_02, M_03 …)가 각자 다른 조인트에 바인드돼 있을 때,
메시마다 **가져올 조인트(lock)** 와 **가져올 양(Blend)** 을 정해 한 메시의 웨이트로 합친다.
결과는 **새 메시**로 만들거나(`Create new mesh`) **이미 있는 메시의 웨이트만 갱신**한다
(`Update existing mesh`). 계획서: [plans/A00275_skinTool_V01_layer_tab_plan.md](plans/A00275_skinTool_V01_layer_tab_plan.md).

### 사용법

1. 스킨된 메시들을 **위에 올 순서대로** 선택 → `Add Selected`. 리스트 **맨 아래가 베이스**다
   (`#` 칸에 `base`). 순서는 `Up` / `Down` 으로 바꾼다.
2. 레이어 줄을 고르면 아래 `Joints` 에 그 메시에 바인드된 조인트가 나온다. **lock 할 조인트를 체크**한다.
   - 행을 클릭 / **Shift+클릭**(범위) / **Ctrl+클릭**(토글)으로 여러 개 고른 뒤, 그중 **하나의 Lock 칸을
     누르면 선택된 행 전부**가 같이 바뀐다(선택은 그대로 남는다). `Space` 도 같다.
     A00290 Shape Editor 의 다중 편집과 같은 조작이다.
   - `Lock Selected` / `Unlock Selected`, 필터에 보이는 행만 `Lock All` / `Unlock All`.
3. 레이어마다 `Blend`(0~1)를 정한다.
4. `Output` 에서 `Create new mesh`(이름) 또는 `Update existing mesh`(대상 — `<- Set`) → **MERGE**.

### 합성 규칙

버텍스마다 lock 값을 **아래 레이어부터** 붓는다 — 합이 1 을 넘으면 **위 레이어부터 잘린다**.

```
cap = 1                                  # 아직 남은 몫
lock 이 있는 레이어마다 (아래 -> 위):
    c = Blend x (lock 한 조인트의 웨이트)   # 절대값 그대로
    합(c) <= cap : 그대로 넣고 cap -= 합(c)
    합(c) >  cap : c 를 cap/합(c) 배로 줄여 넣는다 (넘친 레이어만 잘린다)
베이스에 lock 이 없으면 → 베이스의 전체 웨이트로 남은 cap 을 채운다
그래도 cap 이 남으면 → 재정규화해서 합을 1 로
```

> [!note] v01.23 에서 방향을 바로잡았다
> v01.22 는 lock 을 **위 레이어부터** 부어서 넘치면 **아래 레이어가** 잘렸다. 그래서 위 레이어가 조인트를
> 전부 lock 하면(합 1.0) 아래 레이어의 lock 이 **통째로 사라지고 경고도 없었다**(베이스의 잘림은 세지
> 않았다). 계획서 Q3 답("합이 1 넘긴 부위만 위 레이어에서부터 자르도록")을 반대로 읽은 것이다.
> 예: 위 `M_02`(jnt_02_a, jnt_02_b 전부 lock) / 베이스 `M_01`(jnt_01_a lock) → v01.22 는 jnt_01_a 가
> 한 버텍스에도 안 남았고, v01.23 은 **jnt_01_a 가 M_01 값 그대로**, jnt_02_a/b 가 나머지를 M_02 비율로 채운다.
> lock 합이 1 을 넘지 않는 경우(처음 예시, Q1, Q2)는 두 버전 결과가 같다.

| 경우 | 결과 |
|---|---|
| **lock 값은 절대값으로 보존** | 합이 1 을 넘는 버텍스에서만 **아래 레이어가 먼저 보존되고, 위 레이어부터** 비율대로 줄어든다 |
| lock 한 조인트가 전부 0 인 버텍스 | 그 레이어가 아무것도 안 가져가므로 **아래 레이어의 웨이트가 그대로** 옮겨진다 |
| **베이스에 lock 이 없다** | 베이스의 조인트 **전부**로 나머지를 채운다 |
| 베이스에도 lock 을 걸었다 | 그 조인트만 쓰고, 1.0 에 못 미친 버텍스는 **재정규화** |
| 아무 레이어도 기여하지 못한 버텍스 | 베이스의 **전체 웨이트**를 쓴다(로그로 개수) |
| 베이스가 아닌 레이어에 lock 이 없다 | 그 레이어는 아무것도 더하지 않는다(경고) |

숫자 예 (Blend 전부 1):

| | M_01 (lock `01_a`,`01_b`) | M_02 (베이스) | 결과 |
|---|---|---|---|
| 버텍스 A | a .5 / b .2 / c .3 | a .1 / b .6 / c .3 | `01_a .5 · 01_b .2 · 02_a .03 · 02_b .18 · 02_c .09` |
| 버텍스 B | a 0 / b 0 / c 1 | M_02 행 | **M_02 행 그대로**, `01_c` 는 없다 |

메시 3개 — M_01 `01_a`(.4) lock, M_02 `02_b`(.5) lock, M_03 베이스 `03_a` 1.0 → `01_a .4 · 02_b .5 · 03_a .1`.

> [!warning] lock 합이 1 을 넘으면 **순서가 결과를 바꾼다**
> 그런 버텍스에서는 **아래에 있는 레이어가 자기 lock 값을 다 지키고**, 위 레이어가 남은 만큼만 받는다.
> 예를 들어 `01_a .8` 과 `02_b .7` 을 lock 하면 M_01 이 위일 때 `02_b .7 / 01_a .3`, M_02 가 위일 때
> `01_a .8 / 02_b .2` 다. 메시 2개여도 같다 — 위 레이어가 조인트를 전부 lock 해도 **아래(베이스)의 lock 이
> 먼저** 들어간다. 그런 버텍스 수는 로그에 `the upper layers were cut` 로 나온다.

### 결과 메시

- **형상은 베이스 메시의 rest(skinCluster 입력) 형상**이다. 화면의 변형된 형상을 복제하면 지금 포즈가
  구워지므로 쓰지 않는다. 위치(월드 행렬)도 베이스를 따른다.
- **머티리얼은 면 단위 배정까지 베이스와 똑같이 붙는다 (v01.25~).** 그전에는 베이스에 붙은 셰이딩
  그룹 중 **첫 번째 하나**를 메시 전체에 걸어서, 머티리얼이 5개 붙은 메시로 만들어도 M_new 는
  **한 벌만 입은 채** 나왔다. `listConnections` 로 얻는 그 목록에는 *어떤 면에 무엇이 붙었는지*가
  없기 때문이다. 지금은 `MFnMesh.getConnectedShaders` 로 **면별 배정**을 읽어 그대로 옮긴다 —
  머티리얼 5 / 3 / 1 개 메시에서 **면별 배정이 원본과 완전히 일치**하는 것을 실측했다.
  (머티리얼이 하나면 면 단위가 아니라 셰이프째 건다. 면 개수가 다르면 손대지 않고 경고를 남긴다.)
- 인플루언스는 결과 웨이트가 0 이 아닌 조인트뿐이다(예: M_01 의 `01_c` 는 들어가지 않는다).
- **`bindPreMatrix` 는 그 조인트를 가진 가장 위 레이어의 skinCluster 에서 복사한다.** 새로 바인드하면
  마야는 *지금* 조인트 위치를 바인드 포즈로 삼으므로, 리그가 포즈된 상태에서 Merge 하면 메시가 튄다.
  복사하면 포즈 중에 Merge 해도 그대로다(실측). 같은 조인트가 두 레이어에서 다른 바인드 행렬을 갖고
  있으면 위 레이어 값을 쓰고 경고한다.
- 조인트가 바인드 포즈가 아닐 때 만든 결과에는 `bindPose` 노드를 남기지 않는다(생성 시점 포즈로 잘못
  저장되므로). 로그로 알린다.
- **메시들은 공간상 겹쳐 있어야 한다.** 조인트 개수·위치는 달라도 된다. 결과 메시는 모든 조인트를
  동시에 따르므로, 소스 메시가 옆으로 떨어져 있으면 그 스켈레톤의 피벗을 중심으로 돌아 틀어진다.

### Update existing mesh

- 대상은 **레이어가 아닌** 메시여야 하고 버텍스 수가 같아야 한다.
- 대상에 skinCluster 가 없으면 새로 만든다. 있으면 **없는 조인트만 추가**(바인드 행렬은 레이어에서
  복사)하고, 원래 있던 조인트 중 결과가 쓰지 않는 것은 **웨이트 0 으로 남긴다**(로그에 이름).
  이미 있는 조인트의 바인드 행렬이 레이어와 다르면 대상 것을 그대로 두고 경고한다.
- **Ctrl+Z 한 번**이면 이전 웨이트와 추가한 조인트가 그대로 돌아온다.

### 구현 메모

- 코어: `app/core/weight_layer_manager.py` (`compose_rows` 는 마야 없는 순수 계산), UI: `app/ui/layer_tab.py`.
- **웨이트는 API `setWeights` 가 아니라 버텍스마다 구간 `setAttr` 로 쓴다.** `MFnSkinCluster.setWeights` 는
  undo 기록에 남지 않는다(청크 안에서 써도 `There are no more commands to undo` — mayapy 실측). 갱신
  모드는 Ctrl+Z 로 되돌아가야 해서 두 모드 모두 `weightList[v].weights[lo:hi]` 로 쓴다. 구간은 **새 값과
  지금 들어 있는 값의 인덱스를 모두** 덮는다 — 안 그러면 예전 인플루언스 웨이트가 남아 합이 1 을
  넘는다. 19,881 버텍스 x 8 인플루언스에 0.57초, undo 0.27초. `normalizeWeights` 가 켜져 있어도 직접 쓴
  값은 건드리지 않는다.
- 레이어 웨이트는 API `getWeights` 로 한 번에 읽는다. 합이 1 이 아닌 행은 읽을 때 정규화하고 알린다.
- Lock 리스트 항목에는 `ItemIsUserCheckable` 을 **주지 않는다** — 주면 델리게이트가 마우스를 **놓을 때**
  체크를 한 번 더 뒤집어 한 번 누르면 두 번 바뀐다. 전환은 트리가 누를 때 직접 하고, 선택은 건드리지 않는다.
- 성능: 19,881 버텍스 x 레이어 3 x 조인트 8 **1.0초**.
- 레이어 줄은 `setCurrentItem` 으로 고른다. `setSelected(True)` 는 단일 선택 목록이어도 다른 줄을 해제하지
  않아, 두 줄이 선택된 채 엉뚱한 레이어가 현재 레이어로 읽힌다.
- 검증(mayapy): 코어 47항목 — 위 표의 숫자들, 2레이어 전 버텍스 식, 순서에 따른 결과 차이, **포즈 중 Merge 후
  디포메이션 일치**(lock=1 영역은 M_01, 0 영역은 M_02 와 1e-4 이내, 포즈를 더 바꿔도 유지), Update 모드
  (인덱스가 듬성한 skinCluster, 기존 인플루언스 0, **undo 로 이전 웨이트 정확 복원**), 공유 조인트 합산, 에러 5종.
  UI 33항목 — 실제 마우스 클릭으로 Shift/Ctrl 선택, Lock 칸 다중 토글과 선택 유지, Space, 필터, Blend 동기,
  Create/Update Merge, Up/Down 시 base 표시.


---

## Weights > Smooth — 이웃과 평균해 매끄럽게 (v01.31~)

Kangaroo `SkinCluster > Smooth` 를 **플러그인 없이** 옮긴 탭이다. 코어
`app/core/weight_smooth_manager.py`, 화면 `app/ui/smooth_tab.py`.

식은 원본과 같다 — 선택한 버텍스마다

    new[v] = ( w[v] + Σ w[이웃] ) / (1 + 이웃 수)

를 `Iterations` 번 돌린다.

- **이웃은 선택 밖에 있어도 읽는다. 대신 값이 바뀌는 것은 선택한 버텍스뿐이다.**
  그래서 선택 덩어리의 가장자리가 바깥과 어긋나 튀지 않는다(원본과 같은 규칙).
- 한 iteration 안에서는 **전부 옛 값으로** 계산한다(Jacobi). 버텍스 번호 순서가 결과를 바꾸지 않는다.
- 행의 합이 1 이면 평균도 1 이다 — **정규화가 따로 필요 없다**(`Rigid` 만 예외로 다시 정규화한다).

### 사용법

1. 씬에서 **버텍스를 고른다**(엣지·페이스도 버텍스로 바뀐다). 메시 자체를 고르면 전체가 대상이고,
   여러 메시를 함께 골라도 된다. `Refresh` 로 지금 선택과 skinCluster 목록을 다시 읽는다.
2. 옵션을 정하고 **`Smooth`**. **한 번 누르면 undo 한 스텝**이다(Ctrl+Z 로 웨이트가 돌아온다).
3. 같은 선택에 여러 번 눌러 가며 원하는 만큼 풀어 준다. `Reset Options` 는 전부 기본값으로.

### 옵션 (전부 원본 인자와 1:1)

| 칸 | 원본 | 뜻 |
|----|------|-----|
| **Iterations** | `iIterations` | 평균을 몇 번. 한 번마다 엣지 한 칸씩 번진다(기본 4) |
| **Blend** | `fBlend` | 결과를 얼마나 실을지. `1.0` 전부, `0.5` 절반, `0` 은 변화 없음 |
| **Rigid** | `fRigid` | 이웃 몫을 `1 + Rigid*0.25` 제곱한 뒤 다시 정규화 → **약한 몫이 더 깎인다**(약한 조인트가 번져 드는 것을 줄인다). 몫이 전부 같은 자리에서는 정규화로 되돌아와 **값이 그대로다** |
| **Keep Value One** | `bKeepValueOne` | 한 조인트에 1.0 으로 붙은 버텍스는 건드리지 않는다 |
| **Use Soft Selection** | (원본은 늘 켬) | 소프트 셀렉션 falloff 를 버텍스별 적용량으로 |
| **Joint Locks** | `iJointLocks` | `Ignore` / `Keep locked`(잠긴 값 유지, 나머지로 1 을 맞춘다) / `Only add to locked`(늘어나는 것만) / `Only remove from locked`(줄어드는 것만) |
| **Border Edges** | `iBorderEdges` | `Everything` / `Ignore border edges`(열린 경계 쪽은 그대로) / `Only border edges`(경계 띠만) |
| **Border Mask Steps** | `iSmoothBorderMask` | 그 경계 마스크가 안쪽으로 몇 칸 번지는지(1~10, 기본 2). `Everything` 이면 꺼진다 |
| **Loop Curve** | `sLoopCurve` | 아래 참고 |
| **SkinCluster** | `sChooseSkinCluster` | 메시에 skinCluster 가 여럿일 때 어느 것. `Automatic` 은 히스토리의 첫 번째 |

세 마스크(**Blend · 소프트 셀렉션 · 경계**)는 곱해져 버텍스별 적용량이 된다 —
원본이 같은 lerp 를 순서대로 세 번 하는 것과 값이 같다(테스트로 고정).

### ★ Loop Curve 는 루프를 "따라" 가 아니라 루프를 "가로질러" 푼다

이름만 보면 커브 방향으로 스무딩할 것 같지만, 원본 코드의 동작은 반대다.

1. 커브의 CV 마다 **가장 가까운 버텍스**(rest 자리 기준)를 찾아 씨앗으로 삼고, 씨앗마다 **자기 번호를
   라벨**로 붙인다.
2. 라벨을 이웃으로 번지게 한다. 갈림길(라벨 없는 이웃이 둘 이상)이면 그 자리에서 멈춘다.
3. 라벨이 붙은 버텍스의 이웃 목록은 **"라벨이 같거나 아직 라벨이 없는" 이웃**만 남는다.

커브가 루프의 버텍스를 촘촘히 집으면 **루프 위의 이웃은 서로 라벨이 달라서 3) 에서 빠진다.**
남는 것은 루프에서 벗어나는 쪽 이웃뿐이므로, 입술·눈꺼풀 라인의 **라인 방향 결(구석→가운데
그라데이션)은 그대로 두고 라인을 넘는 쪽만 풀린다.** 5x5 격자의 가운데 행을 커브로 집으면
그 행 버텍스의 이웃이 위/아래 행 둘로 바뀌는 것으로 확인했다.

커브 대신 **버텍스 id 목록**을 코어에 넘겨도 된다(원본도 받는다). 씨앗이 하나면 갈림길이 없는
스트랜드 위에서만 체인이 자란다.

### 옮기지 않은 원본 옵션

| 원본 | 왜 |
|------|-----|
| `bBarycentricWeighted` | 원본 주석이 **실험 중**이라고 적어 둔 경로다(자기 몫 `0.5` 를 박아 두고, 이웃 4개를 면으로 본다). 필요하면 따로 옮긴다 |
| `xDistanceMeshes` · `sSphereMasks` · `xClosestToCurve` | **SkinCluster 탭 전체가 공유하는 마스크**들로 Smooth 만의 것이 아니고, kangaroo 의 `kt_findClosestPoints` 플러그인 명령과 세팅 노드를 필요로 한다 |
| `iCheckMissingInfluences` | 인플루언스를 **새로 더할 때**의 규칙이다. 스무딩은 있는 인플루언스 안에서만 값을 옮긴다 |

### 구현 메모

- **웨이트 쓰기는 API 가 아니라 구간 `setAttr`**(`weightList[v].weights[lo:hi]`).
  `MFnSkinCluster.setWeights` 는 **undo 기록에 남지 않는다**(Layer 탭에서 겪은 것과 같다).
  스무딩은 "눌러 보고 Ctrl+Z" 를 반복하는 기능이라 이게 없으면 쓸 수 없다. 바뀌는 버텍스만 쓴다.
- 읽기는 API bulk(`getWeights`) 이고, **선택 + 그 이웃**만 읽는다.
- numpy 가 있으면 numpy(원본도 numpy), 없으면 **같은 식의 순수 파이썬 경로**로 돈다.
  두 경로의 결과가 같은지 테스트로 고정했다.
- 성능: 14,641 버텍스 x 3 인플루언스, 4 iteration = **0.4초**(numpy, mayapy 2024).

### 검증 (mayapy 2024 + 오프스크린 Qt)

코어 53항목 — 평균 식(손 계산과 일치) · 선택 밖 이웃 불변 · 행 합 1 · Blend 0.5/0 ·
소프트 falloff · Keep Value One · Joint Locks 4모드 · Rigid(식 · 약한 조인트가 덜 번짐 ·
몫이 같으면 제자리) · Border 3모드 · **undo 한 번에 전부 복원** · numpy = 순수 파이썬(4가지 설정) ·
Loop Curve(라벨 · 가로지름 · 씨앗 하나 · 없는 커브) · 메시 2개 동시 · skinCluster 고르기 ·
방어 5종 · 선택 파싱 4종 · 큰 메시 성능.
UI 38항목 — 탭 위치와 기존 탭 불변 · 기본값 10개 · 슬라이더↔스핀박스(범위 밖 값 포함) ·
Border Mask Steps 활성 규칙 · 라디오→옵션 · Loop Curve 버튼 3개(지워진 커브 자동 정리 포함) ·
`Reset Options` · **실제 클릭 한 번 = 스무딩 + undo 한 스텝** · 선택 없음 경고 · 그룹 배치.


---

## Weights > Move — 조인트 n 개 → k 개 웨이트 이동 (v01.37~)

From 에 조인트 **n 개**, To 에 조인트 **k 개**를 넣고(n, k 는 아무 양의 정수, 같아도 된다) 누르면,
**From 조인트들이 웨이트를 가진 범위**의 웨이트가 To 조인트들로 옮겨간다. Kangaroo `SkinCluster > Move` 를 **플러그인 없이** 옮긴 탭이고,
같은 씬에서 Kangaroo 와 **숫자로 대조**해 같은 결과임을 고정했다(아래 검증). 계획서 [plans/A00275_skinTool_V01_move_n_to_k_plan.md](plans/A00275_skinTool_V01_move_n_to_k_plan.md).

> Classic 의 `Joints to Joints` 는 **From[i] → To[i] 1:1** 이다(개수가 같아야 한다). Move 는 n 개 전체를 k 개 전체로 **거리에 따라 나눠** 준다.

```
Engine    (o) Native  ( ) Kangaroo
┌ From (n) ──────────┐ ┌ To (k) ───────────┐
│ fA                 │ │ t1                │
│ fB                 │ │ t2                │
│ [Add][Del][Up][Down]│ │ [Add][Del][Up][Down]│
│ [       Sort      ]│ │ [      Sort      ]│
└────────────────────┘ └───────────────────┘
[                  Swap                    ]
┌ Options ───────────────────────────────────────────────┐
│ Smooth Steps [====|      ] 5     Blend [==========] 1.000│
│ [x] Respect selection   [x] Use soft selection          │
│ [x] Project squash joints (skinParent)  [x] Island check │
└──────────────────────────────────────────────────────────┘
┌ Joint Lines ───────┐┌ Joint Locks ──────────┐┌ Border Edges ─────────┐
│ (o) Children in To ││ (o) Ignore locks      ││ (o) Everything        │
│ ( ) All children   ││ ( ) Keep locked ...   ││ ( ) Ignore border ... │
│ ( ) Points only    ││ ( ) Only add / remove ││ ( ) Only border ...   │
└────────────────────┘└───────────────────────┘│ Border Mask Steps [2] │
[        Move weights  2 -> 3        ] [Reset Options]
```

### 사용법

1. `From (n)` 에 옮길 조인트들, `To (k)` 에 받을 조인트들을 담는다(씬에서 고르고 `Select From` / `Select To`).
   버튼 글자가 `Move weights 2 -> 3` 처럼 개수를 보여 준다.
   - **`Swap`** (v01.51~, v01.52 부터 **Sort 버튼 밑** 한 줄) — From 과 To 를 **통째로 맞바꾼다**(행 순서 그대로). 방금 옮긴 웨이트를 반대 방향으로
     다시 옮기거나, 리스트를 반대로 담았을 때 쓴다. 리스트만 바꾸고 씬은 건드리지 않는다. 담은 뒤 이름이 바뀐 조인트도 그대로 따라간다.
     둘 다 비어 있으면 꺼져 있다.
2. 씬에서 **스킨된 메시**(여러 개 가능) 또는 그 **버텍스 · 엣지 · 페이스**를 고른다.
3. `Move weights n -> k` — **한 번 = undo 한 스텝**(Native). 로그에 메시마다 바뀐 버텍스 수가 적힌다.
   - **진행률 팝업** (v01.55~) — 누르면 게이지 팝업(공용 `JUN_mod_progress_qt_v01`, 제목 `Skin Tool - Move`)이 뜬다.
     메시마다 `reading weights` → `finding the closest To joints` → **From 조인트마다** `moving jnt (3/12)`
     (그 안에서 `smoothing seams` → `adding to the To joints`) →
     `blending` → `writing N vertices` 순으로 게이지가 차고, 아래 줄에 `mesh : 지금 하는 일` 이 보인다. 메시가 여럿이면
     메시 하나가 전체의 1/N 이다. 끝나면 로그에 `Move took 1.2s.`, 에러가 나도 팝업은 닫힌다.
     섬 검사 질문(`split into N islands. Continue?`)은 팝업 위에 뜬다.
     Kangaroo 엔진은 플러그인 호출 하나라 안쪽 진행이 없다 — 팝업과 `kangaroo : moving n -> k joint(s)` 글자만 보인다.

### 동작 (Kangaroo 와 같다)

| 단계 | 내용 |
|------|------|
| 최근접 To | 버텍스(지금 **변형된** 메시의 월드 위치)마다 가장 가까운 To. 거리는 `Joint Lines` 에 따라 **조인트 → 자식 조인트 선분**(끝을 0.999 로 줄임) 또는 점 |
| 분배 | From 조인트마다 따로, 그 웨이트를 최근접 To 에 주고 From 은 0 |
| 스무딩 | k ≥ 2 면 To 사이 경계를 **선택 안 이웃만으로** `Smooth Steps` 번 평균, 버텍스마다 옮기는 양의 합은 그대로 |
| 섞기 | `Blend` x 소프트 falloff → `Joint Locks` → `Border Edges` 마스크 (원본 순서) |

- **From 이 웨이트를 갖지 않은 버텍스는 바뀌지 않는다**(요청의 "n 개 조인트가 영향을 미치는 범위"). 경계 스무딩으로 번진 값도 그 자리 합이 0 이라 0 으로 돌아간다.
- To 가 skinCluster 인플루언스가 아니면 **웨이트 0 으로 자동 추가**하고 로그에 적는다.
- From 이 인플루언스가 아니거나 선택 범위에 웨이트가 없으면 `[SKIP]` 으로 알리고 나머지로 계속한다.
- 같은 조인트가 From 과 To 에 다 있으면 원본처럼 계산한다(그 조인트의 웨이트도 To 들 사이에 거리대로 다시 나뉜다) + `[Info]`.
- 포즈를 잡은 상태에서 누르면 **그 포즈 기준**으로 최근접 To 가 정해진다(원본과 같다).

### 옵션

| 옵션 | 기본 | 원본 인자 | 뜻 |
|------|------|-----------|----|
| Smooth Steps | 5 | `iSmoothSteps` | To 경계 평균 횟수, 0 = 칼 경계. k = 1 이면 무시 |
| Blend | 1.0 | `fBlend` | 결과를 원래 웨이트와 섞는 비율 |
| Joint Lines | Children in To list | `iJointLines` | 뼈 선분의 자식을 To 목록 안에서만 / 모든 자식 / 점만 |
| Joint Locks | Ignore | `iJointLocks` | 잠긴(`liw`) 조인트: 무시 / 값 고정 / 늘기만 / 줄기만 |
| Border Edges + Mask Steps | Everything, 2 | `iBorderEdges` · `iSmoothBorderMask` | 열린 경계를 빼고 / 경계만, 마스크가 번지는 칸 수 |
| **Respect selection** | ON | (이 툴이 더함) | 켜면 버텍스를 고른 경우 **그 버텍스만**, 끄면 컴포넌트를 골랐어도 **메시 전체** |
| Use soft selection | ON | (원본은 늘 켬) | 소프트 셀렉션 falloff 를 옮기는 양으로. Respect selection 을 끄면 같이 꺼진다 |
| Project squash joints | ON | `bProjectSquashToMainJoints` | To 조인트에 `skinParent` 문자열 어트리뷰트가 있으면 그 조인트 위치로 잰다(Kangaroo 리그). 없으면 아무 일 없음 |
| Island check | ON | `bDisableIslandCheck` 의 반대 | 고른 버텍스가 여러 섬이면 진행할지 묻는다 |
| Engine | Native | — | Kangaroo = `moveSkinClusterWeights` 를 같은 옵션으로 부른다(플러그인 필요) |

원본에 있으나 옮기지 않은 것: `xDistanceMeshes`(마스크 메시, kangaroo `kt_findClosestPoints` 플러그인 명령 필요 - Smooth 와 같은 결정) ·
이름 패턴(`*` · `?` · `"찾기, 바꾸기"`) — 리스트에 든 정확한 이름만 쓴다. 패턴이 필요하면 Engine = Kangaroo.

### 알아 둘 것

- **동률 처리** — 버텍스가 두 To 와 거리가 **정확히** 같으면(대칭 메시 등) 이 툴은 **To 리스트 순서**로 앞의 것을 고른다.
  Kangaroo 는 To 를 `list(set(...))` 로 만들어 그 순서가 실행마다(파이썬 문자열 해시) 달라질 수 있다 — 그런 자리에서는 Kangaroo 끼리도 결과가 다를 수 있다.
- **Kangaroo 의 Border Edges 는 numpy 2.x 에서 죽는다**(`getBorderMask` → `smoothValues2d` 의 불리언 인덱스 길이가 패딩 행만큼 어긋남, 예전 numpy 는 허용).
  Native 는 Smooth 탭과 같은 보더 마스크를 쓰므로 문제없다.
- 웨이트 쓰기는 Smooth 와 같이 **구간 `setAttr`**(undo 됨), 읽기는 API bulk. numpy 가 없으면 같은 식의 순수 파이썬으로 돈다.
- 성능: 19,881 버텍스 · From 2 → To 9, **1.2초**(numpy) / 1.8초(순수 파이썬), mayapy 2024.
- 공용 함수(선택 파싱 · 이웃 · 보더 · 락 · 읽기/쓰기)는 v01.37 에 `core/skin_weights_common.py` 로 옮겨 Smooth 와 같이 쓴다(Smooth 동작 불변, 회귀 시험).

### 검증 (mayapy 2024)

- `tests/test_weight_move.py` — **Kangaroo 대조**(환경 변수 `JUN_KANGAROO_DIR`): 기본 · k = 1 · 원통 Joint Lines 3모드 · 컴포넌트 선택 · 소프트 셀렉션 ·
  Smooth Steps 0 / 20 · Blend 0.5 · Joint Locks 3모드 · To 미인플루언스 · skinParent → **15 케이스 차이 0 ~ 2.2e-16**, Kangaroo 엔진 래퍼 = Native(차이 0).
  Border 2 케이스는 Kangaroo 가 죽으므로 성질(경계만 / 경계 빼고)로 확인. 그 밖에 행 합 1 · 선택 밖 불변 · From 이 전부 옮겨감 · **undo 한 번에 복원** ·
  Respect selection 끔 = 메시 전체 · From 웨이트 없는 버텍스 불변 · numpy = 순수 파이썬 · 섬 검사 · 방어. 45 항목.
- `tests/test_move_ui.py` — 오프스크린: 탭 위치(기존 하위 탭 불변) · 기본값 · 버튼 글자 · 옵션 활성 규칙 · Reset · **실제 클릭 = 이동 + undo 한 스텝** · 섬 대화상자. 15 항목.
- `tests/test_weight_smooth_regression.py` — Smooth 9 설정이 공용 모듈로 옮기기 전과 같음.

## Weights > Flood — 조인트에 웨이트 채우기 (v01.40~)

리스트에 담은 조인트(들)에 **선택 메시 / 버텍스의 웨이트를 채운다.** 마야 Paint Skin Weights 의 `Flood` 와 같지만
**소프트 셀렉션이 반영**되고 **조인트 여러 개를 한 번에** 채울 수 있다(버텍스마다 가장 가까운 조인트에).
Kangaroo `SkinCluster > Flood` 를 **플러그인 없이** 옮긴 탭이고, 같은 씬에서 Kangaroo 와 **숫자로 대조**했다(아래 검증).

> **같은 이름 조인트가 있어도 된다.** 원본은 인플루언스를 **짧은 이름**(`fullPathName().split('|')[-1]`)으로 다뤄서,
> 씬에 같은 이름 조인트가 둘이면 `More than one object matches name: dup` 으로 죽는다(인플루언스 표가 겹치고, `xform` ·
> 인플루언스 추가도 짧은 이름이라 실패). 이 탭은 조인트 리스트를 **UUID 로 푼 풀패스**로 넘기고, 인플루언스 열 · 최근접 계산 ·
> `skinParent` · 인플루언스 추가까지 **전부 풀패스**로 맞춘다. 담은 뒤 리네임 · 리페어런트해도 따라간다.

```
┌ Joints ─────────────┐ ┌ Operation ──────────────────────────┐
│ root                │ │ (o) Replace Closest ( ) Add Closest │
│   └ dup             │ │ ( ) Replace All     ( ) Add All     │
│         └ tip       │ │ ( ) Scale All       ( ) Distribute  │
│ dup                 │ │                                     │
│ [Get Bound Joints]  │ │                                     │
│ [Add Influence]     │ │                                     │
│ [Select in List]    │ │                                     │
│ [Add] [Del]         │ │                                     │
└─────────────────────┘ └─────────────────────────────────────┘
┌ Options ─────────────────────────────────────────────────────┐
│ Value        [==========] 1.000                              │
│ Smooth Steps [===|      ] 4      Blend [==========] 1.000    │
│ [x] Respect selection   [x] Use soft selection               │
│ [x] Project squash joints (skinParent)  [x] Island check     │
└──────────────────────────────────────────────────────────────┘
┌ Joint Lines ───────┐┌ Joint Locks ──────────┐┌ Border Edges ─────────┐
│ (o) All children   ││ (o) Ignore locks      ││ (o) Everything        │
│ ( ) Children in .. ││ ( ) Keep locked ...   ││ ( ) Ignore border ... │
│ ( ) Points only    ││ ( ) Only add / remove ││ ( ) Only border ...   │
└────────────────────┘└───────────────────────┘│ Border Mask Steps [1] │
[        Flood  2 joint(s)        ] [Reset Options]
```

### 사용법

1. `Joints` 에 채울 조인트를 담는다. 버튼 글자가 `Flood  2 joint(s)` 처럼 개수를 보여 준다.
   - **`Get Bound Joints`** (v01.41~) — 메시를 고르고 누르면 그 메시 skinCluster 에 **바인드된 조인트 전부**로 리스트를 바꾼다.
     버텍스 · 엣지 · 페이스를 고르고 누르면 **그 버텍스에 웨이트가 있는 조인트만** 담긴다. 메시 여러 개면 합친다.
     같은 이름 조인트는 `A|dup` 처럼 부분 경로로 담겨 구별된다. 필요 없는 것은 `Del` 로 뺀다.
   - **`Add Influence`** (v01.42~) — 아직 바인드되지 않은 조인트를 쓰려면: 메시를 고르고 `Get Bound Joints` 를 한 번 누른 뒤
     (리스트 위 `Mesh : <메시>` 에 기억된다), 씬에서 **조인트를 고르고** `Add Influence`. 그 조인트가 메시 skinCluster 에
     **웨이트 0** 으로 추가되고(모양 그대로, 마야 `Skin > Add Influence` 와 같다) 리스트에도 붙는다. 이때 메시는 선택돼 있지 않아도 된다.
     이미 바인드된 조인트는 건너뛰고 로그로 알린다. 한 번 = undo 한 스텝. (Flood 자체도 미인플루언스 조인트는 자동으로 웨이트 0 추가한다 —
     Add Influence 는 Flood 전에 미리 붙여 두고 싶을 때.)
     **v01.49~** 누른 뒤 그 조인트들(새로 붙인 것 + 이미 바인드돼 있던 것)이 **리스트에서 선택**되고 이전 리스트 선택은 지워진다 —
     바로 `Flood` 하면 그 조인트만 채운다. 조인트를 안 골랐으면 리스트 선택은 그대로.
   - 조인트를 직접 고르고 `Select Joints` / `Add` 해도 된다.
   - **계층 표시** (v01.48~) — 어떻게 담든 리스트는 **아웃라이너 순서**(부모 → 자식, 형제는 아웃라이너 순서)로 놓이고,
     리스트 안에 있는 조상 수만큼 `└` 로 들여 쓴다(리스트에 없는 중간 조인트는 세지 않는다). 글자 자체는 그대로라
     툴 동작은 같다. 순서를 손으로 바꾸는 `Up` / `Down` / `Sort` 는 뺐다 — Flood 결과는 리스트 순서와 무관하다.
   - **`Select in List`** (v01.48~) — 리스트에 담긴 조인트 중 일부만 Flood 하고 싶을 때: 뷰포트 / 아웃라이너에서 그 조인트들을
     고르고 누르면 **리스트에서 그 행들이 선택**된다(같은 이름 조인트도 정확히 그 행, 씬 선택은 그대로). 리스트에 없는 것은 건너뛰고 알린다.
2. 씬에서 **스킨된 메시**(여러 개 가능) 또는 그 **버텍스 · 엣지 · 페이스**를 고른다. 소프트 셀렉션을 켜 두면 falloff 만큼만 채운다.
3. `Flood` — 리스트에서 **고른 행이 있으면 그 조인트만**, 없으면 리스트 전부(버튼이 `Flood  2 selected joint(s)` / `Flood  5 joint(s)` 로 알려 준다).
   **한 번 = undo 한 스텝**. 로그에 메시마다 바뀐 버텍스 수가 적힌다.

### Operation (값까지 원본과 같다)

| Operation | 뜻 |
|-----------|----|
| **Replace Closest** (기본) | 버텍스마다 **가장 가까운 조인트**(뼈 선분) 하나에 `Value`. 조인트가 하나면 전부 그 조인트 |
| Add Closest | 위 값을 **남은 몫(1 - 고른 조인트 합)** 비율로 더한다 |
| Replace All | 고른 조인트 전부에 `Value / 조인트 수` |
| Add All | 위 값을 남은 몫 비율로 더한다 |
| Scale All | 고른 조인트 값에 `Value` 를 곱한다(Value 는 10 까지) |
| Distribute | 고른 조인트들끼리 웨이트를 **거리대로 나눠 갖는다** = Move(From = To = 고른 조인트). Value 는 안 쓴다 |

- 조인트가 2 개 이상이면 조인트 사이 경계를 **선택 안 이웃만으로** `Smooth Steps` 번 평균한다(합 보존). Replace/Add Closest · Distribute 에서만 켜진다.
- 고른 조인트 말고 나머지 인플루언스는 **Value = 1 이면 0**, 아니면 남은 몫에 비례해 줄어든다.
- 섞기는 Move 와 같다 : `Blend` x 소프트 falloff → `Joint Locks` → `Border Edges` 마스크.
- 조인트가 skinCluster 인플루언스가 아니면 **웨이트 0 으로 자동 추가**하고 로그에 적는다(원본의 "추가할까요" 대화 대신).

### 옵션

| 옵션 | 기본 | 원본 인자 | 뜻 |
|------|------|-----------|----|
| Value | 1.0 | `fValue` | 채울 값. Scale All 에서는 배율 |
| Smooth Steps | 4 | `iSmoothSteps` | 조인트 경계 평균 횟수 |
| Blend | 1.0 | `fBlend` | 결과를 원래 웨이트와 섞는 비율 (**원본은 Distribute 외에는 무시** — 아래) |
| Joint Lines | All children | `iJointLines` | 뼈 선분의 자식: 목록 밖 자식도 / 목록 안 자식만 / 점만 |
| Joint Locks | Ignore | `iJointLocks` | 잠긴(`liw`) 조인트: 무시 / 값 고정 / 늘기만 / 줄기만 |
| Border Edges + Mask Steps | Everything, 1 | `iBorderEdges` · `iSmoothBorderMask` | 열린 경계를 빼고 / 경계만 |
| Respect selection · Use soft selection · Project squash joints · Island check | ON | Move 와 같음 | Move 절 참고 |

Engine 선택은 두지 않았다 — Kangaroo 엔진은 바로 그 같은 이름 문제를 안고 있다.
원본에 있으나 옮기지 않은 것: `Subtract All`(원본에서 처리 분기가 주석이라 동작 안 함) · Distance Meshes · Sphere Masks · Closest To Curve(Move 와 같은 결정).

### 원본과 다른 점 (원본 버그 — mayapy 에서 원본과 나란히 돌려 확인)

| 원본 | 이 탭 |
|------|-------|
| 같은 이름 조인트가 있으면 `More than one object matches name` 으로 실패 | 풀패스로 동작. 이름으로 넘어와 여러 조인트에 맞으면 고르지 않고 `[WARN]` 후 건너뜀 |
| `skinParent` 가 같은 이름을 가리키면 `xform` 에서 실패 | 풀패스 하나로 풀릴 때만 그 조인트로 잰다(애매하면 원래 조인트 위치). **Move 탭에도 적용** |
| **Blend 무시** — `floodSkinCluster` 가 `fBlend` 를 `setSkinClusterWeights` 에 안 넘긴다(Distribute 만 먹음) | 모든 Operation 에 Blend 반영 |
| **Scale All** 이 `Value / 조인트 수` 를 곱한다 — 조인트 2 개에 Scale 1 이면 둘 다 반이 되고 나머지 인플루언스는 0(합 < 1) | 조인트마다 `Value` 를 곱하고 나머지가 남은 몫을 채운다. Scale 1 = 변화 없음. 조인트 1 개면 원본과 같다 |

- 고른 조인트 말고 다른 인플루언스가 없는 버텍스(예: 그 조인트 100%)에 `Value < 1` 을 주면 남은 몫을 받을 곳이 없어
  **합이 1 보다 작게 남는다** — 원본과 같게 두고 `[WARN] ... add up to less than 1` 로 개수를 알린다.

### 검증 (mayapy 2024)

- `tests/test_weight_flood.py` — **Kangaroo 대조**(환경 변수 `JUN_KANGAROO_DIR`): Replace Closest(1 개 · Value 0.4 · 체인 3 · Smooth 0 ·
  Joint Lines 3모드) · Add Closest 2 · Replace All · Add All · Scale All(1 개) · Distribute · 컴포넌트 선택 · 소프트 셀렉션 · Blend 0.5(원본 결과와
  원래 웨이트를 섞은 기대값) · Joint Locks 2모드 · 미인플루언스 조인트 → **19 케이스 차이 0 ~ 1.1e-16**.
  같은 이름 씬: **Kangaroo 는 `More than one object matches name: dup` 으로 실패, Native 는 왼쪽 → `A|dup` · 오른쪽 → `B|dup`** ·
  애매한 `skinParent` · 애매한 짧은 이름은 건너뜀 · 부분 경로 OK · 같은 이름 인플루언스 풀패스 추가. 그 밖에 선택 밖 불변 · **undo 한 번에 복원** ·
  Scale 1 = 변화 없음 · Scale 2 개 = 조인트마다 Value 배. 51 항목.
- `tests/test_flood_ui.py` — 오프스크린: 탭 위치(Move 다음) · 기본값 · Operation 별 활성 규칙(Scale 은 Value > 1, Distribute 는 Value 끔) · Reset ·
  리스트 → 풀패스 · **같은 이름 씬에서 리네임 후 실제 클릭 = 채움 + undo 한 스텝**. 16 항목.
- 회귀: `test_weight_move.py` 45/45(Kangaroo 대조 포함) · `test_move_ui.py` 15/15 · `test_tab_fit_ui.py` 35/35 · `test_weight_smooth_regression.py` 통과.


## Select > By Weight — 웨이트로 버텍스 고르기 (v01.27~)

스킨된 메시 M 에서 **체크한 조인트의 웨이트가 기준값 이상 / 이하인 버텍스**를 선택한다.
메시 전체에서 찾을 수도 있고, **M 의 버텍스 일부만** 불러와 그 안에서만 찾을 수도 있다. 씬은 선택 말고 아무것도 바뀌지 않는다.

### 사용법

1. **범위 불러오기** — 메시 M 을 선택하거나(전체), M 의 버텍스 일부를 선택하고(엣지·페이스도 버텍스로 바뀜)
   **Load Mesh / Vertices**. 라벨에 `M  -  61 of 220 vertices  (skinCluster1)` 처럼 범위가 뜬다.
   - 범위는 **불러올 때 저장**된다. 결과를 고르면 마야 선택이 결과로 바뀌고, 조인트 행을 눌러도 조인트가
     선택되기 때문이다 — 그래도 범위는 그대로라 **Value 만 바꿔 다시 고를 수 있다.**
   - **Select Scope** 로 저장한 범위를 다시 선택해 볼 수 있다.
   - 같은 메시를 다시 불러오면 체크해 둔 조인트는 유지된다.
2. **Bound Joints** 리스트에서 조인트를 체크한다. **Check All / Uncheck All**.
   여러 행을 골라 두고(Shift/Ctrl) 그중 하나의 체크박스(또는 `Space`)를 누르면 **고른 행 전부**가 같은 상태로 바뀐다(Layer 탭 Lock 과 같은 조작).
   v01.28 부터 Framework 공용 동작 [`MOD_checkList_qt`](Framework_MOD_checkList_qt.md) 을 쓴다.
   - **Filter** (v01.35~) — 리스트 아래 칸에 이름 일부를 치면 맞는 조인트만 남는다(대소문자 무시, 공백으로 여러 단어 AND).
     공용 [`MOD_filter_qt`](Framework_MOD_filter_qt.md). `Number` 가 `보이는 수 / 전체 수` 로 바뀐다.
   - 체크 조작(Check All / Uncheck All / 고른 행 전파)은 **보이는 행에만** 걸린다.
   - **가려진 조인트의 체크는 유지되고 Select Vertices 에 들어간다** — `spine` 으로 찾아 체크, `neck` 으로 찾아 체크하는 식으로
     모을 수 있다. 가려진 채 체크된 조인트가 있으면 실행 때 `[INFO]` 로 수를 알린다.
3. **Condition**
   - `Weight >= Value` / `Weight <= Value` — **경계값은 포함**(float 오차 1e-6 허용, 1.0 이 0.99999994 로 읽혀도 `>= 1.0` 에 걸린다).
   - `Value` — 0~1 (스핀 박스 + 슬라이더).
   - `Several joints` — 여러 조인트를 체크했을 때
     - **Any checked joint**(기본) : 하나라도 조건을 만족
     - **All checked joints** : 모두 만족
     - **Sum of checked joints** : 웨이트 **합**이 조건을 만족
4. **Select Vertices** — 범위 안에서 맞는 버텍스를 선택한다(선택 교체). 맞는 버텍스가 없으면 **선택을 바꾸지 않고** 경고만 남긴다.

> `<=` 는 그 조인트에 **전혀 묶이지 않은(웨이트 0) 버텍스도** 포함한다 — `Weight <= 0.0` 이 곧 "영향 없는 버텍스" 찾기다.

### 구현 메모

- 코어 `app/core/weight_select_manager.py`, UI `app/ui/weight_select_tab.py`(main_window 가 길어서 Layer 탭처럼 위젯 하나).
- 웨이트는 `MFnSkinCluster.getWeights` **한 번**으로 읽는다(물리 인덱스 열 순서). 19,802 버텍스 전체에서 0.03초.
- 판정 `match_rows()` 는 마야 없는 순수 계산이고, 결과는 연속 구간(`M.vtx[a:b]`)으로 묶어 선택한다.
- 조인트 항목에는 UUID 를 따로 붙여 두어, 불러온 뒤 조인트 이름을 바꿔도 같은 조인트로 찾는다.
- 체크박스 클릭은 리스트 viewport 의 eventFilter 가 직접 처리한다. QListWidget 기본 처리에 맡기면 체크 전파는 되지만
  **고른 행이 누른 행 하나로 풀려**, 다음 클릭부터 한 행씩만 바뀐다(오프스크린 QTest 실측).
- 불러온 버텍스 id 가 지금 메시 버텍스 수를 넘으면(토폴로지 변경) 다시 불러오라고 거절한다.
- 검증(mayapy 2024 + 오프스크린 Qt) **43항목 통과** — 메시 전체 `>=`/`<=` x 기준값 4개가 `skinPercent` 로 센 답과 일치,
  부분 범위(버텍스+페이스 선택)에서 범위 밖이 섞이지 않음, Any/All/Sum, 에러 5종(조인트 없음 · 바인드 안 된 조인트 ·
  범위 밖 값 · 토폴로지 불일치 · 스킨 없는 메시), UI: 카테고리/하위 탭, 체크 가능 항목, **실제 마우스 클릭으로 다중 선택 체크 토글 + 선택 유지**,
  스핀·슬라이더 동기, 선택이 바뀐 뒤에도 저장한 범위로 실행, 재로드 시 체크 유지, 조인트 리네임 후 실행.
---

## 1. Bind > Bind Pose — 무엇을 하는 기능인가

리깅된 캐릭터의 조인트를 옮기거나 돌리면 바인드된 메시가 따라 변형된다.
이때 마야의 **Go to Bind Pose** 를 누르면 **원래** 바인드 포즈로 되돌아간다.

이 탭은 **지금 이 상태가 바인드 포즈가 되게** 만든다. 실행 후에는 Go to Bind Pose 가
이 상태로 돌아온다.

```
┌ Bind Pose ─────────────────────────────┐
│ ┌ Target ────────────────────────────┐ │
│ │ skinCluster1 | body | 54 influence │ │
│ │ [ Load Selection ]      [ Clear ]  │ │
│ └────────────────────────────────────┘ │
│ ┌ Mode ──────────────────────────────┐ │
│ │ (o) Keep current shape             │ │  ← 기본
│ │ ( ) Snap mesh to rest shape        │ │
│ │ [x] Rebuild bindPose node          │ │
│ │ [x] Keep locked vertex normals     │ │
│ │ [x] Update blendShape targets      │ │  ← v01.33
│ └────────────────────────────────────┘ │
│ [       UPDATE BIND POSE       ]       │
└────────────────────────────────────────┘
```

### 사용법

1. 조인트를 원하는 대로 이동·회전한다.
2. **바인드된 메시를 선택**하거나 **그 조인트들을 선택**한 뒤 **Load Selection**.
3. 모드를 고르고 **UPDATE BIND POSE**. 전체가 **한 번의 Ctrl+Z** 로 되돌아간다.
   도는 동안 **진행률 팝업**이 뜬다(v01.34~, 공용 `JUN_mod_progress_qt_v01`). skinCluster 마다
   `Reading the skin` → `Measuring the skin for blendShape targets` → `Setting bind matrices` →
   `Baking the current shape` → `Re-baking locked normals` → `Updating blendShape targets` →
   `Rebuilding the bindPose node` 가 차례로 보이고, 끝나면 닫힌다. 해당 없는 단계는 건너뛴다.

### 두 가지 모드

| 모드 | 메시 | 쓰는 상황 |
|------|------|-----------|
| **Keep current shape** (기본) | **눈에 띄게 움직이지 않는다.** 지금 보이는 변형된 형상이 그대로 새 rest 가 된다 | 포즈를 잡아 놓고 "이 모양을 기준으로" 굳히고 싶을 때 |
| **Snap mesh to rest shape** | 변형이 풀려 **원래 형상으로 돌아간다**(조인트는 옮긴 자리 그대로) | 조인트 위치만 고치고 메시는 원래대로 두고 싶을 때. 마야의 `Move Skinned Joints Tool` 과 같은 결과 |

**Rebuild bindPose node**(기본 켜짐)를 끄면 `bindPose` 노드를 건드리지 않는다. 즉 스킨 계산은
갱신되지만 Go to Bind Pose 는 옛 포즈로 간다. 특별한 이유가 없으면 켜 둔다.

### 지원 범위

- 메시 선택 / 조인트 선택 둘 다 가능
- **여러 skinCluster 동시 처리**
- **blendShape 등 다른 히스토리가 있어도 동작**하고, 그 히스토리는 보존된다(스킨 앞/뒤 무관)
- 메시 트랜스폼이 원점이 아니어도, 루트 조인트 자체를 옮겨도 동작
- **잠긴(user) 버텍스 노멀이 있어도 셰이딩이 그대로다** (v01.29~, 아래)

### 잠긴 버텍스 노멀 (v01.29~, 쓰는 방식은 v01.30 에서 바뀜)

게임용 아바타처럼 **노멀이 잠긴(locked / frozen) 메시**는 `Keep current shape` 로 갱신하면
v01.28 까지 **위치는 그대로인데 셰이딩만 달라졌다.**

- **왜**: `skinCluster.deformUserNormals`(기본 켜짐)가 **잠긴 노멀을 스킨 행렬과 함께 회전**시킨다.
  바인드를 현재 포즈로 갱신하면 스킨 변형이 항등이 되므로 그 회전이 사라지고, 노멀만
  Orig 셰이프에 저장된 **rest 값으로 돌아간다.** 위치는 `pnts` 에 구워서 유지되니 노멀만 튄다.
- **지금**: 갱신 전 스킨 출력의 노멀을 잡아 두었다가, **값이 실제로 달라진 잠긴 노멀만**
  체인 헤드(Orig) 셰이프에 다시 굽는다. 로그에
  `[Info] <skinCluster>: N locked vertex normal(s) re-baked so the shading stays as it was.`
- **잠기지 않은 노멀은 건드리지 않는다.** 위치에서 다시 계산되므로 손댈 필요가 없고, 전부
  써버리면 그 자리에서 잠겨 **이후 디폼에 노멀이 따라 돌지 않는 메시**가 된다.
- 잠긴 노멀이 몇 개인지는 **Diagnose** 의 `locked norms : N / M (deformUserNormals = True)` 줄로 본다.
- `Snap mesh to rest shape` 모드는 형상이 rest 로 돌아가는 게 정상이라 노멀도 그대로 둔다.
- **끄고 싶으면** `Keep locked vertex normals` 체크를 푼다(v01.30~). 끄면 노멀은 rest 로 돌아간다.

> **★ v01.30 — 어떻게 쓰느냐가 마야를 내렸다.**
> v01.29 는 `polyNormalPerVertex` 로 **face-vertex 마다** 썼다. 실측하면 face-vertex 359,400 장
> 메시 하나에 **마야 메모리가 +1.2 GB**(undo 레코드가 face-vertex 당 3 KB 넘는다), **참조된 리그**
> 에서는 face-vertex 89,700 개에 **레퍼런스 편집 131,698 개**가 생긴다(노멀을 안 쓰면 145 개).
> 캐릭터 한 벌이면 수 GB · 수십만 편집이라 마야가 버티지 못한다.
>
> v01.30 은 **`MFnMesh` 로 한두 번에** 쓴다(+114 MB, 1.8 초). 같이 챙긴 것 셋:
>
> - **`cmds.dgdirty`** 로 하류를 깨운다 — API 로 쓰면 노멀이 쪼개진 사실이 skinCluster 출력까지
>   가지 않아 값이 이웃과 뒤섞인다(40 개 중 26 개가 틀렸다).
> - **undo** — 쓸 버텍스 범위에만 `polyNormalPerVertex -freezeNormal` 을 **먼저 한 번** 걸어
>   값 스냅샷을 undo 큐에 남긴다. 그러면 Ctrl+Z 가 옛 노멀까지 되돌린다.
> - **참조된 셰이프는 건너뛴다** — 편집 폭발은 API 로 써도 같다. 개수를 적은 경고가 뜨고,
>   리그 파일에서 작업하거나 레퍼런스를 임포트한 뒤 다시 실행하면 된다.

### 로그에 뜨는 경고 대응법

| 메시지 | 뜻 / 대응 |
|--------|-----------|
| `... is not polygon mesh data` / `input geometry is nurbsSurface` | 대상이 **폴리곤 메시가 아니다**(nurbsSurface·curve·lattice). `Keep current shape` 는 메시에서만 형상을 구울 수 있다. **`Snap mesh to rest shape` 로 실행**하면 정상 동작한다(바인드 행렬만 갱신하므로 지오 타입과 무관). |
| `bindPreMatrix is locked or connected for ...` | 해당 인플루언스의 `bindPreMatrix` 가 **잠겨 있거나 다른 노드에서 연결**돼 있어 건드리지 않았다. 그 조인트만 갱신에서 빠진다. 포함하려면 잠금 해제 또는 연결 해제 후 다시 실행. |
| `bind matrices only - shape NOT kept: <이유>` | `Keep current shape` 를 요청했지만 형상을 굽지 못했다. **콜론 뒤에 이유가 함께 나온다** — 아래 표 참고. 바인드 행렬은 갱신됐다. |
| `still has live target geometry with a non-zero weight` | 아래 항목 참고. |
| `... is referenced, so N locked vertex normal(s) were left alone` | 참조된 메시에는 노멀을 쓰지 않는다(위 v01.30 설명). 리그 파일에서 작업하거나 레퍼런스를 임포트한 뒤 다시 실행한다. 위치·바인드 행렬은 정상 갱신된다. |
| `vertex normals still differ by up to ...` | 잠긴 노멀을 다시 구웠는데도 스킨 출력 노멀이 남아서 어긋난다. 입력 셰이프와 skinCluster 사이에 **노멀을 다시 쓰는 디포머/폴리 노드**가 있는지 본다(Diagnose 의 chain walk). |

#### `shape NOT kept` 이 떴을 때 대응 순서

1. **요약 줄의 콜론 뒤 이유를 읽는다.** 이유별 대응:

| 이유 | 대응 |
|------|------|
| `input geometry is nurbsSurface` 등 / `is not polygon mesh data` | 폴리곤 메시가 아니다 → **`Snap mesh to rest shape` 모드로 실행** |
| `could not resolve the input (Orig) shape from the deformer chain` | 히스토리 체인이 특이해 입력 셰이프를 못 찾았다 → **Diagnose** 로 어디서 끊겼는지 확인 |
| `input shape ... has a different vertex count (N vs M)` | 입력(Orig) 셰이프와 스킨 입력의 버텍스 수가 다르다. 히스토리에 버텍스 수를 바꾸는 노드(deleteComponent, polyReduce 등)가 섞여 있을 수 있다 → 히스토리 정리 후 재시도 |
| `skin input/output vertex counts differ` | 스킨 입출력 버텍스 수가 다르다 → 히스토리 확인 |

2. **Diagnose 버튼을 누른다.** 씬을 건드리지 않는 읽기 전용 리포트로,
   디포머 체인을 **실제 연결 그대로** 한 줄씩 찍어 준다. 어느 단계에서 멈췄는지 바로 보인다.

```
--- skinCluster1 ---
  geometry     : body (mesh)
  geo index    : 0  (input indices [0])
  influences   : 12  (matrix indices [0, 1, 2, ...])
  skin input   : 8204 verts
  skin output  : 8204 verts
  chain walk   :
    <- blendShape1.outputGeometry[0]  [blendShape]
    <- bodyShapeOrig.worldMesh  [mesh]
    == input shape: bodyShapeOrig (8204 verts)
  resolved head: |body|bodyShapeOrig
```

3. 그래도 원인이 불분명하면 이 리포트 내용을 그대로 공유하면 된다.

> 참고: 체인 워크가 실패해도 툴은 같은 트랜스폼 아래에서 **버텍스 수가 같은 intermediate
> 셰이프**를 찾아 자동으로 재시도한다(성공 시 `[Info] ... resolved by fallback`).
> 버텍스 수가 다르면 고르지 않으므로 엉뚱한 셰이프에 굽지 않는다.

### Update blendShape targets — 스킨 앞 blendShape 타겟도 새 포즈에 맞게 (v01.33~)

`blendShape → skinCluster` 로 리깅된 메시에서 조인트를 **회전 · 스케일**한 뒤 갱신하면,
v01.32 까지는 **타겟을 켠 모양이 틀어졌다.** 새 rest 는 굳혀지는데 타겟이 만들던 이동량은
**예전 방향 그대로** 남기 때문이다. (조인트를 **이동만** 했다면 원래도 맞았다.)

**Update blendShape targets**(기본 켬, `Keep current shape` 일 때만)를 켜 두면 타겟도 함께 돌린다.
갱신 후 타겟을 켠 모양 = **갱신 전 그 포즈에서 타겟을 켠 모양**이다.

- 원리: 스킨은 버텍스마다 `f(p) = A·p + t` 인 변형이라 `f(orig + d) = f(orig) + A·d`.
  타겟 이동량 `d` 를 `A·d` 로 바꾼다. **타겟 메시에 같은 웨이트를 입혀 같은 포즈로 변형한 것**과
  결과가 같다(실측 차이 0) — 다만 타겟 메시를 복제하거나 웨이트를 복사하지 않는다.
- `A` 는 스킨을 **3 번만** 계산해 얻는다. 타겟이 많아도 빠르다(19,740 버텍스 · 타겟 20 개 약 0.9 초).
- **저장된 타겟**(타겟 메시를 지운 경우): blendShape 노드의 값을 다시 쓴다. **in-between** 과
  **일부 버텍스만 가진 타겟**도 된다.
- **라이브 타겟**(타겟 메시가 연결된 경우): **타겟 메시 자체를 고친다.** 같은 타겟 메시가 다른
  blendShape 도 구동하면, 그쪽도 고친 메시를 보게 된다고 경고한다.
- **weight 가 켜진 채 갱신해도 된다.** 잴 때는 blendShape 의 envelope 를 잠깐 0 으로 내려 중립에서
  재고, 끝나면 되돌린다. (envelope 가 잠겨 있거나 연결돼 있으면 지금 weight 로 재고 경고한다.)
- **스킨 뒤 blendShape 는 건드리지 않는다** — 스킨 변형이 끝난 뒤에 더해지므로 돌릴 필요가 없다.
- blendShape 와 스킨 **사이에** lattice · wrap · deltaMush · nonLinear 같은 디포머가 있으면
  결과가 근사라서 경고한다.
- 로그: `blendShape 'bs' targets updated to the new bind pose (N stored item(s), M live target mesh(es))`.
- 전체가 한 번의 Ctrl+Z 로 되돌아간다(메시 · 타겟 메시 · 노드 값 · bindPreMatrix 모두).

### 주의 (옵션을 끈 경우의 라이브 blendShape 타겟)

`Update blendShape targets` 를 **끄고** 실행하는데 blendShape 의 **타겟 메시가 씬에 연결돼 있고**
weight 가 0 이 아니면, 이동량이 매 평가마다 `타겟 − 베이스` 로 다시 계산되어 이 툴이 구운 값이
**상쇄된다.** 툴이 로그에 경고를 띄운다. weight 를 0 으로 두고 실행하거나 옵션을 켠다.

---

## 1-B. Edit > Move Joints — 메시를 건드리지 않고 조인트만 옮기기 (v01.08~)

바인드된 메시는 그대로 둔 채 **스켈레톤 배치만 고치고 싶을 때** 쓴다. 조인트 위치를 잘못 잡아
바인드했거나, 리깅 후에 관절 피벗을 조금 옮겨야 할 때가 대표적이다.

### 사용법

1. 바인드된 메시(또는 그 조인트)를 선택하고 **`Load Selection`**.
2. **`EDIT JOINTS`** 를 누른다. 버튼이 주황색 **`EDIT ON`** 으로 바뀐다.
   → 이제 조인트를 아무리 옮기고 돌려도 **메시는 화면에서 1픽셀도 움직이지 않는다.**
3. 뷰포트에서 조인트를 옮긴다. (`Select Influences` 버튼으로 인플루언스 전체를 한 번에 선택할 수 있다)
4. 버튼을 **다시 누른다** → 지금 조인트 배치가 새 바인드 상태로 굳는다.
   메시 형상도 그대로, **버텍스별 웨이트도 편집 전과 완전히 동일**하다.

A00290_BSTool 의 Shape Editor Edit 토글과 같은 조작감이다(켜고 → 고치고 → 다시 꺼서 반영).

- **`Cancel Edit (restore joints)`** — 편집을 버리고 조인트와 바인드 행렬을 **Edit 을 켠 시점으로**
  되돌린다. 시작 시점의 값을 skinCluster 의 `JUN_jointEditBackup` 문자열 어트리뷰트에 JSON 으로
  저장해 두므로, 씬을 저장했다 열어도 취소할 수 있다.
- **`Rebuild bindPose node`**(기본 ON) — 끝낼 때 dagPose 를 다시 만들어 마야의 **Go to Bind Pose** 가
  새 조인트 배치로 돌아오게 한다.
- 편집 중에는 `Load Selection` / `Clear` 가 잠긴다(대상을 바꾸면 임시 노드가 씬에 남기 때문).
- 툴을 닫았다 다시 열어도 **씬을 훑어 편집 중이던 skinCluster 를 되찾는다**(상태는 UI 가 아니라
  노드에 있다). 탭을 열 때마다 씬 상태로 버튼을 맞춘다.

### 원리

skinCluster 의 인플루언스별 스킨 행렬은 `bindPreMatrix[i] * matrix[i]` 다(`matrix[i]` = 조인트의
`worldMatrix`). 편집 중 **이 곱을 상수로 유지**하면 조인트가 어디로 가든 출력이 변하지 않는다.
편집 시작 시점의 값을 `C_i` 로 잡고

```
C_i                = bindPreMatrix_i(0) * worldMatrix_i(0)      (상수)
bindPreMatrix_i(t) = C_i * worldInverseMatrix_i(t)              (라이브)
```

를 인플루언스마다 **multMatrix 노드 하나**로 걸어 준다(`matrixIn[0]` = `C_i`,
`matrixIn[1]` ← 조인트의 `worldInverseMatrix[0]`). `t = 0` 이면 원래 값 그대로라 **켜는 순간에도
무변화**다. Edit 을 끄면 multMatrix 의 현재 출력을 `bindPreMatrix` 에 정적으로 굽고 임시 노드를 지운다.

> **`worldInverseMatrix` 를 `bindPreMatrix` 에 그냥 직결하면 안 된다.**
> 그러면 스킨 행렬이 항등이 되어 메시가 **rest 셰이프로 튄다.** 리그가 바인드 포즈에 있을 때만
> 우연히 결과가 같고, **포즈된 리그에서는 눈에 띄게 점프한다**(실측 3.6 유닛). 위 `C_i` 보정은
> 포즈와 무관하게 항상 무변화다(실측 오차 1e-16).

**웨이트는 어느 단계에서도 건드리지 않는다** — `weightList` 를 읽지도 쓰지도 않으므로 버텍스별
웨이트 동일성은 정의상 보장된다(테스트에서도 배열 전체를 비교해 확인).

### 한계

- `bindPreMatrix` 가 **잠겨 있거나 이미 다른 노드에 연결된** 인플루언스는 잡아둘 수 없다.
  그 조인트(및 그 조인트를 자식으로 갖는 부모)를 움직이면 메시가 따라 변형된다. 어떤 조인트가
  빠졌는지 로그로 알려 준다.
- 조인트를 옮기는 것이지 **웨이트를 다시 계산하지는 않는다.** 관절 위치를 크게 바꾸면 웨이트가
  그 자리에 맞지 않을 수 있고, 그건 의도된 동작이다(웨이트 보존이 요구사항).

---

## 1-B2. Edit > Edit Mesh — 웨이트를 건드리지 않고 메시 고치기 (v01.14~)

Move Joints 와 **정반대 방향**이다. 조인트는 그대로 두고 **메시 쪽을 고친다.**
모델 수정 요청이 리깅 뒤에 들어왔을 때, 스킨을 풀었다 다시 바인드하지 않고 그 자리에서 고친다.

고칠 수 있는 것:

- 메시의 **버텍스 · 엣지 · 페이스**를 기존 위치와 다르게 이동
- **메시 자체의 이동**(트랜스폼 이동/회전/스케일)

**버텍스별 웨이트 수치는 변하지 않는다** — `weightList` 를 읽지도 쓰지도 않는다.

### 사용법

1. 수정할 바인드된 메시를 선택하고 **`Load Selection`**. (스킨이 없는 메시는 대상에서 빠진다)
2. **`EDIT MESH`** 를 누른다. 버튼이 빨갛게 **`EDIT ON`** 으로 바뀐다.
   → skinCluster `envelope` 가 0 이 되어 **rest 셰이프**가 보이고, 스킨이 잠가 둔
   메시 트랜스폼 t/r/s 가 풀린다. 이제 **화면에서 끄는 대로 1:1 로** 움직인다.
3. 뷰포트에서 마음대로 고친다 — 버텍스/엣지/페이스를 옮기든, 메시 자체를 옮기든.
4. 버튼을 **다시 누른다** → 지금 보이는 메시가 새 rest 상태로 굳는다. envelope 와 잠금이
   되돌아가고, **웨이트는 편집 전과 완전히 동일**하다.

- **`Select Mesh`** — 잡아 둔 메시를 뷰포트에서 선택한다(바로 편집을 시작할 수 있게).
- **`Cancel Edit (restore mesh)`** — 편집을 버리고 **버텍스 tweak · 트랜스폼 값 · envelope · 잠금**을
  Edit 을 켠 시점으로 되돌린다. 시작 시점 상태를 메시 셰이프의 `JUN_meshEditData` 문자열
  어트리뷰트에 JSON 으로 저장해 두므로 씬을 저장했다 열어도 취소할 수 있다.
- 편집 중에는 `Load Selection` / `Clear` 가 잠긴다(대상을 바꾸면 envelope 를 내려놓은 메시가
  씬에 남기 때문).
- 툴을 닫았다 다시 열어도 **씬을 훑어 편집 중이던 메시를 되찾는다**(상태는 UI 가 아니라
  셰이프의 `JUN_meshEdit` 어트리뷰트에 있다).

> [!tip] 리그가 포즈 중이면 메시가 rest 셰이프로 점프한다
> 이건 버그가 아니라 **고쳐야 할 대상이 rest 셰이프**이기 때문이다. 포즈된 화면에서 버텍스를
> 끌면 마야는 그 이동을 스킨 *뒤*에 얹으므로 마우스를 따라오지도 않고 조인트를 따라가지도
> 않는다. 그래서 이 탭은 편집 시작 시 rest 를 보여 주고, 그 사실을 로그로 알린다.
> (바인드 포즈 상태라면 애초에 점프가 없다.)

### 원리 — 확정할 때 무엇을 하는가

**1) 셰이프 tweak 을 rest 셰이프로 옮긴다 (이 탭의 핵심)**

뷰포트에서 버텍스를 옮기면 그 값은 `<shape>.pnts` 에 들어가고, **이건 스킨 뒤에 더해진다.**
실측으로 확인한 결과:

| 편집을 넣은 곳 | 포즈 A 에서의 오프셋 | 포즈 B 에서의 오프셋 |
|---|---|---|
| `<shape>.pnts` (스킨 뒤) | `(1.000, 0, 0)` | `(1.000, 0, 0)` — **포즈와 무관한 상수** |
| 체인 헤드 `Orig` (스킨 앞) | `(0.866, 0.500, 0)` | `(0.500, -0.866, 0)` — **조인트를 따라 회전** |

즉 그대로 두면 "고친 메시" 가 아니라 **"화면에만 맞는 메시"** 가 된다. 그래서 확정할 때
편집분(시작 시점 대비 델타)을 **체인 헤드(`...Orig`)에 굽고**, 셰이프 tweak 은 원래 값으로
되돌린다. 체인 **앞쪽에 `tweak` 노드**가 있는 리그는 편집이 거기로 들어가고 그건 이미 스킨
입력이므로 옮길 것이 없다 — 두 경우를 모두 처리한다.

**2) 메시 자체를 옮겼으면 `geomMatrix` 를 따라 옮긴다**

`skinCluster.geomMatrix` 는 "바인드 시점의 메시 월드 행렬" 이다(멀티가 아닌 단일 matrix).
스킨은 이 공간에서 계산한 뒤 결과를 메시 로컬로 되돌리므로, 메시를 옮겨 두고 geomMatrix 를
그대로 두면 **옛 자리 기준으로 계산된 변형이 새 자리에 얹혀** 어긋난다.

```
geomMatrix' = geomMatrix * G0^-1 * G1        (G0 / G1 = 편집 전 / 후 메시 월드 행렬)
```

바인드 포즈에서는 스킨 행렬이 항등이라 **메시는 놓아 둔 자리에 그대로 있고**, 조인트를 돌리면
새 자리에서 다시 바인드된 것처럼 변형된다. 검증에서 **처음부터 그 자리에서 바인드한 리그와
결과가 완전히 같음**을 확인했다(오차 0).

**3) envelope 와 트랜스폼 잠금을 되돌린다**

`skinCluster` 는 바인드할 때 메시 트랜스폼의 t/r/s 9개를 **잠근다**(실측). 편집 중에는 풀어야
"메시 자체의 이동" 이 되고, 확정하면 원래 잠겨 있던 것만 다시 잠근다.

### 한계

- **버텍스 수가 달라지는 편집**(익스트루드, 페이스 삭제 등)은 이 탭의 대상이 아니다. 감지해서
  경고하고 tweak 이동을 건너뛴다(웨이트는 마야 자체 리매핑을 따른다).
- 라이브로 연결된 **blendShape 타겟의 weight 가 0 이 아니면** 굽는 델타가 그 비율만큼 상쇄된다
  (Bind Pose 탭과 같은 제약). 감지해서 경고한다 — 중립(weight 0)에서 편집한다.
- `envelope` 나 `geomMatrix` 가 **연결/잠금** 상태면 그 부분은 처리할 수 없다. 무엇이 막혔는지
  로그로 알려 준다.
- rest 셰이프와 스킨 사이에 델타를 그대로 통과시키지 않는 디포머가 있으면 형상이 조금 달라질 수
  있다. 확정 후 **스스로 검사해** 어긋난 크기를 로그에 적는다.

> **Move Joints 와의 관계**
> - **Move Joints** : 메시는 그대로, **조인트**를 옮긴다.
> - **Edit Mesh** : 조인트는 그대로, **메시**를 고친다.
> 둘 다 Edit 토글이고 둘 다 **웨이트 불변**이다.

---

## 1-C. Bind > Expand Bind — 루프 위 조인트에 고르게 바인드 (v01.09~)

> [!bug] **v01.13 수정 — Ctrl+Z 뒤 재바인드 실패**
> `Bind stored vertices to stored joints` 로 바인드한 뒤 **Ctrl+Z** 로 되돌리고 같은 버튼을 다시
> 누르면 아래 로그만 나오고 바인드가 되지 않았다.
> ```
> # Warning: (kInvalidParameter): Object is incompatible with this method
> ```
> 원인은 셰이프가 아니라 **인플루언스 인덱스**였다. `MFnSkinCluster.setWeights` 는
> `influenceObjects()` 에서의 자리(**물리** 인덱스)를 받는데, 툴은 `indexForInfluenceObject` 가 주는
> **논리** 인덱스를 넘기고 있었다. 둘은 보통 같아서 문제가 없다가, 인플루언스를 추가한 뒤 undo 하면
> 논리 인덱스가 듬성해져서(`[0,1,2]` → undo → `[0]` → 재추가 → **`[0,3,4]`**) 그 순간부터 죽는다.
> 그래서 **이미 스킨이 있는 메시**에서만(= Expand Bind 의 정상 사용 상황) 재현됐다.
> 자세한 내용과 공용 헬퍼: [Framework.core.maya_skin](Framework_maya_skin.md).
> 되돌린 뒤 다시 눌러도 **첫 바인드와 완전히 같은 웨이트**가 나오는 것까지 확인했다.


입술·눈처럼 **한 중심에서 원을 그리며 밖으로 퍼지는 엣지 루프**에 조인트를 죽 늘어놓고 바인드하는
작업 전용 탭이다. Kangaroo 의 `SkinCluster > ClosestExpand` 를 대신한다.

> **왜 만들었나 — ClosestExpand 의 웨이트가 고르지 않다**
> Kangaroo 는 조인트들을 잇는 임시 커브의 최근접 버텍스를 시작점으로 잡고, 조인트 사이 경로를
> **토폴로지 등간격**(경로 인덱스 / 경로 길이)으로 섞은 뒤 바깥으로는 **루프 개수**
> (`iExpandedFullWeightLoops` / `iExpandedFadeOutLoops`)만큼 b-spline 으로 감쇠시킨다.
> 즉 **실제 엣지 길이를 보지 않는다.** 엣지 간격이 조금이라도 불규칙하면(대개 그렇다) 조인트
> 사이 웨이트가 한쪽으로 쏠린다.

### 사용법

1. 바인드할 **버텍스를 선택** → `Store Vertices from Selection`. (엣지/페이스를 골라도 버텍스로
   변환된다. 메시를 통째로 고르면 전체 버텍스가 담긴다.)
2. 조인트가 앉아 있는 **엣지 루프를 선택** → `Store Edge Loop from Selection`. **(선택 입력이지만
   여러 줄짜리 밴드를 바인드한다면 사실상 필수 — 아래 §엣지 루프)**
3. **조인트를 선택** → `Store Joints from Selection`.
4. `Falloff mode` 와 `Soft Select` 반경을 정한다. **`Fit to Joints`** 를 누르면 각 조인트의 falloff 가
   이웃 조인트에 꼭 닿는 반경이 자동으로 들어간다.
   > **조인트 간격이 비균일하거나 밴드 폭이 자리마다 다르다면 `Even distribution` 을 켠다**(v01.16~).
   > 반경 두 개를 쓰지 않고 **자리**로 분배한다 — 아래 §Even distribution.
5. 필요하면 falloff 커브 모양과 `Blend` 를 조정하고 **`BIND`**.

> 저장된 버텍스는 **리스트 위젯으로 펼치지 않는다.** 입술 한 덩이가 수천 개라 그만한 리스트를
> 만들면 창이 바로 느려진다. 대신 `Stored: 1234 vertices (head_geo)` 요약과 `Select` / `Clear`
> 버튼으로 다룬다(Select 는 연속 id 를 `vtx[a:b]` 로 묶어 던져 빠르다).

### 웨이트를 어떻게 내는가

1. 조인트마다 **저장된 집합 안에서** 가장 가까운 버텍스를 시작점(seed)으로 잡는다.
   → `Soft Select` 는 "조인트에서" 가 아니라 **"그 시작 버텍스에서"** 의 범위다. 조인트가 표면에서
   조금 떠 있어도 자기 버텍스는 반드시 웨이트 1 로 시작한다.
2. seed 에서 각 버텍스까지 거리를 잰다(아래 Falloff mode).
3. `거리 / 반경` 을 falloff 커브에 넣어 조인트별 값을 얻고,
4. 버텍스마다 **조인트들 사이에서 정규화**한다.

4번이 핵심이다. 선형 커브라면 두 조인트 사이 버텍스의 웨이트가 정확히 **`d2 / (d1+d2)`** 가 되어,
엣지 간격이 불규칙해도 **거리에 비례해 고르게** 분배된다.

| Falloff mode | 거리 재는 법 | 반경 단위 | 쓰는 때 |
|--------------|--------------|-----------|---------|
| **Surface (edge length)** | 저장 집합 안의 엣지를 따라가는 **측지 거리**(Dijkstra) | 씬 단위 | 기본. 루프 작업 |
| **Topology (edge count)** | **엣지 개수**(홉 수) — 길이 무시 | 엣지 개수 | 간격이 들쭉날쭉해도 "루프 n칸" 으로 세고 싶을 때 |
| **Volume (straight line)** | 시작점에서의 **직선 거리** | 씬 단위 | 토폴로지를 건너뛰어 번지게 하고 싶을 때 |

Surface / Topology 의 탐색은 **저장된 버텍스 집합 안으로 제한**된다. 그래서 falloff 가 영역 밖으로
새지 않는다(윗입술 조인트가 아랫입술로 번지는 사고가 없다).

### 엣지 루프 (v01.10~) — 여러 줄짜리 밴드라면 반드시

조인트가 앉아 있는 **엣지 루프**를 함께 저장하면 계산이 두 방향으로 갈린다.

| 방향 | 무엇을 정하나 | 반경 |
|------|----------------|------|
| 루프를 **따라** | 조인트 사이 **분배 비율** | `Soft Select` |
| 루프에서 **멀어지며** | 이 조인트들이 가져가는 **양(amount)** — 비율은 그대로 | `Across width` (0 = Soft Select 와 동일) |

**왜 필요한가.** 루프 없이 영역 전체를 한 거리로 재면, 루프에서 멀어질수록 "바깥으로 나간 거리" 가
반경을 잡아먹어 **먼 조인트의 falloff 가 먼저 0** 이 된다. 그러면 비율이 부드럽게 섞이지 않고 딱딱하게
갈라진다. 격자 11×7(조인트 2개, 반경 10)에서 실측한 조인트 0 의 웨이트:

| | col 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| 루프 줄 | 1.000 | 0.900 | 0.800 | 0.700 | 0.600 | 0.500 |
| 루프+3 줄 — **루프 없이** | 1.000 | 1.000 | 1.000 | **1.000** | 0.750 | 0.500 |
| 루프+3 줄 — **루프 입력** | 1.000 | 0.900 | 0.800 | 0.700 | 0.600 | 0.500 |

즉 루프를 주면 **밴드 어느 줄에서나 루프와 같은 비율**이 유지된다. 각 버텍스는 자기와 가장 가까운
루프 버텍스(anchor)의 분배를 그대로 물려받고, 루프에서 떨어진 거리는 amount 만 줄이기 때문이다.

- 입력은 **엣지를 골라도, 그 버텍스를 골라도** 된다. 한 줄로 이어지지 않으면(갈래가 지거나 끊김)
  이유를 붙여 거절한다.
- **열린 루프 / 닫힌 루프**를 자동 판별한다. 닫힌 루프는 **양쪽으로 감아 도는 짧은 쪽** 거리로 재므로
  입술처럼 한 바퀴 도는 루프에서 시작 정점 근처가 어긋나지 않는다.
- 루프는 저장한 버텍스 집합 **안에 있는** 루프라고 본다. 빠진 루프 버텍스가 있으면 대상에 끼워 넣고
  몇 개였는지 로그로 알려 준다.
- `Fit to Joints` 도 루프가 있으면 **루프 위 간격**으로 잰다(밴드를 가로지르는 지름길에 속지 않는다).

### Even distribution (v01.16~) — 간격·폭이 제각각이어도 같은 분배

위 방식의 반경 두 개(`Soft Select` / `Across width`)는 **씬 단위 절대 거리**다. 그래서 자리마다
간격이나 폭이 다르면 **분배 모양도 자리마다 달라진다.** `Even distribution` 체크박스는 두 방향 모두
거리 대신 **자리(파라미터)** 로 재서 이것을 없앤다. **엣지 루프가 있어야 켤 수 있다.**

| 방향 | 무엇이 커브의 0~1 이 되나 | 결과 |
|------|---------------------------|------|
| 루프를 **따라** | 이웃한 **두 조인트 사이 구간** 전체 | 간격이 비균일해도 분배 모양이 같다. **조인트가 앉은 버텍스는 그 조인트가 웨이트 1** 이고 다른 조인트는 0 |
| 루프에서 **멀어지며** | 그 자리의 **밴드 폭** (루프 → 밴드 끝) | 폭이 좁은 줄과 넓은 줄의 분배가 **똑같아진다** |

**켜면 `Soft Select` · `Across width` · `Fit to Joints` 가 회색으로 꺼진다.** 계산에서 실제로 빠지기
때문이다("비활성인데 값은 쓰인다"를 만들지 않는다). 다섯 가지 반경 조합(0.0001 ~ 1000)으로 돌려
결과 웨이트가 **완전히 동일**한 것을 헤드리스로 실측했다.

**예 — xy 평면 격자, 조인트 3개가 x 로 비균일 배치(간격 1.0 / 3.0), 열마다 +y 폭이 다름(1.0 / 1.5 / 3.0).**
루프는 `[vtx_01_a, vtx_02_a, vtx_03_a]`, Linear 커브. 열을 따라 `a → b → c` 로 읽은 조인트 웨이트:

| | vtx_*_a | vtx_*_b | vtx_*_c |
|---|---|---|---|
| **off** — 폭 1.0 인 열 (e_01) | 0.600 | 0.500 | 0.400 |
| **off** — 폭 3.0 인 열 (e_03) | 1.000 | 0.500 | 0.000 |
| **on** — 폭 1.0 인 열 | **1.000** | **0.500** | **0.000** |
| **on** — 폭 3.0 인 열 | **1.000** | **0.500** | **0.000** |

끈 상태에서는 `jnt_01` 이 `vtx_02_a` 까지 **0.400** 을 가져가고 자기 버텍스는 0.600 밖에 못 받는다.
켜면 커브 값 그대로 `1.000 / 0.500 / 0.000` 이 되어 **커브 가로축 왼쪽 = `vtx_*_a`, 오른쪽 = `vtx_*_c`**
로 읽힌다. **열린 루프와 닫힌 루프 모두** 같은 결과다(닫힌 루프는 마지막 조인트 → 첫 조인트를
감아 도는 구간까지 이어진다).

- **조인트가 앉은 버텍스의 웨이트 1 은 커브 모양과 무관하게 못박는다.** 끝값이 1 인 커브
  (`Solid` 프리셋)에서는 정규화만으로는 이웃 조인트가 같이 딸려 오기 때문이다. 두 조인트가
  **같은 버텍스로 스냅**했다면 누구 것인지 정할 수 없으므로 손대지 않고 반반으로 둔다.
- **밴드 폭은 anchor 별로** 잰다 — 그 루프 버텍스에서 뻗어 나간 **가장 먼 거리**다. 폭을 알아야
  하므로 이 모드의 바깥 방향 탐색은 **반경으로 자르지 않고** 밴드 끝까지 간다.
- 열린 루프에서 **조인트가 덮지 않는 양 끝** 구간은 끝 조인트가 그대로 잡는다. 여기서 감쇠시키면
  그 구간이 어느 조인트에도 안 잡혀 바인드가 비기 때문이다.
- 조인트 사이 분배는 **합이 1 이 되도록 미리 정규화**한다. 그래서 좌우 비대칭 커브
  (`Ease In` / `Ease Out` / `Spike`)에서도 조인트 사이가 덜 덮이지 않고, `coverage` 는 바깥 방향
  커브만 따른다.
- 루프 없이 켜면 **조용히 무시하지 않고 거절한다** — '따라/바깥' 두 방향을 가를 기준이 없기 때문이다.

### Falloff curve

마야 Soft Select 의 커브 편집(`ref/ref_01.png`)을 PySide 로 재현했다 —
`gradientControlNoAttr` 는 cmds 전용 컨트롤이라 PySide 창에 못 쓴다.

- 가로 = `거리 / 반경`, 세로 = 웨이트 비중.
- **드래그**로 모양 조절, **더블클릭**으로 포인트 추가, **우클릭**으로 삭제(양 끝은 세로로만 이동).
- **`Point` 줄** (v01.20~) : 포인트를 클릭해 고르면 **X · Y 를 숫자로 직접** 넣는다
  (`Point [2 / 4]  X [0.250]  Y [0.900]`). 양 끝 포인트는 x 가 고정이라 X 칸이 꺼진다.
- `Interpolation` : `None`(계단) / `Linear` / `Smooth` / `Spline` / **`Bezier`**(v01.21~).
- **`Bezier` 를 고르면 포인트마다 탄젠트 핸들**이 붙어 포인트 사이가 곡선이 된다. 핸들은
  드래그로도, `Tangent` 줄의 **각도 / 길이** 숫자로도 조절한다. **`Break`** 로 좌우 핸들을
  독립시키고, **`Auto`** 로 자동 탄젠트로 되돌린다.
- `Curve presets` : Linear / Smooth / Ease In / Ease Out / Spike / Solid.
- 그리기와 실제 계산이 **같은 함수**(`Framework/core/falloff_curve.py`)를 쓰므로 화면 모양과
  결과가 어긋나지 않는다.
- v01.19 부터 이 커브 UI 는 **공용 위젯**이다 — [Framework_MOD_falloffCurve_qt](Framework_MOD_falloffCurve_qt.md)
  (`A00410_SecondaryMotion` 의 파라미터 커브도 같은 위젯을 쓴다). 보이는 것과 하는 일은 그대로다.

### Blend — 이미 다른 조인트에 바인드된 버텍스

| 상황 | 결과 |
|------|------|
| 저장한 버텍스에 **다른 인플루언스가 있다** | 이 조인트들이 가져가는 총량 = **`Blend × coverage`** (나머지는 기존 인플루언스가 비율대로 유지) |
| 저장한 버텍스에 **다른 인플루언스가 없다** | Blend 와 무관하게 **총량 1** |

`coverage` = `min(1, 조인트별 커브값의 합)`. 조인트 **사이**에서는 합이 1 이라 coverage 도 1 이고
(=`Blend` 그대로), 바깥쪽 끝으로 갈수록 떨어져 **서서히 빠진다**. 그래서 `Blend = 0.6` 이면
**최댓값이 정확히 0.6**(조인트 자리)이고, 가장자리로 갈수록 그보다 작아진다.

> coverage 없이 정규화만 하면 반경 끝에서 웨이트가 1 → 0 으로 뚝 끊겨 커브 모양이 무의미해진다.
> 다른 인플루언스가 없는 버텍스에서 총량을 1 로 채우는 이유는, 행의 합이 1 이 아니면 마야가 어차피
> 다시 정규화하기 때문이다(남길 곳이 없다).

### 알아둘 것

- **히스토리(blendShape 등)가 있어도 동작한다.** 셰이프는 `extendToShape()` 로 추측하지 않고
  **skinCluster 가 실제로 변형하는 셰이프**를 골라 쓴다(v01.11~).
  > 한 트랜스폼 아래 메시 셰이프가 여럿이면(blendShape 타겟 셰이프를 같은 트랜스폼에 정리해 둔 리그,
  > 머지/임포트 잔재 등) `extendToShape()` 는 **첫 번째 non-intermediate 셰이프**를 집는다. 그게 스킨이
  > 걸린 셰이프가 아니면 `(kInvalidParameter): Object is incompatible with this method` 로 죽었다.
  > 지금은 셰이프를 확정하고, 그래도 어긋나면 **무엇이 어긋났는지 적힌 에러**를 낸다.
- 반경 밖 버텍스는 **손대지 않는다**(로그에 몇 개인지 나온다). 저장 집합의 일부만 닿았다면 반경을 올린다.
- 대상 메시에 skinCluster 가 **없으면 새로 만든다.** 그때 저장 집합 **밖** 버텍스는 마야 기본 바인드가
  실리므로 경고를 남긴다.
- 조인트가 skinCluster 의 인플루언스가 아니면 `addInfluence(weight=0)` 로 먼저 넣는다.
- 같은 설정으로 다시 실행해도 결과가 같다(멱등). 실행은 undo 한 스텝으로 묶인다.
- 순수 파이썬이라 numpy 가 필요 없다. **25,921 버텍스 / 조인트 20개 = 0.60s**(측정).

---

## 2. 왜 툴이 필요한가 — 마야 네이티브로는 안 된다

mayapy 로 직접 검증한 결과다.

| 시도 | 결과 |
|------|------|
| `skinCluster -e -recacheBindMatrices` | **`bindPreMatrix` 가 전혀 바뀌지 않는다.** 무효 |
| `dagPose -reset` | **bindPose 가 갱신되지 않는다.** Go to Bind Pose 가 여전히 옛 포즈로 감 |
| `Move Skinned Joints Tool` | 목적이 다르다 — "메시를 변형시키지 않고 조인트만 이동". 이미 변형된 상태를 굳히지는 못한다. (그 목적이라면 v01.08 의 **Move Joints 탭**을 쓴다 — 마야 툴과 달리 다중 skinCluster·취소·bindPose 재생성을 함께 처리한다) |

그래서 3단계를 직접 수행한다 (`app/core/bind_pose_manager.py`).

1. **`bindPreMatrix[i] = 인플루언스의 현재 worldInverseMatrix`**
   → 스킨 변형 행렬이 항등이 되어 `skinCluster 출력 == 입력` 이 된다.
2. **(Keep 모드) 스킨이 만들던 변형량을 체인 입력에 굽는다**
   `delta = skinCluster 출력 − 입력` 을 **체인 헤드 셰이프**에 더한다.
   → 새 입력이 곧 예전 출력이 되어 화면상 형상이 그대로 유지된다.
   blendShape 는 정적 델타를 더하는 선형 연산이라 `f(orig + d) = f(orig) + d` 가 성립하므로,
   블렌드셰이프가 스킨 앞이든 뒤든 성립한다.
2-b. **(Keep 모드) 잠긴 버텍스 노멀도 현재 값으로 다시 굽는다**
   `deformUserNormals` 가 잠긴 노멀을 스킨 행렬로 돌리고 있었으므로, 1) 로 변형이 항등이 되면
   노멀만 rest 로 되돌아간다. 갱신 전 값을 잡아 두었다가 **달라진 잠긴 노멀만** 다시 쓴다.
3. **`bindPose`(dagPose) 노드를 현재 포즈로 재생성**하고 `skinCluster.bindPose` 에 재연결한다.

---

## 3. 구현 메모 (수정할 때 주의)

mayapy 로 확인한, 전부 **조용히 틀리는** 종류의 함정이다.

- **델타를 구울 때 `MFnMesh.setPoints` 를 쓰면 안 된다.** undo 큐에 안 올라가서, Ctrl+Z 를 누르면
  `bindPreMatrix` 만 되돌아가고 구운 형상은 남아 **메시가 어긋난 채 방치**된다.
  `pnts` 구간(range) `setAttr` 로 쓴다(undo 가능).
- **`pnts` 는 반드시 기존 값에 더해야 한다.** 프리즈한 트랜스폼이 이미 tweak 으로 들어가 있는 경우가
  흔하다(예: `ty=2` 를 freeze 하면 전 버텍스에 `(0,2,0)` 이 남는다). 덮어쓰면 그 값이 통째로 날아간다.
- **체인 헤드는 연결을 타고 올라가 찾는다.** 중간(Orig) 셰이프가 여러 개일 수 있어
  `intermediateObject` 를 이름/순서로 고르면 틀린 셰이프를 잡는다.
- **스킨의 출력은 `skinCluster.outputGeometry` 에서 읽는다.** 화면의 shape 을 읽으면 하류 디포머까지
  섞여 델타가 틀어진다. 입력도 마찬가지로 `input[].inputGeometry` 에서 읽는다.
- **`bindPreMatrix` 인덱스를 `enumerate(skinCluster -q -inf)` 로 매기면 안 된다.**
  인플루언스 목록의 **순서는 `matrix[]`/`bindPreMatrix[]` 의 논리 인덱스와 다를 수 있다.**
  인플루언스를 뺐다 다시 넣은 리그에서는 인덱스가 성겨진다(예: `[0,1,3,4,5,6]` vs `[0,1,2,3,4,5]`).
  그러면 **엉뚱한 조인트 슬롯에 행렬이 들어가 더블 트랜스폼처럼 보인다.**
  반드시 `matrix[i]` 연결을 읽어 `{논리 인덱스: 인플루언스}` 매핑을 만든다(`_influence_index_map`).
  ← **v01.01 에서 고친 실제 버그.** 단순 테스트 씬은 인덱스가 우연히 일치해 통과하므로 못 잡는다.
- **`input[0]` / `outputGeometry[0]` 으로 인덱스를 고정하면 안 된다.** 한 디포머가 여러 지오를 변형하거나
  지오를 뺐다 넣으면 논리 인덱스가 0 이 아니다. 없는 인덱스를 읽으면 빈 데이터가 나와
  **`(kInvalidParameter): Object is incompatible with this method`** 로 터진다.
  `outputGeometry[i]` 가 대상 shape 으로 이어지는 i 를 찾아 쓴다(`_geometry_index`).
- **`bindPose` 노드는 원래 이름을 물려준다.** 안 그러면 실행할 때마다 `bindPose37` 처럼 번호가 튀는
  노드가 새로 생겨 씬이 지저분해진다.
- `getAttr("<shape>.pnts")` 통짜 조회는 *"compound with mixed type elements"* 로 실패한다.
  `MPlug.getExistingArrayAttributeIndices` 로 읽는다.
- `bindPose` 노드를 새로 만든 뒤 **`skinCluster.bindPose` 로 재연결하는 것을 빼먹으면**
  마야의 Go to Bind Pose 가 포즈를 못 찾는다.
- **`skinCluster` 는 위치만 바꾸는 게 아니다.** `deformUserNormals`(기본 ON)가 **잠긴 노멀을 스킨
  행렬로 회전**시킨다. 바인드를 갱신해 변형이 항등이 되면 그 회전이 사라져 **노멀만 rest 로
  돌아간다.** 잠기지 않은 노멀은 위치에서 계산되므로 위치가 같으면 노멀도 같다(확인).
- **노멀을 다시 쓸 때 `MFnMesh.setFaceVertexNormals` 를 쓰면 안 된다** — `setPoints` 와 같은 이유로
  undo 가 안 된다. `polyNormalPerVertex` 에 컴포넌트를 몰아 한 번에 준다(6,400 face-vertex 0.05초,
  히스토리 노드도 안 생긴다). 중간(Orig) 셰이프에 써도 하류로 전달된다(확인).
- **잠긴 노멀만 골라 쓴다.** 안 잠긴 것까지 `polyNormalPerVertex` 로 쓰면 그 자리에서 잠겨 버린다.
  `MFnMesh.isNormalLocked(normalId)` 로 판정하고, 한 버텍스의 face-vertex 가 전부 같은 값이면
  `.vtx[i]` 하나로 써서 공유된 노멀이 쪼개지지 않게 한다.
- **`MPlug.asMObject()` 가 준 데이터는 그 MObject 가 살아 있는 동안만 유효하다.**
  `_mesh_from_plug(plug).getPoints()` 처럼 MObject 를 지역 변수로만 두면 함수가 반환되는 순간
  데이터가 풀려 **`1e19` 같은 쓰레기 값**을 읽는다(실제로 겪음). 호출부가 붙들고 있다가 놓는다.

### 탭 구조를 건드릴 때 (v01.15~)

- **분류는 `main_window.py` 의 `CATEGORIES` 표 하나가 정한다.** 탭을 더하려면
  `WEIGHTS_PAGES` / `BIND_PAGES` / `EDIT_PAGES` 중 한 곳에 `(라벨, 툴팁, 빌더 메서드 이름)`
  한 줄을 넣는다. 빌더는 지금처럼 `QWidget` 을 돌려주면 되고, 스크롤 래핑은 골격이 해 준다.
- **탭 인덱스로 무언가를 판단하지 말 것.** `_on_tab_changed` 가 상위 탭 인덱스로 갈라지고
  있었는데, 중첩하는 순간 그 인덱스는 카테고리 인덱스가 되어 **에러 없이** `Move Joints` ·
  `Edit Mesh` 의 씬 상태 재조회가 죽었다(툴을 껐다 켜면 편집 중이던 대상을 못 되찾는다).
  지금은 상위는 **위젯 동일성**(`self.edit_page`), 하위는 `EDIT_PAGES` 순서와 묶인 상수
  (`JE_SUB_INDEX` / `ME_SUB_INDEX`)로 가린다. 하위 탭 순서를 바꾸면 그 상수도 함께 고칠 것.
- **`tabs.widget(i)` 는 페이지가 아니라 `QScrollArea` 를 돌려준다**(`_scrolled` 가 감쌌다).
  페이지 위젯이 필요하면 `.widget()` 을 한 번 더 벗긴다.
- **스크롤은 하위 페이지에만.** 상위 카테고리 페이지에도 씌우면 스크롤바가 두 겹으로 보인다.
  v01.38 부터 창 높이는 `tab_fit` 이 현재 페이지에 맞추므로 스크롤은 **화면보다 길거나 손으로 줄였을 때**만 보인다.
- TSL 위젯에 `setMaximumHeight` 를 **위젯 전체로** 걸지 말 것(리스트 최소 높이가 안 줄어
  버튼에서 높이를 빼앗아 글자가 잘린다). 필요하면 `list_widget` 에만 건다.

---

## 4. 검증

headless(mayapy) 로 확인한 항목:

- 현재 형상 유지 / rest 스냅 두 모드
- 조인트를 되돌리면 변형되고, 다시 오면 새 rest 로 복귀
- Go to Bind Pose 가 새 포즈(위치·회전)로 정확히 복귀
- blendShape 가 스킨 **앞** / **뒤** 양쪽, 히스토리 보존 및 계속 동작
- 메시 트랜스폼이 원점이 아닌 경우, 루트 조인트 자체를 옮긴 경우
- 여러 조인트 동시 이동+회전, **여러 skinCluster 동시 처리**
- **undo 한 번으로 형상·bindPreMatrix 완전 복원**
- 라이브 blendShape 타겟 경고 출력

v01.01 회귀 테스트(실제 리그에서 보고된 버그):

- **인플루언스 인덱스가 성긴 skinCluster**(뺐다 다시 넣어 `[0,1,3,4,5,6]`) 에서 형상 유지 — 더블 트랜스폼 없음
- nurbsSurface 스킨에서 **예외로 죽지 않고** 안내 출력, `Snap` 모드는 정상 동작
- `bindPreMatrix` 가 연결/잠긴 인플루언스가 있어도 죽지 않고 어떤 조인트가 빠졌는지 안내
- 3회 반복 실행해도 **`bindPose` 이름 유지 + dagPose 노드 개수 불변**
- 지오가 2개인 skinCluster 에서 두 번째 지오의 논리 인덱스(=1)를 정확히 찾음

Move Joints 탭 (v01.08):

- 리그가 **바인드 포즈일 때 / 이미 포즈된 상태일 때** 모두 Edit ON·조인트 이동·확정 전 구간 무변화(오차 1e-16)
- `skinMethod` **linear / dual quaternion / blended** 세 방식 모두
- **버텍스별 웨이트 배열 전체 비교** — 편집 전후 완전 동일
- 확정 후 새 배치에서 정상 디폼되고, 확정 시점 포즈로 되돌리면 형상도 복귀
- `Cancel` 이 조인트 트랜스폼·`bindPreMatrix`·메시 형상을 모두 시작 시점으로 복원
- **인덱스가 성긴 skinCluster**(`[0,1,2,4]`), **여러 skinCluster 동시** 편집
- `bindPreMatrix` 가 잠긴 인플루언스는 경고 후 나머지만 홀드(잠긴 조인트를 움직이면 변형됨을 명시)
- Edit ON 중복 호출 / 편집 아닌 대상 확정은 조용한 no-op, 임시 multMatrix 노드 잔류 없음
- **툴을 새로 띄워도** 씬을 훑어 편집 중이던 skinCluster 를 되찾고 그 창에서 확정 가능
- 확정 후 `Go to Bind Pose` 가 새 조인트 배치로 복귀

Expand Bind 탭 (v01.09) — 코어 44항목 + UI 28항목:

- **균등 분배** — 간격이 일정한 줄에서 선형 램프(`1.0 … 0.5 … 0.0`), **간격이 불규칙해도**
  `1 - d/D` 와 오차 1e-3 이내로 일치(엣지 길이에 비례). 단조 감소 확인
- **닫힌 루프**(반지름 12 링 24분할, 조인트 4개) — 각 조인트가 자기 정점 1.0,
  중간이 0.5/0.5, **0번 정점을 넘어가는 구간까지** 이어짐, 램프 `1.0/0.833/0.667/0.5/0.333/0.167/0`
- **Falloff mode** — topology 는 엣지 **개수**로만(길이 무시), volume 도 시작 버텍스 기준
- **커브** — 선형/스무스/스플라인/계단, 프리셋, 0~1 클램프, 정렬 안 된 입력·중복 x 방어,
  위젯 표시와 코어 계산이 같은 값
- **Blend** — 기존 인플루언스가 있으면 최댓값이 정확히 Blend(0.6), 나머지 0.4 는 기존 인플루언스가 유지,
  행 합 = 1. 기존 인플루언스가 없으면 Blend 와 무관하게 1.0
- **coverage** — 조인트 사이는 총량 1 유지, 바깥으로는 서서히 감소(단일 조인트도 커브대로 페이드)
- **범위/방어** — 반경 밖 정점은 방치(개수 로그), 저장 집합 밖으로 falloff 가 새지 않음,
  두 번 실행해도 동일(멱등), 없는 메시/빈 입력/반경 0/토폴로지 변경 후 stale id 모두 명확한 에러
- **UI** — 저장/선택/해제, `Fit to Joints` 가 이웃 조인트 간격을 정확히 계산, 모드 전환 시 반경 단위 표기,
  프리셋이 Interpolation 콤보와 동기, 버텍스 리스트 위젯을 만들지 않음
- **성능** — 3,721/0.04s · 10,201/0.15s · 25,921 버텍스 20조인트 **0.60s**

셰이프 해석 (v01.11) — 15항목:

- blendShape → skinCluster / skinCluster → blendShape 양쪽 히스토리에서 정상 바인드
- 한 트랜스폼에 **메시 셰이프가 여럿**일 때(여분 셰이프가 첫 번째든 마지막이든)
  스킨이 걸린 셰이프를 골라 바인드하고, 웨이트가 그 셰이프에 실림
- 셰이프 이름을 직접 넘겨도 동작 / 스킨 없는 다중 셰이프 메시는 **고른 셰이프에** 새 skinCluster 생성
- 셰이프가 여럿인 트랜스폼에서도 버텍스 수가 정수로 나옴(문자열 반환 함정)
- 어긋난 skinCluster 는 원시 API 에러 대신 **무엇이 어긋났는지 적힌 에러**

엣지 루프 (v01.10) — 24항목:

- **정렬** — 엣지 선택/버텍스 선택 모두에서 한 줄로 정렬, **열린 루프 / 닫힌 루프** 자동 판별,
  닫힌 루프를 실제 순서대로 순회(칸 간격 일정 확인)
- **거절** — 갈래가 지는 선택, 두 조각으로 끊긴 선택, 정점 1개
- **핵심** — 11×7 밴드에서 **7줄 전부** 루프와 같은 비율(`1.0/0.9/0.8/0.7/0.6/0.5`),
  루프를 안 주면 같은 씬이 `1.0/1.0/1.0/1.0/0.75/0.5` 로 갈라지는 것까지 회귀로 고정
- **Across width** — 줄이 멀어질수록 amount 만 `1.00 → 0.67 → 0.33 → 0` 으로 빠지고 **비율(0.8/0.2)은 불변**,
  반경 밖은 기존 인플루언스가 100% 유지, 0 이면 Soft Select 값으로 대체
- **닫힌 루프** — 토러스 밴드에서 각 조인트가 자기 루프 정점 1.0, 중간 50/50, **0번 정점을 넘어가는 wrap**,
  루프에서 한 줄 떨어진 정점도 같은 비율
- **Fit to Joints** — 루프 위 간격으로 측정, 토폴로지 변경 후 stale 루프는 명확한 에러

Copy Weights (v01.17) — 30항목:

- **그대로 복사** — 목표 7개가 각자 자기 열의 소스 행과 **값까지 동일**(정규화되지 않은 행 포함),
  6 인플루언스 행도 열 순서 그대로. 소스 자신에게 붙여넣으면 값이 변하지 않는다(no-op)
- **세 모드가 실제로 다른 소스를 고른다** — 열 간격이 넓은 격자에서 같은 목표를 두고
  Surface/Volume 은 가까운 쪽, **Topology 는 홉 수가 적은 먼 쪽**을 고른다
- **떨어진 조각** — Surface 는 하나도 못 닿고 **아무것도 쓰지 않은 채** `Volume` 을 쓰라고
  알리며 거절, Volume 은 전부 붙여넣고 값이 소스와 동일
- **격자 최근접이 전수 비교와 같은 답** — 소스 3 / 70 / 400 / 1599 네 경우, 목표 200개에서
  거리 차 `0.0e+00`. 목표가 소스 bbox **바깥**에 있는 경우도 동일
- **성능** — 22,500 정점에서 소스 5,000 / 목표 15,000 volume 이 **1.00초**(전수 비교 환산
  약 20초 → **20배**), surface 는 같은 규모 end-to-end **0.14초**
- **방어** — 소스 없음 · 목표 없음 · 토폴로지 바뀐 stale id · skinCluster 없는 메시 ·
  다른 메시에 붙여넣기(UI) 전부 명확한 에러

Even distribution (v01.16) — 43항목:

- **요청 1 (폭이 달라도 같은 분배)** — 폭 `1.0 / 1.5 / 3.0` 인 세 열이 전부
  `1.000 / 0.500 / 0.000` 으로 **완전히 동일**하고, 그 값이 Linear 커브 값 그대로다
  (= 커브 가로축 왼쪽이 `vtx_*_a`, 오른쪽이 `vtx_*_c`). 행 배치가 비례하지 않아도
  (`0 / 0.25 / 1`) 두 열이 같다
- **요청 2 (조인트 버텍스 웨이트 1)** — 조인트 간격이 비균일(`1.0` / `3.0`)해도
  `vtx_01_a → jnt_01`, `vtx_02_a → jnt_02`, `vtx_03_a → jnt_03` 이 전부 **1.000000000**,
  나머지 조인트는 **0.000000000**. 끝값이 1 인 `Solid` 커브에서도 유지
- **대조군** — 같은 씬을 `even=False` 로 돌리면 두 열이 `0.600/0.500/0.400` vs
  `1.000/0.500/0.000` 으로 갈리고 `jnt_01` 이 `vtx_02_a` 에 **0.400** 을 흘린다
  (= 보고된 문제 그대로). 회귀로 고정
- **닫힌 루프** — 6열 링(폭 `1.0/3.0` 교차, 조인트 3개 비균일)에서도 요청 1·2 동일,
  마지막 조인트 → 첫 조인트를 **감아 도는 구간**의 열도 조인트 합 1.0 으로 덮인다
- **반경이 정말 안 쓰인다** — `radius × across` 다섯 조합(`0.0001/0` · `1/0` · `1000/999` ·
  `0.0001/999` · `7.5/0.3`)의 결과 웨이트가 **전부 동일**
- **seed 스냅** — 조인트를 표면에서 2.0 띄워도 결과 동일
- **방어** — 루프 없이 `even=True` 는 조용히 무시하지 않고 명확한 에러
- **행 합** — 9 버텍스 전부 정확히 1.0 (기존 인플루언스가 나머지를 유지)

탭 재분류 (v01.15) — UI 스모크 52항목:

- 상위 탭이 정확히 `Weights` / `Bind` / `Edit` 3개, 순서와 툴팁까지 일치
- 하위 기능 7개가 전부 존재하고 라벨이 재분류 표와 일치(빠진 기능 없음)
- 하위 페이지가 **전부 스크롤 영역에 담기고**, 상위 페이지는 **담기지 않음**(이중 스크롤 없음)
- 탭마다 대표 위젯 12개(`tsl_classic_from` · `btn_bp_update` · `btn_eb_bind` · `btn_je_edit` ·
  `btn_me_edit` 등)가 **스크롤 래핑 뒤에도** `self.*` 로 접근됨
- **씬 상태 동기화 회귀 4종** — 툴 밖에서 편집을 시작해 두고 ① 다른 카테고리에 갔다 돌아오기
  ② 하위 탭만 전환 ③ `Edit` 밖에서는 씬을 조회하지 않기 ④ `Move Joints` · `Edit Mesh` 각각
  토글 복원. **이 항목들이 재분류의 진짜 통과 기준이다**(§3 "탭 구조를 건드릴 때" 참고)
- 재분류 뒤에도 `Edit Mesh` 전체 왕복(Load → EDIT ON → 버텍스 이동 → EDIT OFF)과
  `Bind Pose` 의 Load 가 그대로 동작
- 코어 51항목은 **손대지 않았고 그대로 통과**

---

## 창 높이 자동 맞춤 (v01.38~)

상위(카테고리) · 하위(기능) 어느 탭을 눌러도 **창 높이가 지금 보이는 페이지에 맞게 늘거나 줄어** 스크롤 없이 페이지
전체가 보인다. 예전에는 710px 고정이고 긴 페이지(Expand Bind · Layer · Move)는 스크롤해야 했다.

- 공용 위젯 [`JUN_mod_tabFit_qt_v01`](Framework_MOD_tabFit_qt.md) 한 줄(`self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs)`).
  **이 툴이 첫 적용** — 잘 되면 모든 PySide 툴에 같은 방식으로 붙인다.
- 페이지가 모니터 작업 영역보다 길면 화면 높이에서 멈추고 **그 페이지만 스크롤**된다. 창 아래가 화면 밖이면 위로 올린다.
- 창을 손으로 줄이면 예전처럼 스크롤이 생기고, 다음 탭 전환 때 다시 맞춘다. **폭은 건드리지 않는다**(기본 620).
- 로그창은 90 ~ 160px 사이에서 예전과 같다.
- 검증은 `tests/test_tab_fit_ui.py` 34/34(mayapy 오프스크린, 하위 탭 12개 전부 창 높이 = 내용 높이 · 스크롤바 없음 · 줄어듦 · 화면 제한).
  **마야 GUI 확인 아직.**

## 로그창 (v01.24)

로그창은 **공용 위젯 `JUN_mod_log_qt_v01`** 이다. 오른쪽 위에 작은 버튼 셋이 붙어 있다.

| 버튼 | 동작 |
|------|------|
| `Expand` | 로그를 **별도 창으로 옮겨** 크게 본다. 확장 중에 들어온 로그도 같은 곳에 쌓이고, 창을 닫으면 제자리로 돌아온다 |
| `Clear` | 로그를 비운다 |
| `Copy` | 로그 **전문**을 클립보드로 |

자세한 것은 [`Framework_MOD_log_qt.md`](Framework_MOD_log_qt.md).
