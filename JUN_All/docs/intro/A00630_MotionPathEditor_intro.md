# A00630_MotionPathEditor — 소개 문서

> 2026-12-03 작성 (툴 v01.32 기준). 포트폴리오 · 노션 툴 페이지용 소개 문서.
> 읽는 사람 두 부류: **(1) 이 툴을 처음 쓰는 3D 애니메이터** — 2장 · 3장, **(2) 게임 · 애니메이션 회사 채용 담당자** — 1장 · 4장 · 5장.
> 근거 자료: 사용 안내 [`../A00630_MotionPathEditor.md`](../A00630_MotionPathEditor.md) (실측 표 §3 · 시험 표 §7),
> 계획서 `../plans/A00630_MotionPathEditor_*.md`. 수치는 전부 mayapy 실측값이다.

---

## 1. 소개 문구

### 헤드라인 (페이지 상단 콜아웃)

**마야 Motion Trail 을 다시 설계했습니다 — 궤적을 보는 도구에서, 궤적을 직접 다듬는 도구로.**

> `A00630_MotionPathEditor` 는 캐릭터 · 소품의 움직임을 뷰포트에 경로로 그리고, 그 경로를 끌고 · 돌리고 · 브러시로 칠해서
> 애니메이션 커브를 고칩니다. 마야 기본 Editable Motion Trail 과 같은 일을 하되, **편집 반응은 약 70 ~ 90배 빠르고**,
> 기본 기능에 없는 **속도 그래프 · 스무딩 브러시 · 폴오프 편집 · 매니퓰레이터**를 더했습니다.

짧은 버전 (한 줄 소개가 필요할 때):

- 궤적을 보면서 끌어 고치는 모션 경로 편집기. 마야 Motion Trail 보다 편집이 70 ~ 90배 빠르고, 속도 그래프와 스무딩 브러시를 갖췄습니다.

### 메인 소개 문구

마야의 Editable Motion Trail 은 궤적을 보여 주고 키 점을 끌게 해 주지만, 키 하나를 움직일 때마다 씬 전체를 다시 계산합니다.
리그가 무거워질수록 끌기가 끊기고, 궤적이 "왜 울퉁불퉁한지" — 속도가 어디서 튀는지 — 는 그래프 에디터로 돌아가서 따로 찾아야 합니다.

**Motion Path Editor 는 이 두 가지를 바꾸는 것을 목표로 처음부터 다시 만든 툴입니다.**

- **빠르게** — 부모 · 컨스트레인트 공간은 처음에 한 번만 계산해 두고, 끄는 동안에는 애니메이션 커브만 직접 계산합니다.
  키를 바꾼 뒤 다시 그리는 데 0.002초(마야 Motion Trail 0.15초), 1,000 프레임 경로를 끄는 동안 마우스 한 번에 3.4 ms 입니다.
- **보이게** — Speed 탭이 경로의 속도 · 가속도를 그래프로 보여 줍니다. 튀는 곳에 브러시를 문지르면 **경로 모양은 그대로 두고 타이밍만** 고르게 됩니다.
- **손으로 다듬듯이** — 프레임 점을 고르고 폴오프(소프트 셀렉션처럼 둘레가 함께 움직임)로 궤적을 부드럽게 휘고, 이동 · 회전 매니퓰레이터로 구간 전체를 돌립니다.
- **결과는 일반 키** — 모든 편집은 키프레임 값과 탄젠트로 되돌아가 저장됩니다. 끌기 · 붓질 한 번이 Ctrl+Z 한 번이고,
  그리기 노드는 씬 파일에 저장되지 않아 툴이 없는 동료도 파일을 그대로 엽니다.

### 마야 기본 Motion Trail 과 무엇이 다른가

