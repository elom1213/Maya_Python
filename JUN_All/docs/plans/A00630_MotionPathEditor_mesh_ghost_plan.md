---
title: A00630_MotionPathEditor — 메시 고스트(어니언 스킨) · 경로/고스트 보기 전환 (작업 계획서)
aliases: [A00630 mesh ghost, A00630 onion skin, 메시 고스트, 어니언 스킨, ghost mesh]
tags: [plan, maya-python, animation, motion-path, onion-skin, viewport, A00630]
updated: 2026-12-01
---

# A00630_MotionPathEditor — 메시 고스트(어니언 스킨) · 경로/고스트 보기 전환

> 작성 2026-12-01 (같은 날 요청 3 = 페이스 부분집합 추가) · 상태: **v01.29 완료 — mayapy 시험 통과 + 사용자 GUI 확인 OK (2026-12-01)** — §10 사용자 답 반영 · 대상 버전 **v01.29** (현재 v01.28) · 플러그인 `PLUGIN_VERSION` **2.0 → 2.1**
> · 상위 계획서 [`A00630_MotionPathEditor_plan.md`](A00630_MotionPathEditor_plan.md) §4-5(그리기 노드) · §4-8(Watcher)
> · 툴 문서 [`../A00630_MotionPathEditor.md`](../A00630_MotionPathEditor.md)
>
> 요청 (2026-12-01):
> 마야 애니메이션 때 **현재 프레임 기준 앞 · 뒤 프레임의 메시를 고스트로** 띄워, 그 구간 동안 메시가 어떻게 움직이는지 에디터에서 본다.
> A00630 에 얹는다. 필요한 것:
> 1. **경로만 보기**, **고스트 메시만 보기** 기능.
> 2. 고스트 표시 방식 두 가지 — **메시가 온전히 보이는 모드**, **와이어프레임만 보이는 모드**
>    (디스플레이 레이어 타입이 **T(Template)** 인 오브젝트가 보이는 모습처럼).
> 3. (추가 요청, 같은 날) **메시의 일부만 고스팅** — 예: 손 부위 페이스만 선택해 넣으면 **그 부위만** 고스트로 보인다.
>
> **이 문서만 보고 구현할 수 있게** 결정 사항 · 파일 위치 · 데이터 구조 · 로직 · 시험 · GUI 확인 항목을 모두 적는다.

---

## 0. 결론 (먼저)

- **가능하고, 지금 구조에 그대로 얹힌다.** A00630 은 이미 (a) 시간 문맥(`MDGContext`)으로 다른 프레임 값을 읽고,
  (b) 플러그인 로케이터(`junMotionPath`) + VP2 draw override 로 뷰포트에 그리고, (c) Watcher 가 커브 편집 · undo · 시간 변경을 알려 준다.
  고스트는 **읽는 plug 가 `parentMatrix` 대신 메시 `outMesh` + `worldMatrix`** 이고, **그리는 것이 선 대신 삼각형 / 모서리**일 뿐이다.
- 마야 순정 Ghosting 을 쓰지 않는 이유: 와이어(템플릿) 모양 · 툴 안에서의 켜고 끄기 · 경로와 한 화면 · 편집 직후 갱신을 우리가 정할 수 없다.
  우리 그리기 노드는 **씬에 저장되지 않고(doNotWrite + 저장 전 삭제) undo 큐에도 안 남는다** — 고스트도 같은 성질을 갖게 된다.
- mayapy 사전 실측 (2026-12-01, Maya 2024, 3,660 정점 스킨 실린더 · 부모 그룹 스케일 2):

| 항목 | 결과 |
|------|------|
| `MDGContext(t)` 로 `shape.outMesh` + `transform.worldMatrix[0]` 읽기 vs 실제로 시간을 옮겨 `getPoints(kWorld)` | **최대 오차 0** (6 프레임) |
| 비용 | **3.2 ms / 프레임** (3,660 정점, 스킨 계산 포함) · 사용자 현재 시간 **불변** |
| 키를 고친 직후 같은 프레임 다시 읽기 | 오차 0 (편집 뒤 낡지 않음, mayapy) |
| 위상(삼각형 7,316 · 모서리 7,260) 읽기 | 3.3 ms (메시마다 **한 번**) |
| numpy → `MPointArray` | 1.4 ms (3,660 점) |
| `MUIDrawManager.mesh(mode, position, normal=None, color=None, index=None, texcoord=None)` · `setPaintStyle(kFlat/kShaded/kStippled)` · `beginDrawInXray` | 모두 있음 |
| 템플릿 색 `cmds.displayRGBColor("template", q=True)` | mayapy 에서 **None** → G0 에서 GUI 로 확인 (§3-6) |

  재현 스크립트는 G0 에서 `tests/bench_mesh_ghost.py` 로 옮긴다(§5 G0).

---

## 1. 용어 · 이름 (충돌 주의)

- 이 문서의 **"고스트" = 메시 고스트(어니언 스킨)**.
- ⚠ 코드에는 이미 `"ghost"` 가 있다 — `draw_bridge.DATA[key]["ghost"]` = **Speed 그래프 Smooth 미리보기 중의 원래 경로(회색 점선)**
  (`draw_nodes.payload(ghost=...)`, 플러그인 `_GHOST_COLOR`). **건드리지 않는다.** 새 기능의 코드 이름은 전부 **`mesh_ghost` / `MeshGhost`** 로 한다.
  설정 키는 `ghost_` 접두사(설정에는 옛 ghost 가 없어서 충돌 없음).
- "경로" = 지금 그리는 motion path (`junMotionPath` 노드 하나당 경로 하나).
- 기존 `Mode` 줄의 **View / Edit** 는 *경로의 편집 가능 여부*다. 이번에 만드는 **Show** 는 *무엇을 그릴지*다 — 다른 개념, 다른 줄.

---

## 2. 요구 사항 · 결정

