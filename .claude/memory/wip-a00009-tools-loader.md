---
name: wip-a00009-tools-loader
description: "A00009_JUN_Tools_Loader (셸프 프로파일 저장 · 불러오기 · Push/Pull, Maya 2023+) - 2026-12-07 계획서만, 구현 전. 재개 = 계획서 P0 탐침"
metadata:
  node_type: memory
  type: project
  originSessionId: 3cc5886c-b962-4734-b78e-1569b33f5ded
  modified: 2026-12-07T05:20:19.703Z
---

2026-12-07 사용자 요청으로 **계획서만** 작성: `JUN_All/docs/plans/A00009_JUN_Tools_Loader_plan.md`. 코드 없음.

- 요구: 체크한 셸프만 프로파일(생성 · 삭제 · 이름 변경 + 읽기 전용 Default)로 저장, 프로파일 골라 불러오기
  (있으면 Overwrite/Cancel, 없으면 Create/Cancel 팝업), 저장소 Push/Pull, **Maya 2023 이상**(이 PC 엔 2024 만 설치).
- 핵심 결정: `.mel` 통째 저장 · 안 열어 본 탭(`shelfLoad<i>`=0, 자식 0)은 파일 복사 · 덮어쓰기 = 탭 비우고 그 자리에서 source ·
  새 셸프 = `loadNewShelf` · 프로파일은 별도 private git 저장소(`~/Documents/maya/JUN_Tools_Loader/repo`, `profiles/` 만 스테이징) ·
  아이콘 동봉 + `{{JUN_ALL}}` 토큰. 열린 결정 D1~D8 은 기본값으로 정해 둠(사용자 확인 전).
- A00210 `git_sync.py` 는 `text=True`(cp949 디코딩 버그) — 복사하지 말 것 ([[release-install-scripts]]).
- 재개 = 계획서 P0 (부록 13-1 Q1~Q5 GUI 탐침) → P1.

관련: [[shelf-childarray-has-separators]] · [[maya-2023-compat]] · [[new-tool-needs-icon]]
