# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-08
# B00000_License_Checker - launch entry point (Qt)
#
# 라이선스 파일(*.jlic)을 찾아 유효한지 알려 주는 검사기. 진입점이 두 개다.
#   run()  : 마야 안 - 셸프 버튼이 tools.B00000_License_Checker.run(True) 로 부른다
#   main() : 윈도우 스탠드얼론 - run_standalone.bat 또는 `python launch.py`
# 창(MainWindow)은 하나이고 부모 창만 다르다 (마야 메인 윈도우 / 없음).
# 계획서 docs/plans/B00000_License_Checker_plan.md

import sys, os

# dev 트리와 릴리즈본은 배치가 다르다 - 경로는 "있는 것"을 보고 정한다.
#   dev 트리 : Framework · config.py · dev/ 가 JUN_All 에 있고 모든 툴이 공유한다
#   릴리즈본 : Framework 는 툴 폴더 안에 동봉되고, config.py 와 dev/ 는 실리지 않는다
# 자세한 것은 docs/Release_Layout.md
TOOL_ROOT = os.path.dirname(os.path.abspath(__file__))

# tools 패키지를 담은 폴더 (dev: JUN_All, 릴리즈: 저장소 루트)
ROOT = os.path.abspath(
    os.path.join(
        TOOL_ROOT,
        "..",
        ".."
    )
)

# 툴 폴더 안에 Framework 가 동봉돼 있으면 릴리즈본이다.
IS_RELEASE = os.path.isdir(os.path.join(TOOL_ROOT, "Framework"))

# Framework 가 실제로 있는 곳과 tools 패키지 루트를 둘 다 sys.path 에 올린다.
for _path in ((TOOL_ROOT, ROOT) if IS_RELEASE else (ROOT,)):
    if _path not in sys.path:
        sys.path.append(_path)


if IS_RELEASE:
    # 릴리즈본에는 config.py 도 dev/reloader_v02 도 없다 - 리로드 없이 그냥 연다.
    DEV_MODE = False
else:
    import config as jun_config                 # JUN_All/config.py
    DEV_MODE = bool(getattr(jun_config, "DEV_MODE", False))

from Framework.themes.theme_manager import ThemeManager

THEME = "slate_dark"
APP_USER_MODEL_ID = "JUN.B00000.LicenseChecker"

window_instance = None


def _icon_path():
    # svg 가 있으면 svg (작업표시줄 크기에서도 또렷하다), 없으면 png.
    for name in ("B00000_License_Checker.svg", "B00000_License_Checker.png"):
        path = os.path.join(TOOL_ROOT, "icon", name)
        if os.path.exists(path):
            return path
    return ""


def run(reload_module=True):
    """마야 진입점. reload_module=True 이고 DEV_MODE 면 패키지 트리를 리로드한 뒤 연다."""

    global window_instance

    if reload_module and DEV_MODE:
        # 자기 자신 + Framework 만 reload (다른 툴 창 닫힘 방지).
        # dev/ 는 릴리즈본에 없다 - DEV_MODE 가 꺼져 있으므로 여기까지 오지 않는다.
        from dev.reloader_v02 import reload_for_tool
        reload_for_tool("tools.B00000_License_Checker")

    # 리로드 후 갱신된 클래스를 잡기 위해 지역 import.
    from tools.B00000_License_Checker.app.ui.main_window import MainWindow, WINDOW_OBJECT_NAME
    from Framework.qt.qt import QApplication
    from Framework.qt.maya_window import maya_main_window

    # objectName 으로 떠 있는 기존 창을 모두 닫는다 (창 누적 방지).
    for w in QApplication.topLevelWidgets():
        if w.objectName() == WINDOW_OBJECT_NAME:
            try:
                w.close()
                w.deleteLater()
            except:
                pass

    window_instance = MainWindow(maya_main_window())

    ThemeManager.load_theme_to_widget(window_instance, THEME)     # 이 창에만 - 마야 전역에 걸지 않는다

    window_instance.show()

    return window_instance


def _set_windows_app_id():
    # 작업표시줄이 python / mayapy 아이콘 대신 이 창의 아이콘을 쓰게 한다. QApplication 보다 먼저.
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


def main():
    """스탠드얼론 진입점. 마야 없이 (mayapy 또는 PySide 가 깔린 python 으로) 연다."""

    from Framework.qt.qt import QApplication, QIcon
    from tools.B00000_License_Checker.app.ui.main_window import MainWindow

    _set_windows_app_id()

    app = QApplication.instance() or QApplication(sys.argv)

    icon = _icon_path()
    if icon:
        app.setWindowIcon(QIcon(icon))

    window = MainWindow(None)
    ThemeManager.load_theme_to_widget(window, THEME)
    window.show()

    # exec_ 는 PySide2 · PySide6 양쪽에 있다.
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