| # | 항목 | 결정 | 이유 |
|---|------|------|------|
| D1 | 무엇을 그릴지 | **Show** 라디오 3개, 탭 밖(Range 묶음 바로 아래): `Paths + Ghosts`(기본) · `Paths only` · `Ghosts only` | 요청 1. v01.28 에서 Range 를 탭 밖으로 뺀 것과 같은 이유 — 어느 탭에서든 보여야 한다 |
| D2 | 고스트 대상 메시 | 고스트 탭의 **Ghost Meshes 리스트**(Set Selected / Add / Del) **만**. ~~`From Paths`~~ 는 **넣지 않는다**(§10 사용자 답 1 - 경로와 고스트는 서로 독립) | 경로 대상은 컨트롤러 · 조인트라 메시가 아니다. 두 기능을 잇는 도우미도 두지 않는다 |
| D3 | 고스트 프레임 | 현재 프레임 기준 **Before N · After N · Step S** (기본 3 · 3 · 1), **현재 프레임은 그리지 않는다**(진짜 메시가 있다). 경로 Range 밖 프레임은 자른다(`Clip to Range`, 기본 켬) | 요청 그대로. Step 으로 넓은 구간을 적은 개수로 |
| D4 | 표시 방식 | `Style`: **Shaded**(면, 반투명, 조명) / **Wireframe**(템플릿처럼: 회색 1px 모서리, 깊이 판정) | 요청 2 |
| D5 | 색 | Shaded = **앞(과거) 파랑 계열 · 뒤(미래) 주황 계열**, 현재에서 멀수록 옅게(`Opacity` 가 가장 가까운 것, 끝은 그 1/3). Wireframe = **템플릿 회색 하나**(기본), `Tint wireframe` 켜면 Shaded 와 같은 앞/뒤 색 | 어니언 스킨 관례 + "T 레이어처럼" 은 회색 한 색이 정답 |
| D6 | 깊이 | 고스트는 **x-ray 를 쓰지 않는다**(메시처럼 다른 물체에 가려진다). 경로는 지금처럼 위에 그린다 | 템플릿 오브젝트도 깊이 판정을 한다. x-ray 안의 3D 선은 어차피 가려진다(메모 maya-vp2-xray) |
| D7 | 갱신 | **캐시 + 필요한 프레임만** 계산. 키 편집 · undo/redo · 상류 변화 = 캐시 비우고 다시. 시간 이동 = 없는 프레임만. **재생 중에는 계산 안 함 + 숨김**(`Hide while playing`, 기본 켬). 경로 드래그 · Speed 획 **중에는 갱신 안 함**, 놓으면 갱신 | 재생 · 드래그를 느리게 만들지 않는다 |
| D8 | Ghosts only 일 때 편집 | 경로가 안 보이므로 **Edit Path 를 끈다**(켜져 있으면 해제, 버튼 비활성) · 고를 것 없음(`pickable` 빈 목록) · 매니퓰레이터 안 그림. **Speed 탭 그래프는 그대로**(경로 캐시는 계속 유지) | 안 보이는 것을 끌 수 없게 |
| D9 | Paths only 일 때 비용 | 고스트 **계산 자체를 안 한다**(캐시도 비움) | 고스트를 안 쓰는 사람은 비용 0 |
| D10 | 저장 · undo | 고스트 그리기 노드도 경로 노드와 같은 규칙: API 로 만들고(undo 밖), doNotWrite, **저장 직전 삭제 · 저장 뒤 다시**. 고스트 계산은 씬을 안 바꾼다 | 툴 없이 파일이 열려야 한다 (메모 maya-time-context-traps 3) |
| D12 | **메시 일부만 고스팅** (요청 3) | 리스트 항목 = **메시 하나**(줄 하나) + 그 메시의 **페이스 부분집합**(없으면 전체). 페이스를 고르고 `Set Selected` / `Add` = 그 페이스만, 트랜스폼을 고르면 전체. 버텍스 · 엣지를 고르면 그것이 닿는 페이스로 바꾼다. 같은 메시를 다시 Add 하면 **합집합**. `Whole Mesh`(부분집합 지우기) · `Select Faces`(마야에서 그 페이스 선택 - 확인용) | 공용 TSL 은 선택을 펼쳐(`ls -fl`) **페이스마다 한 줄**을 넣는다 — 손 2,000 페이스 = 2,000 줄. 메시 단위로 묶어야 쓸 수 있다(§3-10) |
| D11 | 대상 리스트 · 설정 저장 | 메시 리스트는 **저장하지 않는다**(경로 리스트와 같음, 창을 닫으면 끝). 숫자 · 체크 설정은 기존 optionVar(`DEFAULT_SETTINGS`) | 기존 관례 |

### 2-1. 설정 키 (`path_manager.DEFAULT_SETTINGS` 에 추가)

```python
    # v01.29 메시 고스트 (mesh ghost 계획서)
    "show": "both",                 # both / paths / ghosts   (D1)
    "ghost_before": 3,              # 현재 프레임 앞 고스트 수 (0 ~ 20)
    "ghost_after": 3,               # 뒤 고스트 수 (0 ~ 20)
    "ghost_step": 1,                # 프레임 간격 (1 ~ 20)
    "ghost_clip": True,             # 경로 Range 밖 프레임은 안 그림
    "ghost_style": "shaded",        # shaded / wire            (D4)
    "ghost_opacity": 0.35,          # Shaded 의 가장 가까운 고스트 불투명도 (0.05 ~ 1.0)
    "ghost_tint_wire": False,       # Wireframe 에도 앞/뒤 색   (D5)
    "ghost_hide_playing": True,     # 재생 중 숨김              (D7)
```

`_load_settings` 는 기본값 타입으로 읽으므로(`type(default)(raw)`, bool 은 int) **int 설정은 int 기본값**, 불투명도는 float.

---

## 3. 설계

### 3-1. 새 모듈 `app/core/mesh_ghost.py` (DCC 로직 — UI 비의존)

```
GHOST_KEY = "__mesh_ghost__"        # draw_bridge.DATA 의 키 = 그리기 노드의 pathKey

def resolve_meshes(nodes) -> [MeshItem]       # 트랜스폼/셰이프 → 중간(intermediate) 아닌 mesh 셰이프들 (UUID 로 기억)
def skinned_meshes_of(joints) -> [transform]  # From Paths: 조인트 → skinCluster(influence) → outputGeometry → 트랜스폼
def ghost_frames(current, before, after, step, clip_range=None) -> ([앞 프레임], [뒤 프레임])
def bake_frames(items, frames, prime=False) -> {(uuid, frame): (N,3) numpy 월드 점}
def vertex_normals(points, tri) -> (N,3)      # numpy 면 법선 누적 → 정규화 (Shaded 조명용)
def payload(...)                              # draw_bridge 에 넣을 dict (§3-5)

class MeshItem:                     # 메시 하나
    uuid, shape(긴 이름 - 그때그때 UUID 로 다시 찾는다), transform
    tri  : MUintArray   삼각형 정점 인덱스 (MFnMesh.getTriangles 의 두 번째 값)   - 한 번
    edge : MUintArray   모서리 정점 쌍 (2*E)                                     - 한 번
    tri_np : (T,3) numpy (법선 계산용)
    topo_sig : (정점 수, 면 수)  - 바뀌면 위상을 다시 읽는다 (스무스 · 편집 대비)
    faces  : None (전체) 또는 정렬된 numpy int 배열 (페이스 부분집합, D12 · §3-10)
    used   : 부분집합이 쓰는 정점 인덱스 (정렬, 전체면 None) - 굽은 점에서 이것만 꺼내 그린다
    tri / edge 는 부분집합이면 **used 기준으로 다시 번호를 매긴 것**(compact)

class MeshGhostManager:
    def __init__(self, manager)     # PathManager 를 받아 settings · frame_range · log 를 쓴다
    items : [MeshItem]
    cache : {(uuid, frame): {"pts": (N,3), "nrm": (N,3) or None}}
    node  : 그리기 트랜스폼 이름 또는 None
    def set_meshes(nodes) / add / remove / clear
    def invalidate(prime=False)     # 캐시 전부 버림 (키 편집 · undo · 상류 변화)
    def wanted() -> (앞, 뒤)        # 지금 그려야 할 프레임
    def update(budget=None)         # 없는 프레임만 굽고 payload 를 draw_bridge 에 넣는다. 남으면 True(다음 idle 에 계속)
    def hide() / drop()             # 그리기 데이터 비우기 / 노드 삭제
```

**굽기 (`bake_frames`) — 경로 굽기와 같은 규칙** (`parent_space.py` 를 따라 쓴다):

