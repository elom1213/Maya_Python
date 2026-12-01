# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - Debug > Undo probe (live upstream 계획서 §10-3 U0, v01.19)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_undo_probe.py
# 진단이 GUI 순서(idle 큐)로 undo 뒤에 돌고, 로그를 남기고, 씬 · 시간 · undo/redo 를 건드리지 않는지.
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scenes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import undo_probe   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import watcher as watcher_mod   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher   # noqa: E402

QUEUE = []


class _CmdsProxy(object):                       # GUI 순서: evalDeferred 는 idle 큐
    def __getattr__(self, name):
        return getattr(cmds, name)

    def evalDeferred(self, fn, **kw):
        QUEUE.append(fn)


watcher_mod.cmds = _CmdsProxy()


def idle():
    while QUEUE:
        QUEUE.pop(0)()


draw_nodes.ensure_plugin()
cmds.undoInfo(state=True, infinity=True)
names = scenes.hierarchy(120)
logs = []
mgr = PathManager(log=logs.append)
w = Watcher(mgr)
w.start()
mgr.set_targets([names["ctrl"]])
cache = mgr.cache_list()[0]
probes = []


def hook():
    p = undo_probe.UndoProbe(mgr, w, logs.append)
    p.begin()
    p.stage("idle")
    probes.append(p)


w.on_after_undo = hook
cmds.currentTime(55)
crv = cmds.listConnections("driver.translateX", s=True, d=False, type="animCurve")[0]
v0 = cmds.keyframe(crv, q=True, index=(1, 1), valueChange=True)[0]
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=3.0)
idle()
check("edit: probe does not run (only after undo / redo)", not probes)
del logs[:]
cmds.undo()
idle()
check("undo: probe ran once", len(probes) == 1, len(probes))
check("undo really restored the key", abs(cmds.keyframe(crv, q=True, index=(1, 1), valueChange=True)[0] - v0) < 1e-9)
head = [m for m in logs if m.startswith("[UndoProbe] after undo")]
check("summary line names what the tool re-baked", head and "re-baked" in head[0], logs[:2])
lines = [m for m in logs if m.startswith("[UndoProbe idle]")]
check("one line per probed frame (current + re-baked rows)", len(lines) >= 2, lines)
check("current frame line has the viewport value", any("(current" in m and "normal-move=-" not in m for m in lines), lines)
check("U0b: environment line (EM mode, cached playback)", any(m.startswith("[UndoProbe] EM=") and "cachedPlayback=" in m
                                                            for m in logs), logs[:3])
check("U0b: every line has getAttr and ctx-after-move columns", all("getAttr-move=" in m and "ctx2-move=" in m for m in lines))
check("U0b: neighbour frames are probed too", len(lines) >= 4, len(lines))
check("headless: tool, ctx and time move agree (no stale value here)",
      all("tool-move=0 " in m and "ctx-move=0 " in m for m in lines), lines)
check("probe leaves the current time as it was", cmds.currentTime(q=True) == 55)
check("probe leaves the watcher not busy", not w.busy)

# 나중 단계 + dgdirty 단계도 돌고, undo / redo 를 깨지 않는다
p = probes[0]
p.stage("+100ms")
p.stage("+700ms after dgdirty", dirty_all=True)
check("dgdirty stage logs how many upstream nodes it marked",
      any("dgdirty -allPlugs on" in m and " 0 upstream" not in m for m in logs), [m for m in logs if "dgdirty" in m])
check("later stages log lines too", any(m.startswith("[UndoProbe +100ms]") for m in logs) and
      any(m.startswith("[UndoProbe +700ms after dgdirty]") for m in logs))
cmds.redo()
idle()
check("redo still works after the probe", abs(cmds.keyframe(crv, q=True, index=(1, 1), valueChange=True)[0] - v0 - 3.0) < 1e-9)
check("redo runs the probe again", len(probes) == 2)

# 끄면 돌지 않는다
w.on_after_undo = None
cmds.undo()
idle()
check("probe off -> nothing", len(probes) == 2)
mgr.clear()
w.stop()
_common.finish()