| | 마야 Editable Motion Trail | Motion Path Editor |
|---|---|---|
| 키를 바꾼 뒤 다시 그리기 (1,000 프레임) | 0.15 ~ 0.17초 (전체 재계산) | **0.002초** |
| 끄는 동안 마우스 한 번 | 매번 위와 같은 재계산 | **3.4 ms** |
| 위쪽 컨트롤러 키 하나 고친 뒤 (실제 캐릭터 씬, 74 프레임) | 0.83초 (전 프레임) | **0.014초** (바뀐 프레임만) |
| 속도 · 가속도 그래프 | 없음 (그래프 에디터에서 따로 추정) | **Speed 탭** — 프레임별 속도 · 위치 · 가속도 |
| 타이밍 스무딩 | 없음 | **Smooth Speed 브러시** — 모양 유지, 타이밍만 |
| 궤적 모양 · 떨림 스무딩 | 없음 | **Smooth Shape / Smooth Acceleration 브러시** |
| 키 사이 프레임 점 편집 | 키 점만 | **프레임 점 + 폴오프** (놓으면 필요한 곳에만 키를 추가) |
| 여러 점 한꺼번에 이동 · 회전 | — | **매니퓰레이터** (World / Path 축) |
| 애니메이션 레이어 | — | 경로 = 레이어를 합친 실제 움직임, 키 = 고른 레이어만 편집 |
| 메시 어니언 스킨 | 별도 Ghost 기능 | 같은 창의 **Ghost 탭** (페이스 일부만 고스트, 경로와 계산 독립) |
| 씬 파일에 남는 것 | 모션 트레일 노드가 저장됨 | **아무것도 남지 않음** |

> 속도 수치는 `docs/A00630_MotionPathEditor.md` §3 의 mayapy 2024 실측값. "없음 / —" 은 마야 기본 Motion Trail 에 해당 기능이 없다는 뜻이다.

---

## 2. 처음 쓰는 애니메이터를 위한 안내

### 2-1. 설치 (1분)

1. `JUN_All/tools/A00630_MotionPathEditor/__dragDrop_A00630.py` 를 Maya 뷰포트로 **드래그&드롭**합니다.
2. 셸프에 **MPath** 버튼이 생깁니다. 누르면 툴 창이 열립니다.
   (툴 런처 `A00370` 의 ANIM 프로파일에도 **MotionPath** 버튼이 있습니다.)

### 2-2. 5분 따라하기 — 공을 던지는 궤적 다듬기

| 단계 | 할 일 | 보이는 것 |
|---|---|---|
| 1. 경로 보기 | 애니메이션이 있는 컨트롤러(또는 조인트)를 고르고 **Paths > Set Selected** | 뷰포트에 궤적 선, 프레임마다 작은 점, 키마다 흰 큰 점, 현재 프레임 빨간 점 |
| 2. 속도 읽기 | 작은 점의 **간격**을 봅니다 | 촘촘하면 느림, 넓으면 빠름. 간격이 갑자기 바뀌는 곳이 "튀는" 곳 |
| 3. 편집 켜기 | **Speed 탭 맨 아래 Edit Path** | 버튼이 연한 빨강 = 편집 툴 켜짐 |
| 4. 키 끌기 | 흰 키 점을 클릭해 고르고(주황), 그 점을 잡고 끕니다 | 오브젝트와 궤적이 바로 따라옴. 놓으면 확정, **Ctrl+Z 한 번**에 되돌림 |
| 5. 부드럽게 휘기 | **`b` 를 톡** 눌러 폴오프를 켜고, **`b` 를 누른 채 좌우로 끌어** 반경을 정한 뒤 점을 끕니다 | 둘레 점이 노랑 → 빨강 색으로 표시되고 가중치만큼 함께 휨 |
| 6. 타이밍 고르기 | Speed 탭 그래프에서 튀는 곳을 **오른쪽 버튼으로 문지릅니다** | 회색 = 원래 곡선, 색 = 새 곡선. 뷰포트 프레임 점 간격이 고르게 바뀜. 놓으면 키에 기록 |
| 7. 끝내기 | Edit Path 를 다시 누르거나 `Q` | 버튼이 꺼지고 일반 마야 선택 툴로 돌아감 |

### 2-3. 조작 한눈에 보기 (Edit Path 가 켜져 있을 때)

| 입력 | 동작 |
|---|---|
| 클릭 | 키 점 · 프레임 점 고르기 (같은 자리면 키가 먼저) |
| Shift + 클릭 / Ctrl + 클릭 | 더하기 · 빼기 / 빼기 |
| 빈 곳 드래그 | 박스 선택 · 빈 곳 클릭 = 선택 해제 |
| 고른 점 위에서 드래그 | 고른 점 전부 이동 |
| 드래그 중 오른쪽 버튼 | 취소 (원래대로) |
| `w` / `e` | 매니퓰레이터 이동 / 회전 |
| `b` 톡 · `b` + 좌우 끌기 | 폴오프 켜기 · 끄기 · 반경 (프레임 단위, 커서 옆 숫자) |
| Alt + 드래그 | 마야 카메라 (편집과 무관) |
| **Speed 그래프** 오른쪽 드래그 | 스무딩 브러시 (휠 = 반경, Shift + 휠 = 세기) |
| **Speed 그래프** 곡선 잡고 위 · 아래 | 그 구간을 빠르게 · 느리게 |

