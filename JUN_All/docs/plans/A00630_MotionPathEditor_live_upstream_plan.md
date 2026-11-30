---
title: A00630_MotionPathEditor — 상위 컨트롤러 편집에 경로가 실시간으로 따라오기 (작업 계획서)
aliases: [A00630 live upstream, A00630 upstream follow, 부모 공간 실시간 갱신, 체인 분할, partial rebake]
tags: [plan, maya-python, animation, motion-path, dependency, performance, A00630]
updated: 2026-11-30
---

# A00630_MotionPathEditor — 상위 컨트롤러 편집에 경로가 실시간으로 따라오기

> 작성 2026-11-30 · 상태: **G1(L1) v01.16 GUI 확인(편집 OK · Ctrl+Z 안 따라옴) → v01.17 undo 수정(GUI 재확인 대기) · 다음 G2** — 진행 상황은 **§7 진행표**가 기준이다 · 시작 시 툴 v01.15
> · 상위 계획서 [`A00630_MotionPathEditor_plan.md`](A00630_MotionPathEditor_plan.md) §4-2(부모 공간 굽기) · §4-8(Watcher)
>
> 요청 (2026-11-30):
> `C:\JUN\A000010_PortFolio\A000020_Vivian\A000030_ANI\0020_vivian_attack_0110.mb` 의 `knifEnd_loc` 는 자기 키가 아니라
> **다른 컨트롤러가 움직인다.** 이 로케이터를 Paths 에 올리고 경로를 그린 뒤 **다른 컨트롤러의 애니메이션을 고치면 경로가 따라오지 않는다.**
> 자기 키로 움직이지 않는 오브젝트도 경로가 실시간으로 갱신되게 할 수 있는지 진단하고, 작업 계획서를 쓴다.
> **조건: 마야 기본 Create Editable Motion Trail 보다 훨씬 빨라야 의미가 있다.**

---

## 0. 결론 (먼저)

- **가능하다.** 원인은 설계상 의도된 캐시다 — 경로 점 `P = (c + T)·PM` 에서 **부모 공간 `PM` 은 한 번만 굽고**, 편집 뒤
  갱신(`refresh_all`)은 **자기 translate 커브만** 다시 평가한다. 위쪽 컨트롤러의 커브가 바뀌어도 `PM` 을 다시 굽지 않으니 경로가 그대로다.
- 그대로 "바뀌면 전부 다시 굽기" 로 고치면 **마야 Motion Trail 과 똑같이 느리다** (이 씬 74 프레임: 둘 다 **0.80 초**, 실측).
  이 씬에서 비용의 거의 전부는 **캐릭터 리그의 손목**(컨스트레인트 대상) 계산이다.
- 그래서 세 단으로 간다:

| 단계 | 방법 | 이 씬에서 기대 속도 (실측 근거) | 마야 Motion Trail 대비 |
|------|------|----------------------------------|------------------------|
| **L1** 의존 감지 + 바뀐 프레임만 다시 굽기 | 경로의 상류 애님 커브 집합을 알고, 그 커브가 바뀌면 **값이 달라진 프레임만** 시간 문맥으로 다시 굽는다 | 키 하나 편집 → 28/74 프레임 → **약 0.30 초** | 약 2.7 배 |
| **L2** 체인 분할 (핵심) | 대상에서 위로 올라가며 **키로만 움직이는 트랜스폼**(TRS = 애님 커브 · 상수)은 numpy 로 직접 합성, 그 위 **처음 만나는 "다른 것이 구동하는" 노드**(컨스트레인트 · IK · 표현식 …)의 worldMatrix 만 굽는다 | `spear_xx_ctl` 편집 → **약 1 ms, 오차 0.0** (시제품 실측) | **약 800 배** |
| **L3** (선택) 컨스트레인트 직접 계산 | parent / point / orient 컨스트레인트를 대상 행렬(구움) + 가중치 커브(직접 평가)로 계산 | 공간 전환 가중치 · 우산 컨트롤 편집도 ms 단위 | 수백 배 |

- 무거운 쪽(손목 = 캐릭터 리그를 고친 경우)은 L1 로만 줄어든다. 대신 **바뀐 프레임만, 현재 프레임 근처부터, idle 에 조금씩** 구워
  화면이 멈추지 않게 한다(§3-5). 이 경우에도 마야 Motion Trail 보다 느릴 일은 없다(같은 평가를 더 적은 프레임에만 한다).

---

## 1. 진단 — 이 씬 실측 (2026-11-30, mayapy 2024 — 재현 스크립트 `tests/bench_upstream.py`)

### 1-1. `knifEnd_loc` 가 움직이는 구조

