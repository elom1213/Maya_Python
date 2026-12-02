# -*- coding: utf-8 -*-
# A00660_MayaUITheme - version info
#
# 01.00  첫 버전 (계획서 docs/plans/A00660_MayaUITheme_plan.md). Framework/styles 의 qss 를 마야 전체 UI 에
#        걸고(Apply) 원래 마야 UI 로 되돌린다(Restore).
#        - 범위 Whole application(기본, QApplication) / Main window only - 한 번에 한 범위
#        - Colors only(기본 켬) : padding · margin · font · 크기 선언을 걷어 색만 - 마야 레이아웃 유지
#        - 원본 시트는 QApplication(대상) 동적 프로퍼티에 보관 - 리로드 · 창 닫기 · 테마 바꿔 끼우기에도 원본 유지
#        - 그 사이 다른 코드가 시트를 바꿨으면 Restore 가 묻는다. 비상 복구 t.restore()
#        - 마야를 켤 때는 늘 기본 마야 UI (시작 시 다시 걸지 않는다)

# 01.01  켜짐 / 꺼짐이 같은 모양이던 문제 (사용자 보고: purple_dark 에서 F1 메시 선택 막기 토글 아이콘이 그대로).
#        원인 = 툴 창 qss 에 버튼 :checked 규칙이 없어 앱 전역 QWidget 배경이 두 상태를 같은 색으로 칠함
#        (오프스크린 재현 : checkable QPushButton 두 상태가 픽셀까지 같다).
#        - 마야용 qss 새 폴더 Framework/styles/maya_ui/ (22 개, 생성기 app/core/maya_qss.py) = 색 + 상태 규칙
#          (QAbstractButton / QToolButton / QPushButton :checked · hover · pressed, 비활성 글자, 모든 뷰의 선택 행)
#        - 툴은 마야용 파일을 건다. Colors only 끔 = 원본 테마 전체 + 마야용 파일. 손으로 고친 파일은 재생성이 덮지 않음
#        - State Check : Snapshot -> 핫키 -> Compare 로 "상태는 바뀌었는데 모양이 같은" 버튼을 마야 안에서 찾는다

# 01.02  Tint 탭(기본) - 마야 원래 UI 의 명도 · 채도는 그대로, 색상(hue)만 바꾼다. qss 가 아니라 앱 QPalette 를 바꿔
#        마야가 버튼을 그리는 방식(켜짐 / 꺼짐 표현)이 그대로 남는다. 마야 회색은 채도 0 이라 색상만으로는 안 바뀌므로
#        Accent(원래 색 있는 곳 = H 만 교체) + Tint(회색에 0 ~ 30 % 채도, 명도 그대로) 두 갈래.
#        프리셋 data/tint_presets.json 10 개(Purple · Blue · Teal ... · Accent only). qss 테마와는 한 번에 하나,
#        Restore 는 둘 다. 탭 = Tint / Theme (qss), 창 높이는 공용 tabFit.

VERSION = "01.02"
LAST_UPDATE = "2026-12-02"
