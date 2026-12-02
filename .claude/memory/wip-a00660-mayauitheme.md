---
name: wip-a00660-mayauitheme
description: "A00660_MayaUITheme - 마야 전체 UI 를 Framework qss 로 바꾸고 복구하는 툴, 계획 단계(2026-12-02), P0 GUI 탐침 + 사용자 결정 3 개 대기"
metadata:
  node_type: memory
  type: project
  originSessionId: 33efe61e-a604-403a-ab08-87552283f287
  modified: 2026-12-02T03:48:36.000Z
---

계획서 `JUN_All/docs/plans/A00660_MayaUITheme_plan.md` (2026-12-02 작성, 구현 전).

핵심: `QApplication.setStyleSheet` (A00510 v01.04 사고와 같은 경로, [[wip-release-builder-qt]]).
원본 시트는 **`QApplication` 동적 프로퍼티**에 보관 — 모듈 전역이면 `run(True)` 리로드 뒤 물든 시트를 원본으로 찍는다.
`Colors only` 필터(padding · font-size · 크기 속성 제거)로 마야 레이아웃을 지킨다. 마야 재시작 = 자동 원복.

**Why:** 사용자가 예전 사고를 의도적 기능으로 바꾸고 싶어 함.
**How to apply:** 재개 시 계획서 5장 P0(마야 GUI 탐침, 부록 A 스니펫) 결과와 6장 결정(기본 범위 · Colors only 기본값 · 시작 시 자동 적용)을 먼저 확인.
