# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-10
# B00010_License_Test - 릴리즈본의 라이선스 차단이 실제로 걸리는지 보는 시험용 툴 (Qt)
#
# 01.00  첫 버전. 릴리즈 빌더가 이 파일의 run() 맨 앞에 라이선스 검사 블록을 넣는다.
#        라이선스가 유효하면 이 창이 열리고, 아니면(없음 · 만료 · 해지 · 다른 PC) 차단 안내창만 뜬다.
#
# 왜 따로 있나 - 개발 PC 의 마야는 userSetup 으로 dev 트리(JUN_All)를 먼저 경로에 올린다. 그래서
# 릴리즈본 셸프 버튼을 눌러도 `import tools.A00330_NamingTool` 은 **검사 블록이 없는 dev 사본**을
# 불러, 해지한 라이선스로도 툴이 열린다 (2026-12-10 에 겪음). 이 툴은 그 영향을 받지 않게 만든다.
#   - 셸프 버튼이 `import tools.<이름>` 이 아니라 **이 파일을 경로로 직접** 불러온다 (__dragDrop_B00010.py)
#   - 그래서 이 파일은 `tools.B00010_License_Test...` 를 import 하지 않는다 - 창까지 이 파일 하나에 있다
#     (다른 Qt 툴의 app/core · app/ui 분리를 따르지 않는 이유)
#   - 창이 "어느 사본이 실행됐는지 · 검사 블록이 들어 있는지" 를 보여 준다
#
# 진입점 : run() = 마야 셸프 / main() = `python launch.py` (스탠드얼론)
# 모든 UI 문자열/로그는 영어.

import os
import sys

TOOL_NAME = "B00010_License_Test"
VERSION = "01.00"
LAST_UPDATE = "2026-12-10"

TOOL_ROOT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(TOOL_ROOT, "..", ".."))

# 툴 폴더 안에 Framework 가 동봉돼 있으면 릴리즈본이다 (docs/Release_Layout.md).
IS_RELEASE = os.path.isdir(os.path.join(TOOL_ROOT, "Framework"))

for _path in ((TOOL_ROOT, ROOT) if IS_RELEASE else (ROOT,)):
    if _path not in sys.path:
        sys.path.append(_path)

THEME = "slate_dark"
WINDOW_OBJECT_NAME = "JUN_B00010_License_Test_window"

# 결과 띠 색 (배경, 글자)
BANNER_OK = ("#2e6b47", "#eafff2")
BANNER_WARN = ("#7a6320", "#fff7dc")
BANNER_FAIL = ("#7c2f2f", "#ffecec")

window_instance = None


def guard_injected():
    """이 파일에 릴리즈 빌더의 검사 블록이 들어 있는가.

    찾는 글자를 한 덩어리로 적지 않는다 - 적으면 빌더가 '이미 넣었다' 고 보고 주입을 건너뛴다.
    """
    marker = "# --- JUN license " + "guard"
    try:
        with open(os.path.abspath(__file__), "r", encoding="utf-8") as f:
            return marker in f.read()
    except Exception:
        return False


def current_verdict():
    """지금 이 PC 의 판정. 릴리즈 툴의 guard 와 같은 순서 (오프라인 검사 -> 온라인 해지 · 오프라인 수명)."""
    from Framework.license import jun_license as JL
    offline = JL.best(JL.evaluate_all(TOOL_NAME)) or JL.not_found_result()
    return JL.evaluate_online(offline) if offline.ok else offline


def _icon_path():
    for name in (TOOL_NAME + ".svg", TOOL_NAME + ".png"):
        path = os.path.join(TOOL_ROOT, "icon", name)
        if os.path.exists(path):
            return path
    return ""