```
globalMain_xx_zro > globalMain_xx_con > globalMain_xx_ctl              (키 없음)
  > global_xx_zro > global_xx_con  ◀ parentConstraint (대상: Vivi 왼손목 / globalMain_tgt / 오른손목, 가중치 = global_xx_ctl 의 키)
  > global_xx_ctl (TRS 키 253)
  > main_zro > main_con > main_ctl (TRS 키 280) > main_xx_zro > main_xx_con > main_xx_ctl (TRS 키 280)
  > joint1
  > spear_xx_zro > spear_xx_con    ◀ parentConstraint (대상: main_xx_tgt / Vivi 왼손목 / 오른손목, 가중치 = spear_xx_ctl 의 키)
  > spear_xx_ctl (TRS 키 + 가중치 키 3개 = 공간 전환)
  > knifEnd_loc  (자기 translate 커브 있음 - 평평한 키 30)
```

- 경로를 움직이는 것은 `knifEnd_loc` 의 키가 아니라 **위쪽 계층 전체**다(`parentMatrix`).
- DAG 를 따라 올라가며 연결까지 거슬러 본 상류: **노드 748 개, 애님 커브 408 개**(씬 전체 2,332 개 중). 훑는 데 0.09 초.
  ※ `MItDependencyGraph` 를 `parentMatrix` plug 에서 돌리면 **0 개**가 나온다 — `parentMatrix` 는 연결이 아니라 DAG 부모에서 계산되므로
  DAG 부모를 직접 따라 올라가야 한다(§3-1 의 걷기 방식).

### 1-2. 왜 지금 안 따라오나 (코드)

| 위치 | 하는 일 | 문제 |
|------|---------|------|
| `watcher._curves_edited` | **아무 애님 커브**가 바뀌면 idle 에 `refresh_all` | 감지는 된다 |
| `path_manager.refresh_all` → `PathCache.refresh()` | 자기 translate 커브 재평가 + `PM` 그대로 | `dirty_bake` 가 서는 경우는 프레임 목록 · 레이어가 바뀔 때뿐 → **상위 커브 편집은 다시 굽기 대상이 아니다** |
| `PathCache.rebake()` | 전 범위 `parentMatrix` 시간 문맥 굽기 | Refresh 버튼으로만 불린다 (0.80 초) |

→ 상위 컨트롤러를 고친 뒤 **Refresh 를 누르면 맞게 나오지만**, 자동으로는 안 된다. 이게 보고된 증상이다.

### 1-3. 속도 (74 프레임, ntsc 30fps, EM off — standalone)

| 측정 | 시간 |
|------|------|
| `knifEnd_loc.parentMatrix` 전 범위 굽기 (지금 Refresh) | **0.80 s** (프레임당 약 11 ms) |
| 그중 `spear_xx_con.worldMatrix` (컨스트레인트 경계) | 0.78 s — 사실상 전부 |
| Vivi 손목 `CH_r_Wrist_xx_tgt.worldMatrix` 혼자 | 0.58 s |
| `globalMain_tgt` (키뿐인 계층) | 0.004 s |
| EM parallel / serial 로 바꾼 뒤 같은 굽기 | 0.66 / 0.65 s (시간 문맥 평가는 EM 덕을 거의 못 본다) |
| **마야 `snapshot -motionTrail` 만들기** | **0.82 s** |
| **마야 Motion Trail — 키 하나 고친 뒤 다시 계산** | **0.80 s** |
| 15 프레임만 굽기 | 0.16 s |
| `spear_xx_ctl` 가중치 키(22f) 하나 값 변경 → 실제로 바뀐 프레임 | 20~47 (28 프레임) |
| 상류 커브 408 개를 경로 시간 전부에서 평가 (바뀐 프레임 찾기용) | **0.004 s** |
| **체인 분할 시제품**: `spear_xx_ctl` 로컬 행렬을 자기 커브로 합성 × 구운 `spear_xx_con` 월드 | **0.001 s, 마야 값과 최대 오차 0.0** |

- 마야 Motion Trail 은 편집마다 **전 프레임을 다시 평가**한다(0.80 s). 지금 툴이 전부 다시 구워도 같은 값이 나오므로
  "전부 다시 굽기" 로는 **요청 조건(훨씬 빠르게)을 못 맞춘다.** L2 가 핵심이다.
- 시제품에서 한 번 틀렸던 것: `MFnTransform.rotationOrder()` 는 1 부터(kXYZ = 1), `MEulerRotation` 순서는 0 부터 — 그대로 넘기면 오차 1.42.
  구현 · 시험에서 회전 순서 6 가지를 전부 골든으로 본다.

