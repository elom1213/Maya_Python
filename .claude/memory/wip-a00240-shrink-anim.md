---
name: wip-a00240-shrink-anim
description: "A00240 Shrink(v01.25 부터 272x155, Pin 은 Shrunk 아래) + 파일 트리 애니메이션(v01.11) — 버튼 옆 자리, 무한 반복"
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

**2026-12-02 계획 — 새 Shrink 애니메이션 "Path Search"** (`docs/plans/A00240_PathTool_shrink_search_anim_plan.md`, 구현 전).
사용자 요청 "책이 채워져있는" 은 "꽉 채워진"(JUN_Memo memo_anim · DeathCalendar shrink_anim 같은 벡터 · 다색 · 막 구성)으로 해석 — 계획서 8장 6번에서 확인 중.
DFS 탐색 그래프 + 후광 · 펄스 + 금색 발견 경로, `View > Shrink Animation` 으로 기존 파일 트리와 선택(ui_state `shrink_anim`).
