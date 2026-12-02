---
name: wip-a00660-mayauitheme
description: "A00660_MayaUITheme v01.02 (2026-12-02, Tint = QPalette 색상만 + maya_ui qss + State Check) - 마야 전체 UI 를 Framework qss 로 Apply / Restore, 원본은 QApplication 프로퍼티, Colors only 도 버튼은 줄어듦, 마야 GUI 확인 대기"
metadata:
  node_type: memory
  type: project
  originSessionId: 33efe61e-a604-403a-ab08-87552283f287
  modified: 2026-12-02T04:59:56.439Z
---

`tools/A00660_MayaUITheme` v01.00, 사용법 `JUN_All/docs/A00660_MayaUITheme.md`, 계획서 `docs/plans/A00660_MayaUITheme_plan.md`.

- 원리: `QApplication.setStyleSheet` (A00510 v01.04 사고 경로, [[wip-release-builder-qt]]).
- **원본은 대상 QObject 동적 프로퍼티** `JUN_A00660_original` — 모듈 전역이면 `run(True)` 리로드 뒤 물든 시트를 원본으로 찍는다.
  `setProperty(name, None)` 으로 지운다. 빈 문자열 원본도 `is not None` 으로 기억.
- 사용자 결정: 기본 범위 Whole application · Colors only 기본 켬 · **마야 시작은 늘 기본 UI**(시작 시 자동 적용 금지 — 넣지 말 것).
- ★ **Colors only 도 버튼 크기를 못 지킨다**: QPushButton 에 border 가 걸리면 Qt 가 기본 여백을 버려 줄어든다(오프스크린 25 / 30 / 19 px).
- **v01.01**: 토글 켜짐/꺼짐이 같은 모양(사용자 F1 보고) → 마야에 거는 글 = `Framework/styles/maya_ui/<테마>.qss`(생성기 `app/core/maya_qss.py`,
  손 고친 파일은 머리 해시로 감지해 안 덮음, 툴 창 qss 는 그대로) + **State Check**(Snapshot → 핫키 → Compare, 그림 비교).
  마야 실제 버튼 클래스는 모름 — 사용자 State Check 로그가 오면 그 클래스 규칙을 maya_ui 에 추가. [[qss-checked-state-and-offscreen-text]]
- **v01.02 Tint 탭(기본)**: 사용자가 "기존 마야 UI 와 같은 명도 · 채도, 색만" 을 원함 → qss 대신 **앱 QPalette** HSL 변환(`app/core/palette_tint.py`).
  ★ 마야 회색은 채도 0 → 색상만으로는 안 바뀜: Accent(채도 ≥ 0.15 = H 만) + Tint(회색에 0~30 % 채도, L 유지). 프리셋 `data/tint_presets.json`.
  원본 팔레트도 앱 프로퍼티(QPalette 그대로 보관 가능). qss 와 한 번에 하나. 마야 위젯이 팔레트를 따르는지는 GUI 확인 대기.
- 시험 `tests/test_maya_ui_theme.py` 66/66 (v01.01 47, v01.00 34, mayapy 오프스크린). 런처 UTIL > Scene 에 버튼.

**Why:** 예전 사고를 의도적 기능으로.
**How to apply:** 재개 시 마야 GUI 확인 결과(계획서 P0 · 부록 A 스니펫)부터 — 버튼 납작함 · 직접 그리는 위젯 미적용을 보고 P3 보정 결정.
