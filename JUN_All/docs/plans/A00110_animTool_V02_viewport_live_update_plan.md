# A00110_animTool_V02 — 그래프 에디터 편집이 뷰포트에 실시간 반영 안 되는 문제: 진단 + Force Refresh 확장 계획서

- 작성: 2026-11-30 (현재 V02 = v02.64) → 구현 버전 **v02.65** (F1) / **v02.66** (F3, 필요 시)
- 상태: **F1 v02.65 구현 완료 (2026-11-30)** — `tests/test_fix_viewport.py` 35/35(mayapy, EM off/serial/parallel). **GUI 확인(F2) 대기.**
  원인은 아직 **확정 안 됨**(재현 · 실측 전). 아래 후보 · 순서는 추정이다.
  - 구현 중 정한 것: R6 은 같은 프레임 재설정 대신 **옆 프레임(+1) 갔다 돌아오기**(MAnimControl). A00630 v01.22 에서
    "바로 전에 평가된 시간을 다시 읽으면 낡고, 다른 시간을 한 번 평가하면 풀림"(GUI 실측)과 같은 방향.
  - 전 단계를 `undoInfo -stateWithoutFlush false` 로 감싼다 — 시험 V12: 복구 뒤 Ctrl+Z 가 사용자의 직전 편집을 되돌린다.
  - 진단 로그 4줄 + 결과 줄. mayapy 에서는 `refresh -q -suspend` · `ogs -q -pause` 가 None → 로그에 `unknown`.
- 이 문서만 보고 구현할 수 있도록 결정 사항 · 파일 위치 · 로직 · 검증을 모두 적는다.

---

## 1. 증상 (사용자 보고)

1. 평소엔 그래프 에디터에서 커브(키)를 끌면 **그 프레임에서 바로** 뷰포트의 컨트롤러가 따라 움직인다.
2. A00110 을 쓰다 보면 **어느 순간부터** 커브를 끌어도 뷰포트가 그대로다.
3. **다른 프레임으로 갔다가 돌아오면** 수정 결과가 보인다 (= 데이터는 맞게 바뀌었고, *그 프레임에서의 재평가 · 재그리기*만 빠진다).
4. 하단 **Force Refresh (Unfreeze Viewport)** 를 눌러도 실시간 반영이 돌아오지 않는다.

## 2. 지금 Force Refresh 가 하는 일과, 안 듣는 이유

`Framework/core/maya_refresh.py`

```python
def force_refresh():
    cmds.refresh(suspend=False)
    cmds.refresh()
```

- v01.16 에서 생긴 버튼. 그때 원인은 **`refresh(suspend=True)` 누수**(베이크 finally 순서 버그)였고, 이 함수는 그 한 가지만 푼다.
- 이번 증상에서는 눌러도 안 풀린다 → **suspend 가 아닌 다른 전역 상태**가 원인일 가능성이 크다.
  `cmds.refresh()` 는 "지금 한 번 그리기" 일 뿐이고, 그 뒤 **커브 편집 → 컨트롤러 재평가** 로 이어지는 더티 전파 경로는 건드리지 않는다.
- 3번(프레임 이동이 고친다)이 중요한 단서다. 프레임 이동은 시간에 걸린 노드 전체를 **강제로 재평가**하지만, 같은 프레임에서의 커브 편집은
  **animCurve → (blend) → 컨트롤러 → 뷰포트** 로 *더티 신호가 전파돼야만* 다시 그려진다. 즉 "전파가 어딘가에서 끊긴 상태" 로 본다.

## 3. 원인 후보 (추정, 가능성 높은 순)

