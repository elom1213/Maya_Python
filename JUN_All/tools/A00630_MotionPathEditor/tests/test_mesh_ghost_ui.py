# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.29 - 메시 고스트 UI 오프스크린 시험 (mesh ghost 계획서 §6 U1~U11)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_mesh_ghost_ui.py
# QApplication 은 maya.standalone 보다 먼저 (메모 qapplication-before-maya-standalone).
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
from Framework.themes.theme_manager import ThemeManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_bridge   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import mesh_ghost as mg   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_manager as pm   # noqa: E402
from tools.A00630_MotionPathEditor.app.ui import main_window as mw   # noqa: E402

saved_vars = {k: cmds.optionVar(q=mw.OPTVAR + k) for k in pm.DEFAULT_SETTINGS if cmds.optionVar(exists=mw.OPTVAR + k)}
for k in pm.DEFAULT_SETTINGS:
    cmds.optionVar(remove=mw.OPTVAR + k)

cmds.file(new=True, force=True)
cmds.undoInfo(state=True, infinity=True)
body = cmds.polyCylinder(r=1, h=10, sx=24, sy=20, n="body")[0]
cmds.setKeyframe(body, at="translateX", t=1, v=0)
cmds.setKeyframe(body, at="translateX", t=20, v=10)
ctl = cmds.spaceLocator(n="ctl")[0]
cmds.setKeyframe(ctl, at="translateY", t=1, v=0)
cmds.setKeyframe(ctl, at="translateY", t=20, v=5)
cmds.playbackOptions(minTime=1, maxTime=20)
cmds.currentTime(10)
shape = cmds.listRelatives(body, shapes=True, fullPath=True)[0]

win = mw.MainWindow()
ThemeManager.load_theme_to_widget(win, "blue_dark")
logs = []
win.log = lambda text: logs.append(text)
win.manager.log = win.log
win.ghost.log = win.log
win.ghost.is_playing = lambda: False
win.show()
app.processEvents()

# ---------------------------------------------------------------- U1 · U2 배치
radios = win.show_buttons.buttons()
check("U1 Show radios (3) outside the tabs, default Paths + Ghosts",
      len(radios) == 3 and all(not win.tabs.isAncestorOf(b) for b in radios) and
      win.show_buttons.checkedButton().property("show") == mg.SHOW_BOTH)
check("U2 Ghost tab is the third tab", win.tabs.count() == 3 and win.tabs.tabText(2) == "Ghost")
page = win.tabs.widget(2)
check("U2 Ghost tab widgets", all(page.isAncestorOf(w) for w in (
    win.tsl_ghost, win.sp_ghost_before, win.sp_ghost_after, win.sp_ghost_step, win.cb_ghost_clip,
    win.sl_ghost_opacity, win.cb_ghost_tint, win.cb_ghost_playing, win.btn_ghost_whole, win.btn_ghost_faces)))
check("U2 defaults 3 / 3 / 1, clip on, shaded (tint off)", (win.sp_ghost_before.value(), win.sp_ghost_after.value(),
      win.sp_ghost_step.value()) == (3, 3, 1) and win.cb_ghost_clip.isChecked() and
      win.sl_ghost_opacity.isEnabled() and not win.cb_ghost_tint.isEnabled())

# ---------------------------------------------------------------- U9 페이스 Set Selected → 한 줄
cmds.select(["{0}.f[0:9]".format(shape), "{0}.f[30:31]".format(shape)])
win.tsl_ghost.btn_select.click()
app.processEvents()
win.ghost_watcher.run()
check("U9 faces -> one row, subset = those faces",
      win.tsl_ghost.list_widget.count() == 1 and len(win.ghost.items) == 1 and
      win.ghost.items[0].faces.tolist() == list(range(10)) + [30, 31], win.ghost.items[0].describe())
check("U9 ghosts drawn", bool(draw_bridge.DATA.get(mg.GHOST_KEY, {}).get("items")))
cmds.select("{0}.f[40:41]".format(shape))
add_btn = [b for b in win.tsl_ghost.findChildren(mw.QPushButton) if b.text() == "Add"][0]
add_btn.click()
app.processEvents()
check("U9 Add on the same mesh = union, still one row",
      win.tsl_ghost.list_widget.count() == 1 and len(win.ghost.items[0].faces) == 14)