```python
for f in frames:                                       # 프레임 바깥 루프, 메시 안쪽 루프
    ctx = om.MDGContext(ui_time(f)); prev = ctx.makeCurrent()
    try:
        for it in items:
            data = it.out_plug.asMObject()             # shape.outMesh
            fn = om.MFnMesh(data)
            pts = np.array(fn.getPoints(om.MSpace.kObject))[:, :3]   # ★ data 를 다 읽을 때까지 붙든다
            mobj = it.wm_plug.asMObject()              # transform.worldMatrix[0] (인스턴스면 해당 번호)
            m = np.array(list(om.MFnMatrixData(mobj).matrix())).reshape(4, 4)
            del fn, data, mobj
            out[(it.uuid, f)] = np.hstack([pts, ones]) @ m[:, :3] ... (행 벡터 규약, 마지막 열 버림)
    finally:
        prev.makeCurrent()
```

- ⚠ `asMObject()` 의 데이터는 **그 MObject 가 살아 있는 동안만** 유효 — 함수로 빼서 `MFnMesh` 만 돌려주면 쓰레기 값 (메모 mplug-asmobject-lifetime).
- ⚠ `cmds.currentTime(update=False)` + plug 읽기는 **낡은 값** — 쓰지 않는다 (메모 maya-time-context-traps 2).
- ⚠ **undo / redo 직후**에는 굽기 전에 다른 시간을 한 번 평가(prime) — 바로 전에 평가한 시간을 다시 읽으면 undo 전 값(메모 time-context 8, GUI 에서만 재현).
  `parent_space._prime` 과 같은 방법: 굽는 프레임 중 가장 이른 것 − 1 에서 `outMesh` · `worldMatrix` 를 한 번 읽고 버린다. `invalidate(prime=True)` 가 표시.
- 메시마다 **월드 행렬도 그 시간으로** 읽는다(트랜스폼 자체가 움직이는 메시 · 부모 스케일). 사전 실측에서 오차 0.
- 부분집합(D12)이어도 **`outMesh` 평가는 메시 전체**다(디포머가 메시 단위로 계산) — 절약되는 건 그 뒤(점 꺼내기 · 행렬 곱 · MPointArray 변환 · 그리기)뿐.
  `pts = all_pts[it.used]` 를 **행렬 곱 전에** 한다. 캐시에는 부분집합 점만 둔다.
- 메시를 못 찾거나(지워짐 · 이름 바뀜은 UUID 로 해결) 읽기가 실패하면 그 메시만 빼고 로그 `[WARN] Ghost: <name> skipped (...)` 한 번.

**위상** — `MFnMesh(dagPath)` 로 한 번 (전부 numpy, 파이썬 루프 없음):
- 삼각형: `counts, tv = fn.getTriangles()` → `tri (T,3)`, 삼각형의 페이스 = `np.repeat(np.arange(F), counts)`.
- 모서리: `pc, pv = fn.getVertices()`(페이스별 정점 수 · 평탄 정점 목록) → 페이스마다 (v[i], v[i+1]) 와 닫는 쌍 → 작은 번호가 앞으로 정렬 → `np.unique(axis=0)`.
  각 쌍의 페이스 번호도 같이 두면(`pair_face`) **부분집합 모서리 = 부분집합 페이스의 둘레 쌍만** 고르면 된다(§3-10).
  `getEdgeVertices(i)` 루프는 쓰지 않는다(모서리 수만큼 파이썬 호출). G0-a 에서 두 방법 시간을 한 번 비교해 기록.
- 위상 시그니처가 바뀌면 다시 읽고 캐시를 버린다. 부분집합이 있었으면 §3-10 규칙.

### 3-2. 프레임 고르기 (`ghost_frames`)

```
before = [current - step*k for k in 1..N_before]   (정수 프레임, current 가 소수면 round 한 기준)
after  = [current + step*k for k in 1..N_after]
clip 켬: frame_range() = (start, end) 밖은 버린다
가까운 것부터 정렬 (앞: 내림차순, 뒤: 오름차순) - 거리 k 로 불투명도 계산
```

### 3-3. 캐시 · 갱신 흐름 (`MeshGhostManager.update`)

1. `show == "paths"` 또는 메시 없음 → `hide()` 후 끝 (계산 0).
2. 재생 중이고 `ghost_hide_playing` → `hide()` 후 끝. 재생 여부 = `oma.MAnimControl.isPlaying()` (`timeChanged` 콜백 안에서 싸게).
   재생이 멈추면(`playingBack` 이벤트 또는 다음 `timeChanged` 가 재생 아님) 다시 `update`.
3. `wanted()` 프레임 중 캐시에 없는 것 = `missing`.
4. **예산 안에서만 굽는다**: 비용 추정 = `메시 정점 합 × 프레임 수`. 프레임 단위로 굽고 경과 시간이 `budget`(기본 30 ms — 경로 나눠 굽기 `process_queue` 와 같은 값) 를 넘으면 멈추고 `True`(남음) 를 돌려 **idle 에 이어서**(Watcher 의 `schedule_queue` 패턴, §3-7).
   가까운 프레임부터 굽는다 → 한 번에 다 못 해도 현재 프레임 주변부터 보인다.
5. 캐시 정리: `wanted` 에서 `±(N+20)` 프레임 밖의 항목은 버린다(메모리 상한). 메시 정점 × 프레임이 **2,000,000 점을 넘으면** 로그 경고 한 번(`[WARN] Ghost: heavy (... points) - lower Before / After or raise Step.`).
6. Shaded 면 법선 계산(캐시에 같이 둔다), payload 만들어 `draw_bridge.put(GHOST_KEY, ...)`, 그리기 노드 없으면 만든다.

**무효화 (`invalidate`) 를 부르는 곳**

| 사건 | 지금 경로 쪽 처리 | 고스트 |
|------|-------------------|--------|
| 애님 커브 편집 (그래프 에디터 · 다른 툴) | Watcher `_curves_edited` → idle `refresh_all(edited)` | `refresh_all` 끝에서 `ghost.invalidate()` + `update()` — **어느 커브든** 메시에 영향 가능(리그 전체)이라 전부 버린다 |
| undo / redo | `refresh_all(None, after_undo=True)` | `invalidate(prime=True)` + `update()` |
| 키 없는 포즈 변화 · 상류 영구 변화 | `check_live` | 영구 변화로 다시 구운 경로가 있으면 `invalidate()` |
| 경로 드래그 · Speed 획 (편집 세션) | 세션이 직접 경로 갱신, Watcher `busy` | **세션 중에는 안 건드림**, 세션 끝(`busy=False` 뒤 `refresh_all`)에서 위 1행으로 갱신 |
| 시간 이동 | `_time_changed` → `redraw` | `update()` (없는 프레임만) |
| Before/After/Step/Clip/Range 변경 | `_set` → redraw | `update()` (캐시는 그대로, 필요한 것만) |
| Style · Opacity · Tint 변경 | — | 굽지 않고 payload 만 다시 (`refresh_payload()`) |
| 메시 리스트 변경 | — | 새 메시는 위상 읽기 + 굽기, 빠진 메시는 캐시에서 제거 |
| 새 씬 · 열기 | `_scene_change` | `clear()` (리스트 · 캐시 · 노드) |

### 3-4. 그리기 노드