---

## 2. 요청 해석 · 정할 것 (구현 전 확인)

추천대로면 그대로 진행한다. 다르면 이 표만 고치면 된다.

| # | 질문 | 추천 | 이유 |
|---|------|------|------|
| Q1 | "실시간" 의 범위 | **편집이 확정될 때마다**(키 설정 · 오토키 · 그래프 에디터에서 놓기 · undo/redo) 경로가 바로 따라온다. 키를 안 찍고 컨트롤러를 끄는 중에는 **현재 프레임 점만** 실제 위치를 따라간다 | 키가 바뀌지 않은 동안은 애니메이션이 바뀐 게 아니다. 그 순간 다른 프레임은 계산할 근거가 없다(마야 Motion Trail 도 같다) |
| Q2 | 무거운 경계(캐릭터 손목)가 바뀐 경우 | **바뀐 프레임만, 현재 프레임에서 가까운 쪽부터, idle 에 나눠서**(한 번에 약 30 ms) 굽는다. 다 될 때까지 그 구간은 옅은 점선 | 한 번에 0.3~0.8 초를 막으면 그래프 에디터 조작이 끊긴다 |
| Q3 | L3(컨스트레인트 직접 계산)까지 할지 | **L2 까지 먼저 하고, 사용자 확인 뒤 결정**. 한다면 parentConstraint(interpType Average · Shortest) · pointConstraint · orientConstraint 만, 나머지는 구운 경계로 둔다 | 이 씬은 공간 전환 가중치가 `spear_xx_ctl` 에 있어 L3 가 있으면 이득이 크다. 그러나 컨스트레인트 수식 재현은 위험이 커서 골든 시험이 먼저다 |
| Q4 | 자동 갱신 끄기 | 창에 **`Follow upstream edits`** 체크(기본 켬). 끄면 지금처럼 Refresh 로만 | 아주 무거운 씬에서 사용자가 고를 수 있게 |
| Q5 | 이 대상의 **자기** 키 편집(경로 끌기)과의 관계 | 그대로 둔다. 자기 translate 는 지금처럼 커브 직접 평가, `PM` 만 이번 작업으로 살아 있게 된다 | 기존 편집 세션 · refit · undo 회귀 없음 |

---

## 3. 설계

### 3-1. 의존 그래프 — `app/core/upstream.py` (신규)

대상 하나에 대해 한 번 만든다(경로를 올릴 때 · Refresh · DAG/연결이 바뀌었을 때).

```
걷기(node):  애님 커브면 기록 → DAG 노드면 DAG 부모를 넣는다 → 모든 입력 연결의 소스를 넣는다   (방문 집합으로 한 번씩)
```

- 결과 `Upstream`:
  - `curves` : 상류 애님 커브 집합 (MObjectHandle · 이름) — 이 씬 408 개
  - `segments` : 대상에서 위로 올라간 **체인 분할**(§3-3) — 키로만 움직이는 구간 + 경계 노드
  - `boundary_curves` : 경계 노드의 상류 커브 집합 (이게 바뀌면 경계를 다시 굽는다)
  - `local_curves` : 체인 구간 트랜스폼에 직접 꽂힌 커브 (이게 바뀌면 numpy 만)
- 입력 시간이 아닌 커브(`animCurveU*` = 드리븐 키)는 시간으로 샘플할 수 없다 → 이 커브가 바뀌면 **그 경계 전 범위 dirty**.
- 다시 만드는 때: `MDGMessage` 연결 추가 · 제거, `MDagMessage` 부모 변경, 노드 삭제(상류에 있는 것만 의미 있음 — 일단 아무 거나 오면
  idle 에 한 번 다시 걷는다, 0.09 s). 실패해도 Refresh 버튼이 전부 다시 만드는 안전판이다.

### 3-2. 바뀐 프레임 찾기 — 커브 샘플 지문

- `PathCache` 가 상류 커브마다 **경로 시간 전부의 값 배열**을 들고 있다(408 × 74 = 4 ms, 1,000 프레임이면 약 50 ms — 첫 굽기 때 한 번).
- `MAnimMessage.addAnimCurveEditedCallback` 이 **바뀐 커브 목록**을 준다(지금은 버린다 → 쓴다).
  그 커브만 다시 샘플해서 이전 배열과 비교 → **값이 달라진 프레임** = dirty 프레임. 키 위치 · 탄젠트 규칙(auto / spline 이 이웃 키 탄젠트까지 바꾸는 것)을
  따로 추론할 필요가 없다(실제 값으로 본다).
