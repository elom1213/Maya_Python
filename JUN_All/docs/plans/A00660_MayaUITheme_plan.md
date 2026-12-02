---
title: A00660_MayaUITheme 계획서 - 마야 전체 UI 테마 적용 · 복구
aliases: [MayaUITheme, A00660, 마야 UI 테마, Maya UI Theme]
tags: [plan, maya-python, qss, theme, ui, pyside]
updated: 2026-12-02
---

# A00660_MayaUITheme 계획서

마야 **전체 UI** 의 색을 `Framework/styles/*.qss` 중 하나로 바꾸고, **원래 상태로 정확히 되돌리는** 툴.

- **작성일**: 2026-12-02
- **상태**: **v01.00 구현** (2026-12-02, P1 + P2, 오프스크린 시험 34/34) — 마야 GUI 확인(P0 탐침) 대기. 사용법 [`../A00660_MayaUITheme.md`](../A00660_MayaUITheme.md)
- **형태**: arch B (in-Maya PySide), `tools/A00660_MayaUITheme/`

---

## 1. 출발점 — 예전에 일어난 "사고"

A00510_release_builder v01.04 (2026-11-03) 에서 마야 셸프로 툴을 띄우자 **마야 UI 전체가 `dark.qss` 로 바뀌었다.**

```python
# 예전 launch.run() - 마야 안에서도 이렇게 불렀다
ThemeManager.load_theme_dev(app, "dark")   # = QApplication.instance().setStyleSheet(qss)
```

마야 안의 `QApplication` 은 **마야 자신**이라, 앱 전역 스타일시트가 마야의 모든 위젯으로 번졌다.
그때는 버그라 `load_theme_to_widget(win)`(이 창에만)으로 고쳤다
(`docs/A00510_release_builder.md`, `Framework/themes/theme_manager.py`).

**이 툴은 그 사고를 의도적으로, 되돌릴 수 있게 일으킨다.**

---

## 2. 진단

### 2-1. 결론: 된다

| 질문 | 답 | 근거 |
|------|----|------|
| 마야 전체 색을 qss 로 바꿀 수 있나 | **된다** | 위 사고가 실증. `QApplication.setStyleSheet` 한 줄 |
| 원래대로 되돌릴 수 있나 | **된다** | 적용 직전의 `app.styleSheet()` 문자열을 들고 있다가 그대로 다시 넣으면 된다. 마야는 팔레트 · `QStyle` 을 따로 쓰고, 우리는 **스타일시트 하나만** 바꾼다 |
| 되돌리기를 놓치면? | **마야 재시작 = 원상복구** | 앱 스타일시트는 마야 prefs 에 저장되지 않는다. 최악의 경우에도 영구 손상은 없다 |
| 우리 툴 창은? | **자기 테마 유지** | 툴 창은 `load_theme_to_widget` 으로 **위젯 스타일시트**를 갖는다 - 위젯 쪽이 앱 쪽보다 우선 |

### 2-2. 함정 — 그냥 `setStyleSheet` 만 하면 생기는 일