- **경로와 같은 `junMotionPath` 로케이터 하나**를 `pathKey = GHOST_KEY` 로 만든다(`draw_nodes.create_node(GHOST_KEY, "meshGhost")`). 새 노드 타입을 만들지 않는다 — 플러그인 등록 · 저장 처리 · 재로드 로직을 그대로 쓴다.
- `PathManager.hide_for_save` / `show_after_save` 에서 고스트 노드도 지우고 다시 만든다(`self.ghost.drop()` / `self.ghost.update()`).
- 아웃라이너 숨김 · doNotWrite · undo 밖은 `create_node` 가 이미 한다.

### 3-5. `draw_bridge.DATA[GHOST_KEY]` payload

```python
{
  "kind": "mesh_ghost",            # 플러그인이 경로 payload 와 구분
  "style": "shaded" | "wire",
  "items": [                        # 고스트 하나 = 메시 하나 x 프레임 하나 (먼 것부터 - 반투명 겹침이 덜 어색)
     {"pts": MPointArray, "nrm": MVectorArray 또는 None, "index": MUIntArray(삼각형 또는 모서리),
      "color": MColor(rgb + alpha), "frame": 12.0},
     ...
  ],
}
```

- `pts` · `nrm` 은 **payload 를 만들 때 한 번** MPointArray / MVectorArray 로 바꾼다(그릴 때마다 바꾸지 않는다 — 경로와 같은 원칙). 캐시에 MPointArray 까지 함께 둬서 Style 만 바뀔 때 다시 바꾸지 않는다.
- `index` 는 MeshItem 의 `tri` / `edge` 를 그대로 공유(복사 안 함).

### 3-6. 플러그인 `app/plugin/jun_motion_path.py` 변경 (`PLUGIN_VERSION = "2.1"`, 주석에 `2.1 = v01.29 메시 고스트`)

`addUIDrawables` 맨 앞:

```python
p = getattr(data, "payload", None)
if p and p.get("kind") == "mesh_ghost":
    self._draw_mesh_ghost(dm, p)
    return
```

```python
@staticmethod
def _draw_mesh_ghost(dm, p):
    wire = p.get("style") == "wire"
    dm.beginDrawable(omr.MUIDrawManager.kNonSelectable)
    dm.setDepthPriority(0)                      # 보통 물체와 같은 깊이 판정 (x-ray 안 씀 - D6)
    if wire:
        dm.setLineWidth(1.0); dm.setLineStyle(omr.MUIDrawManager.kSolid)
    else:
        dm.setPaintStyle(omr.MUIDrawManager.kShaded)
    for g in p["items"]:
        dm.setColor(g["color"])
        if wire:
            dm.mesh(omr.MUIDrawManager.kLines, g["pts"], None, None, g["index"])
        else:
            dm.mesh(omr.MUIDrawManager.kTriangles, g["pts"], g["nrm"], None, g["index"])
    dm.setPaintStyle(omr.MUIDrawManager.kFlat)
    dm.endDrawable()
```

- 예외는 잡아서 경로 그리기를 막지 않는다(지금 `_draw_lines` 처럼).
- **템플릿 회색**: 툴 쪽(`mesh_ghost.template_color()`)에서 정한다 — `cmds.displayRGBColor("template", q=True)` 가 값을 주면 그것, 아니면(mayapy · 실패) 상수 `(0.47, 0.47, 0.47)`. G0 에서 GUI 반환값과 실제 T 레이어 와이어 색을 나란히 비교해 상수를 고친다. 와이어 alpha = 1.0.
- Shaded 색: 앞 `(0.35, 0.60, 1.00)`, 뒤 `(1.00, 0.60, 0.25)`, alpha = `opacity × (1 − (k−1)/N × 2/3)` (k = 1 이 가장 가까움, 끝은 1/3). 색은 상수로 `mesh_ghost.py` 맨 위.

### 3-7. Watcher · PathManager 연결

- `PathManager.__init__`: `self.ghost = mesh_ghost.MeshGhostManager(self)`.
- `PathManager.redraw()` 끝(뷰 refresh 전): `self.ghost.update(budget=...)` → 남았으면 `self.request_idle()`(이미 있는 idle 예약) — idle 처리 `Watcher.run_queue` 에서 `manager.process_queue()` 다음에 `manager.ghost.update(budget)` 도 부르고, 남았으면 다시 예약.
- `PathManager.redraw()` 의 경로 payload: `show == "ghosts"` 면 경로마다 `draw_bridge.put(key, {})`(빈 payload = 아무것도 안 그림, 노드는 유지) 하고 `GIZMO` 비우기.
- `pickable()` · `pickable_frames()`: `show == "ghosts"` 면 `[]`.
- `refresh_all` 끝 · `check_live` 의 영구 변화 분기 · undo 경로에 §3-3 표대로 `invalidate`.
- `Watcher._time_changed`: 지금처럼 `redraw` (그 안에서 `ghost.update`). 재생 중 숨김은 `update` 가 판단.
- `clear()` (경로 전부 지움) 는 고스트를 지우지 않는다 — 고스트 리스트는 따로다. 창을 닫을 때(`closeEvent` 정리)와 새 씬에서 `ghost.clear()`.

### 3-8. UI (`app/ui/main_window.py`)

**(1) Show 줄 — 탭 밖, Range 묶음 바로 아래** (`root.addWidget(self._build_range_group())` 다음 줄)

```
Show  (o) Paths + Ghosts  ( ) Paths only  ( ) Ghosts only
```
- `QButtonGroup` 라디오 3개, `rangeMode` 와 같은 방식으로 `property("show")` = both / paths / ghosts. `_set("show", v)`.
- 툴팁: `"What to draw in the viewport. Ghosts only hides the paths (Edit Path is turned off)."`
- `ghosts` 로 바꾸면: 편집 컨텍스트가 켜져 있으면 `set_edit_mode(False)`, Edit Path 버튼 `setEnabled(False)` + 툴팁 `"Paths are hidden (Show: Ghosts only)."`. 다른 값이면 다시 켠다.

**(2) 새 탭 `Ghost`** (Path · Speed 다음, 세 번째) — `self.tabs.addTab(self._build_ghost_tab(), "Ghost")`, 탭 툴팁 `"Ghost meshes before / after the current frame."`

```
┌ Ghost Meshes ─ (GhostMeshList: Set Selected / Add / Del) ┐   [From Paths]
│ body            (툴팁: 1,240 of 7,316 faces)            │
└──────────────────────────────────────────────────────────┘
Faces    [Whole Mesh] [Select Faces]      body: 1,240 of 7,316 faces     (§3-10)
Frames   Before [ 3 ]  After [ 3 ]  Step [ 1 ]   [x] Clip to Range
Style    (o) Shaded  ( ) Wireframe (template)
         Opacity [=====|-----] 0.35          (Shaded 일 때만 켜짐)
         [ ] Tint wireframe                  (Wireframe 일 때만 켜짐)
[x] Hide while playing
<상태 글: "6 ghost(s) on 1 mesh - 22,0xx points" / "Computing 3 / 6 ..." >
```

