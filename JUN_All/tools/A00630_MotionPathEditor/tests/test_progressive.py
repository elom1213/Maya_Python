# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - 나눠 굽기 (live upstream 계획서 §9 V3, v01.26)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_progressive.py
# 배치에선 idle 이 없어 시험이 process_queue() 를 직접 부른다 (Watcher.schedule_queue 는 GUI 에서만 예약).
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check, world_pivot   # noqa: E402
import scenes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_bridge   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_cache as pc   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher   # noqa: E402

draw_nodes.ensure_plugin()
cmds.undoInfo(state=True, infinity=True)


def obj(name):
    s = om.MSelectionList()
    s.add(name)
    return s.getDependNode(0)


def curve_of(plug):
    return cmds.listConnections(plug, s=True, d=False, type="animCurve")[0]


def truth(cache):
    fresh = pc.PathCache(cache.node, cache.start, cache.end)
    fresh.rebake()
    return fresh.points


def gap(cache):
    return float(np.abs(cache.points - truth(cache)).max())


def grey_lines(key):
    return [seg for col, seg in draw_bridge.DATA[key]["fall_lines"] if abs(col.r - 0.55) < 1e-6]


names = scenes.hierarchy(120)
mgr = PathManager()
mgr.progressive = True
mgr.IMMEDIATE_ROWS = 2
mgr.NEAR_ROWS = 1
w = Watcher(mgr)
w.start()
mgr.set_targets([names["ctrl"]])
ctrl = mgr.caches[mgr.order[0]]
cmds.currentTime(60)
check("watcher hooks the idle request", mgr.request_idle == w.schedule_queue)

# ---- 1. 위쪽 키 편집 → 가까운 1 행만 바로, 나머지는 큐
crv = curve_of("driver.translateX")
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=3.0)
w.note_curves([obj(crv)])
w.flush()
q = mgr.queued_rows(ctrl.key)
check("many rows -> queued (all but the nearest)", len(q) >= 100, len(q))
row60 = ctrl.row_of(60)
check("the current frame row is baked at once (exact)", row60 not in q and
      float(np.abs(ctrl.point_at(60) - np.array(world_pivot(ctrl.node, 60))).max()) < 1e-6)
check("the rest is still the old path (not baked yet)", gap(ctrl) > 0.1, gap(ctrl))
check("not-yet-baked part is drawn as grey lines", len(grey_lines(ctrl.key)) >= 1)

# ---- 2. 예산만큼씩, 가까운 순
before = set(q)
more = mgr.process_queue(budget=0.0)
done = before - mgr.queued_rows(ctrl.key)
check("a tiny budget still bakes at least one row and says more is left", more and len(done) >= 1, (more, len(done)))
nearest = sorted(before, key=lambda r: abs(ctrl.times[r] - 60))[:len(done)]
check("it bakes the rows nearest the current frame first", set(nearest) == done, (sorted(done), sorted(nearest)))

# ---- 3. 도중 새 편집은 합친다
cmds.keyframe(crv, edit=True, index=(2, 2), relative=True, valueChange=-1.0)
w.note_curves([obj(crv)])
w.flush()
check("a new edit while queued merges into the same queue", len(mgr.queue) == 1 and len(mgr.queued_rows(ctrl.key)) >= 1)

# ---- 4. 끝까지 → 바로 구운 것과 같다
n_calls = 0
while mgr.process_queue(budget=0.002):
    n_calls += 1
check("the queue drains in several idle slices", n_calls >= 1 and not mgr.queue, n_calls)
check("after the queue the path == a full bake", gap(ctrl) < 1e-9, gap(ctrl))
check("no grey lines left", not grey_lines(ctrl.key))

# ---- 5. 편집 시작 = 그 경로 큐 먼저 끝내기
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=1.0)
w.note_curves([obj(crv)])
w.flush()
check("queued again", bool(mgr.queue))
mgr.finish_queue([ctrl.key])
check("finish_queue bakes everything for that path", not mgr.queue and gap(ctrl) < 1e-9, gap(ctrl))

# ---- 6. undo 로 생긴 큐는 prime
cmds.undo()
w._undo_redo()
item = mgr.queue.get(ctrl.key)
check("undo rows are queued with prime", item is not None and item["prime"], item and item["prime"])
mgr.finish_queue()
check("after undo + queue the path == a full bake", gap(ctrl) < 1e-9, gap(ctrl))

# ---- 7. 영구 변화(전부 다시 굽기) = 그림자 캐시
mgr.set_targets([names["ctrl"], "j3"])
j3 = [c for c in mgr.cache_list() if c.node.endswith("|j3")][0]
mgr.set_view([j3.key], True)
old_obj = j3
cmds.setAttr("holder.scaleX", 2.5)
w.check_live()
item = mgr.queue.get(j3.key)
check("permanent change -> shadow cache queued", item is not None and item["shadow"] is not None)
r_now = j3.row_of(cmds.currentTime(q=True))
check("... nearest row shows the new value at once",
      float(np.abs(j3.points[r_now] - np.array(world_pivot(j3.node, cmds.currentTime(q=True)))).max()) < 1e-6)
mgr.finish_queue()
j3n = mgr.caches[j3.key]
check("... finished: the cache object is swapped", j3n is not old_obj and not mgr.queue)
check("... exact, View kept, upstream fingerprint rebuilt", gap(j3n) < 1e-9 and j3n.is_view and j3n.fp is not None,
      (gap(j3n), j3n.is_view))

# ---- 8. Refresh · clear 는 큐를 비운다
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=1.0)
w.note_curves([obj(crv)])
w.flush()
mgr.rebake_all()
check("Refresh bakes everything at once and drops the queue", not mgr.queue and gap(mgr.caches[ctrl.key]) < 1e-9)
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=1.0)
w.note_curves([obj(crv)])
w.flush()
mgr.clear()
check("clear drops the queue", not mgr.queue)

# ---- 9. progressive 꺼져 있으면(헤드리스 기본) 예전처럼 바로
mgr2 = PathManager()
mgr2.set_targets([names["ctrl"]])
c2 = mgr2.cache_list()[0]
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=1.0)
mgr2.refresh_all(edited=[obj(crv)])
check("progressive off -> no queue, exact at once", not mgr2.queue and gap(c2) < 1e-9)
mgr2.clear()
w.stop()
_common.finish()