- undo / redo 로 커브가 돌아올 때 콜백이 그 커브 목록을 주는지 **G0 에서 확인**. 안 주면 undo/redo 때 상류 커브 전부를 다시 샘플해 비교(4 ms).

### 3-3. 체인 분할 (L2 — 핵심) — `app/core/local_chain.py` (신규)

```
PM(대상, f) = L_k(f) · OPM_k · L_{k-1}(f) · OPM_{k-1} · … · L_1(f) · OPM_1 · B(f)
              └──────── 키로만 움직이는 트랜스폼들: numpy 로 직접 ────────┘   └ 경계: 시간 문맥으로 굽는다 ┘
```

- 대상의 부모부터 위로 올라가며 각 트랜스폼을 분류:
  - **local** : translate · rotate · scale(필요하면 shear · rotateAxis · 피벗 · jointOrient)의 입력이 **없거나 애님 커브**(+ `animBlendNode*` 레이어 쌓임 —
    `anim_channels` 의 레이어 합성을 translate 밖 채널에도 쓴다), `offsetParentMatrix` 입력 없음, `inheritsTransform = 1`.
  - 처음 만나는 local 이 아닌 노드 = **경계 B**. `B = 그 노드의 worldMatrix` 를 굽는다 (이 씬: `spear_xx_con`).
  - 체인 맨 위까지 다 local 이면 B = 단위 행렬(굽기 없음).
- 로컬 행렬 = 마야 트랜스폼 식 `[-sp][S][Sh][sp][spt][-rp][Ra][R][rp][rpt][T]`, 조인트는 `[S][Sh][Ra][R][JO][IS][T]`(segmentScaleCompensate 의 부모 역스케일 포함).
  1차 구현은 시제품처럼 `MTransformationMatrix` 에 T·R·S 만 바꿔 넣어 정확도를 먼저 잡고, 1,000 프레임 · 깊은 체인에서 느리면 numpy 벡터화로 바꾼다.
- 커브 값: `MFnAnimCurve.evaluate` (내부 단위 — 회전은 라디안). 회전 순서는 `MTransformationMatrix` ↔ `MEulerRotation` 의 0/1 기준 차이에 주의(§1-3).
- 편집 반응:
  - `local_curves` 에 든 커브가 바뀜 → **그 트랜스폼의 L 만 다시 계산 → 곱 한 번** (ms)
  - `boundary_curves` 에 든 커브가 바뀜 → **B 의 dirty 프레임만 다시 굽기**(§3-4)
  - 둘 다 아님 → 아무것도 안 한다 (지금처럼 씬 전체 커브 편집에 반응해 refresh 하던 것도 줄어든다)
- 여러 경로가 같은 경계를 쓰면 경계 굽기를 공유한다(경계 노드 UUID 로 묶기 — `bake_many` 의 "프레임 바깥 루프" 그대로).

### 3-4. 경계 부분 굽기 (L1)

- `parent_space.bake(nodes, frames)` 를 **dirty 프레임 목록**으로 부르고 결과를 기존 배열 그 행에만 쓴다. 그 뒤 `_evaluate()`(이미 있음).
- dirty 프레임 = 바뀐 커브들의 dirty 프레임 합집합. 단 경계의 상류 커브 하나가 바뀌었다고 **경계 값이 꼭 바뀌는 것은 아니다**(예: 가중치 0 인 대상 쪽 커브) —
  일단 굽고, 값이 안 바뀐 프레임은 그리기를 생략한다(최적화는 나중).

### 3-5. 나눠 굽기 (무거운 경계 — Q2)

- dirty 프레임을 **현재 프레임과의 거리순**으로 줄 세우고, idle(`evalDeferred lowestPriority` 또는 `MTimerMessage`)에 **한 번 약 30 ms 분량**씩 굽는다.
  덜 구운 프레임은 그리기 데이터에 `stale` 표시 → 그 구간을 옅은 점선으로(플러그인 그리기 소폭 수정, **PLUGIN_VERSION 올림**).
- 굽는 중 또 편집이 오면 dirty 집합에 합친다(같은 프레임을 두 번 굽지 않는다). 편집 세션(경로 끌기) 중에는 미룬다(지금 `Watcher.busy` 규칙).
- 시간 문맥 평가는 메인 스레드에서만 안전하다 → 스레드는 쓰지 않는다.

### 3-6. 키 없이 끄는 동안 — 현재 프레임 점 (Q1)