| # | 후보 | 왜 A00110 뒤에 생길 수 있나 (추정) | 진단 질의 | 복구 |
|---|------|-----------------------------------|-----------|------|
| C1 | **Evaluation Manager(Parallel/Serial) 그래프가 낡음** — EM 은 미리 만든 평가 그래프로 더티를 전파한다. 그래프에 새 연결이 빠져 있으면 같은 프레임 편집이 컨트롤러까지 안 간다. 시간 변경은 그래프와 무관하게 시간 노드를 다 평가하므로 고쳐 보인다 | A00110 은 **refresh suspend · undo off 상태에서 노드를 만들고 지운다**: 베이크 임시 컨스트레인트, 로케이터, 애니메이션 레이어 · blend 노드(Counter / Merge / Cut to Layer), Noise 커브(`rebuild`), Fix Sliding 디버그 커브(`MFnAnimCurve` 로 키 재기록). 위상 변경이 EM 그래프 무효화로 이어지지 않는 경우가 있다고 가정 | `evaluationManager -q -mode` (`off` = DG 면 C1 아님) | `cmds.evaluationManager(invalidate=True)` |
| C2 | **애니메이션 레이어 blend 사슬의 낡은 평가** | 메모 `maya-time-context-traps` 6번: 새로 만든 레이어 커브를 undo 하면 blend 사슬 하류 평가가 낡음, `dgdirty(target + blend 노드)` 로 고침(실측). A00110 레이어 기능이 많다 | 선택 컨트롤러의 키 채널 상류에 `animBlendNode*` 가 있는지 | 선택 노드 + 상류 animCurve · blend 노드 `cmds.dgdirty` |
| C3 | **Cached Playback 캐시가 낡음** | 캐시가 켜져 있으면 뷰포트가 캐시를 그린다. 스크립트 편집이 캐시 무효화를 놓치면 같은 프레임에 옛 값 | `evaluator(name="cache", q=True, enable=True)` | `cmds.cacheEvaluator(flushCache="destroy")` |
| C4 | **DG 컨텍스트 누수** (현재 컨텍스트가 normal 이 아님) | A00110 자체엔 `MDGContext.makeCurrent` 가 없다(grep 0건). 그러나 **같은 세션의 A00630 MotionPathEditor** 는 쓴다 — 복원 실패 시 세션 전역이 다른 시간 컨텍스트로 평가 | `om.MDGContext.current().isNormal()` | `om.MDGContext.kNormal.makeCurrent()` |
| C5 | refresh suspend · 뷰포트 Pause | 기존 원인. 이번엔 안 듣지만 계속 확인 | `refresh(q=True, suspend=True)`, `ogs(q=True, pause=True)` | `refresh(suspend=False)`, Pause 켜져 있으면 `ogs(pause=True)` 토글 |

> C1 이 가장 유력하다고 보지만 **실측 전**이다. 사용자 증상(마야 재시작 없이 프레임 이동으로 풀림, refresh 로 안 풀림)과 가장 잘 맞을 뿐이다.
> 확인 방법이 단순하다: 증상이 났을 때 **Windows > Settings/Preferences > Settings > Animation > Evaluation mode 를 DG 로 바꿨다 돌려놓으면**
> 풀리는지 보면 C1 여부가 바로 갈린다 (모드 변경 = 그래프 재구축).

mayapy 2024 로 확인한 것(2026-11-30): 위 질의 · 복구 명령은 **전부 에러 없이 호출된다**.
단 standalone 에서는 `refresh(q=True, suspend=True)` · `ogs(q=True, pause=True)` 가 `None` 을 돌려줬다 → **GUI 마야에서 반환값을 다시 확인**해야 한다(F0).

## 4. 결정 — Force Refresh 를 "진단 + 단계적 복구" 로 확장 (새 버튼 대신)

사용자가 둘 다 허용했다. **기존 버튼을 확장**한다:

- 증상이 났을 때 누를 버튼이 하나로 유지된다(어느 걸 눌러야 하나 고민 없음).
- 진단이 매번 로그에 남아, 다음 재발 때 **원인이 무엇이었는지** 로그만으로 좁힐 수 있다.

라벨: `Force Refresh (Fix Viewport)` — 툴팁에 "Shift+Click: diagnose only (no changes)".

### 4.1 동작 (한 번 클릭)

1. **진단(before)** — 아래 상태를 읽어 로그 한 덩어리로 남긴다(변경 없음).
   ```
   [Viewport] EM mode: parallel | cache: on | refresh suspended: no | paused: no | DG context: normal
   [Viewport] Selected: 3 nodes, 2 with layer blend upstream
   ```
2. **복구 — 싼 것부터 전부 적용** (각 단계가 무해하므로 고르지 않고 다 한다):
   | 단계 | 내용 | 비고 |
   |------|------|------|
   | R1 | `refresh(suspend=False)`, Pause 면 해제 | 기존 동작 |
   | R2 | DG 컨텍스트가 normal 이 아니면 `MDGContext.kNormal.makeCurrent()` | 정상이면 건너뜀 |
   | R3 | 선택 노드(없으면 씬의 모든 animBlendNode* 와 그 출력 대상) + 키 채널 상류 animCurve · blend 노드를 `dgdirty` | `dgdirty(allPlugs=True)` 전체는 큰 씬에서 무거워 마지막 폴백으로만 |
   | R4 | EM 이 `off` 가 아니면 `evaluationManager(invalidate=True)` | 그래프 재구축. 다음 평가 때 한 번 느려질 수 있음 |
   | R5 | 캐시가 켜져 있으면 `cacheEvaluator(flushCache="destroy")` | 캐시 다시 채움 |
   | R6 | 같은 프레임 재평가: `MAnimControl.setCurrentTime(t)` + `refresh(force=True)` | **`cmds.currentTime` 금지** — 호출마다 undo 항목이 생긴다(메모 time-context 7번). 같은 프레임이면 마야가 평가를 건너뛸 수 있어 F0 에서 확인, 안 되면 `t+1 → t` 두 번(역시 MAnimControl) |
