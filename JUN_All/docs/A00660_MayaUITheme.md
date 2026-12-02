---
title: A00660_MayaUITheme 사용법
aliases: [Maya UI Theme, MayaUITheme, A00660, 마야 UI 테마]
tags: [maya-python, tool-guide, qss, theme, ui, pyside]
updated: 2026-12-02
---

# A00660_MayaUITheme 사용법

마야 **전체 UI** 의 색을 `Framework/styles/*.qss` 중 하나로 바꾸고(**Apply**), **원래 마야 UI 로 되돌린다**(**Restore**).
in-Maya PySide 툴(arch B). 계획 · 진단은 [`plans/A00660_MayaUITheme_plan.md`](plans/A00660_MayaUITheme_plan.md).

- **버전**: `app/config/version.py` (v01.02 — **Tint 탭: 마야 원래 UI 의 명도 · 채도 그대로, 색상만**(§1-C) · v01.01 — **토글 버튼 켜짐 / 꺼짐이 같은 모양이던 문제** → 마야용 qss 폴더
  `Framework/styles/maya_ui/` + **State Check**(§1-B) · v01.00 — 첫 버전)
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

## 1-B. 켜짐 / 꺼짐이 구분되게 (v01.01)

**보고**: purple_dark 로 바꾼 뒤 핫키 F1(메시가 선택되지 않게 토글)을 누르면, 켜진 상태와 꺼진 상태의 **아이콘 모양이 같았다.**

**원인**: 툴 창용 qss(`Framework/styles/*.qss`)에는 **버튼의 `:checked` 규칙이 없다** — 22개 테마 모두 `:checked` 는
체크박스 · 라디오의 작은 표시(indicator)에만 있고, `QToolButton` 규칙은 아예 없다. 그런데 앱 전역에 `QWidget { background-color }`
가 걸리면 Qt 스타일시트 엔진이 버튼 배경을 **그 한 색으로 직접 칠해**, 마야가 원래 그리던 켜짐 하이라이트가 사라진다.
오프스크린 재현: purple_dark 에서 checkable `QPushButton` 의 두 상태가 **픽셀까지 같다**(스타일시트 없을 땐 다르다).
같은 이유로 **비활성 글자도 활성과 같은 색**이었다(테마가 글자색 하나를 모든 상태에 건다 — `#e6e6e6` / `#e6e6e6`).

**고친 것 — 마야용 qss 새 폴더 `Framework/styles/maya_ui/`** (22개, 테마 이름 그대로)

- 툴 창 qss 를 고치면 **모든 JUN 툴 창이 함께 바뀌므로** 손대지 않고, 마야에 걸 글을 따로 둔다.
- 파일 = **원본 테마의 색 선언(Colors only)** + **상태 블록**(그 테마 색에서 계산):

| 상태 | 규칙 | 모양 |
|------|------|------|
| 아이콘 버튼 켜짐 (상태 줄 · 패널 툴바 · 셸프) | `QToolButton:checked` | 강조색 칠 + 밝은 테두리 |
| 아이콘 버튼 꺼짐 | `QToolButton` | 투명 + 투명 테두리(켜져도 크기가 안 바뀌게 1px 자리 고정) |
| 마우스 올림 / 누름 | `QToolButton:hover` / `:pressed` | 옅은 칠 + 강조 테두리 / 어두운 칠 |
| 글자 버튼 켜짐 | `QPushButton:checked` | 평소가 강조색이라 **눌려 들어간 어두운 칠 + 글자색 테두리** |
| 마야 전용 버튼 클래스 | `QAbstractButton:checked` | 강조색 (체크박스 · 라디오는 다시 원래대로) |
| 비활성 글자 | `QWidget:disabled` · `QMenu::item:disabled` | 테마의 비활성 회색 |
| 선택 행 | `QTableView / QListView / QTreeView ::item:selected` | 강조색 (채널박스 · 아웃라이너 · 리스트) |

- 툴은 이 폴더의 파일을 건다. **Colors only 끔** = 원본 테마 전체(크기 포함) + 마야용 파일(뒤에 와서 상태 규칙이 이긴다).
- **손으로 고쳐도 된다.** 파일 머리에 본문 해시가 있어, 고친 파일은 다시 생성해도 덮지 않는다.
  다시 생성: `JUN_All` 에서 `python -m tools.A00660_MayaUITheme.app.core.maya_qss` (`--force` = 고친 파일도 덮기).
  새 테마 qss 를 추가하고 생성을 안 돌렸으면 툴이 그 자리에서 만들어 쓴다(로그에 `generated on the fly`).

### State Check — 마야 안에서 직접 확인

마야가 어떤 버튼 클래스를 쓰는지는 화면 없이 알 수 없다. 그래서 마야 안에서 재는 도구를 넣었다.

1. **Snapshot** — 보이는 토글 버튼 전부의 켜짐 여부와 **그 순간 그림**을 찍는다(버튼은 누르지 않는다). 로그에 클래스별 개수.
2. 마야에서 핫키(F1 등)를 누르거나 토글을 클릭한다.
3. **Compare** — 상태가 바뀐 버튼마다 `ok, looks different` 또는 `[warning] LOOKS THE SAME` 과 클래스 · 이름 · 툴팁을 찍는다.
   같은 모양이 남아 있으면 마지막 줄에 **규칙이 필요한 클래스 이름**이 나온다 — 그 로그를 주면 `maya_ui` 에 규칙을 더한다.

## 1-C. Tint — 마야 원래 모습 그대로, 색상만 (v01.02, 기본 탭)