# ---------------------------------------------------------------- U10 Whole Mesh · Select Faces
win.on_ghost_select_faces()
sel = cmds.ls(sl=True, flatten=True)
check("U10 Select Faces selects the ghosted faces", len(sel) == 14 and all(".f[" in s for s in sel), len(sel))
win.on_ghost_whole()
win.ghost_watcher.run()
check("U10 Whole Mesh clears the subset", win.ghost.items[0].faces is None and
      "whole mesh" in win.lbl_ghost_faces.text() or win.ghost.items[0].faces is None)

# ---------------------------------------------------------------- U6 메시 아님
logs[:] = []
cmds.select(ctl)
win.tsl_ghost.btn_select.click()
app.processEvents()
check("U6 non-mesh Set Selected: warning, no ghosts", any("has no mesh" in l for l in logs) and not win.ghost.items, logs)
cmds.select(body)
win.tsl_ghost.btn_select.click()
app.processEvents()
win.ghost_watcher.run()

# ---------------------------------------------------------------- U4 Ghosts only → Edit Path 막힘
win.tsl_paths.set_items([cmds.ls(ctl, long=True)[0]])
app.processEvents()
ghost_only = [b for b in radios if b.property("show") == mg.SHOW_GHOSTS][0]
both = [b for b in radios if b.property("show") == mg.SHOW_BOTH][0]
ghost_only.click()
app.processEvents()
check("U4 Ghosts only: Edit Path disabled, paths not drawn, ghosts drawn",
      not win.btn_edit.isEnabled() and not win.speed_panel.btn_edit.isEnabled() and
      draw_bridge.DATA.get(win.manager.cache_list()[0].key) == {} and
      bool(draw_bridge.DATA.get(mg.GHOST_KEY, {}).get("items")))
both.click()
app.processEvents()
check("U4 back to Paths + Ghosts: Edit Path enabled, tooltip back",
      win.btn_edit.isEnabled() and "hidden" not in win.btn_edit.toolTip())
paths_only = [b for b in radios if b.property("show") == mg.SHOW_PATHS][0]
paths_only.click()
app.processEvents()
check("U4 Paths only: no ghost data", mg.GHOST_KEY not in draw_bridge.DATA)
both.click()
app.processEvents()
win.ghost_watcher.run()

# ---------------------------------------------------------------- U5 Style - 굽지 않고 그리기 데이터만
n0 = win.ghost.bake_count
wire = [b for b in win.ghost_style_buttons.buttons() if b.property("ghostStyle") == mg.STYLE_WIRE][0]
wire.click()
app.processEvents()
check("U5 Wireframe: style wire, no bake, Tint on / Opacity off",
      draw_bridge.DATA[mg.GHOST_KEY]["style"] == "wire" and win.ghost.bake_count == n0 and
      win.cb_ghost_tint.isEnabled() and not win.sl_ghost_opacity.isEnabled())
win.sl_ghost_opacity.setValue(60)
check("U5 opacity saved", abs(win.manager.settings["ghost_opacity"] - 0.6) < 1e-9)

# ---------------------------------------------------------------- 프레임 칸 → 다시 굽기
win.sp_ghost_after.setValue(5)
app.processEvents()
win.ghost_watcher.run()
check("Before / After change: more ghosts", len(draw_bridge.DATA[mg.GHOST_KEY]["items"]) == 3 + 5,
      len(draw_bridge.DATA[mg.GHOST_KEY]["items"]))

# ---------------------------------------------------------------- U3 저장 · 복원
win.close()
app.processEvents()
check("U8 closing the window removes ghost node and data, stops ghost callbacks",
      not cmds.ls(type="junMotionPath") and mg.GHOST_KEY not in draw_bridge.DATA and not win.ghost_watcher.ids)
win2 = mw.MainWindow()
check("U3 settings restored (show, after, style, opacity)",
      win2.manager.settings["ghost_after"] == 5 and win2.manager.settings["ghost_style"] == "wire" and
      abs(win2.manager.settings["ghost_opacity"] - 0.6) < 1e-9 and win2.sp_ghost_after.value() == 5 and
      win2.manager.settings["show"] == mg.SHOW_BOTH)
win2.close()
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
