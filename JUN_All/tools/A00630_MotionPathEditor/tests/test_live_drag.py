# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - 끄는 동안 따라오기 (live upstream 계획서 §9 V4, v01.27)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_live_drag.py
# 그래프 에디터에서 키를 끄는 동안은 커브 편집 알림이 오지 않는다(놓을 때 온다) → API 로 커브 값을 바꿔 그 상태를 만들고
# check_live(curve_pass=True) 가 커브를 직접 비교해 따라오는지 본다.
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import maya.api.OpenMayaAnim as oma   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scenes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_cache as pc   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher   # noqa: E402

draw_nodes.ensure_plugin()


def curve_fn(plug):
    name = cmds.listConnections(plug, s=True, d=False, type="animCurve")[0]
    s = om.MSelectionList()
    s.add(name)
    return oma.MFnAnimCurve(s.getDependNode(0)), name


def drag(plug, index, delta):
    """그래프 에디터 끄는 중처럼: 알림 없이 키 값만 (API, undo 없음)."""
    fn, _name = curve_fn(plug)
    fn.setValue(index, fn.value(index) + delta)


def gap(cache):
    fresh = pc.PathCache(cache.node, cache.start, cache.end)
    fresh.rebake()
    return float(np.abs(cache.points - fresh.points).max())


# knifEnd_loc 모양: 컨스트레인트 그룹(경계) > 키 컨트롤(체인) > 대상
scenes.new(90)
drv = cmds.spaceLocator(name="wrist")[0]
for f, v in ((1, 0.0), (45, 4.0), (90, 1.0)):
    cmds.setKeyframe(drv, attribute="translateX", time=f, value=v)
con = cmds.group(empty=True, name="spear_con")
cmds.parentConstraint(drv, con, maintainOffset=False)
ctl = cmds.group(empty=True, name="spear_ctl", parent=con)
tip = cmds.spaceLocator(name="tip_loc")[0]
cmds.parent(tip, ctl)
cmds.setAttr(tip + ".translate", 2, 0.5, 3)        # 회전축 위에 두면 rotateZ 를 바꿔도 안 움직인다
for f, v in ((1, 0.0), (30, 2.0), (60, -1.0), (90, 0.5)):
    cmds.setKeyframe(ctl, attribute="rotateZ", time=f, value=v * 15)
cmds.currentTime(30)

mgr = PathManager()
mgr.set_targets([tip])
c = mgr.cache_list()[0]
check("setup: chain + boundary", c.chain is not None and c.chain.depth == 1)

# ---- 1. 체인 컨트롤 커브를 끄는 중 → 굽지 않고 경로 전체
drag(ctl + ".rotateZ", 1, 0.7)
check("before the pass the path is stale (no curve notice while dragging)", gap(c) > 0.1, gap(c))
mgr.check_live(curve_pass=True)
check("chain control drag -> whole path follows at once", gap(c) < 1e-9, gap(c))
check("... without baking (recomposed)", mgr.last_follow == (0, 0, 0) and c.key in mgr.last_curve_pass,
      (mgr.last_follow, mgr.last_curve_pass))
check("... not judged as a permanent / pose change", mgr.last_live == (0, 0), mgr.last_live)

# ---- 2. 경계 상류(손목) 커브를 끄는 중 → 그 행 굽기
drag(drv + ".translateX", 1, 2.0)
mgr.check_live(curve_pass=True)
check("boundary-upstream drag -> rows re-baked, exact", mgr.last_follow[1] > 0 and gap(c) < 1e-9,
      (mgr.last_follow, gap(c)))

# 진행형(창): 가까운 행만 바로, 나머지 큐
mgr.progressive = True
mgr.IMMEDIATE_ROWS = 2
mgr.NEAR_ROWS = 1
drag(drv + ".translateX", 1, -3.0)
mgr.check_live(curve_pass=True)
check("progressive: nearest row now, the rest queued", bool(mgr.queue) and c.row_of(30) not in mgr.queued_rows(c.key),
      len(mgr.queued_rows(c.key)))
mgr.finish_queue()
check("... after the queue exact", gap(c) < 1e-9, gap(c))
mgr.progressive = False

# ---- 3. 놓을 때 알림이 와도 다시 굽지 않는다 (지문은 끄는 동안 이미 갱신)
_fn, name = curve_fn(drv + ".translateX")
s = om.MSelectionList()
s.add(name)
mgr.refresh_all(edited=[s.getDependNode(0)])
check("release notice after the drag pass -> nothing more to bake", mgr.last_follow == (0, 0, 0), mgr.last_follow)

# ---- 4. 커브 패스 없이(시간 이동 틱)는 끄는 편집을 못 본다 - 그 틱에서 건너뛰는 이유는 비용, 다음 틱이 잡는다
drag(ctl + ".rotateZ", 2, 0.4)
mgr.check_live(curve_pass=False)
stale = gap(c)
mgr.check_live(curve_pass=True)
check("without the pass the drag is not seen; the next pass catches it", stale > 1e-6 and gap(c) < 1e-9, (stale, gap(c)))

# ---- 5. Watcher: 시간만 바뀐 틱 · 방금 알림 처리한 틱은 커브 패스 안 함
calls = []
orig = mgr.check_live
mgr.check_live = lambda curve_pass=False: (calls.append(curve_pass), orig(curve_pass=curve_pass))[1]
w = Watcher(mgr)
w.check_live()
w.time_tick = True
w.check_live()
w._edited_all = True
w.check_live()
check("watcher: plain dirty -> pass, time tick -> no pass, just flushed -> no pass", calls == [True, False, False], calls)
check("time tick flag is consumed", not w.time_tick)

mgr.clear()
_common.finish()
