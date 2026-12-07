---
name: wip-a00009-tools-loader
description: "A00009_JUN_Tools_Loader v01.00 (셸프 프로파일 저장 · 불러오기 · Push/Pull, Maya 2023+) - 2026-12-07 구현, 헤드리스 시험 통과, 마야 GUI 확인 대기. 원격 = elom1213/JUN_Tools_Loader_repo"
metadata:
  node_type: memory
  type: project
  originSessionId: 3cc5886c-b962-4734-b78e-1569b33f5ded
  modified: 2026-12-07T06:24:41.264Z
---

2026-12-07 계획서(`JUN_All/docs/plans/A00009_JUN_Tools_Loader_plan.md`) → 같은 날 v01.00 구현. 사용법 `JUN_All/docs/A00009_JUN_Tools_Loader.md`.

- **사용자 결정**: 프로파일 저장소 = `~/Documents/maya/JUN_Tools_Loader/repo` **고정** + 탐색기로 여는 `Open Folder` 버튼.
  원격 = **`https://github.com/elom1213/JUN_Tools_Loader_repo.git`** (`settings.DEFAULT_REMOTE_URL`, 12-07 기준 비어 있음).
  D2 ~ D8 기본값(스냅샷 교체 · Cancel = 그 셸프만 · Default = 공장 셸프를 그때 읽음 · 새 탭은 맨 뒤 · 토큰 + remap · 아이콘 _JTL<n> · 동기 git).
- 구조: core 는 순수(settings · profile_store · mel_shelf · git_repo · shelf_ops), 마야 호출은 `maya_shelf.MayaShelfBackend` 하나.
  시험은 `tests/fake_backend.FakeShelfBackend` + 대역 `ask_*` (실제 셸프는 GUI 전용이라 mayapy 불가).
- 마야 사실: 안 연 탭은 자식 0 → `loadShelf <i>` · Custom 탭 파일은 `shelf_Shelf1` 일 수 있음(`shelfFile<i>` 를 볼 것) · `saveShelf` 는 확장자 없는 경로 ·
  `deleteShelfTab` 은 확인창 → 덮어쓰기는 탭 비우고 제자리 source.
- **남은 것**: 마야 GUI 확인(계획서 13-1 Q3~Q5 · 11-4 S1~S10, 2023 은 다른 PC). 루트 README 행은 푸시 때.

관련: [[shelf-childarray-has-separators]] · [[maya-2023-compat]] · [[release-install-scripts]] · [[new-tool-needs-icon]]
