---
title: A00660_MayaUITheme 사용법
aliases: [Maya UI Theme, MayaUITheme, A00660, 마야 UI 테마]
tags: [maya-python, tool-guide, qss, theme, ui, pyside]
updated: 2026-12-02
---

# A00660_MayaUITheme 사용법

마야 **전체 UI** 의 색을 `Framework/styles/*.qss` 중 하나로 바꾸고(**Apply**), **원래 마야 UI 로 되돌린다**(**Restore**).
in-Maya PySide 툴(arch B). 계획 · 진단은 [`plans/A00660_MayaUITheme_plan.md`](plans/A00660_MayaUITheme_plan.md).

- **버전**: `app/config/version.py` (v01.00 — 첫 버전)
- **설치**: `__dragDrop_A00660.py` 를 Maya 뷰포트로 드래그&드롭 → 셸프 버튼 **UITheme** → `tools.A00660_MayaUITheme.run(True)`.
  런처(A00370) `UTIL` 프로파일의 `Scene` 칸에도 있다.
- **마야를 켜면 늘 기본 마야 UI** — 테마는 그 마야 세션 동안만 걸린다. 시작 때 다시 걸지 않는다.

---

## 1. 쓰는 법

```
┌ Maya UI Theme v01.00 ──────────────────────┐
│ Theme   [ teal_dark              ▼][Reload]│
│         [Background][Text][Button][Highl.] │  ← 견본
│ Options (•) Whole application              │
│         ( ) Main window only               │
│         [x] Colors only (keep Maya's sizes)│
│ [ Apply ]                 [ Restore ]      │
│ Status : applied teal_dark (colors only)   │
│          on the whole application          │
│ ┌ log ─────────────────────────────────┐   │
└────────────────────────────────────────────┘
```

1. **Theme** 에서 스타일을 고른다. 견본 네 칸이 배경 · 글자 · 버튼 · 강조 색을 보여 준다.
   밝은 테마는 `(light - icons may fade)` 표시 — 마야 아이콘은 어두운 배경용이라 묻힐 수 있다.
2. **Apply** — 마야 UI 에 건다. **처음 걸 때 원래 마야 UI 를 기억**하고, 다른 테마로 바꿔 끼워도 그 기억은 그대로다.
3. **Restore** — 원래 마야 UI 로. 몇 번을 바꿔 끼웠든 처음 상태로 돌아간다.

- **이 툴 창은 자기 테마(`slate_dark`)를 유지한다** — 위젯 시트가 앱 시트보다 우선이라 마야 색과 섞이지 않는다.
  다른 JUN 툴 창들도 마찬가지로 자기 테마를 지킨다.
- **창을 닫아도 테마는 그대로**다(닫기 = 복구 아님). 다시 열면 Status 가 지금 걸린 테마를 보여 준다.
- 고른 테마 이름은 기억된다(`optionVar A00660_lastTheme`) — **선택만**, 다시 걸지는 않는다.

### 옵션

| 옵션 | 기본 | 뜻 |
|------|------|----|
| **Whole application** | ✔ | `QApplication` 에 건다 — 메인창 · 떠 있는 에디터 · 다이얼로그 · 메뉴 전부 |
| Main window only | | 마야 메인창과 그 자식에만. 메인창 자식이 아닌 창은 마야 색 그대로 |
| **Colors only** | ✔ | `padding · margin · font · width/height · min-/max- · border-radius · spacing` 선언을 빼고 **색만** 건다 |

한 번에 **한 범위**만 걸린다 — 다른 범위로 Apply 하면 앞 범위는 먼저 되돌린다.

### 비상 복구 (창 없이)

스크립트 에디터(Python) 한 줄:

```python
import tools.A00660_MayaUITheme as t; t.restore()
```

그래도 이상하면 **마야를 다시 켠다** — 앱 스타일시트는 마야 설정에 저장되지 않으므로 항상 원래 UI 로 뜬다.