- 대상(또는 상류 트랜스폼)이 지금 시간에서 바뀌면 **현재 프레임 점만** 대상의 실제 `worldMatrix`(일반 문맥 — 뷰포트가 이미 계산한 값)로 그린다.
  감지: 대상에 `MNodeMessage.addNodeDirtyPlugCallback` (timeChanged 직후 오는 것은 무시) 또는 뷰포트 그리기 직전(`prepareForDraw`)에 대상 월드 위치를 읽기.
  **G0 에서 둘 중 싼 쪽**을 고른다. 키가 찍히는 순간 §3-2 경로로 전체가 갱신된다.

### 3-7. 컨스트레인트 직접 계산 (L3 — 선택, Q3)

- 경계가 parent / point / orient 컨스트레인트로만 움직이고 그 **대상들의 worldMatrix 는 따로 굽는다**(대상마다 경계 하나 — 손목은 손목대로).
  컨스트레인트 출력 = 대상 행렬 · 오프셋(`target[i].targetOffset*`) · 가중치(커브 직접 평가)로 계산 → 다음 local 체인에 이어 붙인다.
- 지원: parentConstraint interpType **Average(1) · Shortest(2)**, pointConstraint, orientConstraint(Average). 그 밖(No Flip · Cache · aim · IK …)은 경계로 굽기.
- 골든: 무작위 오프셋 · 가중치 · 회전 순서 조합에서 마야 출력과 1e-6 이내. 못 맞추면 그 유형은 끄고 경계로 남긴다.
- 이 씬 효과: `spear_xx_ctl` 의 **공간 전환 가중치**를 고쳐도 손목을 다시 굽지 않는다(손목은 안 바뀌었으니까).

---

## 4. 단계 (버전)

### G0 — 실측 (먼저, 결과를 §6 에 적는다) — `tests/bench_upstream.py`

1. 이 씬 + 합성 씬(깊은 local 체인 · 레이어 · 드리븐 키 · 조인트 jointOrient/segmentScaleCompensate · 6 회전 순서 · 피벗 · OPM)에서
   **체인 분할 합성 = 마야 `parentMatrix`** 골든 (1e-9).
2. 상류 걷기 결과에 빠진 게 없는지: 상류 커브 아무거나 바꾸고 → 우리 dirty 판정 프레임 ⊇ 실제 바뀐 프레임 (전 범위 재굽기와 비교).
3. GUI (사용자 마야): `animCurveEdited` 콜백이 **그래프 에디터 끌기 중에도** 오는지 / 놓을 때만인지, **오토키 · `s` 키 · undo/redo** 때 커브 목록을 주는지.
4. §3-6 현재 프레임 점 — dirtyPlug 콜백 vs 그리기 직전 읽기 비용.
5. 1,000 프레임 · 6,000 프레임 실제 씬(`bench_scene_6000.py`)에서 샘플 지문 · 걷기 비용.

### G1 — 의존 감지 + 바뀐 프레임만 다시 굽기 (L1, v01.16)

- `upstream.py`, `PathCache` 에 상류 커브 샘플 지문 · `rebake_frames(frames)`, `Watcher` 가 바뀐 커브 목록을 관리자에 넘긴다.
- 상류에 없는 커브 편집은 무시. 창에 `Follow upstream edits`(Q4).
- 이 단계 끝: **증상 해결**(자동으로 따라온다). 속도는 마야보다 약 2~3 배.

### G2 — 체인 분할 (L2, v01.17)

- `local_chain.py`, `PathCache` 의 `PM` = local 체인 × 경계 B. 경계 없는 대상은 굽기 자체가 사라진다(첫 경로 올리기도 빨라짐).
- 이 단계 끝: `spear_xx_ctl` · 대상 바로 위 키 컨트롤 편집이 **ms 단위**.

### G3 — 나눠 굽기 + 현재 프레임 점 (v01.18, 플러그인 버전 올림)

- §3-5 idle 분할 · stale 점선, §3-6.
- (2026-11-30 사용자 피드백 추가) **키를 끄는 동안에도 경로가 따라오기** — `animCurveEdited` 는 놓을 때만 온다(GUI 확인).
  후보: 상류 커브에 `MNodeMessage.addNodeDirtyPlugCallback`(끄는 동안 커브 출력이 dirty 가 된다)으로 그 커브만 표시해 두고, 일정 간격(약 30 ms)으로
  그 커브의 바뀐 프레임만 갱신. local 체인(G2)에 걸린 커브는 ms 라 매번, 무거운 경계에 걸린 커브는 현재 프레임 근처만 · 나머지는 놓을 때.
  콜백을 상류 커브 수만큼 거는 비용(이 씬 398개)과 그래프 에디터 끌기 중 콜백 빈도는 G0 에서 먼저 잰다.

### G4 — (Q3 승인 시) 컨스트레인트 직접 계산 (L3, v01.19)

### G5 — 정리