3. **진단(after)** 다시 읽어 바뀐 항목만 로그: `[Viewport] Fixed: EM graph rebuilt, cache flushed.` / 아무것도 이상 없었으면 `Nothing abnormal found; graph rebuilt anyway. If curves still don't update live, see docs (Evaluation mode -> DG).`

### 4.2 지켜야 할 것

- **undo 큐에 아무것도 남기지 않는다** — 사용자가 증상 직전 편집을 Ctrl+Z 할 수 있어야 한다. 위 명령 중 undo 항목을 만드는 게 있는지 F0 에서 `undoInfo -q -undoName` 전후 비교로 확인, 있으면 `stateWithoutFlush=False` 로 감싼다.
- **현재 프레임 · 선택 · EM 모드 · 캐시 켜짐 여부는 그대로**. 바꿔서 고치는 게 아니라 다시 짓기만 한다.
- UI · 로그 문자열은 영어.

### 4.3 공용 코드 위치

`force_refresh()` 는 A00110(옛판) · A00110_V02 · A00120 · A00280 이 같이 쓴다.

- `Framework/core/maya_refresh.py` 에 새 함수를 **추가**한다. 기존 `force_refresh()` 는 **그대로** 둔다(다른 툴 동작 불변).
  - `diagnose_viewport(nodes=None) -> dict` — 4.1-1 의 상태 값.
  - `fix_viewport(nodes=None) -> (before, after, actions)` — 4.1-2 전 단계. `actions` = 실제로 한 단계 이름 목록.
  - `format_viewport_report(before, after, actions) -> list[str]` — 영어 로그 줄.
- A00110_V02 `on_force_refresh` 만 `fix_viewport` 로 바꾼다. 다른 툴로 넓히는 건 효과 확인 뒤 별도 요청으로.

## 5. 현재 코드 위치 (2026-11-30 기준)

| 무엇 | 위치 |
|------|------|
| 버튼 생성 | `tools/A00110_animTool_V02/app/ui/main_window.py:325` (`btn_force_refresh`) |
| 핸들러 | 같은 파일 `:3874` `on_force_refresh` |
| 공용 헬퍼 | `Framework/core/maya_refresh.py` (`suspend_refresh`, `force_refresh`) |
| suspend 로 감싼 작업 (C1 의심 경로) | `bake_manager:138` · `counter_layer_manager:339` · `fill_key_manager:282` · `fix_sliding_manager:205` · `follow_match_manager:235` · `layer_merge_manager:585` · `locator_bake_manager:407` |
| API 로 커브 직접 쓰기 | `noise_node_manager.refresh` (`MFnAnimCurve.setValue`, undo off) · `fix_sliding_manager:515` · `locator_bake_manager:338` |
| 버전 · 이력 | `app/config/version.py` (`VERSION = "02.64"`) |
| 툴 문서 | `docs/A00110_animTool_V02.md` (Force Refresh 설명 576 · 2796 행 근처) |

## 6. 단계

| 단계 | 내용 | 산출 |
|------|------|------|
| **F0** | **재현 · 실측** — GUI 마야(Parallel, Cached Playback 켬/끔 각각)에서 5장의 의심 기능을 하나씩 돌린 뒤 같은 프레임 커브 편집이 뷰포트에 반영되는지 본다. 재현되면 R1~R6 를 **하나씩** 적용해 어느 단계가 고치는지 기록. `refresh -q -suspend` · `ogs -q -pause` GUI 반환값, 각 명령의 undo 항목 여부 확인 | 이 문서 §3 표에 "실측" 열 추가, 원인 확정 또는 "재현 못 함" 기록 |
| **F1** (v02.65) | `maya_refresh.py` 에 `diagnose_viewport` / `fix_viewport` / `format_viewport_report`, A00110_V02 버튼 라벨 · 툴팁 · 핸들러(Shift+Click = 진단만) | 코드 + `tests/test_fix_viewport.py`(mayapy: 에러 없이 돈다, 프레임 · 선택 · undo 큐 · EM 모드 불변, 레이어 씬에서 R3 대상 수집) |
| **F2** | 사용자 GUI 확인 — 실제로 증상이 났을 때 버튼으로 풀리는지, 로그가 원인을 짚는지 | 결과를 이 문서 · 메모에 |
| **F3** (v02.66, 필요 시) | F0/F2 에서 원인 기능이 특정되면 **그 기능 끝에서 예방 처리**(예: 레이어 · 노드를 만든 작업 뒤 `invalidate` 또는 blend `dgdirty`) — 버튼은 사후 복구, F3 는 재발 방지 | 해당 manager 수정 + 회귀 |

