# -*- coding: utf-8 -*-
# A00630 v01.17 - 위쪽 컨트롤러 편집 → undo / redo 를 **GUI 순서**로 (evalDeferred = idle 큐).
#   사용자 보고(2026-11-30): Ctrl+Z 뒤 경로가 안 따라오고 Refresh 해야 맞았다.
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_undo_upstream.py [off|parallel]
# GUI 와 같게: 감시자 콜백을 진짜로 받는다(Undo 이벤트 포함), 오토키 이동 · 키 편집 둘 다, EM 모드 선택.
import sys

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scenes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_cache as pc   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher   # noqa: E402

MODE = sys.argv[1] if len(sys.argv) > 1 else "off"
draw_nodes.ensure_plugin()
cmds.undoInfo(state=True, infinity=True)
names = scenes.hierarchy(120)
cmds.evaluationManager(mode=MODE)
print("EM", cmds.evaluationManager(q=True, mode=True))
LOGS = []
mgr = PathManager(log=LOGS.append)
calls = []
orig = mgr.refresh_all


def spy(edited=(), **kw):
    calls.append("None" if edited is None else ("()" if edited == () else len(edited)))
    orig(edited, **kw)
    calls.append(mgr.last_follow)


mgr.refresh_all = spy
# GUI 순서: evalDeferred 는 idle 에 돈다 - mayapy 는 바로 돌려서 undo 실행 도중에 갱신해 버린다. 큐로 바꾸고 idle() 로 비운다.
from tools.A00630_MotionPathEditor.app.core import watcher as watcher_mod   # noqa: E402
QUEUE = []


class _CmdsProxy(object):
    def __getattr__(self, name):
        return getattr(cmds, name)

    def evalDeferred(self, fn, **kw):
        QUEUE.append(fn)


watcher_mod.cmds = _CmdsProxy()


def idle():
    while QUEUE:
        QUEUE.pop(0)()


w = Watcher(mgr)
w.start()
mgr.set_targets([names["ctrl"]])
cache = mgr.cache_list()[0]


def truth():
    fresh = pc.PathCache(cache.node, cache.start, cache.end)
    fresh.rebake()
    return fresh.points


def gap():
    return float(np.abs(cache.points - truth()).max())


# A. 그래프 에디터처럼 키 값 편집 → undo
crv = cmds.listConnections("driver.translateX", s=True, d=False, type="animCurve")[0]
del calls[:]
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=3.0)
idle()
print("A edit calls", calls)
check("A edit follows", gap() < 1e-6, gap())
del calls[:]
cmds.undo()
idle()
print("A undo calls", calls)
check("A undo follows", gap() < 1e-6, gap())

# B. 뷰포트 이동 + 오토키 (driver 를 프레임 50 에서 옮김) → undo
cmds.autoKeyframe(state=True)
cmds.currentTime(50)
bcrv = cmds.listConnections("driver.translateX", s=True, d=False, type="animCurve")[0]
print("B curve", bcrv, "keys", cmds.keyframe(bcrv, q=True, timeChange=True), "v50", cmds.keyframe(bcrv, q=True, time=(50, 50), valueChange=True), "path@60", cache.point_at(60))
del calls[:]
cmds.undoInfo(openChunk=True)
cmds.move(2, 0, 0, "driver", relative=True)
cmds.setKeyframe("driver", attribute="translateX")          # 오토키가 하는 일 (헤드리스에는 오토키 훅이 없다)
cmds.undoInfo(closeChunk=True)
idle()
print("B move calls", calls, "v50", cmds.keyframe(bcrv, q=True, time=(50, 50), valueChange=True), "path@60", cache.point_at(60))
check("B move+key follows", gap() < 1e-6, gap())
del calls[:]
cmds.undo()
idle()
print("B undo calls", calls, "v50", cmds.keyframe(bcrv, q=True, time=(50, 50), valueChange=True), "path@60", cache.point_at(60), "truth@60", truth()[cache.row_of(60)])
check("B undo follows", gap() < 1e-6, gap())
check("B undo: an unkeyed attribute value left by the undo is not a false alarm", not any("did not match" in m for m in LOGS), LOGS)
del calls[:]
cmds.redo()
idle()
print("B redo calls", calls)
check("B redo follows", gap() < 1e-6, gap())

# ---- v01.22 U1: undo / redo 뒤엔 굽기 전에 다른 시간을 한 번 평가(prime). getAttr 방법은 같은 값 (헤드리스)
from tools.A00630_MotionPathEditor.app.core import parent_space   # noqa: E402
PRIMES = []
_orig_prime = parent_space._prime


def _spy_prime(plug_names, frames, layers=()):
    PRIMES.append((list(plug_names), min(frames) - 1.0, list(frames)))
    return _orig_prime(plug_names, frames, layers)


parent_space._prime = _spy_prime
crv2 = cmds.listConnections("driver.translateY", s=True, d=False, type="animCurve")[0]
cmds.keyframe(crv2, edit=True, index=(1, 1), relative=True, valueChange=2.0)
idle()
check("U1: a plain edit bakes with the time context, no prime", mgr.last_method == "context" and not PRIMES,
      (mgr.last_method, PRIMES))
cmds.undo()
idle()
check("U1: after undo the rows are baked after a prime", mgr.last_method == "context + prime" and PRIMES, mgr.last_method)
check("U1: the prime time is not one of the baked times", all(t not in fr_ for _p, t, fr_ in PRIMES), PRIMES)
check("U1: path exact after undo", gap() < 1e-6, gap())
cmds.redo()
idle()
check("U1: after redo too", mgr.last_method == "context + prime" and gap() < 1e-6, (mgr.last_method, gap()))
plug = cache.node + ".parentMatrix[0]"
fr = [1.0, 17.5, 60.0, 120.0]
a = parent_space.bake_plugs([plug], fr, layers=())[0][plug]
b = parent_space.bake_plugs([plug], fr, layers=(), method="getattr")[0][plug]
check("U1: getattr bake == context bake (matrix rows in the same order)", float(abs(a - b).max()) < 1e-9, float(abs(a - b).max()))

_common.finish()
