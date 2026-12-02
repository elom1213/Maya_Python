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

VERSION = "01.00"
LAST_UPDATE = "2026-12-02"
