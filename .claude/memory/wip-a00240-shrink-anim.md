---
name: wip-a00240-shrink-anim
description: "A00240 Shrink(v01.25 부터 272x155, Pin 은 Shrunk 아래) + 파일 트리 애니메이션(v01.11) · v01.35 Path Search 애니메이션(기본) + View > Shrink Animation 선택"
metadata: 
  node_type: memory
  type: project
  originSessionId: 8fc27b42-f7ec-4155-b340-da985ee075b0
  modified: 2026-09-18T01:23:00.346Z
---

A00240_PathTool — Help 메뉴 + **Shrink**(v01.10): 탭·메뉴 바를 감추고 **350 x 155** —
A00220_BackupTool 이 줄었을 때와 **같은 크기**(green_mid 오프스크린 실측, [[wip-a00220-shrink]]).
**v01.13**: 처음엔 요청을 "가로 같게, 세로 절반(78)" 으로 만들었는데 사용자가 "너무 작다, A00220 과 같게" 로 바로잡았다.
78px 용 여백 2px 조정은 걷어냈다. 트리는 줄 높이에 맞춰 커진다(155px 에서 아이콘 20x24, 선 4px).

**파일 트리 애니메이션(v01.11, 2026-09-18)** — `app/ui/file_tree_anim.py` `FileTreeAnimWidget`.
파일 0 → 0.5초 뒤 파일 1 셋 → 0.5초 뒤 파일 2 셋, 한 단계 0.25초 ease-out(위치 · 연결선 · 투명도를 진행값 하나로).
- 자리는 버튼 **옆**(아래면 그릴 높이 20px). 줄었을 때만 창 여백 11→2px 로 190 x 74, 한 행 10.6px.
- **v01.12 피드백**: 무한 반복(단계마다 0.5초, 한 바퀴 1.5초 — 완성 직후 되감으면 완성된 트리가 한순간만 보임) · 맨 밑 한 쌍 제거(5행) · 연결선+아이콘 테두리 2px(아이콘 10x12). 머무는 구간엔 다시 그리지 않는다.
- Shrink 켤 때마다 처음부터, 끄면 정지. 색은 테마 글자색(공룡과 같은 방식).
- 테스트용 `set_elapsed(sec)` / `visible_icons()` 가 있다 — 시각별 캡처로 눈 확인한다.

**Why:** 사용자가 계획서를 받고 "계획대로 진행" — 확인 5가지는 전부 추천안으로 정했다.
**How to apply:** 속도·반복·색을 바꿔 달라면 `FileTreeAnimWidget` 클래스 상수(STEP_DELAY/UNFOLD)와 `paintEvent` 색만 보면 된다.

**v01.25 (2026-10-23)** — 줄었을 때 **`Pin` 이 `Shrunk` 아래**(`QGridLayout` `button_grid`, 토글에서
Pin 만 (0,1) ↔ (1,0)), 비는 Pin 칸만큼 `SHRINK_WIDTH` 350 → **272**. A00220 v01.20 · A00370 v01.12 와
같은 모양 · 크기([[wip-a00370-shrink-rocket]]). 트리 영역 172 x 133.

**v01.35 (2026-12-02) — 새 Shrink 애니메이션 "Path Search"** (`app/ui/search_anim.py`, 계획서 `docs/plans/A00240_PathTool_shrink_search_anim_plan.md`).
"책이 채워져있는" = "꽉 채워진" 오타였다(사용자 확인). 8장 전부 추천안 + 추가 요청 "노드 · 경로 많이, 복잡하게" → 노드 24~36 · 깊이 5 · 교차선 · 배경 성좌.
- 장면은 `Scene(seed)`(Qt 없음) 가 트리 · 배치 · DFS 이동 · 시각표를 미리 계산, 그리기는 진행값 f 하나로 — `set_elapsed(sec, seed_base)` 로 어느 장면이든 재현.
- 메뉴 `View > Shrink Animation`(QActionGroup), `anim_area` 는 QStackedWidget, `ui_state.json` 키 `shrink_anim`. `main_window.current_anim()` / `set_shrink_anim()`.
- **함정**: 새 위젯 minimumSizeHint 를 80 으로 두면 창 최소 폭 150 → 180 — 기존과 같은 50 으로. 오프스크린 테스트는 show 뒤 이벤트를 충분히 돌린 다음 Shrink 해야 한다
  (안 그러면 fit_to_content · tabFit 의 singleShot 이 Shrink 뒤에 돌아 창이 줄지 않은 것처럼 보인다 — 코드 문제 아님).
- 검증 스크립트는 스크래치(`verify_a00240_search_anim.py`, prefs.UI_STATE_PATH 도 임시로 바꿀 것 — import 때 계산된 상수). GUI 확인 아직.
- **v01.36 튜닝**: 탐색 갈래 3 개 동시(`LANES`, 출발 간격 `LANE_GAP` 0.5~1초), 갈래별 `Run` 을 `Scene._plan_runs` 가 바퀴 시작 때 계획 — 가장 먼저 비는 갈래에 다음 Run,
  다른 갈래의 진행 중 목표는 피함. 시간 단위는 초(PERIOD 9). 속도는 `FWD_SEC/BACK_SEC`, 머무름은 `FOUND_SEC/HOLD_SEC/TRAIL_SEC`, 색은 `LANE_COLORS`.
- **v01.37**: 바퀴마다 새 `Scene` → **`World`**(시각 순으로 Run · 가지 교체를 PLAN_AHEAD 6초분 계획, 지난 것 prune, 같은 seed = 같은 그림).
  깊이 1 가지 교체는 **은퇴 방식** — "빈 가지를 기다리는" 방식은 진단상 23%(1.3초 내내는 11%) 순간에만 가능해 버렸다. 은퇴 = 새 Run 계획에서 제외(`_usable`) →
  기존 Run 끝(`last_use`, 가장 빨리 끝나는 가지 선택) → vanish/gone → born/grow, 배치는 `layouts` 구간 보간. 노드 2 배 `NODE_SCALE`(잎 몰린 곳은 맞닿음).
  함정: 계획 루프 안에서도 prune 해야 긴 점프가 O(n²) 로 안 느려진다(1시간 점프 12초 → 1초).
- **줄인 크기 기억 (2026-12-02, 6툴 공통)**: A00240 v01.38 · A00210 v01.64 · A00220 v01.23 · JUN_Memo v01.15 · DC v01.18 · Library v01.06.
  패턴 = `toggle_shrink`/`set_shrunk` 를 `_shrink_switching` 가드 껍데기로 감싸고 실제 일은 `_apply_shrink`/`_apply_shrunk`, 줄어든 동안 `resizeEvent` 가
  크기 기억, Shrink 때 `_shrink_target()`(기억 or 272x155), 설정 키 `shrunk_size`. JUN_Memo 는 store 가 list_view 키를 골라 읽어서 읽기 쪽에도 추가해야 했다.
  새 Shrink 툴을 만들면 같은 패턴을 넣을 것.
