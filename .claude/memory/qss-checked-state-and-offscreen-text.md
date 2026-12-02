---
name: qss-checked-state-and-offscreen-text
description: 앱/창 전역 QSS 에 QWidget 배경을 걸면 checkable 버튼의 켜짐/꺼짐이 같은 모양이 된다(:checked 규칙 필요) · 오프스크린은 글꼴이 없어 글자가 안 그려진다
metadata:
  node_type: memory
  type: feedback
  originSessionId: 33efe61e-a604-403a-ab08-87552283f287
  modified: 2026-12-02T04:59:43.177Z
---

1. **`QWidget { background-color }` 가 걸린 스타일시트에서 checkable 버튼은 `:checked` 규칙이 없으면 켜짐 / 꺼짐이 같은 모양**이다
   (오프스크린 재현: QPushButton 두 상태 픽셀 동일). Framework 툴 창 qss 22개도 버튼 `:checked` 가 없다(체크박스 · 라디오 indicator 만).
   글자색도 상태 하나뿐이라 비활성 글자가 활성과 같다 → `QWidget:disabled { color }` 필요.
   마야 전체용은 `Framework/styles/maya_ui/` (A00660 v01.01, [[wip-a00660-mayauitheme]]).
2. **mayapy 오프스크린(QT_QPA_PLATFORM=offscreen)에는 글꼴이 없어 글자가 그려지지 않는다** — 글자색 비교를 `grab()` 그림으로
   하면 늘 같다고 나온다. `palette().color(QPalette.Disabled, QPalette.ButtonText)` 처럼 palette 로 본다.

**Why:** 2026-12-02 사용자 보고(purple_dark 에서 F1 토글 아이콘이 그대로) 진단 중 확인. 2 는 시험이 거짓 실패해서 알았다.
**How to apply:** 새 qss 나 체크형 버튼 스타일을 만들 때 :checked · :disabled 를 같이 정의. 오프스크린 시험에서 글자 관련은 palette 로.