F0 에서 재현이 안 되면 F1 을 먼저 배포해, **증상이 실제로 난 순간의 진단 로그**를 받아 원인을 좁힌다(그래서 진단을 매 클릭 로그로 남긴다).

## 7. 검증

- mayapy (headless): 함수가 모든 EM 모드(`off/serial/parallel`)에서 예외 없이 돌고, 호출 전후 `currentTime` · 선택 · `evaluationManager -q -mode` · `evaluator cache enable` · undo 큐 맨 위 이름이 같다.
  레이어 2개 · 컨트롤러 3개 씬에서 R3 가 blend 노드를 빠짐없이 모은다.
- headless 로는 **뷰포트 반영 자체를 볼 수 없다** → 최종 판단은 F2 GUI 확인. 결과 보고 때 "mayapy 확인 / GUI 미확인" 을 구분해 쓴다.

## 8. 사용자에게 확인할 것 (F0 전에 알면 빨라짐)

1. 증상이 날 때 **Evaluation mode** 가 Parallel 인가? **Cached Playback**(타임슬라이더 오른쪽 아이콘)이 켜져 있나?
2. 증상 직전에 쓴 A00110 기능이 기억나나? (Bake / Counter Layer / Merge Layers / Cut to Layer / Noise / Fix Sliding / Locator …)
3. 같은 세션에서 **A00630 MotionPathEditor** 를 썼나? (C4)
4. 증상이 났을 때 Evaluation mode 를 DG 로 바꿨다 돌려놓으면 풀리나? (풀리면 C1 확정에 가깝다)

---

## 9. 사용자 답 반영 (2026-11-30) — 후보 재정렬

| # | 사용자 답 | 영향 |
|---|-----------|------|
| 1 | Evaluation mode = **Parallel**, Cached Playback **꺼짐** | C1 대상 맞음. **C3(캐시) 제외** — R5 는 캐시가 켜졌을 때만 도는 조건부로 남긴다(무해) |
| 2 | 주로 쓴 기능 = **Transfer > Mirror Key**, **Curve > Euler** | 두 manager 를 읽어 봄: `mirror_key_manager` = `getAttr` · `setAttr` · `setKeyframe` · `keyframe`, `euler_filter_manager` = `keyframe` · `filterCurve`. 전부 **일반 cmds**(undo 가능, refresh suspend · undo off · API 커브 쓰기 · 노드 생성/삭제 없음). → **원인일 가능성 낮음** |
| 3 | 같은 씬에서 **A00630 MotionPathEditor 동시 사용** | **가장 유력한 출처로 올라감** (아래) |
| 4 | DG 전환 시험은 모름 | F1 진단 로그 + 재발 때 DG 전환 시험으로 확인 |

### A00630 이 유력한 이유 (코드 근거)

- `app/plugin/jun_motion_path.py` `JunMotionPathSetKeysCmd`: 드래그 동안 **컨트롤러 커브를 API(`MAnimCurveChange`)로 직접 고치고**, 끝나고 undo 기록만 한 번 넣는다.
  cmds 를 거치지 않는 커브 쓰기 = EM 평가 그래프 · 더티 전파가 마야 기본 경로와 다르게 탈 수 있는 지점.
- 같은 파일 `_dirty()` 독스트링: "레이어에 새로 만든 커브가 undo 로 지워진 뒤 마야가 블렌드 체인 아래쪽을 다시 계산하지 않아 오브젝트가 낡은 위치에 남았다"
  — **같은 계열의 '평가가 낡는' 증상을 A00630 이 이미 한 번 겪고 대상 노드만 국소 처치**했다. 처치 범위 밖(다른 컨트롤러 · 다른 경로)은 남을 수 있다.
- `core/parent_space.py` 의 `MDGContext.makeCurrent()` 는 전부 `try/finally` 로 `prev.makeCurrent()` 복원 → **C4(컨텍스트 누수)는 가능성 낮음**. 진단에는 계속 넣는다(싸다).
- `junMotionPath` 로케이터(파이썬 MPxLocatorNode + DrawOverride)가 씬에 있다 — EM 그래프에 들어가는 플러그인 노드.