| # | 함정 | 결과 | 대책 |
|---|------|------|------|
| T1 | **원본 스냅샷이 리로드에 날아간다** | 모듈 전역에 원본을 두면, 적용 후 `run(True)`(리로드)가 전역을 비우고 다음 적용이 **이미 물든 시트를 "원본"으로** 찍는다 → 복구해도 물든 채로 | 원본을 **`QApplication` 동적 프로퍼티**(`app.setProperty("JUN_A00660_original", ...)`)에 둔다. 리로드 · 창 닫기와 무관하게 마야 세션 동안 살아 있다. 프로퍼티가 **없을 때만** 찍는다 |
| T2 | **크기 속성이 마야 레이아웃을 흔든다** | 툴용 qss 는 `QPushButton { padding: 8px }` · `QWidget { font-size: 12px }` · 인디케이터 크기 등 **파일당 9~21 줄**의 크기 속성이 있다. 마야 전역에 걸면 버튼이 부풀고 글자 크기가 바뀌어 셸프 · 채널박스 · 어트리뷰트 에디터 배치가 달라진다 | **`Colors only`**(기본 켬) — 적용 전에 `padding · margin · font-size · width · height · min-/max-* · border-radius · spacing` 선언을 걷어 **색 계열만** 남긴다. 순수 파이썬 필터라 Qt 없이 시험 가능 |
| T3 | **마야가 직접 그리는 위젯은 안 따라온다** | 타임라인 · 레인지 슬라이더 · 뷰포트 · 그래프 에디터 커브 영역 · 노드 에디터 캔버스 · 일부 셸프 버튼은 qss 를 보지 않는다 → **부분 적용**(배경은 바뀌고 일부는 마야 색 그대로) | 1차는 한계로 문서화. 2차(P3)에 GUI 에서 `objectName` 을 찍어 **마야 전용 보정 블록**을 덧붙일지 판단 |
| T4 | **앱 전역 repolish 비용** | 적용 · 복구 때 마야의 모든 위젯이 다시 polish → 수 초 멈출 수 있다. 적용 중에는 `QStyleSheetStyle` 이 모든 페인트를 거쳐 **평소에도 약간 무거워진다** | P0 에서 실측(적용 / 복구 각각 ms). 진행 표시(공용 progress)는 측정값을 보고 결정 |
| T5 | **누가 이미 앱 시트를 건드렸을 수 있다** | 고치지 않은 옛 launch 나 다른 플러그인이 `app.setStyleSheet` 를 부르면, 우리 복구가 그걸 지우거나 그쪽이 우리 테마를 덮는다 | 적용할 때 **우리가 넣은 문자열**도 프로퍼티에 기록. 복구 전에 `app.styleSheet() == 넣은 것` 을 확인하고, 다르면 로그로 알리고 `Force Restore` 로만 진행 |
| T6 | **마야 원래 시트가 빈 문자열이라는 보장이 없다** | `''` 로 "복구"하면 마야가 원래 가진 규칙을 날린다 | 가정하지 않고 **문자열 그대로** 저장 · 복원. P0 에서 마야 2023 / 2024 의 실제 값을 기록 |
| T7 | **밝은 테마 + 마야 아이콘** | 마야 아이콘은 어두운 배경용(흰색 계열) → `*_light` 테마에선 아이콘이 묻힌다 | 콤보에서 `*_light` 를 따로 표시(`(light - icons may fade)`). 막지는 않는다 |
| T8 | **`url(@STYLES@/...)` 경로** | 스핀박스 화살표 png 경로 | 기존 `_read_qss()` 가 절대경로로 바꿔 준다 - 그대로 재사용. 릴리즈본도 Framework 동봉이라 문제 없음 |

### 2-3. 적용 범위 (Scope)

| 범위 | 방법 | 차이 |
|------|------|------|
| **Whole application** (기본) | `QApplication.setStyleSheet` | 메인창 · 떠 있는 창 · 다이얼로그 · 메뉴 팝업 전부. 사고 때와 같은 범위 |
| Main window only | `MQtUtil.mainWindow()` 위젯에 `setStyleSheet` (`Framework/qt/maya_window.py` 재사용) | 메인창과 그 자식만. 부모가 메인창이 아닌 창 · 일부 팝업은 빠진다. 복구도 그 위젯 시트만 |

두 범위의 원본은 **따로** 기록한다(T1 과 같은 프로퍼티 방식, 키만 다르게).

---

## 3. 툴 설계

### 3-1. 구조 (arch B, in-Maya)

```
tools/A00660_MayaUITheme/
├── __init__.py / launch.py      # run() - 창은 load_theme_to_widget 으로 자기 테마만 (사고 재발 금지)
├── __dragDrop_A00660.py         # 셸프 설치 (고유 이름 규칙)
├── icon.png
├── app/
│   ├── config/version.py
│   ├── core/
│   │   ├── qss_filter.py        # Colors only 필터 - 순수 파이썬 (Qt · 마야 불필요)
│   │   └── ui_theme.py          # list_themes / build_qss / apply / restore / state  (Qt 만, 마야 불필요)
│   └── ui/main_window.py
└── tests/
    ├── test_qss_filter.py       # 블록 · 선언 파싱, 크기 속성 제거, 주석 · url() 보존
    └── test_ui_theme_roundtrip.py  # offscreen QApplication: 원본 -> apply -> 리로드 흉내 -> restore == 원본
```

core 는 **마야를 몰라도** 된다 — 대상이 `QApplication`(또는 넘겨받은 위젯)일 뿐이라 offscreen Qt 로 전부 시험된다.
마야가 필요한 건 "Main window only" 의 메인창 포인터 하나이고, 그건 ui 쪽에서 넘긴다.

### 3-2. 화면

```
┌ Maya UI Theme ─────────────────────────────┐
│ Theme   [ teal_dark              ▼]        │
│         ■■■■  (배경 · 글자 · 버튼 · 강조 견본) │
│ Scope   (•) Whole application              │
│         ( ) Main window only               │
│ [x] Colors only (keep Maya's sizes)        │
│                                            │
│ [ Apply ]                 [ Restore ]      │
│ Status : Applied teal_dark (colors only)   │
│ ┌ log ─────────────────────────────────┐   │
└────────────────────────────────────────────┘
```