- 리스트: `GhostMeshList(title="Ghost Meshes", select_label="Set Selected", show_order=False, show_sort=False, list_hint_height=80, log_callback=self.log)` — 경로 리스트와 같은 공용 위젯의 하위 클래스(§3-10, 페이스를 메시 한 줄로). 모델 `rowsInserted/rowsRemoved/modelReset` → `self.manager.ghost.set_meshes(tsl.get_all_nodes())`. mesh 가 아닌 것을 넣으면 로그 `[WARN] Ghost: <name> has no mesh - skipped.`
- `From Paths`: 경로 대상 중 조인트(와 그 하위 조인트는 안 감 — 대상 조인트 자체)만 모아 `skinned_meshes_of` → 리스트에 추가. 없으면 `[Info] Ghost: no skinned mesh found for the path joints. Add meshes with Set Selected.`
- 숫자: `QSpinBox` (Before/After 0~20, Step 1~20), `valueChanged` → `_set(...)`. **슬라이더는 `JUN_mod_sliderStyle_qt_v01(self)` 공용 스타일**(메모 feedback-sliders-use-shared-style) — Opacity 는 0.05~1.00 을 5~100 정수 슬라이더로.
- 상태 글: `MeshGhostManager.status()` 문자열을 redraw 리스너에서 갱신.
- 탭 높이: `JUN_mod_tabFit_qt_v01(self, self.tabs)` 가 이미 있으니 탭만 추가하면 맞춰진다 (메모 framework-tabfit-widget).
- UI · 로그 문자열은 **영어**.

### 3-9. 파일 · 변경 목록

| 파일 | 변경 |
|------|------|
| `app/core/mesh_ghost.py` | **신규** — §3-1 ~ 3-3, 3-5, 색 상수, `template_color()` |
| `app/core/path_manager.py` | 설정 키(§2-1), Show: Ghosts only 면 경로 payload 빈 dict · `pickable*` 빈 목록 · 기즈모 없음, `clear()` 가 고스트를 남김 (**고스트 호출 없음 - §10**) |
| ~~`app/core/watcher.py`~~ → `app/core/ghost_watcher.py` | **신규** 고스트 전용 감시 (§10). 경로 Watcher 는 고치지 않는다 |
| `app/core/draw_nodes.py` | `delete_all(keep=())` — 경로 정리가 고스트 노드를 남긴다 |
| `app/plugin/jun_motion_path.py` | `_draw_mesh_ghost`, `PLUGIN_VERSION = "2.1"` — **플러그인 파일을 고치면 버전 필수**(옛 플러그인이 남아 안 그려진다, 메모 maya-loaded-plugin-stays-stale) |
| `app/core/draw_bridge.py` | 독스트링에 `GHOST_KEY` payload 설명(§3-5) 추가 — 코드는 그대로 |
| `app/ui/main_window.py` | Show 줄, Ghost 탭(Faces 줄 포함), Edit Path 비활성 처리, 닫을 때 `ghost.clear()` |
| `app/ui/ghost_mesh_list.py` | **신규** — `GhostMeshList`(공용 TSL 하위 클래스, 페이스를 메시 한 줄로 묶기, §3-10) |
| `app/config/version.py` | `01.29` 항목, `VERSION = "01.29"` |
| `tests/bench_mesh_ghost.py` | **신규** G0 (§5) |
| `tests/test_mesh_ghost.py` | **신규** 코어 시험 (§6) |
| `tests/test_mesh_ghost_ui.py` | **신규** 오프스크린 UI 시험 (§6) |
| `tests/g0_ghost_gui_probe.py` | **신규** GUI 눈 확인 스크립트 (§5 G0-b) |
| `docs/A00630_MotionPathEditor.md` | 화면 그림 · 사용법 `Ghost` · Show · 시험 표 · 버전 줄 |
| `JUN_All/docs/WORKLOG.md` · 메모 `wip-a00630-motion-path.md` | 끝나고 |

### 3-10. 메시 일부만 고스팅 — 페이스 부분집합 (D12, 요청 3)

**리스트 위젯** — 공용 TSL 은 고치지 않는다. A00630 안에 얇은 하위 클래스 `app/ui/ghost_mesh_list.py`:

```python
class GhostMeshList(JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01):
    """Set Selected / Add 가 페이스를 펼치지 않고 메시 한 줄로 넣는다. 고른 페이스는 picked 에 남긴다."""
    def _maya_selection(self):
        self.picked = mesh_ghost.faces_from_selection()            # {mesh_uuid: set(face) 또는 None(전체)}
        return [mesh_ghost.transform_of(u) for u in self.picked]   # 메시 트랜스폼 이름 (중복 없음)

    def _on_select(self):
        self.last_action = "set"
        super()._on_select()

    def _on_add(self):
        self.last_action = "add"
        super()._on_add()
```

- **인자 없는 `super()`** 만 (메모 reload-stale-instance-super).
- 공용 위젯의 `_maya_selection` 은 비공개 메서드다 → 덮어쓴다는 사실을 클래스 독스트링 + 툴 문서에 적고,
  `test_mesh_ghost_ui.py` U9 가 이 경로를 지나가게 해 공용 위젯이 바뀌면 바로 깨지게 한다.
- 창은 리스트 모델 신호(`rowsInserted/rowsRemoved/modelReset`)에서 `picked` · `last_action` 을 읽어 매니저에 넘긴다:
  `set` → `ghost.set_meshes(nodes, faces=picked)`(교체), `add` → `ghost.add_meshes(nodes, faces=picked)`(합집합).
  `Del` 은 `rowsRemoved` → 리스트에 남은 메시만 유지. 처리 뒤 `picked = {}`.

**`faces_from_selection()`** (`mesh_ghost.py`, 씬 변경 없음, 펼치지 않음):

```
sel = om.MGlobal.getActiveSelectionList()
for i in range(sel.length()):
    dag, comp = sel.getComponent(i)            # 컴포넌트 없으면 comp.isNull()
    shape = 메시 셰이프로 (트랜스폼이면 그 아래 중간이 아닌 mesh 셰이프 - 여럿이면 각각)
    comp 없음                → None (전체) - 같은 메시에 부분집합이 있어도 전체가 이긴다
    kMeshPolygonComponent    → MFnSingleIndexedComponent(comp).getElements()
    kMeshVertComponent / kMeshEdgeComponent → 닿는 페이스 (MItMeshVertex / MItMeshEdge .getConnectedFaces)
    그 밖 (UV 등)            → 무시 + 경고 한 번
메시가 아닌 것은 건너뛰고 경고 ([WARN] Ghost: <name> has no mesh - skipped.)
```

- 한 메시가 선택 목록에 여러 번(범위 여러 개) 나오면 합친다.

**부분집합 위상 (`MeshItem.apply_faces`)**

```
keep_tri  = np.isin(tri_face, faces)                  # 삼각형의 페이스가 부분집합에 있나
tri_sub   = tri[keep_tri]
edge_sub  = np.unique(pairs[np.isin(pair_face, faces)], axis=0)   # 부분집합 페이스의 둘레 쌍
used      = np.unique(np.concatenate([tri_sub.ravel(), edge_sub.ravel()]))
remap     = np.full(nV, -1); remap[used] = np.arange(len(used))
tri, edge = remap[tri_sub], remap[edge_sub]           # compact 번호 → MUintArray
```

- 법선(Shaded)은 부분집합 삼각형으로만 계산 — 잘린 가장자리는 열린 면으로 보인다(의도).
- Wireframe 은 부분집합 페이스의 모서리만 — 잘린 경계 모서리도 그린다.
- 페이스 인덱스가 메시 면 수 이상이면(위상 바뀜) **부분집합을 지우고 전체로** + 로그
  `[WARN] Ghost: <mesh> topology changed - face subset cleared (whole mesh).`

**UI (Ghost 탭 리스트 아래 한 줄)**