---

## 2. 원리

예전 A00510_release_builder v01.04 의 **사고**(`launch` 가 마야 안에서 `QApplication.setStyleSheet` 를 불러 마야 전체가
`dark.qss` 로 바뀜)를 의도적으로, 되돌릴 수 있게 일으킨다.

- **Apply** = `QApplication.instance().setStyleSheet(qss)`.
- **원본 보관** — 걸기 직전의 `styleSheet()` 문자열을 **`QApplication` 동적 프로퍼티** `JUN_A00660_original` 에 둔다.
  모듈 전역에 두면 `run(True)` 리로드가 값을 비우고, 다음 Apply 가 **이미 물든 시트를 원본으로** 찍어 Restore 가 안 된다.
  프로퍼티는 마야 세션 동안 살아 있다. 원본이 빈 문자열이어도 그대로 기억한다.
- **Restore** = 원본 문자열을 그대로 다시 넣고 프로퍼티를 지운다.
- **충돌 감지** — 우리가 넣은 시트도 `JUN_A00660_applied` 에 적어 둔다. Restore 때 지금 시트가 그것과 다르면(다른 코드가
  그 사이 `setStyleSheet` 를 불렀다) 바로 되돌리지 않고 **묻는다** — 되돌리면 그 다른 변경도 함께 사라지기 때문.
- 팔레트 · `QStyle` · 뷰포트 색(`displayRGBColor`)은 건드리지 않는다 — 되돌릴 것을 스타일시트 하나로 묶어 복구를 확실히 한다.
- 기존 `Framework/styles/*.qss` 파일은 수정하지 않는다. Colors only 필터는 적용 순간에 글만 걸러 쓴다(`app/core/qss_filter.py`).

## 3. 한계 (알고 쓸 것)

- **Colors only 도 크기를 완전히 지키지는 못한다.** QPushButton 에 `border` 같은 색 선언이 걸리면 Qt 가 기본 스타일의 여백을
  버린다 — 오프스크린 실측 버튼 높이 **원래 25 / qss 그대로 30 / Colors only 19 px**. `padding: 8px` 로 부푸는 것은 막지만,
  마야 버튼이 조금 납작해질 수 있다. 마야 GUI 에서의 실제 모양은 아직 확인 전(계획서 P0).
- **마야가 직접 그리는 곳은 색이 안 바뀐다** — 타임라인 · 레인지 슬라이더 · 뷰포트 · 그래프 에디터 커브 영역 · 노드 에디터 캔버스 등.
- 적용 · 복구 때 마야의 모든 위젯을 다시 그리므로 잠깐 멈출 수 있다 — 걸린 시간을 로그에 ms 로 남긴다.

## 4. 구조

```
tools/A00660_MayaUITheme/
├── __init__.py              # run() · restore() (비상 복구)
├── launch.py                # 창에는 load_theme_to_widget 만 - 앱 시트는 Apply 전까지 안 건드린다
├── __dragDrop_A00660.py
├── icon/A00660_MayaUITheme.svg / .png
├── app/config/version.py
├── app/core/qss_filter.py   # 순수 파이썬 - 블록 파싱 · Colors only · 견본 색
├── app/core/ui_theme.py     # Qt 만 - list_themes / build_qss / apply / restore / 범위
├── app/ui/main_window.py
└── tests/test_maya_ui_theme.py
```

## 5. 검증

`"C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" tests/test_maya_ui_theme.py` — 오프스크린 **34/34**.
필터(22개 스타일 전부 크기 선언 0 · `@STYLES@` 치환 · url 보존) · 원본(빈 문자열 포함) 정확 복원 · **리로드 뒤에도 원본 유지** ·
테마 바꿔 끼우기 · 충돌 감지 / force · 범위 한 번에 하나 · 툴 창 자기 테마 유지 · UI Apply / Restore 로그 · `t.restore()`.
**마야 GUI 확인 대기.**