### 2-4. 탭 구성

- **Path 탭** — 표시 옵션(프레임 점 · 키 · 프레임 번호 · 선 굵기)과 편집할 **애니메이션 레이어** 선택.
- **Speed 탭** — 속도 · 위치 · 가속도 그래프, 스무딩 브러시 3종, 그리고 **Edit 묶음**(Edit Path · Manipulator · Falloff).
  - `Smooth Speed` = 모양 그대로, 타이밍만 / `Smooth Shape` = 궤적의 울퉁불퉁함 / `Smooth Acceleration` = 튐 · 떨림.
  - `Whole Pose` 를 켜면 회전 · 스케일 키도 같은 타이밍 변화로 함께 옮깁니다.
- **Ghost 탭** — 현재 프레임 앞뒤 메시를 반투명 · 와이어프레임으로 겹쳐 봅니다. 손 페이스만 골라 손만 고스트할 수도 있습니다.
- 탭 위 **Range** — 경로를 그릴 범위(Playback · Scene · Custom). **Show** — 경로 · 고스트 표시 선택.
- Paths 목록 위 **Mode View / Edit** — View 는 보기 전용(키 점 없음). 여러 캐릭터 궤적을 참고용으로 띄울 때 씁니다.

### 2-5. 알아 두면 좋은 것

- **회색 경로**는 편집할 수 없는 경로입니다. 이유는 로그에 나옵니다(translate 가 컨스트레인트로 구동됨 · 잠김 · 레이어에 없음 등).
- 그래프 에디터 · 다른 툴에서 키를 고치거나, **부모 · 컨스트레인트 대상 컨트롤러**를 고쳐도 경로가 따라옵니다.
  범위나 리그 구조를 바꿨는데 이상하면 **Refresh**.
- 키가 적은 커브를 크게 휘면 모양을 지키기 위해 키가 몇 개 늘 수 있습니다(로그에 개수 표시). `Tolerance %` 를 키우면 덜 늘어납니다.
- 툴 창을 닫거나 씬을 저장하면 그리기 노드는 사라집니다. 결과는 오직 애니메이션 키로만 남습니다.
- 자세한 설명: [`docs/A00630_MotionPathEditor.md`](../A00630_MotionPathEditor.md)

---

## 3. 이런 작업에 씁니다 (애니메이터 관점)

- **점프 · 낙하 · 투척 궤적** — 포물선이 찌그러진 곳을 폴오프로 한 번에 휘고, 정점에서의 감속(체공감)을 속도 그래프로 확인.
- **손 · 무기 궤적 정리** — 무기 끝 로케이터처럼 부모 컨트롤러가 움직이는 대상도 궤적을 그리고, 위쪽 컨트롤러를 고치면 경로가 따라옴.
- **모캡 떨림 정리** — 매 프레임 키도 Smooth Acceleration 브러시로 문질러 정리. 키 개수는 늘지 않습니다.
- **카메라 · 소품 이동 경로** — 매니퓰레이터로 구간 전체를 회전해 진행 방향만 바꿈.
- **레이어 위 수정** — 베이스 애니메이션은 건드리지 않고 애니메이션 레이어의 키만 궤적에서 고침.

---

## 4. 채용 담당자께 — 이 툴로 보여 드리는 것

### 4-1. 애니메이터의 불편을 기술 문제로 정의하고 푼다

- **문제** — 기본 Motion Trail 은 끌 때마다 씬 전체를 평가해서 무거운 리그에서 느리고, 타이밍 문제를 보여 주지 않는다.
- **한 일** — 경로 점을 `(피벗 + translate(f)) · parentMatrix(f)` 로 분해해, 부모 공간만 한 번 굽고 자기 translate 는 커브를 직접 평가하도록 설계.
  놓은 위치에서 키 값을 **정확히 역산**한다. 위쪽 컨트롤러 편집은 **값이 바뀐 프레임만** 다시 굽고, 키로만 움직이는 부모 체인은 굽지 않고 수식으로 합성.