```
Faces  [Whole Mesh] [Select Faces]     body: 1,240 of 7,316 faces
```

- 리스트에서 고른 항목(없으면 전부)에 적용. `Whole Mesh` = 부분집합 지움, `Select Faces` = 마야에서 그 페이스 선택(전체면 트랜스폼 선택).
  `cmds.select` 라 undo 항목 하나가 생긴다(마야에서 직접 고르는 것과 같음, 허용).
- 리스트 항목 텍스트는 노드 이름 그대로(TSL 이 UUID 로 관리), **툴팁**과 오른쪽 상태 글에 `N of M faces` / `whole mesh`.
- 리스트 툴팁: `"Select faces (or vertices / edges) to ghost only that part of the mesh."`

---

## 4. 위험과 대응

| 위험 | 대응 |
|------|------|
| 무거운 캐릭터(정점 10만+, 리그 무거움)에서 프레임당 수십 ms | 가까운 프레임부터 · 30 ms 예산으로 idle 나눠 굽기 · 캐시 · 재생 중 안 함 · 경고 로그. G0 에서 실제 씬(아래)으로 잰 값을 §7 에 |
| 반투명 Shaded 고스트가 서로 겹칠 때 그리는 순서가 어색 | 먼 것부터 그린다(§3-5). 완벽한 정렬은 하지 않는다 — G0 에서 보고 문제면 `Opacity` 기본을 낮춘다 |
| `MUIDrawManager` 의 alpha 가 실제로 반투명이 되는지 · `kShaded` 조명이 보기 좋은지 | **G0-b GUI 확인 1순위.** 안 되면: Shaded = `kStippled`(점무늬) 또는 `kFlat` + alpha 로 대체, 결과를 이 문서에 |
| 깊이 판정 선(Wireframe)이 실제 메시와 같은 깊이라 겹치는 부분이 깜빡임(z-fighting) | 고스트는 다른 프레임 = 다른 위치라 대부분 문제 없음. 정지 구간(움직임 없음)에선 겹친다 → `setDepthPriority` 를 1~2 로 올려 보고 G0-b 에서 결정 |
| undo 직후 낡은 값 (메모 time-context 8) | `invalidate(prime=True)` 경로 — 경로 굽기와 같은 prime. GUI 에서만 재현되므로 G0-b 에 시험 절차 포함 |
| 다른 컨트롤러(경로 대상 아님) 키 편집 때도 고스트가 갱신돼야 함 | 고스트는 **모든 애님 커브 편집**에 무효화(§3-3). Watcher 는 이미 모든 커브 편집 콜백을 받는다(`addAnimCurveEditedCallback`) — 경로 대상과 무관하게 `refresh_all` 이 불리는지 확인, 안 불리면 Watcher 에 "고스트만 갱신" 분기 추가 |
| 그래프 에디터에서 키를 **끄는 동안**은 마야가 커브 편집을 알리지 않음(놓을 때만, v01.27 메모) | 끄는 동안 고스트는 낡은 채로 둔다(놓으면 갱신). v01.27 의 커브 패스(`curve_pass`)가 바뀐 경로를 찾으면 그때 `invalidate` — 무거우면 끄는 동안은 안 하고 놓을 때만 |
| 블렌드셰이프 · 디포머 위상 변화(스무스 미리보기 3 키 등) | `outMesh` 는 스무스 미리보기와 무관(디스플레이만). 위상 시그니처가 바뀌면 다시 읽기 |
| 레퍼런스 · 인스턴스 메시 | 읽기만 하므로 레퍼런스 무관. 인스턴스는 `worldMatrix[i]` 중 리스트에 넣은 경로의 인스턴스 번호(`MDagPath.instanceNumber()`) |
| 페이스 수천 개 선택 → 리스트 · 처리 느림 | 펼치지 않는다(`getComponent` + `getElements` 한 번, §3-10). 리스트는 메시 한 줄 |
| 공용 TSL 비공개 메서드 `_maya_selection` 덮어쓰기 | 하위 클래스 한 곳에서만, UI 시험(U9)이 그 경로를 지나가게 — 공용 위젯이 바뀌면 시험이 깨진다 |
| 고스트 노드가 파일에 남아 `requires` 줄 | 경로 노드와 같은 저장 전 삭제(§3-4) + 시험 |

---

## 5. 단계

### G0 — 실측 (먼저, 결과를 §7 에 적는다)

**G0-a mayapy — `tests/bench_mesh_ghost.py`**
1. 사전 실측(§0) 재현: 스킨 메시 · 부모 스케일 · 트랜스폼 자체 애니 · 블렌드셰이프 하나를 섞은 씬에서 `bake_frames` vs 시간 이동 정답, 오차 < 1e-6.
2. 실제 씬 비용: `C:\JUN\A000010_PortFolio\A000020_Vivian\A000030_ANI\0020_vivian_attack_0110.mb`(live upstream 계획서에서 쓴 씬) 의
   캐릭터 메시 전부(없으면 가장 큰 스킨 메시 3개) — 메시별 정점 수, **프레임당 ms**, 위상 읽기 ms, 모서리 모으기 두 방법 비교(§3-1), MPointArray/MVectorArray 변환 ms, 법선 계산 ms.
3. 현재 시간 · 선택 · undo 큐 맨 위가 그대로인지.

**G0-b GUI — `tests/g0_ghost_gui_probe.py`** (마야 창의 Script Editor 에서 실행, 사용자에게 보고받음)
1. Shaded: alpha 0.35 반투명이 되는가 · 조명이 보이는가 · 실제 메시 뒤 · 앞 가림이 자연스러운가.
2. Wireframe: 같은 메시를 Display Layer `T` 로 둔 복제본 옆에 그려 **색 · 굵기 비교** → `template_color()` 상수 확정. `cmds.displayRGBColor("template", q=True)` GUI 반환값 기록.
3. 정지 구간 겹침 깜빡임(§4) — depthPriority 0 / 1 / 2 비교.
4. 무거운 씬에서 스크럽(시간 슬라이더 끌기) 체감, 재생 중 숨김.
5. undo 직후 고스트가 맞는지 (키 편집 → Ctrl+Z → 고스트가 원래 자세로 돌아오는가).

### G1 — 코어 (`mesh_ghost.py` + 페이스 부분집합 §3-10 + PathManager/Watcher 연결) + `tests/test_mesh_ghost.py`
### G2 — 플러그인 그리기 (`_draw_mesh_ghost`, PLUGIN_VERSION 2.1) + `test_plugin_reload.py` 에 2.1 반영
### G3 — UI (Show 줄 · Ghost 탭 · `GhostMeshList` · Faces 줄 · Edit Path 비활성) + `tests/test_mesh_ghost_ui.py`
### G4 — 문서 · 버전 v01.29 · WORKLOG · 메모, 기존 시험 전부 재실행
### G5 — 사용자 GUI 확인 → 결과 §7, 고칠 것 있으면 v01.30

G1~G4 를 한 버전(v01.29)으로 낸다. 단계마다 §8 진행표를 갱신한다.

---

## 6. 시험 (mayapy, `mayapy -u`, 기존 `tests/_common.py` 의 `check` · `finish` 사용)

### `tests/test_mesh_ghost.py`

