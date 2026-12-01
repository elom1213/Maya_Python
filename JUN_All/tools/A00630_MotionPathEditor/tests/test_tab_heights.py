# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.30 - 탭을 바꿔도 맨 위 Paths 리스트 높이가 같다 (사용자 요청 2026-12-01)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_tab_heights.py
# tabFit 이 탭마다 창 높이를 맞추는데, Paths 리스트가 레이아웃 stretch 를 받아 창 높이 변화를 나눠 가졌다.
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scenes   # noqa: E402
from Framework.themes.theme_manager import ThemeManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_manager as pm   # noqa: E402
from tools.A00630_MotionPathEditor.app.ui import main_window as mw   # noqa: E402

saved_vars = {k: cmds.optionVar(q=mw.OPTVAR + k) for k in pm.DEFAULT_SETTINGS if cmds.optionVar(exists=mw.OPTVAR + k)}
for k in pm.DEFAULT_SETTINGS:
    cmds.optionVar(remove=mw.OPTVAR + k)

scenes.hierarchy(120)
win = mw.MainWindow()
ThemeManager.load_theme_to_widget(win, "blue_dark")
win.log = lambda text: None
win.manager.log = win.log
win.show()
for _ in range(5):
    app.processEvents()


def measure(index):
    win.tabs.setCurrentIndex(index)
    for _ in range(5):
        app.processEvents()
    return win.tsl_paths.height(), win.height(), win.tabs.height()


def heights_with_screen(max_h):
    """실제 마야처럼 tabFit 이 창을 화면 작업 영역(max_h)으로 자른다고 두고 탭마다 잰다."""
    win.tab_fit._max_height = lambda: max_h
    for i in (0, 1, 2, 1, 0):
        measure(i)
    return {i: measure(i) for i in (0, 1, 2)}


big = heights_with_screen(5000)                 # 모든 탭이 다 들어가는 큰 화면
mid = heights_with_screen(1200)                 # Path(약 1,060) 는 들어가고 Speed(약 1,400) 는 잘리는 화면 - GUI 보고 상황
small = heights_with_screen(700)                # 전부 잘리는 작은 화면
print("big   (paths list, window, tabs):", big)
print("mid   (paths list, window, tabs):", mid)
print("small (paths list, window, tabs):", small)
check("big screen: Paths list height same on Path / Speed / Ghost", len({h[0] for h in big.values()}) == 1, big)
check("mid screen (Speed tab cut by the screen): Paths list height still the same",
      len({h[0] for h in mid.values()}) == 1, mid)
check("small screen: Paths list height still the same", len({h[0] for h in small.values()}) == 1, small)
check("same Paths list height whatever the screen", big[0][0] == mid[1][0] == small[1][0], (big[0][0], mid[1][0], small[1][0]))
check("the window still fits each tab on a big screen", len({h[1] for h in big.values()}) == 3, big)
check("Paths list shows its buttons and rows (>= 150 px)", big[0][0] >= 150, big[0][0])

win.close()
app.processEvents()
for k in pm.DEFAULT_SETTINGS:
    cmds.optionVar(remove=mw.OPTVAR + k)
for k, v in saved_vars.items():
    if isinstance(v, int):
        cmds.optionVar(intValue=(mw.OPTVAR + k, v))
    elif isinstance(v, float):
        cmds.optionVar(floatValue=(mw.OPTVAR + k, v))
    else:
        cmds.optionVar(stringValue=(mw.OPTVAR + k, v))
_common.finish()