- **Apply** — 처음이면 원본을 찍고 적용, 이미 적용 중이면 **원본은 그대로 두고** 테마만 바꿔 끼운다.
- **Restore** — 원본 복원 후 프로퍼티 삭제. 적용 중이 아니면 "Nothing to restore". T5 불일치면 경고 + `Force Restore` 확인.
- **Status** — 창을 닫았다 다시 열어도 프로퍼티를 읽어 "지금 무엇이 걸려 있는지" 보여 준다.
- 창을 닫아도 테마는 **유지**(닫기 = 복구 아님). 비상용으로 셸프 · 스크립트 한 줄 복구도 둔다:
  `import tools.A00660_MayaUITheme as t; t.restore()`
- UI 문자열은 전부 영어, 로그도 영어(전역 규칙 6장).

---

## 4. 하지 않는 것

- 마야 **팔레트 · `QStyle` · `displayRGBColor`(뷰포트 / 와이어 색)** 는 건드리지 않는다 — 되돌릴 것이 하나(스타일시트)여야 복구가 확실하다.
- 기존 `Framework/styles/*.qss` 파일은 **수정하지 않는다**. 마야용 조정은 필터(T2)와 보정 블록(P3)으로 적용 시점에만.
- 마야 시작 시 자동 적용은 1차 범위 밖(P4, 원하면).

---

## 5. 단계

| 단계 | 내용 | 확인 |
|------|------|------|
| **P0 GUI 탐침** | 마야 2023 / 2024 에서 스크립트 에디터로: 원래 `app.styleSheet()` 길이 · 앞부분 기록, `teal_dark` 원본 / Colors only 각각 적용 · 복구 시간(ms), 스크린샷(메인창 · 채널박스 · AE · 아웃라이너 · 그래프 에디터 · 셸프) | **사용자 GUI 필요** - 스니펫을 계획서 부록으로 준비 |
| P1 core | `qss_filter.py` + `ui_theme.py`, 시험 두 개 | mayapy / python offscreen 시험 통과 |
| P2 UI | 창 · 드롭 파일 · 아이콘 · docs/A00660_MayaUITheme.md | mayapy 로 창 생성 · Apply / Restore 핸들러 호출 |
| P3 마야 보정 | P0 스크린샷에서 안 따라온 위젯 중 qss 로 잡히는 것만 `objectName` 선택자로 보정 블록 | GUI 확인 |
| P4 (선택) | 마야 시작 시 마지막 테마 자동 적용 - `A00230_StartupTool` 연동 | 사용자 결정 |

---

## 6. 사용자 결정 (2026-12-02)

1. **기본 범위 = Whole application** (Main window only 는 옵션으로 남김).
2. **`Colors only` 기본 켬.**
3. **마야를 켤 때는 기본 마야 UI** — 시작 시 자동 적용(P4) 하지 않는다. 고른 테마 이름만 기억(선택), 걸지는 않는다.

### 구현에서 새로 안 것

- **Colors only 도 버튼 크기를 그대로 지키지는 못한다** — QPushButton 에 border 가 걸리면 Qt 가 기본 스타일 여백을 버려
  오히려 줄어든다(오프스크린 실측 25 / 30 / 19 px). T2 의 "크기 유지" 는 "padding 으로 부풀지 않는다" 까지만 성립.
  P0 에서 마야 셸프 · AE 버튼 모양을 보고, 필요하면 버튼에만 `padding` 을 남기는 등 조정(P3).

---

## 부록 A. P0 탐침 스니펫 (마야 스크립트 에디터, Python)

```python
import time
from Framework.qt.qt import QApplication
from Framework.themes.theme_manager import ThemeManager, _read_qss
import os

app = QApplication.instance()
orig = app.styleSheet()
print("original length :", len(orig))
print("original head   :", repr(orig[:300]))

qss = _read_qss(os.path.join(ThemeManager.get_root(), "styles", "teal_dark.qss"))
t = time.time(); app.setStyleSheet(qss); QApplication.processEvents()
print("apply ms   :", int((time.time() - t) * 1000))
# ... 스크린샷을 찍은 뒤 ...
t = time.time(); app.setStyleSheet(orig); QApplication.processEvents()
print("restore ms :", int((time.time() - t) * 1000))
print("restored exactly :", app.styleSheet() == orig)
```