| # | 확인 |
|---|------|
| M1 | `ghost_frames(10, 3, 3, 1)` = 앞 [9, 8, 7] · 뒤 [11, 12, 13] · 현재 10 없음 / step 2 = [8, 6, 4] · [12, 14, 16] / clip (1, 12) → 뒤 [11, 12] |
| M2 | 스킨 메시 + 부모 스케일 2 + 루트 이동: `bake_frames` 의 점 = 시간을 옮겨 읽은 월드 점 (오차 < 1e-6), 6 프레임 |
| M3 | 트랜스폼 자체에 키(메시 트랜스폼 이동 · 회전) — 월드 행렬도 그 시간 값 |
| M4 | 블렌드셰이프 가중치 키 — 고스트에 반영 |
| M5 | 굽기 전후 현재 시간 · 선택 · `undoInfo -q -undoName` 불변, 새 undo 항목 없음 |
| M6 | 캐시: 시간을 1 프레임 옮긴 뒤 `update` 가 **새 프레임 하나만** 굽는다 (굽기 횟수 카운터) |
| M7 | 키 편집(`keyframe -e`, Watcher 가 refresh_all 부름) 뒤 그 프레임 고스트가 새 값 |
| M8 | undo 뒤 고스트 = 편집 전 값 (`invalidate(prime=True)` 경로가 돈다) |
| M9 | 경로 대상이 **아닌** 컨트롤러 키 편집에도 고스트 갱신 |
| M10 | `show = "paths"` → 굽기 0 회 · `DATA[GHOST_KEY]` 없음 / `"ghosts"` → 경로 payload 빈 dict · `pickable() == []` · `pickable_frames() == []` · `GIZMO` 빔 |
| M11 | payload: Shaded = `kind/style/items`, items 수 = 메시 × 프레임, alpha 가 가까운 것 > 먼 것, 앞 색 ≠ 뒤 색 / Wire = 모든 색이 템플릿 회색(tint 끔), tint 켜면 앞/뒤 색 |
| M12 | 예산: budget 1 ms 로 `update` → `True`(남음), 반복하면 다 채워짐 · 가까운 프레임이 먼저 |
| M13 | 저장: `hide_for_save` 뒤 씬에 `junMotionPath` 노드 0 · 파일에 `requires` 플러그인 줄 없음, `show_after_save` 뒤 고스트 노드 다시 |
| M14 | 메시 삭제 · 이름 바꿈 — 이름 바꿈은 UUID 로 계속, 삭제는 경고 한 번 + 빠짐, 예외 없음 |
| M15 | `From Paths`: 경로 대상 조인트 → 스킨된 메시 트랜스폼 찾음 / 조인트 아닌 대상만이면 빈 목록 |
| M16 | 위상 바뀜(`polySmooth` 로 정점 수 변경) → 위상 다시 읽고 캐시 버림, 예외 없음 |
| M17 | 재생 중 숨김: `MAnimControl.isPlaying` 을 가짜로 True → `update` 가 굽지 않고 payload 지움 |
| M18 | 부분집합: 실린더 위쪽 페이스 범위만 → payload 점 수 = 그 페이스들의 정점 수, 삼각형 수 = 그 페이스들의 삼각형 수, 인덱스 전부 < 점 수 |
| M19 | 부분집합 점 = 전체 굽기의 같은 정점 (오차 0) — remap 이 맞다 |
| M20 | 부분집합 Wire 모서리 = 그 페이스들의 모서리 집합(경계 포함)과 같음 (`polyListComponentConversion -fromFace -toEdge` 정답과 비교) |
| M21 | `faces_from_selection`: 트랜스폼 = None(전체) · 페이스 범위 여러 개 = 합집합 · 정점 선택 = 닿는 페이스 · 같은 메시 트랜스폼+페이스 = 전체 · 메시 아님 = 건너뜀. 선택 · undo 큐 불변 |
| M22 | 위상 바뀜(`polySmooth`) + 부분집합 → 경고 한 번, 전체로 돌아감, 예외 없음 |
| M23 | 모서리 모으기(numpy `getVertices` 방법) = `getEdgeVertices` 루프 결과와 같은 집합 (전체 메시) |

### `tests/test_mesh_ghost_ui.py` (오프스크린 PySide2, `test_ui.py` 처럼)

| # | 확인 |
|---|------|
| U1 | Show 라디오 3개가 **탭 밖**(`not win.tabs.isAncestorOf(...)`), 기본 Paths + Ghosts |
| U2 | Ghost 탭 존재(세 번째), 리스트 · Before/After/Step · Clip · Style · Opacity · Tint · Hide while playing |
| U3 | 설정 optionVar 저장 · 다시 열면 복원 (show, before, after, step, style, opacity …) |
| U4 | Ghosts only → Edit Path 꺼지고 비활성, 다시 Paths + Ghosts → 활성 |
| U5 | Style Shaded ↔ Wire 에 따라 Opacity / Tint 활성 전환, 굽기 횟수 늘지 않음(payload 만) |
| U6 | 메시가 아닌 것 Set Selected → 경고 로그, 리스트엔 남아도 고스트 0 |
| U7 | From Paths 버튼 → 리스트에 스킨 메시 |
| U8 | 창 닫기 → 고스트 노드 · DATA 정리 |
| U9 | 페이스를 고르고 `Set Selected` → 리스트 **한 줄**(메시), 매니저 부분집합 = 그 페이스 / 다른 페이스 고르고 `Add` → 합집합, 줄 수 그대로 |
| U10 | `Whole Mesh` → 부분집합 None, 상태 글 `whole mesh` / `Select Faces` → 마야 선택 = 그 페이스 |
| U11 | 2,000 페이스 선택 `Set Selected` 가 1 초 안 (펼치지 않음 확인) |

기존 시험 전부 다시: 특히 `test_ui.py`(58) · `test_speed_graph_ui.py`(60) · `test_plugin_reload.py` · `test_watcher.py` · `test_view_mode.py` · `test_progressive.py`.

**결과 보고 때 "mayapy 확인 / GUI 미확인" 을 나눠 쓴다** — 반투명 · 조명 · 템플릿 색 · 깜빡임은 headless 로 못 본다.

---

## 7. 결과 기록 (단계가 끝날 때마다 채운다)

| 단계 | 날짜 | 결과 |
|------|------|------|
| 사전 실측 | 2026-12-01 | §0 표 (mayapy, 3,660 정점 스킨 실린더): 오차 0 · 3.2 ms/프레임 · 시간 불변 · 템플릿 색 질의 None |
| G0-a | 2026-12-01 | `tests/bench_mesh_ghost.py` + Vivian 씬(`0020_vivian_attack_0110.mb`, mayapy · EM off): 본체 31,701 정점 · 우산 8,255 · 1,810 — **한 프레임 문맥에서 셋 = 236 ms/프레임**(따로면 203 · 43 · 153 - 리그 평가가 거의 전부, 메시 크기와 무관). 처음 6 고스트 2.0 초(idle 나눠 굽기), 1 프레임 이동 0.66 초(새 2 프레임), 캐시만 다시 그리기 0 ms. MPointArray 변환 45 ms(31k), 법선 10 ms, 위상 65 ms(한 번 - `np.unique(axis=0)` 116 ms 를 1 차원 키로). → **스크럽 중엔 굽지 않음(SETTLE 0.25 초)** 추가. 부분 고스트는 그리기 · 변환만 줄고 리그 평가는 그대로 |
| G0-b | 2026-12-01 | 사용자 GUI 확인: "다 잘 된다" (`tests/g0_ghost_gui_probe.py` 항목 전부) |
| G1 | 2026-12-01 | `mesh_ghost.py` · `ghost_watcher.py` (경로와 독립 §10), `test_mesh_ghost.py` 41/41 |
| G2 | 2026-12-01 | 플러그인 2.1 `_draw_mesh_ghost`, `test_plugin_reload` 12/12 |
| G3 | 2026-12-01 | Show 줄 · Ghost 탭 · `GhostMeshList`, `test_mesh_ghost_ui.py` 18/18 |
| G4 | 2026-12-01 | v01.29, 문서 · WORKLOG · 메모, 기존 A00630 시험 전부 통과(`test_speed_graph_ui` 탭 기대값만 Ghost 추가) |
| G5 | 2026-12-01 | 사용자 GUI 확인 OK - 고칠 것 없음 |

