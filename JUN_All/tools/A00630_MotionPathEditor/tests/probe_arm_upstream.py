# -*- coding: utf-8 -*-
# A00630 사용자 보고 진단 (2026-11-30): Vivi:cage:CH_r_LowerArm_xx_ctl / CH_r_UpperArm_xx_ctl 키를 고치면 knifEnd_loc 경로가 안 따라온다.
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u probe_arm_upstream.py
# 실제 씬을 읽기만 한다 (저장 안 함).
import os
import sys
import time

SCENE = r"C:\JUN\A000010_PortFolio\A000020_Vivian\A000030_ANI\0020_vivian_attack_0110.mb"
if not os.path.exists(SCENE):
    print("SKIP scene not found")
    sys.exit(0)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402,F401
from tools.A00630_MotionPathEditor.app.core import draw_nodes, parent_space, upstream   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402

cmds.file(SCENE, open=True, force=True)
node = [n for n in cmds.ls("*knifEnd_loc", long=True, recursive=True) if cmds.objectType(n, isAType="transform")][0]
draw_nodes.ensure_plugin()
mgr = PathManager()
mgr.set_targets([node])
c = mgr.cache_list()[0]
print("chain boundary", c.chain and c.chain.boundary, "curves in upstream", len(c.up.curves))


def obj(name):
    s = om.MSelectionList()
    s.add(name)
    return s.getDependNode(0)


def walk_report(ctl):
    full = cmds.ls(ctl, long=True)
    if not full:
        print(ctl, "NOT FOUND")
        return []
    curves = cmds.listConnections(full[0], s=True, d=False, type="animCurve") or []
    inside = [cv for cv in curves if upstream._hash(obj(cv)) in c.up.curves]
    print(ctl, "type", cmds.nodeType(full[0]), "curves", len(curves), "in upstream", len(inside))
    print("   ctl node in upstream nodes:", upstream._hash(obj(full[0])) in c.up.nodes)
    print("   outgoing:", sorted(set(cmds.nodeType(x) for x in (cmds.listConnections(full[0], s=False, d=True) or []))))
    return curves


def truth():
    return parent_space.bake([c.node], c.times)[0][c.node]


for ctl in ("Vivi:cage:CH_r_LowerArm_xx_ctl", "Vivi:cage:CH_r_UpperArm_xx_ctl"):
    curves = walk_report(ctl)
    keyed = [cv for cv in curves if (cmds.keyframe(cv, q=True, keyframeCount=True) or 0) > 2 and
             cmds.nodeType(cv) == "animCurveTA"]
    if not keyed:
        print("   no rotate curve with keys")
        continue
    cv = keyed[0]
    before = truth()
    k = cmds.keyframe(cv, q=True, timeChange=True)
    mid = k[len(k) // 2]
    cmds.keyframe(cv, edit=True, time=(mid,), relative=True, valueChange=25.0)
    after = truth()
    real = int(np.count_nonzero(np.abs(after - before).reshape(len(c.times), -1).max(axis=1) > 1e-9))
    t0 = time.time()
    mgr.refresh_all(edited=[obj(cv)])
    dt = time.time() - t0
    print("   edit", cv, "key", mid, "-> really changed rows", real, "| tool follow", mgr.last_follow, mgr.last_chain,
          "| tool error", float(np.abs(c.PM - after).max()), "| s", round(dt, 3))
    mgr.refresh_all(edited=None)
    print("   compare-all -> follow", mgr.last_follow, "error", float(np.abs(c.PM - after).max()))
    cmds.keyframe(cv, edit=True, time=(mid,), relative=True, valueChange=-25.0)
    mgr.refresh_all(edited=None)

# 손목 대상까지 무엇이 있나: 손목 tgt 의 상류에 팔 컨트롤이 있나 (DAG 부모 · 연결)
wrist = cmds.ls("Vivi:cage:CH_r_Wrist_xx_tgt", long=True)[0]
up_w = upstream.walk(wrist, start=wrist)
for ctl in ("Vivi:cage:CH_r_LowerArm_xx_ctl", "Vivi:cage:CH_r_UpperArm_xx_ctl"):
    print("wrist upstream has", ctl, upstream._hash(obj(ctl)) in up_w.nodes)
print("wrist path:", wrist)
sys.stdout.flush()
os._exit(0)