- **결과** — 편집 반응 약 70 ~ 90배, 실제 캐릭터 씬에서 위쪽 컨트롤러 편집 반영 0.83초 → 0.014초.

### 4-2. 애니메이션 커브를 수학 수준에서 다룬다

- 마야 애니메이션 커브의 내부 형식(Bezier 핸들, 가중 · 비가중 탄젠트)을 재현해 **마야 평가값과 1e-11 이내로 일치**하는 계산기를 만들고 검증
  (24 / 30 / 60 fps, cm / m 단위).
- 브러시 결과를 키로 되돌리는 **refit** — 키 프레임은 유지하고, 값과 탄젠트를 최소제곱으로 맞추고, 허용 오차를 넘는 곳에만 키를 추가.
- 타이밍 스무딩 = 경로 위 시간 왜곡(호 길이 보존, 정지 구간 보존), 모양 스무딩 = Taubin 평활(큰 호가 오그라들지 않음).

### 4-3. 마야 내부 동작을 실측으로 파고든다

- 애니메이션 레이어 블렌드 노드의 계산식을 실측해, 레이어를 합친 결과로부터 **고른 레이어 값만 정확히 역산**.
- GUI 에서만 생기는 "Ctrl+Z 직후 경로가 되돌아오지 않는" 버그를 진단 로그(Undo probe)를 만들어 추적 → 마야가 undo 뒤
  **마지막으로 평가한 시간의 값을 다시 돌려주는** 동작을 찾아내고 우회.
- 뷰포트 그리기는 VP2 draw override 플러그인으로 직접 구현(메시에 가려지지 않는 선 · 점 · 화면 크기 고정 매니퓰레이터).

### 4-4. 프로덕션에서 안심하고 쓰게 만든다

- **Undo 설계** — 끌기 · 붓질 한 번 = Ctrl+Z 한 번(여러 경로 · 레이어 커브 생성 포함). 그래프 스크럽은 undo 큐에 쌓지 않음.
- **씬 오염 없음** — 그리기 노드는 저장 직전에 제거되어 파일에 플러그인 의존이 남지 않음. 툴이 없는 동료 · 팜도 그대로 연다.
- **무거운 씬 대응** — 다시 굽기를 현재 프레임 근처부터 쉬는 시간에 나눠 처리(편집 직후 멈춤 0.31초 → 0.037초),
  메시 고스트는 경로와 계산 · 캐시 · 감시를 완전히 분리해 서로 느려지지 않게 함.
- **자동 시험** — mayapy 헤드리스 시험 29개 파일, **786개 항목**(경로 = 마야 `xform` 정답 대조, undo / redo, 레이어, 매니퓰레이터, 오프스크린 UI 등).

### 4-5. 라이선스를 의식한 독자 구현

아이디어는 블렌더 애드온 *Editable Motion Paths*(GPL-3.0) 에서 얻었지만, **코드를 쓰지 않고 마야 구조에 맞게 독자 설계 · 구현**했습니다.
상용 파이프라인에 넣을 수 있는 툴인지를 처음부터 고려했습니다.

### 4-6. 기술 키워드

`Maya Python API 2.0` · `VP2 MPxDrawOverride` · `MPxContext / draggerContext` · `MDGContext` · `MAnimCurveChange` (undo) ·
`PySide2/6` · `numpy` · Bezier / Hermite 커브 · 최소제곱 refit · 호 길이 재매개화 · Taubin smoothing · animation layer blending ·
mayapy headless testing · 성능 계측 · 애니메이터 UX 설계

---

## 5. 영상 · 이미지 캡션 (노션 페이지용 제안)

| 장면 | 캡션 |
|---|---|
| 경로 표시 | 프레임마다 점 하나 — 점 간격이 곧 속도입니다. 메시에 가려지지 않습니다. |
| 키 끌기 | 궤적 위 키를 끌면 캐릭터가 바로 따라옵니다. 놓으면 Ctrl+Z 한 번으로 되돌아갑니다. |
| 폴오프 편집 | `b` 로 반경을 정하고 프레임 점을 끌면, 둘레가 가중치만큼 함께 휩니다. |
| 매니퓰레이터 | 고른 구간 전체를 경로 축 기준으로 돌려 진행 방향만 바꿉니다. |
| Speed 탭 브러시 | 그래프의 튀는 곳을 문지르면, 궤적 모양은 그대로 두고 타이밍만 고르게 됩니다. |
| Ghost 탭 | 앞뒤 프레임 메시를 겹쳐 봅니다. 손 페이스만 골라 손만 볼 수도 있습니다. |
| 비교 | 같은 리그, 같은 편집 — 마야 Motion Trail 0.15초, Motion Path Editor 0.002초. |