→ 새 순위: **C1(EM 그래프 낡음, 계기는 A00630 API 커브 편집 추정) > C2(레이어 blend) > C4 > C5**, C3 제외.

### 계획 변경

1. 진단(4.1-1)에 A00630 흔적 추가: `junMotionPath` 노드 수, 플러그인 로드 여부, A00630 창 열림 여부.
   로그 예: `[Viewport] A00630: plugin loaded, 2 junMotionPath node(s)`.
2. **복구(F1)는 A00110 버튼에 그대로** 둔다 — EM invalidate · dgdirty 는 출처와 무관하게 듣는다. 사용자가 A00110 하단 버튼을 누르는 흐름도 유지.
3. **F3(재발 방지)는 A00110 이 아니라 A00630 쪽일 가능성이 크다** — 원인이 확정되면 A00630 드래그 끝(SetKeysCmd doIt/undoIt/redoIt)에서
   `evaluationManager -invalidate` 또는 범위를 넓힌 dgdirty. 이건 A00630 작업으로 따로 요청받아 진행한다.
4. F0 재현 순서: Parallel · 캐시 끔 → A00630 으로 컨트롤러 경로를 드래그 편집(+ undo/redo) → 그 컨트롤러와 **다른** 컨트롤러를 그래프 에디터에서 편집해 실시간 반영 확인.
   A00110 Mirror Key · Euler 만 쓴 세션에서도 같은 시험을 한 번 해 대조군으로 쓴다.

---

## 10. F2 결과 (2026-12-01) — C1 탈락, C6 (열린 undo chunk) 추가 · v02.67

| 사용자 GUI 확인 | 결론 |
|-----------------|------|
| 증상 환경에서 v02.65 버튼 → 안 풀림 | R1~R6 (suspend · 컨텍스트 · dgdirty · EM invalidate · 캐시 · 옆 프레임 재평가) 로는 안 된다 |
| Evaluation mode DG ↔ Parallel 번갈아 전환 → 증상 같음 | **C1 (EM 그래프 낡음) 탈락** — 모드 전환 = 그래프 재구축인데도 남는다 |

- 버튼 · 프레임 이동은 **그 순간의 평가**는 고친다. 그런데 **다음 드래그부터 다시 안 따라온다** → 끊긴 건 데이터가 아니라
  "인터랙티브 편집 한 번이 끝날 때마다 재그리기" 로 이어지는 **세션 전역 상태**.
- **C6 — 열린 채 남은 undo chunk** (새 1순위, 추정): `undoInfo -openChunk` 뒤 예외로 `-closeChunk` 가 건너뛰어지면 세션 내내 열려 있다.
  그 뒤 모든 편집이 끝나지 않은 한 명령 안에 쌓인다. EM 모드와 무관하고 프레임 이동으로는 그 순간만 보인다 — 증상과 맞는다.
  - 출처 후보: A00630 `DragSession` (`edit_session.py`) 은 **누를 때 openChunk · 놓을 때 closeChunk**. `cancel()` 은
    `self.change.undoIt()` 이 예외를 던지면 `_close_chunk()` 를 건너뛴다(finally 아님). 놓기 이벤트가 안 오는 경우도
    다음 누르기 · 툴 전환까지 열린 채다.
- **C7 — undo 기록이 꺼진 채 남음** (추정, 싸서 같이 처리).
- mayapy 실측 (Maya 2024): `undoInfo -q -chunkName` = 열린 **바깥** chunk 이름(없으면 `""`), **이름 없는 chunk 는 `""`** 라 안 보인다.
  남는 `closeChunk` 는 무해(이후 chunk · 중첩 chunk 정상), 새어 나간 chunk 를 닫으면 그 안 편집이 undo 한 번으로 되돌려진다.
- **v02.67 구현**: R0 = undo 꺼짐이면 켜기 + `closeChunk` 64 번(`close_leaked_undo_chunks`), `_no_undo` 보다 먼저. 진단 줄
  `[Viewport] Undo recording: on | open undo chunk: 'X' / none named`. 시험 V19~V26 (43/43).
- **남은 것**: GUI 에서 풀리는지(F2 재확인). 풀리면 F3 = A00630 `DragSession.cancel` 의 `_close_chunk` 를 finally 로 (별도 요청).
  안 풀리면 다음 후보: VP2 자체(`ogs -reset`), 그래프 에디터 인터랙티브 갱신 경로.