- 가이드 `docs/A00630_MotionPathEditor.md` 에 "위쪽 컨트롤러를 고쳐도 따라온다 · 무거운 리그는 점선 구간이 채워진다" 추가,
  `version.py` · WORKLOG · 포트폴리오, 상위 계획서 §4-2 · §4-8 에 링크.

---

## 5. 위험과 대응

| 위험 | 대응 |
|------|------|
| 상류 걷기가 무언가를 놓침(메시지 · 표현식 안의 이름 참조 · 플러그인 노드의 숨은 의존) → 고쳐도 안 따라옴 | 표현식 노드 · 알 수 없는 노드는 **경계로** 분류(local 로 계산하지 않는다). Refresh 버튼은 늘 전부 다시 만든다. G0-2 에서 실제와 비교 |
| local 합성이 마야와 미세하게 다름(피벗 · 조인트 · 레이어 · 단위) | 지원하지 않는 속성 입력이 하나라도 있으면 그 트랜스폼부터는 경계. 골든 1e-9 로 막는다 |
| 상류가 넓은 씬(캐릭터 리그 전체)에서 콜백마다 비교 비용 | 바뀐 커브가 상류 집합에 있는지만 먼저 본다(집합 조회). 샘플은 그 커브만 |
| 그래프 에디터 끌기 중 콜백이 너무 자주 옴 | idle 합치기(지금 `_pending` 규칙) + 경계 굽기는 분할 큐라 쌓이지 않는다 |
| 경계 굽기 중 사용자가 시간 · 선택을 바꿈 | 시간 문맥 평가라 현재 시간 · 포즈를 건드리지 않는다(지금 방식 그대로) |
| 편집 세션(경로 끌기) 중 상류 갱신이 끼어듦 | `Watcher.busy` 동안 dirty 만 쌓고, 세션이 끝나면 처리 |
| 대상 자신의 커브가 자기 상류에도 있음(순환 리그) | 걷기에서 대상 자신은 제외, 순환이면 경계로 |

---

## 6. 시험 · GUI 확인 · 결과 기록

- 헤드리스(mayapy `-u`): `test_upstream.py`(걷기 · 분류 · dirty 프레임), `test_local_chain.py`(골든 — 회전 순서 6 · 조인트 · 피벗 · OPM · 레이어),
  `test_live_upstream.py`(상위 컨트롤 키 편집 → `watcher.flush()` → 경로 = 전 범위 재굽기 결과, undo/redo 뒤도), 기존 시험 전부 회귀.
- 이 씬 회귀 벤치: `spear_xx_ctl` TRS 키 편집 · 가중치 키 편집 · Vivi 손목 컨트롤 편집 각각의 갱신 시간 vs 마야 Motion Trail 재계산.
- GUI (사용자): 그래프 에디터에서 `spear_xx_ctl` · `main_ctl` · Vivi 팔 컨트롤 키를 끌고 놓기 / 오토키로 포즈 바꾸기 / Ctrl+Z → 경로가 따라오는지, 끊김이 없는지.

### 결과 기록 (단계가 끝날 때마다 채운다)

- 진단 (2026-11-30): §1 표. 체인 분할 시제품 오차 0.0 · 1 ms, 마야 Motion Trail 재계산 0.80 s.
- **G1 (2026-11-30, v01.16)** — `bench_upstream.py`, 실제 씬 74 프레임:

  | 측정 | 시간 |
  |---|---|
  | 경로 올리기(굽기 + 상류 걷기 + 지문) | 0.86 s (굽기와 같음 — 걷기 0.006 s · 739 노드 · 398 커브, 지문 0.004 s) |
  | `spear_xx_ctl` 공간 전환 가중치 키 하나 | **0.34 s, 28 행**, PM = 전부 굽기와 1e-9 |
  | `spear_xx_ctl` translateY 키 하나 | **0.014 s, 1 행** |
  | undo 식 전부 비교(바뀐 것 없음) | 0.015 s |
  | 마야 Motion Trail 재계산 | 0.83 s |

  구현 중 알게 된 것:
  - **애니메이션 레이어 노드는 멤버 채널을 전부 `dagSetMembers` 로 받는다** — 그대로 걸으면 같은 레이어의 다른 오브젝트 커브가 상류로 잡힌다.
    메시지 속성 · `dagSetMembers` / `dnSetMembers` / `blendNodes` 연결은 걷지 않는다.
  - API 2.0 `MFnAnimCurve` 에 `unitlessInput` 이 없다 — 드리븐 키도 `input(i)` 가 float 를 준다.
  - **mayapy 에서도 `keyframe -e` 는 커브 편집 콜백이 바로 오고 `evalDeferred` 가 즉시 돈다** — 감시자가 스스로 갱신한다.
    시험은 refresh_all 마다 결과를 모아 본다(`test_upstream_follow.FOLLOW`).
  - 체크박스는 계획의 Path 탭 Display 가 아니라 Edit 묶음(Refresh 아래)에 두었다 — Refresh 와 짝인 기능.


