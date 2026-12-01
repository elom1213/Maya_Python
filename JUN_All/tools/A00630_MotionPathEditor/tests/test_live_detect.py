# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - 키가 아닌 수정 감지 (live upstream 계획서 §9 V2, v01.25)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_live_detect.py
# 대상 dirty 콜백 → (배치에선 표시만) → check_live(): 영구 변화는 다시 굽고, 키 없는 포즈는 View 경로의 현재 점만.
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check, world_pivot   # noqa: E402
import scenes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_bridge   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher   # noqa: E402

draw_nodes.ensure_plugin()
cmds.undoInfo(state=True, infinity=True)
FR = list(range(1, 121, 9)) + [120]


def err(cache, frames=FR):
    return max(float(np.abs(cache.point_at(f) - np.array(world_pivot(cache.node, f))).max()) for f in frames)


names = scenes.hierarchy(120)
logs = []
mgr = PathManager(log=logs.append)
w = Watcher(mgr)
w.start()
mgr.set_targets([names["ctrl"], "j3", names["driven"]])
ctrl = [c for c in mgr.cache_list() if c.node.endswith("|ctrl")][0]
j3 = [c for c in mgr.cache_list() if c.node.endswith("|j3")][0]
dv = [c for c in mgr.cache_list() if c.node.endswith("|driven")][0]
mgr.set_view([j3.key], True)
check("dirty callbacks on every path target and its DAG ancestors",
      {ctrl.node, j3.node, dv.node, "|holder", cmds.ls(names["top"], long=True)[0]} <= set(w.node_cbs), sorted(w.node_cbs))
cmds.currentTime(50)


def act(fn):
    """수정 하나 → (배치) dirty 표시 → idle 확인. (표시됐나, (영구, 포즈))."""
    w.live_pending = False
    fn()
    flagged = w.live_pending
    w.check_live()
    return flagged, mgr.last_live


check("live point (API) == Maya rotate pivot", float(np.abs(j3.live_point() - np.array(world_pivot(j3.node, 50))).max())
      < 1e-6)

# ---- 시간 이동 → 영구 아님
flagged, res = act(lambda: cmds.currentTime(40))
check("time change: nothing re-baked", res[0] == 0, (flagged, res))

# ---- 키 없는 정적 값 (holder 스케일 - j3 위) → 영구
flagged, res = act(lambda: cmds.setAttr("holder.scaleX", 3.0))
check("static unkeyed setAttr upstream -> flagged by the dirty callback", flagged)
check("... permanent change -> j3 re-baked", res[0] >= 1, res)
check("... j3 path == Maya", err(j3) < 1e-6, err(j3))
check("... logged", any("something other than keys changed" in m for m in logs), logs[-2:])

# ---- undo 도 영구 변화로
flagged, res = act(lambda: cmds.undo())
# undo 는 Undo 이벤트 쪽(v01.17 안전판 - 현재 프레임 확인 → 전부 굽기)이 먼저 고친다 → 여기선 바뀐 게 없을 수 있다
check("undo of that setAttr -> j3 back, exact", err(j3) < 1e-6, (res, err(j3)))

# ---- 컨스트레인트 오프셋 (구동되는 대상, View) → 영구
con = cmds.listConnections(dv.node + ".translateX", s=True, d=False)[0]
flagged, res = act(lambda: cmds.setAttr(con + ".offsetY", 2.0))
check("constraint offset setAttr -> driven path re-baked, exact", res[0] >= 1 and err(dv) < 1e-6, (res, err(dv)))

# ---- 연결 추가 (holder.rotateZ 를 상수 노드가 구동) → 영구
md = cmds.createNode("multiplyDivide", name="liveMD")
cmds.setAttr(md + ".input1X", 25.0)
flagged, res = act(lambda: cmds.connectAttr(md + ".outputX", "holder.rotateZ"))
check("new connection upstream -> re-baked, exact", res[0] >= 1 and err(j3) < 1e-6, (res, err(j3)))

# ---- 키 있는 채널을 키 없이 만짐(현재 프레임만) → 포즈: View 경로는 현재 점만, 경로 그대로
before = j3.points.copy()
flagged, res = act(lambda: cmds.setAttr("j1.rotateZ", cmds.getAttr("j1.rotateZ") + 30.0))
check("unkeyed tweak of a keyed channel -> pose, not re-baked", res[0] == 0 and res[1] >= 1, res)
check("... j3 path unchanged", float(np.abs(j3.points - before).max()) < 1e-12)
live = mgr.live.get(j3.key)
check("... View path's current dot sits on the real (tweaked) position",
      live is not None and float(np.abs(np.array(list(draw_bridge.DATA[j3.key]["current"][0])[:3]) - live).max()) < 1e-9
      and float(np.abs(live - j3.live_point()).max()) < 1e-9)
flagged, res = act(lambda: cmds.currentTime(41))
check("time change clears the pose dot", j3.key not in mgr.live)

# Edit 경로의 포즈는 현재 점을 바꾸지 않는다
flagged, res = act(lambda: cmds.setAttr(names["ctrl"] + ".translateY", cmds.getAttr(names["ctrl"] + ".translateY") + 2))
check("Edit path pose: not re-baked, current dot not moved", res[0] == 0 and ctrl.key not in mgr.live, res)
cmds.currentTime(42)
w.check_live()

# ---- 커브 편집 → 커브 경로가 먼저 따라가고, 영구 판정은 안 한다
crv = cmds.listConnections("driver.translateX", s=True, d=False, type="animCurve")[0]
flagged, res = act(lambda: cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=2.0))
check("curve edit: not counted as a non-key change", res[0] == 0, res)
check("... paths exact", err(ctrl) < 1e-6 and err(dv) < 1e-6, (err(ctrl), err(dv)))

# ---- 경로를 빼면 콜백도 뺀다
mgr.set_targets([names["ctrl"]])
check("callbacks follow the path list (ctrl and its ancestors only)",
      ctrl.node in w.node_cbs and j3.node not in w.node_cbs and "|holder" not in w.node_cbs, sorted(w.node_cbs))
w.stop()
check("stop removes the dirty callbacks", not w.node_cbs)
mgr.clear()
_common.finish()
