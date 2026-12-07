# A00009_JUN_Tools_Loader CHANGELOG

## 01.00 (2026-12-07)

- 첫 버전. 계획서 `JUN_All/docs/plans/A00009_JUN_Tools_Loader_plan.md`, 사용법 `JUN_All/docs/A00009_JUN_Tools_Loader.md`.
- Maya Shelves 체크 리스트 -> `Save to Profile` (체크한 셸프만, 스냅샷 교체 + 확인창).
  안 열어 본 탭은 `loadShelf` 로 먼저 버튼을 만들고 저장한다(빈 셸프 저장 방지).
- 프로파일 `New` / `Rename` / `Delete`, 읽기 전용 `Default (Maya <버전>)` = 마야 공장 셸프.
- `Load into Maya` - 셸프마다 `Overwrite` / `Create` 확인 (`Cancel` = 그 셸프만 건너뜀, `Apply to the remaining shelves`).
  덮어쓰기는 탭을 비우고 그 자리에서 채운다(탭 위치 유지), 새 셸프는 `loadNewShelf`.
- 다른 PC 대비: 절대 경로 · 사용자 아이콘 폴더 아이콘을 프로파일에 동봉, JUN_All 경로는 `{{JUN_ALL}}` 토큰, 불러올 때 Path remap.
- 저장소 `~/Documents/maya/JUN_Tools_Loader/repo` (`Open Folder` 버튼), 원격 기본값
  `https://github.com/elom1213/JUN_Tools_Loader_repo.git`. `Pull` / `Push` 는 `profiles/` 만 스테이징.