---

## 7. 작업 재개 — 진행표 (컴퓨터가 갑자기 꺼져도 이어 갈 수 있게)

### 7-1. 원칙

- **진행 상태의 기준은 이 표 하나다.** 세부 단계(☐)를 끝낼 때마다 ☑ 로 바꾸고 **그 코드와 함께 바로 로컬 커밋**한다
  (커밋 메시지 끝에 `[G1-3]` 처럼 단계 번호). 표와 커밋이 어긋나면 **커밋(코드)이 진실**이고 표를 고친다.
- 커밋하지 않은 작업은 잃어도 되는 크기로만 쌓는다 — 세부 단계 하나 = 커밋 하나.
- **스크래치 폴더(`%TEMP%\claude\...\scratchpad`)는 재부팅 · 정리 때 지워진다.** 진단 프로브는 저장소 `tests/bench_upstream.py` 로 옮겨 두고
  계획서는 그 파일만 가리킨다. 실측 숫자는 §1 · §6 에 적는다(스크래치 출력에 기대지 않는다).
- 마야 GUI 쪽 확인 항목은 사용자만 할 수 있다 → "GUI 대기" 로 적어 두고 헤드리스로 할 수 있는 다음 단계로 넘어간다.
- 실제 씬(`0020_vivian_attack_0110.mb`)은 **읽기만** 한다(열기 · 프로브). 저장하지 않는다 — 시험은 `force=True` 로 닫는다.

### 7-2. 재개 절차

1. `git log --oneline -15` 에서 `[G?-?]` 태그가 붙은 마지막 커밋 확인 → 아래 표와 대조.
2. `git status` — 이 작업 경로(`tools/A00630_MotionPathEditor/`, 이 계획서)에 커밋 안 된 변경이 있으면 내용을 보고
   그 단계가 끝났는지 판단한다(시험을 돌려 본다). 반쯤 된 것은 고쳐서 끝내거나 `git diff` 로 보고 사용자에게 묻는다.
3. 시험 묶음 실행: `mayapy -u tests/test_upstream_follow.py` + 기존 회귀(§6). 통과 수를 표의 마지막 기록과 비교.
4. 표의 첫 ☐ 부터 이어 간다.

### 7-3. 진행표

