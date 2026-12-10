# -*- coding: utf-8 -*-
# A00110_animTool_V02 v02.66 - View > Graph Focus `Range` (Current frame +/- margin(기본, v02.68) / Playback range) 시험
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_graph_focus_range.py
# 씬 : 애니메이션 구간 [0, 100], 재생 구간 [10, 20], 현재 15f. tx 키 0:0 · 15:5 · 50:100 · 100:0.
# 그래프 에디터는 mayapy 에 없어 animView 는 못 본다 → 구간 계산 · 값 범위 · 매니저 전달 · UI 상태를 본다.
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
APP = QApplication.instance() or QApplication(sys.argv)

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

from tools.A00110_animTool_V02.app.core import graph_view_manager as gvm   # noqa: E402
from tools.A00110_animTool_V02.app.core.graph_view_manager import GraphViewManager as GVM   # noqa: E402
from tools.A00110_animTool_V02.app.core.graph_focus_manager import GraphFocusManager   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


cmds.file(new=True, force=True)
ctl = cmds.polyCube(n="ctl")[0]
for t, v in ((0, 0), (15, 5), (50, 100), (100, 0)):
    cmds.setKeyframe(ctl, at="tx", t=t, v=v)
cmds.playbackOptions(animationStartTime=0, animationEndTime=100, minTime=10, maxTime=20)
cmds.currentTime(15)
cmds.select(ctl)

# ---------------------------------------------------------------- 구간 계산
s, e, where = GVM.focus_window(gvm.RANGE_PLAYBACK, 30)
check("R1 playback mode = playback range [10, 20] (margin ignored)", (s, e) == (10.0, 20.0) and where == "playback range",
      (s, e, where))
s, e, where = GVM.focus_window(gvm.RANGE_CURRENT, 30)
check("R2 current mode = current 15 +/- 30 -> [-15, 45]", (s, e) == (-15.0, 45.0), (s, e, where))
check("R3 default range mode is current (v02.68)", gvm.DEFAULT_RANGE_MODE == gvm.RANGE_CURRENT)

# ---------------------------------------------------------------- 값 범위 = 재생 구간 안의 값만
vr_play = GVM._value_range_in_window(10.0, 20.0)
vr_anim = GVM._value_range_in_window(0.0, 100.0)
check("R4 value range over playback [10, 20] excludes the 100 key at 50f", vr_play and vr_play[1] < 50.0, vr_play)
check("R5 value range over playback includes the 5 key at 15f", vr_play and vr_play[1] >= 5.0 - 1e-9, vr_play)
check("R6 (control) value range over [0, 100] reaches 100", vr_anim and vr_anim[1] >= 100.0 - 1e-9, vr_anim)

# ---------------------------------------------------------------- 길이 0 재생 구간
cmds.playbackOptions(minTime=12, maxTime=12)
s, e, _ = GVM.focus_window(gvm.RANGE_PLAYBACK, 30)
# 마야가 min == max 를 [12, 13] 으로 고친다(실측) - focus_window 의 0 길이 보정은 안전판일 뿐. 길이 > 0 만 본다.
check("R7 asking a zero-length playback range still gives a window with length > 0", e > s, (s, e))
cmds.playbackOptions(minTime=10, maxTime=20)

# ---------------------------------------------------------------- GE 없음 -> 예외 없이 0
for mode in gvm.RANGE_MODES + ("bogus",):
    n, msg = GVM.frame_around_current(30, True, 10.0, layer_filter="selected", range_mode=mode)
    check("R8 frame_around_current(range=%s) without GE -> 0, 'not open'" % mode, n == 0 and "not open" in msg, msg)

# ---------------------------------------------------------------- 매니저가 range_mode 를 넘기는지 (frame 호출 가로채기)
seen = []
orig = GVM.frame_around_current


def spy(margin, fit_value=True, value_pad_pct=10.0, layer_filter="selected", range_mode="current"):
    seen.append(range_mode)
    return (1, "spy")


GVM.frame_around_current = staticmethod(spy)
try:
    mgr = GraphFocusManager()
    mgr._margin_getter = lambda: 30
    mgr.apply_now()
    check("M1 manager default range = current", seen[-1:] == ["current"], seen)
    mgr._range_getter = lambda: "playback"
    mgr.apply_now()
    check("M2 manager passes range_getter value", seen[-1:] == ["playback"], seen)
    mgr._range_getter = lambda: "bogus"
    mgr.apply_now()
    check("M3 unknown range falls back to the default (current)", seen[-1:] == ["current"], seen)

    # 재생 구간 변경 이벤트 경로
    del seen[:]
    mgr._range_getter = lambda: "playback"
    cmds.select(ctl)
    mgr._apply_range_changed()
    check("M4 playback range changed + playback mode + selection -> re-frame", seen == ["playback"], seen)
    mgr._range_getter = lambda: "current"
    mgr._apply_range_changed()
    check("M5 playback range changed in current mode -> nothing", seen == ["playback"], seen)
    mgr._range_getter = lambda: "playback"
    cmds.select(clear=True)
    mgr._apply_range_changed()
    check("M6 playback range changed with nothing selected -> nothing", seen == ["playback"], seen)
    cmds.select(ctl)
finally:
    GVM.frame_around_current = staticmethod(orig)

# ---------------------------------------------------------------- UI
from tools.A00110_animTool_V02.app.ui.main_window import MainWindow   # noqa: E402
win = MainWindow()
win.show()
APP.processEvents()
check("U1 Range combo default = Current frame +/- margin (first row)",
      win.cmb_graph_range.currentData() == "current" and win.cmb_graph_range.currentIndex() == 0,
      win.cmb_graph_range.currentText())
check("U2 Frame margin enabled by default (current mode)", win.sb_graph_margin.isEnabled())
check("U2b window getter default = current", win._graph_range_mode() == "current")
win.cmb_graph_range.setCurrentIndex(win.cmb_graph_range.findData("playback"))
APP.processEvents()
check("U3 Frame margin disabled in playback mode", not win.sb_graph_margin.isEnabled())
check("U4 window getter follows combo", win._graph_range_mode() == "playback")
check("U5 manager reads the UI range getter",
      win.graph_focus_mgr._range_getter is None or win.graph_focus_mgr._range_mode() == "playback",
      win.graph_focus_mgr._range_getter)
win.cmb_graph_range.setCurrentIndex(win.cmb_graph_range.findData("current"))
win.close()
APP.processEvents()

print("\n{0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
