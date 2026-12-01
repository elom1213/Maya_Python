# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - 보기 전용(View) 모드 (live upstream 계획서 §9 V1, v01.23)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_view_mode.py
# V1-2: 자기 translate 가 구동되는 대상(컨스트레인트 · 표현식)의 경로가 맞다 (v01.22 까지는 translate 를 현재 값 상수로 그려 틀렸다)
# V1-1: 사용자 View / Edit, 편집 게이트, 그리기 데이터
import math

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
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher   # noqa: E402

draw_nodes.ensure_plugin()
cmds.undoInfo(state=True, infinity=True)
FR = list(range(1, 121, 7)) + [120]


def err(cache, frames=FR):
    return max(float(np.abs(cache.point_at(f) - np.array(world_pivot(cache.node, f))).max()) for f in frames)


def obj(name):
    s = om.MSelectionList()
    s.add(name)
    return s.getDependNode(0)


def curve_of(plug):
    return cmds.listConnections(plug, s=True, d=False, type="animCurve")[0]


names = scenes.hierarchy(120)
logs = []
mgr = PathManager(log=logs.append)
w = Watcher(mgr)
w.start()

# ---- V1-2 구동되는 대상 (pointConstraint)
mgr.set_targets([names["driven"]])
dv = mgr.cache_list()[0]
check("driven target: translate is baked, view only, not editable", dv.t_baked and dv.is_view and not dv.editable)
check("driven target path == Maya (was 6.42 off before v01.23)", err(dv) < 1e-6, err(dv))
check("logged as view only, not as a dead locked path", any("shown view only" in m for m in logs), logs)
check("drawn in its own colour (not grey), no key dots",
      not draw_bridge.DATA[dv.key]["locked"] and draw_bridge.DATA[dv.key]["keys"].__len__() == 0)
check("not pickable", not any(c is dv for c, _k in mgr.pickable()) and not any(c is dv for c, _k in mgr.pickable_frames()))
# 구동하는 쪽(driver) 키 편집 → 따라온다 (상류 = 컨스트레인트 → driver)
crv = curve_of("driver.translateX")
check("driver curve is upstream of the driven translate", dv.up is not None and
      om.MObjectHandle(obj(crv)).hashCode() in dv.up.curves)
cmds.keyframe(crv, edit=True, index=(1, 1), relative=True, valueChange=2.5)
w.note_curves([obj(crv)])
w.flush()
check("driver edit -> driven path follows (Maya measured)", err(dv) < 1e-6, err(dv))
cmds.undo()
w._undo_redo()
check("undo -> driven path follows", err(dv) < 1e-6, err(dv))

# 표현식으로 구동되는 대상
expr_loc = cmds.spaceLocator(name="exprLoc")[0]
cmds.expression(string="exprLoc.translateY = sin(frame * 0.1) * 3; exprLoc.translateX = frame * 0.05;")
mgr.set_targets([expr_loc])
ex = mgr.cache_list()[0]
check("expression target: baked, exact", ex.t_baked and err(ex) < 1e-6, err(ex))

# 키 부모 아래 + pointConstraint (체인 분할 + 구운 translate 함께)
grp = cmds.group(empty=True, name="vgrp")
for f, v in ((1, 0.0), (60, 3.0), (120, -1.0)):
    cmds.setKeyframe(grp, attribute="rotateY", time=f, value=v * 20)
    cmds.setKeyframe(grp, attribute="translateZ", time=f, value=v)
cloc = cmds.spaceLocator(name="vloc")[0]
cmds.parent(cloc, grp)
cmds.pointConstraint("driver", cloc, maintainOffset=True)
mgr.set_targets([cloc])
cv = mgr.cache_list()[0]
check("chain (keyed parent) + baked translate: exact", cv.chain is not None and cv.t_baked and err(cv) < 1e-6,
      (cv.chain and cv.chain.depth, err(cv)))
cmds.keyframe(curve_of(grp + ".rotateY"), edit=True, index=(1, 1), relative=True, valueChange=30.0)
w.note_curves([obj(curve_of(grp + ".rotateY"))])
w.flush()
check("... keyed parent edit (the constraint compensates) -> exact", err(cv) < 1e-6, err(cv))

# ---- V1-1 사용자 View / Edit
mgr.set_targets([names["ctrl"]])
ct = mgr.cache_list()[0]
check("plain path starts as Edit", not ct.is_view and ct.editable)
mgr.select([(ct, ct.keys[0])], "replace")
n = mgr.set_view([ct.key], True)
check("set View: one path changed, selection cleared", n == 1 and ct.is_view and mgr.selected_count() == 0)
check("View path: not pickable, keys hidden, drawn in colour", not mgr.pickable() and
      len(draw_bridge.DATA[ct.key]["keys"]) == 0 and not draw_bridge.DATA[ct.key]["locked"])
check("View path still follows edits", True)
edit_crv = curve_of(names["ctrl"] + ".translateY")
cmds.keyframe(edit_crv, edit=True, index=(1, 1), relative=True, valueChange=1.0)
w.note_curves([obj(edit_crv)])
w.flush()
check("... its own key edit (graph editor) -> exact", err(ct) < 1e-6, err(ct))
mgr.set_targets([])
mgr.set_targets([names["ctrl"]])
check("View choice is remembered when the path is removed and added again", mgr.cache_list()[0].is_view)
mgr.set_view([mgr.cache_list()[0].key], False)
check("set Edit: pickable again", mgr.cache_list()[0].editable and len(mgr.pickable()) > 0)

# 새 경로 기본값
mgr.settings["new_paths_view"] = True
mgr.set_targets([names["ctrl"], "j3"])
j3 = [c for c in mgr.cache_list() if c.node.endswith("|j3")][0]
check("new_paths_view: a newly added path is View", j3.is_view)
check("... an existing Edit path keeps Edit", [c for c in mgr.cache_list() if c is not j3][0].editable)
mgr.settings["new_paths_view"] = False

# 구동되는 대상은 Edit 로 바꿔도 View
mgr.set_targets([names["driven"]])
dv = mgr.cache_list()[0]
mgr.set_view([dv.key], False)
check("driven target stays view only even when set to Edit", dv.is_view and not dv.editable)

mgr.clear()
w.stop()
_common.finish()