| 단계 | 내용 | 끝났다는 기준 | 상태 |
|------|------|---------------|------|
| P0 | 진단 · 계획서 | 커밋 `docs(plans): A00630 상위 컨트롤러 ...` | ☑ 2026-11-30 |
| P1 | 재개 장치(이 절) | 이 절이 커밋됨 | ☑ 2026-11-30 |
| G1-1 | `tests/bench_upstream.py` — 진단 프로브를 저장소로(실제 씬, 없으면 건너뜀) | 실행하면 §1-3 표의 숫자가 다시 나온다 | ☑ 2026-11-30 (걷기 0.004 s · 739 노드 · 398 커브, L2 오차 0.0) |
| G1-2 | `app/core/upstream.py` — DAG 를 따라 올라가는 상류 걷기 · 커브 샘플 지문 · dirty 프레임 | 합성 씬 시험: 상위 커브 편집 → dirty ⊇ 실제 바뀐 프레임 | ☑ 2026-11-30 (실제 씬 dirty 28 = 실제 28, 합성 시험은 G1-4 시험에 함께) |
| G1-3 | `PathCache` — 상류 정보 보관 · `rebake_rows()` 부분 굽기 · 새 상류 커브(정적 채널에 키) → 다시 걷기 + 전체 굽기 | 시험: 부분 굽기 결과 = 전 범위 굽기 결과 | ☑ 2026-11-30 |
| G1-4 | `Watcher` 가 바뀐 커브 목록을 모아 넘김 · undo/redo 는 "전부 비교" · `PathManager.refresh_all(edited)` | 시험: 상위 키 편집 · undo · redo 뒤 경로 = 마야 실측 | ☑ 2026-11-30 (`test_upstream_follow.py` 32/32, 회귀는 G1-5 에서) |
| G1-5 | 창 `Follow upstream edits` 체크(**Edit 묶음 Refresh 아래** — Refresh 와 짝이라, 설정 저장) · version 01.16 · 가이드 · WORKLOG | 기존 시험 전부 통과 + UI 시험 | ☑ 2026-11-30 (전체 534/534, test_ui 41) |
| G1-6 | 실제 씬 벤치(`spear_xx_ctl` 가중치 키 편집 갱신 시간) 기록 → §6 | 숫자 기록 | ☑ 2026-11-30 |
| G1-GUI | 사용자 마야 GUI 확인 (§4 G0-3 콜백 항목 포함) | 사용자 확인 | ☑ 2026-11-30 — 위쪽 컨트롤 이동 = 따라옴 · **Ctrl+Z = 안 따라옴(Refresh 하면 맞음)** · 키는 **끄는 동안 갱신 안 됨, 놓으면 갱신** |
| G1-7 | Ctrl+Z 수정 v01.17 (§8) | 헤드리스 GUI 순서 시험 + 사용자 GUI 재확인 | ☑ 헤드리스 2026-11-30 · GUI 대기 |
| G2-1 | `app/core/local_chain.py` (분류 · 로컬 행렬 numpy) + 골든 `tests/test_local_chain.py` (transform 피벗 · shear · rotateAxis · 6 회전 순서 · OPM, joint JO · RA · SSC/IS, 분류 이유) | 마야 parentMatrix 와 1e-9 | ☑ 2026-11-30 (18/18, 오차 ≤ 5e-15, 1,000 프레임 × 조상 5 = 0.007 s vs 굽기 0.144 s. 비균일 스케일 그룹 아래 조인트엔 마야가 보정 transform 을 끼운다) |
| G2-2 | `PathCache` 통합 — 체인이 있으면 경계 worldMatrix 만 굽고 합성, 상류를 **체인 커브 / 경계 상류** 로 나눠 체인 커브 편집 = 굽기 없이 재합성 | `test_upstream_follow` · 전체 회귀 통과 | ☐ |
| G2-3 | 실제 씬 벤치(`spear_xx_ctl` translate · 가중치 키) + 시험 추가 (체인 편집 = 굽기 0 행) | 숫자 기록 §6 | ☐ |
| G2-4 | version 01.18 · 가이드 · WORKLOG · 메모 | 커밋 | ☐ |
| G3 ~ | §4 (끄는 중 실시간 포함) | | ☐ |

---

## 8. 사용자 GUI 피드백 (2026-11-30, v01.16) 과 반영

| 보고 | 판단 | 반영 |
|------|------|------|
| `spear_xx_ctl` · 다른 컨트롤을 옮기면 경로가 잘 따라온다 | G1 목표 달성 | — |
| **Ctrl+Z 뒤에는 안 따라오고 Refresh 를 눌러야 맞다** | 헤드리스(EM off · parallel, idle 큐로 GUI 순서 재현)에서는 undo 뒤 감지 · 굽기 모두 맞음 → 감지는 커브를 직접 평가하므로 놓칠 수 없고, Refresh(같은 굽기)는 맞으니 **undo 직후의 시간 문맥 평가가 낡은 값**을 준 것으로 본다(v01.03 레이어 undo · `parent_space` 독스트링의 `getAttr -time` 캐시와 같은 종류) | v01.17: undo/redo 갱신을 idle 한 번 더 미룸 · 바뀐 상류 커브 `dgdirty` 후 굽기 · 굽은 뒤 현재 프레임 하나를 다시 구워 비교 → 어긋나면 전부 다시 굽기 + `[WARN]`, 따라갔으면 `[Info] Undo / redo` 한 줄 (**GUI 재확인 때 이 두 줄이 원인 판별 근거**) |
| 키는 끄는 동안 갱신 안 되고 놓으면 갱신 | §4 G0-3 의 답: `animCurveEdited` 는 **놓을 때** 온다 | 끄는 동안 따라오려면 다른 신호가 필요 → §4 G3 에 "끄는 중 실시간" 항목 추가 (G2 체인 분할로 갱신이 ms 가 된 뒤에만 의미가 있다) |

- 진단 중 알게 된 것: mayapy 에서 `evalDeferred` 가 바로 돌면 갱신이 **undo 실행 도중**에 일어나 GUI 와 순서가 달라진다(실측: 키가 안 되돌아간 것처럼 보이거나 redo 가 사라짐).
  undo 관련 시험은 `test_undo_upstream.py` 처럼 `evalDeferred` 를 큐로 바꿔 GUI 순서로 돌린다.
- 현재 프레임 확인을 처음엔 일반 문맥 값(뷰포트)과 했는데, undo 가 키 대신 속성 값만 되돌리거나 키 없이 컨트롤을 옮겨 둔 상태(커브 ≠ 속성)마다 헛경고가 났다 → 시간 문맥 한 프레임 굽기와 비교.