**요청**: 기존 마야 UI 와 같은 명도 · 채도로, 색만 다르게.

**방식**: qss 를 덧씌우지 않고 **앱 QPalette**(마야가 버튼 · 창을 그릴 때 쓰는 색표)를 바꾼다.
마야가 자기 방식으로 그리기 때문에 **켜짐 / 꺼짐 같은 상태 표현이 마야 그대로** 남는다(qss 의 §1-B 문제가 원천적으로 없다).

**★ 마야 UI 는 대부분 회색(채도 0)이다.** 채도 0 은 색상을 바꿔도 같은 색이라, "명도 · 채도 그대로 색상만" 을 글자 그대로
하면 바뀌는 곳은 선택 · 강조 파랑뿐이다. 그래서 두 갈래로 조절한다:

| 조절 | 대상 | 바뀌는 것 |
|------|------|-----------|
| **Hue** (0 ~ 359) | 아래 둘 다 | 새 색상 |
| **Accent** (체크, 기본 켬) | 원래 색이 있는 곳(채도 ≥ 15 % - 선택 파랑 · 링크) | **명도 · 채도 그대로, 색상만** — 요청 그대로 |
| **Tint** (0 ~ 30 %) | 회색 | **명도 그대로**, 그 만큼의 채도. 0 이면 회색 그대로(= `Accent only` 프리셋) |

예 (Purple: hue 265 / tint 10 %): 선택 파랑 `#5285a6` → `#7552a6`, 바탕 회색 `#444444` → `#433d4b`.
명도는 HSL lightness 로 지킨다(같은 L 이라도 노랑이 파랑보다 밝아 보이는 것은 HSL 의 성질).

**프리셋** — `tools/A00660_MayaUITheme/data/tint_presets.json` 10 개(Purple · Blue · Teal · Green · Yellow · Brown · Coral ·
Red · Slate · Accent only). 이 파일에 항목을 더하거나 고치면 `Reload` 로 바로 보인다. 프리셋을 고른 뒤 Hue / Tint 를 손으로 바꿔도 된다.
견본 네 칸(Window · Base · Button · Highlight)이 **위 = 원래 마야 색 / 아래 = 이 Tint** 를 보여 준다.

- **Apply Tint** — 처음 걸 때 원래 팔레트를 앱 프로퍼티에 기억한다. 값을 바꿔 다시 걸어도 **원래 팔레트에서 다시 계산**(누적 없음).
- qss 테마와는 **한 번에 하나** — Tint 를 걸면 qss 테마를 먼저 걷어 내고, 그 반대도 같다. **Restore Original Maya UI** 는 둘 다 되돌린다.
- 마야를 켜면 늘 원래 색(팔레트도 마야 설정에 저장되지 않는다). 고른 프리셋 이름만 기억한다.
- **한계 (마야 GUI 확인 전)**: 마야 위젯 중 팔레트를 쓰지 않고 자기 색을 직접 칠하는 것(타임라인 · 일부 에디터)은 안 바뀔 수 있다.
  JUN 툴 창들은 자기 qss 를 가지므로 그대로다.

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
├── app/core/maya_qss.py     # 순수 파이썬 - 마야용 qss 생성기 (상태 색 계산 · 손 고침 감지) (v01.01)
├── app/core/palette_tint.py # Qt 만 - Tint (팔레트 색상 교체 · 프리셋 · 걸기 / 되돌리기) (v01.02)
├── data/tint_presets.json   # Tint 프리셋 (v01.02)
├── app/core/state_probe.py  # Qt 만 - State Check (Snapshot / Compare) (v01.01)
├── app/core/ui_theme.py     # Qt 만 - list_themes / build_qss / apply / restore / 범위
├── app/ui/main_window.py
└── tests/test_maya_ui_theme.py
```

## 5. 검증

`"C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" tests/test_maya_ui_theme.py` — 오프스크린 **66/66** (v01.02).
v01.02 추가분: Accent 는 명도 · 채도 그대로 색상만 · 회색은 명도 그대로 Tint · 모든 팔레트 역할 명도 유지 · 원래 팔레트 정확 복원 ·
다시 걸어도 누적 없음 · 리로드 안전 · Tint 아래에서도 토글 3종 구분 · qss 와 한 번에 하나 · 프리셋 · UI(탭 · 견본 · Apply / Restore).
v01.01 분: 47/47 →
v01.01 추가분: 고치기 전 qss 로 **같은 모양 재현** · 22개 테마 × 버튼 3종(QToolButton · QPushButton · 마야식 커스텀
QAbstractButton) × 두 모드 전부 켜짐 / 꺼짐이 다르게 그려짐 · 비활성 글자색 구분 · `maya_ui` 파일이 생성기 결과와 같음 ·
화살표 그림 경로 실재 · State Check 가 고치기 전엔 `LOOKS THE SAME` 을 잡고 고친 뒤엔 없음.
(오프스크린에는 글꼴이 없어 글자는 그려지지 않는다 — 글자색은 그림이 아니라 위젯 palette 로 비교.)
v01.00 분:
필터(22개 스타일 전부 크기 선언 0 · `@STYLES@` 치환 · url 보존) · 원본(빈 문자열 포함) 정확 복원 · **리로드 뒤에도 원본 유지** ·
테마 바꿔 끼우기 · 충돌 감지 / force · 범위 한 번에 하나 · 툴 창 자기 테마 유지 · UI Apply / Restore 로그 · `t.restore()`.
**마야 GUI 확인 대기.**
