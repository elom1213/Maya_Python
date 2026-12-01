# -*- coding: utf-8 -*-
# A00650_SegmentSkin - 창 · 탭 오프스크린 시험 (S0 뼈대, 단계마다 늘린다)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_ui_offscreen.py
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402  (QApplication 을 standalone 보다 먼저)
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402

from Framework.themes.theme_manager import ThemeManager   # noqa: E402
import tools.A00650_SegmentSkin as tool   # noqa: E402
from tools.A00650_SegmentSkin import launch   # noqa: E402
from tools.A00650_SegmentSkin.app.config import version   # noqa: E402
from tools.A00650_SegmentSkin.app.ui import main_window as mw   # noqa: E402

cmds.file(new=True, force=True)

# ---- S0: 창 · 탭
win = launch.run(reload_module=False)
for _ in range(5):
    app.processEvents()
check("run() opens the window", win is not None and win.isVisible())
check("title has the version", win.windowTitle() == "A00650 SegmentSkin v" + version.VERSION, win.windowTitle())
check("object name (single instance key)", win.objectName() == mw.WINDOW_OBJECT_NAME)
names = [win.tabs.tabText(i) for i in range(win.tabs.count())]
check("4 tabs in work order", names == ["Planes", "Mirror", "Skin", "Proxy"], names)
check("every tab has a tooltip", all(win.tabs.tabToolTip(i) for i in range(win.tabs.count())))

win.log("hello A00650")
check("log writes to the shared log view", "hello A00650" in win.log_view.toPlainText())

heights = []
for i in range(win.tabs.count()):
    win.tabs.setCurrentIndex(i)
    for _ in range(3):
        app.processEvents()
    heights.append(win.height())
check("tabFit: switching tabs works", len(heights) == 4 and all(h > 0 for h in heights), heights)

# 다시 run() = 옛 창을 닫고 하나만
win2 = launch.run(reload_module=False)
for _ in range(5):
    app.processEvents()
alive = [w for w in QApplication.topLevelWidgets() if w.objectName() == mw.WINDOW_OBJECT_NAME and w.isVisible()]
check("run() again keeps a single window", len(alive) == 1 and alive[0] is win2, len(alive))

check("package exposes run()", callable(tool.run))

# 드롭 파일 · 아이콘
tool_dir = os.path.dirname(os.path.dirname(os.path.abspath(mw.__file__)))
tool_dir = os.path.dirname(tool_dir)
drop = os.path.join(tool_dir, "__dragDrop_A00650.py")
check("drag & drop installer exists", os.path.isfile(drop))
src = open(drop, encoding="utf-8").read() if os.path.isfile(drop) else ""
check("drop installer runs this tool", "A00650_SegmentSkin.run(True)" in src and "A00630" not in src)
for ext in ("svg", "png"):
    check("icon ." + ext, os.path.isfile(os.path.join(tool_dir, "icon", "A00650_SegmentSkin." + ext)))

win2.close()
_common.finish()