def _build_window(parent):
    """창 클래스를 여기서 만든다 - Qt import 를 run() 뒤로 미뤄, 검사 블록이 먼저 돌게 한다."""
    from Framework.qt.qt import (QWidget, QVBoxLayout, QFormLayout, QGroupBox, QLabel, QLineEdit,
                                 QPushButton, QApplication, QIcon, Qt)
    from Framework.license import jun_license as JL

    class LicenseTestWindow(QWidget):

        def __init__(self, parent=None):
            super().__init__(parent)
            self.setObjectName(WINDOW_OBJECT_NAME)
            self.setWindowTitle("License Test v{0}".format(VERSION))
            self.setWindowFlags(Qt.Window)
            self.resize(540, 400)
            icon = _icon_path()
            if icon:
                self.setWindowIcon(QIcon(icon))

            self.has_guard = guard_injected()

            main = QVBoxLayout(self)

            self.lbl_banner = QLabel()
            self.lbl_banner.setAlignment(Qt.AlignCenter)
            self.lbl_banner.setWordWrap(True)
            self.lbl_banner.setMinimumHeight(70)
            main.addWidget(self.lbl_banner)

            box_copy = QGroupBox("This copy")
            form = QFormLayout(box_copy)
            self.lbl_build = QLabel()
            self.lbl_build.setWordWrap(True)
            form.addRow("Build", self.lbl_build)
            form.addRow("Loaded from", self._path_field(os.path.abspath(__file__)))
            form.addRow("License module", self._path_field(getattr(JL, "__file__", "?")))
            main.addWidget(box_copy)

            box_lic = QGroupBox("License on this PC (checked now)")
            form2 = QFormLayout(box_lic)
            self.lbl_status = QLabel("-")
            self.lbl_status.setWordWrap(True)
            self.lbl_id = QLabel("-")
            self.lbl_licensee = QLabel("-")
            self.lbl_expires = QLabel("-")
            self.le_file = self._path_field("-")
            form2.addRow("Result", self.lbl_status)
            form2.addRow("License ID", self.lbl_id)
            form2.addRow("Licensee", self.lbl_licensee)
            form2.addRow("Expires", self.lbl_expires)
            form2.addRow("File", self.le_file)
            main.addWidget(box_lic)

            self.btn_check = QPushButton("Check Again")
            self.btn_check.setToolTip("Run the license check again now.\n"
                                      "A revoked license can take about 5 minutes to show up after the push.")
            self.btn_check.clicked.connect(self.refresh)
            main.addWidget(self.btn_check)
            main.addStretch(1)

            self.refresh()

        @staticmethod
        def _path_field(text):
            # 경로는 띄어쓰기가 없어 QLabel 이면 창 폭을 밀어낸다 -> 읽기 전용 입력 칸.
            le = QLineEdit(text)
            le.setReadOnly(True)
            le.setCursorPosition(0)
            le.setToolTip(text)
            return le

        def _banner(self, colors, text):
            self.lbl_banner.setText(text)
            self.lbl_banner.setStyleSheet(
                "QLabel {{ background-color: {0}; color: {1}; border-radius: 4px; padding: 8px;"
                " font-weight: bold; }}".format(colors[0], colors[1]))

        def refresh(self, *_args):
            QApplication.processEvents()
            try:
                result = current_verdict()
            except Exception as exc:
                result = None
                self.lbl_status.setText("ERROR - the license check failed: {0}".format(exc))

            if self.has_guard:
                self.lbl_build.setText("Release build - the license check runs before this window opens.")
            else:
                self.lbl_build.setText("Development source - NO license check in this copy. It always opens.")

            passed = bool(result and result.ok)
            if result is not None:
                payload = result.payload
                self.lbl_status.setText("{0} - {1}".format(result.status, result.message))
                self.lbl_id.setText(str(payload.get("license_id") or "-"))
                self.lbl_licensee.setText(str(payload.get("licensee") or "-"))
                self.lbl_expires.setText(str(payload.get("expires") or "-"))
                self.le_file.setText(result.path or "-")
                self.le_file.setCursorPosition(0)
                self.le_file.setToolTip(result.path or "")

            if not self.has_guard:
                self._banner(BANNER_WARN,
                             "NOT A LICENSE TEST - THIS COPY HAS NO LICENSE CHECK\n"
                             "Install the copy from the release folder to test a license.\n"
                             "A licensed release tool would {0} on this PC right now.".format(
                                 "OPEN" if passed else "be BLOCKED"))
            elif passed:
                self._banner(BANNER_OK,
                             "LICENSE CHECK PASSED\n"
                             "This window opened because the license on this PC is valid.")
            else:
                self._banner(BANNER_FAIL,
                             "LICENSE IS NO LONGER VALID\n"
                             "This window is already open. Next time, this tool will be blocked.")

    return LicenseTestWindow(parent)


def run(reload_module=True):
    """마야 진입점. 릴리즈본에서는 이 줄 바로 아래에 라이선스 검사 블록이 들어간다."""

    global window_instance

    from Framework.qt.qt import QApplication
    from Framework.qt.maya_window import maya_main_window
    from Framework.themes.theme_manager import ThemeManager

    # objectName 으로 떠 있는 기존 창을 모두 닫는다 (창 누적 방지).
    for w in QApplication.topLevelWidgets():
        if w.objectName() == WINDOW_OBJECT_NAME:
            try:
                w.close()
                w.deleteLater()
            except Exception:
                pass

    window_instance = _build_window(maya_main_window())
    ThemeManager.load_theme_to_widget(window_instance, THEME)     # 이 창에만 - 마야 전역에 걸지 않는다
    window_instance.show()
    return window_instance


def main():
    """스탠드얼론 진입점 (`python launch.py`). run() 을 거치므로 검사 블록도 그대로 탄다."""
    from Framework.qt.qt import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    window = run(False)
    if window is None:
        return 1                      # 차단됨 - 안내창은 이미 떴다
    # exec_ 는 PySide2 · PySide6 양쪽에 있다.
    return app.exec_() if hasattr(app, "exec_") else app.exec()


if __name__ == "__main__":
    sys.exit(main())