---

## English version

### Headline

**Maya's Motion Trail, redesigned — from a tool for looking at a trajectory to a tool for shaping it.**

`A00630_MotionPathEditor` draws the motion of characters and props as paths in the viewport and lets animators fix the animation
by dragging, rotating and brushing those paths. It does what Maya's Editable Motion Trail does, but **edits respond roughly
70–90x faster**, and it adds what the built-in trail lacks: **a speed graph, smoothing brushes, falloff editing and a manipulator.**

### Why it exists

Maya's Editable Motion Trail re-evaluates the whole scene every time a key moves. On heavy rigs dragging stutters, and finding
*why* an arc looks bumpy — where the speed spikes — means going back to the Graph Editor.

- **Fast** — parent and constraint space is baked once; while dragging, only the animation curves are evaluated.
  Redraw after a key change: 0.002 s (Maya Motion Trail: 0.15 s). One mouse move on a 1,000-frame path: 3.4 ms.
- **Visible** — the Speed tab graphs speed, position and acceleration. Brush over a spike and the **timing evens out while the
  shape stays the same.**
- **Hand-shaped** — pick frame points and bend the arc with falloff, or rotate a whole section with a move / rotate manipulator.
- **Plain keys out** — every edit is written back as key values and tangents. One drag or stroke = one Ctrl+Z. Draw nodes are never
  saved, so teammates without the tool open the file as is.

### Quick start for animators

1. Drag `__dragDrop_A00630.py` into the viewport → shelf button **MPath**.
2. Select an animated control → **Paths > Set Selected**. Dot spacing shows speed (dense = slow).
3. **Edit Path** (bottom of the Speed tab) → click a key, drag it. Right-click while dragging cancels.
4. Tap **`b`** for falloff, hold `b` and drag sideways for the radius. **`w` / `e`** = move / rotate manipulator.
5. On the Speed graph, **right-drag** to smooth (wheel = radius, Shift + wheel = strength). Press `Q` to leave.

### What it shows about me

- **Turning an animator's pain point into an engineering problem** — path = (pivot + translate(f)) · parentMatrix(f); bake the parent
  space once, evaluate own curves directly, solve key values exactly. Upstream edits re-bake only changed frames
  (real character scene: 0.83 s → 0.014 s).
- **Animation curves at the math level** — reproduced Maya's Bezier curve evaluation to within 1e-11; least-squares refit that keeps
  key frames and adds keys only where needed; arc-length-preserving retiming; Taubin shape smoothing.
- **Digging into Maya internals by measurement** — exact inverse through animation-layer blends; traced a GUI-only undo bug with a
  purpose-built probe (Maya returns the last-evaluated time's stale value after undo) and worked around it; custom VP2 draw override.
- **Production safety** — one undo per action, no scene pollution, progressive re-baking on heavy scenes (freeze 0.31 s → 0.037 s),
  **786 headless mayapy checks** in 29 test files.
- **Licence-aware** — idea from the Blender add-on *Editable Motion Paths* (GPL-3.0), independently designed and implemented with no
  code reuse.

---

## 확인할 점

- **GUI 확인 대기 항목**: v01.32 Paths 행 잠금, v01.27 그래프 에디터에서 끄는 동안 따라오기는 아직 마야 GUI 확인 전이다(사용 안내 §7).
  영상을 찍을 때 이 두 기능은 먼저 확인할 것.
- **비교 표의 "없음 / —"**: 마야 2024 기본 Editable Motion Trail 기준이다. 다른 마야 버전이나 서드파티 플러그인과 비교한 것은 아니다.
- **비교 영상**: 1장 마지막 줄 캡션(0.15초 vs 0.002초)은 실측 수치다. 영상으로 체감 차이를 보여 주려면 무거운 리그(Vivian 씬 등)에서 나란히 녹화하는 것이 좋다.
