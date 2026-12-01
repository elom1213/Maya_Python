# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - launch entry point (Qt)
#
# 조인트마다 plane 을 두고 메시를 나눠 바인딩하는 in-Maya PySide 툴 (Kangaroo Segments 재구현).
# 계획서 docs/plans/A00650_SegmentSkin_plan.md

import sys, os

# dev 트리와 릴리즈본은 배치가 다르다 - 경로는 "있는 것"을 보고 정한다 (docs/Release_Layout.md).
#   dev 트리 : Framework · config.py · dev/ 가 JUN_All 에 있고 모든 툴이 공유한다
#   릴리즈본 : Framework 는 툴 폴더 안에 동봉되고, config.py 와 dev/ 는 실리지 않는다
TOOL_ROOT = os.path.dirname(os.path.abspath(__file__))

# tools 패키지를 담은 폴더 (dev: JUN_All, 릴리즈: 저장소 루트)
ROOT = os.path.abspath(os.path.join(TOOL_ROOT, "..", ".."))

# 툴 폴더 안에 Framework 가 동봉돼 있으면 릴리즈본이다.
IS_RELEASE = os.path.isdir(os.path.join(TOOL_ROOT, "Framework"))

for _path in ((TOOL_ROOT, ROOT) if IS_RELEASE else (ROOT,)):
    if _path not in sys.path:
        sys.path.append(_path)


if IS_RELEASE:
    DEV_MODE = False
else:
    import config as jun_config                 # JUN_All/config.py
    DEV_MODE = bool(getattr(jun_config, "DEV_MODE", False))

from Framework.themes.theme_manager import ThemeManager


window_instance = None

#: 스킨 계열 툴 색 (A00275_skinTool_V01 과 같다)
THEME = "green_dark"


def run(reload_module=True):
    """UI 실행 진입점. 셸프 버튼은 run(True) 로 부른다 (DEV_MODE 면 이 툴 + Framework 리로드)."""

    global window_instance

    if reload_module and DEV_MODE:
        from dev.reloader_v02 import reload_for_tool
        reload_for_tool("tools.A00650_SegmentSkin")

    # 리로드 후 갱신된 클래스를 잡기 위해 지역 import.
    from tools.A00650_SegmentSkin.app.ui.main_window import MainWindow, WINDOW_OBJECT_NAME
    from Framework.qt.qt import QApplication

    # objectName 으로 떠 있는 기존 창을 모두 닫는다 (창 누적 방지).
    for w in QApplication.topLevelWidgets():
        if w.objectName() == WINDOW_OBJECT_NAME:
            try:
                w.close()
                w.deleteLater()
            except Exception:                              # noqa: BLE001
                pass

    window_instance = MainWindow()
    ThemeManager.load_theme_to_widget(window_instance, THEME)
    window_instance.show()
    return window_instance