---

## 8. 작업 재개 — 진행표

원칙: 단계를 끝낼 때마다 이 표를 갱신하고 **로컬 커밋**한다(푸시는 그 턴에 요청이 있을 때만). 중간에 끊겨도 이 표 + `git log` 로 이어 간다.

| 단계 | 상태 | 커밋 | 메모 |
|------|------|------|------|
| 계획서 | 완료 | | 이 문서 |
| G0-a | 완료 | | §7 |
| G0-b | 완료 (사용자 GUI OK) | | |
| G1 | 완료 | v01.29 커밋 | |
| G2 | 완료 | v01.29 커밋 | |
| G3 | 완료 | v01.29 커밋 | |
| G4 | 완료 | v01.29 커밋 | |
| G5 | 완료 (사용자 GUI OK) | | |

---

## 10. 사용자 답 (2026-12-01) 과 반영

| # | 답 | 반영 |
|---|----|------|
| 1 | "From Path 를 돕는 방식이라기보다 **패스와 메시 고스팅은 서로 독립**이어야 한다. 서로의 기능 때문에 **서로의 성능에 영향**을 미치지 않았으면" | ① `From Paths` 버튼 없음(D2). ② **고스트 전용 감시 `app/core/ghost_watcher.py`** — 경로 `Watcher` 와 콜백 · idle 예약이 따로(§3-7 의 "PathManager 에 연결" 은 **하지 않았다**). 경로 `refresh_all` · `redraw` · `check_live` 는 고스트를 부르지 않고, 고스트 갱신도 경로를 부르지 않는다. ③ `PathManager.clear()` 의 `draw_nodes.delete_all()` 이 고스트 노드 · 데이터까지 지우던 것 → `delete_all(keep=(GHOST_KEY,))`. ④ 같이 보는 것은 **설정 dict(읽기)** · **Range(Clip 용 `frame_range`, 읽기)** · 경로 편집 세션의 `busy`(읽기 - 드래그 중 고스트 굽기를 미뤄 **드래그를 느리게 하지 않게**) 뿐. 시험: 경로 다시 굽기 = 고스트 굽기 0 · 경로 정리 뒤 고스트 노드 · 데이터 유지 |
| 2~5 | 계획대로 | 기본 3 · 3 · 1, 앞 파랑 / 뒤 주황, Ghost 탭, 페이스 지정 방식 그대로 |

### 10-1. 구현하며 정한 것 (계획과 다른 점)

- **고스트 갱신 신호** (`ghost_watcher.py`): 커브 편집 · undo/redo(+ prime, idle 두 번 미룸) · **`DragRelease`**(뷰포트에서 키 없는 컨트롤러를 옮기고 놓을 때도 다시) · `timeChanged`(있는 프레임은 바로, 없는 것만 idle) · 재생 조건 `playingBack`(GUI 전용 - mayapy 목록엔 없어 실패해도 건너뜀) · 저장 전후.
  채널 박스에 키 없는 값을 쳐 넣는 변화는 못 잡는다 → Ghost 탭 **`Refresh`** 버튼.
- `GhostMeshList` 는 Set Selected / Add 직후 **콜백 `on_picked`** 로 넘긴다 — 이미 있는 메시를 Add 하면 공용 위젯이 줄을 늘리지 않아 모델 신호가 오지 않는다. `Del` 만 `rowsRemoved` 신호.
- 시험 씬 함정: `skinCluster(j0, mesh, tsb=True)` 는 **j0 하나만** 영향으로 묶는다(toSelectedBones) — 자식 조인트 키를 바꿔도 메시가 안 움직여 undo 시험이 헛돌았다. 조인트를 모두 넘긴다.

### 10-2. 시험 결과 (mayapy 2024)

- `tests/test_mesh_ghost.py` **41/41** — 정답 대비 오차 0(스킨 · 부모 스케일 · 트랜스폼 애니 · 블렌드셰이프), 경로 대상 아닌 컨트롤러 키 편집 · undo 따라감, 캐시(1 프레임 이동 = 새 프레임만), Show 3 모드, **독립성 2건**, 색 · 투명도, 예산 나눠 굽기, 저장 파일에 노드 · requires 없음, 이름 바꿈 · 삭제, 부분집합 점 · 삼각형 · 모서리(경계 포함) 정답 비교, 선택 → 페이스(범위 합집합 · 버텍스 → 페이스 · 오브젝트 이김 · 메시 아님), numpy 모서리 = `getEdgeVertices`, 위상 바뀜 경고, 재생 중 숨김, 6,000 페이스 선택 0.5 ms.
- `tests/test_mesh_ghost_ui.py` **18/18** — Show 탭 밖 · Ghost 탭 · 페이스 Set Selected = 한 줄 · Add 합집합 · Whole Mesh · Select Faces · 메시 아님 경고 · Ghosts only 에서 Edit Path 막힘 / 복귀 · Paths only 고스트 없음 · Wireframe 은 굽지 않음 · 설정 저장 · 복원 · 닫으면 정리.
- **GUI 미확인**: 반투명 · 조명 · 템플릿 회색 · 깊이(가림) · 깜빡임 · 무거운 씬 체감 → `tests/g0_ghost_gui_probe.py`.

## 9. 사용자에게 확인할 것 (답이 없으면 §2 기본값으로 진행)

1. **고스트 대상 메시 고르기**: 리스트에 직접 넣기 + `From Paths` 도우미 (D2) 로 괜찮은가? (자동으로만 고르는 방식은 넣지 않는다)
2. **기본 개수**: 앞 3 · 뒤 3 · 간격 1 (D3) — 더 넓게(예: 5 · 5 · 2) 원하면 기본값을 바꾼다.
3. **Shaded 색**: 앞 파랑 · 뒤 주황, 멀수록 옅게 (D5) — 한 색(회색)을 원하면 바꾼다.
4. **Ghost 설정 위치**: 새 `Ghost` 탭 (§3-8) + Show 줄만 탭 밖. 탭 대신 Path 탭 안 묶음을 원하면 바꾼다.
5. **부분 고스트 지정 방식**: 페이스를 골라 Set Selected / Add (버텍스 · 엣지는 닿는 페이스로), 메시당 한 줄 + `Whole Mesh` · `Select Faces` (D12 · §3-10). 경계를 한 칸 넓혀 보여 주는 옵션이 필요하면 말해 달라.
6. (선택, 이번 범위 밖) mGear Blocking Ghosts 처럼 **키 프레임마다 고스트** 모드 — 필요하면 다음 버전에 `Frames: Around current / Keys` 로 추가.
