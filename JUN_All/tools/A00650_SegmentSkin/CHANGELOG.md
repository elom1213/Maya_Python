# Changelog — A00650_SegmentSkin

조인트마다 plane 을 두고 메시를 나눠 바인딩하는 툴(Kangaroo Segments 재구현).
계획서 `docs/plans/A00650_SegmentSkin_plan.md` — 단계 진행표 · 재개 방법이 맨 위에 있다.

## v01.00 (2026-12-01) — S0 뼈대

- 창 `A00650 SegmentSkin v01.00` (Maya 메인 창 부모, 같은 창은 하나만), 테마 `green_dark`(A00275 와 같은 스킨 계열 색).
- 탭 `Planes` · `Mirror` · `Skin` · `Proxy` — 아직 빈 페이지(어느 단계에서 채우는지 안내 문구). 탭마다 창 높이 자동(공용 tabFit).
- 공용 로그창 · Help > About · 메뉴 바.
- `__dragDrop_A00650.py`(셸프 버튼 `SegSkin`) · 아이콘 `icon/A00650_SegmentSkin.svg/.png`.
- 시험 `tests/run_all.py` · `tests/test_ui_offscreen.py`.
