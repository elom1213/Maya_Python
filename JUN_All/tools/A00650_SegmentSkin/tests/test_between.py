# -*- coding: utf-8 -*-
# A00650_SegmentSkin S7 - Place Between Chains (계획서 §7-7)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_between.py
import os
import tempfile

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_classify as sc   # noqa: E402
from tools.A00650_SegmentSkin.app.core import between as bt   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_io   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_mirror as pm   # noqa: E402


def J(n):
    return cmds.ls(n, l=True)[0]


def hand():
    """손(0,0,0) + 손가락 A(z=-1) · B(z=+1), 각 3 조인트, X 가 자식 방향."""
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    cmds.select(clear=True)
    cmds.joint(name="palm", p=(0, 0, 0))
    for name, z in (("fA", -1.0), ("fB", 1.0)):
        cmds.select("palm")
        for i, x in enumerate((1.0, 3.0, 5.0)):
            cmds.joint(name="{0}{1}".format(name, i + 1), p=(x, 0, z))
        cmds.joint(name + "1", e=True, oj="xyz", secondaryAxisOrient="yup", ch=True, zso=True)
    cmds.select(clear=True)
    cmds.joint("palm", e=True, oj="xyz", secondaryAxisOrient="yup", zso=True)
    joints = [J(n) for n in ("palm", "fA1", "fA2", "fA3", "fB1", "fB2", "fB3")]
    g = pb.create_planes(joints, "hand_GRP", skip_origin_root=False)["group"]
    return g


g = hand()
plane, msgs = bt.place_between(J("fA1"), J("fB1"), "hand_GRP")
mapping, _ = sd.joint_planes(g)
check("B's plane is the between plane", plane == mapping[J("fB1")] and bt.between_joint(plane) == J("fA1"))
check("U = chain length (3), V = 3", pb.cv_counts(plane) == (3, 3))
grid = pm._world_cvs(plane)
check("middle row = midpoints between the chains (z = 0)", np.allclose(grid[:, 1, 2], 0.0, atol=1e-6)
      and np.allclose(grid[:, 1, 0], [1, 3, 5], atol=1e-6), grid[:, 1].round(3).tolist())
check("sheet width = 0.25 x chain distance per row (|z dist| 2 -> 0.5 each side)",
      np.allclose(np.linalg.norm(grid[:, 0] - grid[:, 1], axis=1), 0.5, atol=1e-6))
n = np.array(list(pb.plane_normal(plane)))
check("normal points toward chain B (+Z)", n @ np.array([0, 0, 1.0]) > 0.9, n.round(3))

geos, gm = sc.read_planes(g)
idx = {x.joint: x.index for x in geos}
gb = geos[idx[J("fB1")]]
check("read_planes: between partner linked, sheet kept as between_geo", gb.between == idx[J("fA1")]
      and gb.between_geo is not None and not gm)
check("... and a flat joint plane at fB1 for its joint boundary", gb.flat and np.allclose(gb.center, [1, 0, 1]))

chain_a = {J("fA1"), J("fA2"), J("fA3")}
chain_b = {J("fB1"), J("fB2"), J("fB3")}
probe = np.array([[3.3, 0.0, -0.3], [3.3, 0.0, 0.3], [2.0, 0.2, -0.7], [4.0, -0.1, 0.8]])
own = sc.classify(probe, geos)
names = [geos[o].joint for o in own]
check("Auto with a centred sheet: z<0 -> A chain, z>0 -> B chain", names[0] in chain_a and names[1] in chain_b
      and names[2] in chain_a and names[3] in chain_b, [sd.short_name(x) for x in names])

# 면을 A 쪽으로 옮기면(z -0.6) 가까운 뼈는 A 인데 면 앞 → B
for u in range(3):
    for v in range(3):
        cmds.xform("{0}.cv[{1}][{2}]".format(pb.plane_shape(plane), u, v), r=True, ws=True, t=(0, 0, -0.6))
geos, _ = sc.read_planes(g)
own = sc.classify(probe[:1], geos)
check("moved sheet decides, not the nearest bone (z=-0.3 is nearer A, but in front of the sheet -> B)",
      geos[own[0]].joint in chain_b, sd.short_name(geos[own[0]].joint))
own_k = sc.classify(np.array([[3.0, 0.0, -0.3]]), geos, sc.MODE_KANGAROO)
check("Kangaroo mode: the sheet is B's plane (in front -> B chain)", geos[own_k[0]].joint in chain_b)
check("moved vertex keeps the joint boundary inside chain B (x=3.3 is past fB2's plane -> fB2)",
      geos[sc.classify(probe[:1], geos)[0]].joint == J("fB2"))
own = sc.classify(np.array([[2.7, 0.0, -0.3]]), geos)
check("... and before fB2's plane -> fB1", geos[own[0]].joint == J("fB1"), sd.short_name(geos[own[0]].joint))

# B 의 관절 경계는 조인트 자리의 평면이 맡는다
own = sc.classify(np.array([[0.7, 0.0, 0.95]]), geos)
check("B's joint boundary still works (behind fB1 near the palm -> palm)", geos[own[0]].joint == J("palm"),
      sd.short_name(geos[own[0]].joint))

# Clear Between → 다시 가까운 뼈
bt.clear_between([plane])
geos, _ = sc.read_planes(g)
own = sc.classify(probe[:1], geos)
check("Clear Between: back to the nearest bone (A)", geos[own[0]].joint in chain_a)
cmds.undo()
check("Clear Between is one undo step", bt.between_joint(plane) == J("fA1"))

# Export / Import 에 짝이 실린다
path = os.path.join(tempfile.mkdtemp(prefix="a00650_"), "hand.json")
plane_io.export_planes(g, path)
cmds.delete(g)
out = plane_io.import_planes(path)
mapping, _ = sd.joint_planes(out["group"])
check("Export / Import keeps the Between pair", bt.between_joint(mapping[J("fB1")]) == J("fA1"))

# undo
g = hand()
before = set(cmds.ls())
cv_before = pm._world_cvs(sd.joint_planes(g)[0][J("fB1")])
bt.place_between(J("fA1"), J("fB1"), "hand_GRP")
cmds.undo()
check("Place Between Chains is one undo step", np.allclose(pm._world_cvs(sd.joint_planes(g)[0][J("fB1")]), cv_before)
      and bt.between_joint(sd.joint_planes(g)[0][J("fB1")]) is None)
try:
    bt.place_between(J("fA3"), J("fB3"), "hand_GRP")
    check("single-joint chains are refused", False)
except ValueError:
    check("single-joint chains are refused", True)

# 미러: 짝도 미러된다
cmds.file(new=True, force=True)
cmds.select(clear=True)
cmds.joint(name="root_m", p=(0, 0, 0))
for side, sx in (("l", 1.0), ("r", -1.0)):
    for name, z in (("idx", -1.0), ("mid", 1.0)):
        cmds.select("root_m")
        for i, x in enumerate((1.0, 3.0, 5.0)):
            cmds.joint(name="{0}_{1}_{2}".format(name, i + 1, side), p=(x * sx, 2, z))
cmds.select(clear=True)
allj = cmds.listRelatives("root_m", ad=True, type="joint", f=True) + [J("root_m")]
g = pb.create_planes(allj, "m_GRP", skip_origin_root=False)["group"]
bt.place_between(J("idx_1_l"), J("mid_1_l"), "m_GRP")
pm.mirror_planes([sd.joint_planes(g)[0][J("mid_1_l")]])
dst = sd.joint_planes(g)[0][J("mid_1_r")]
check("Mirror carries the Between pair to the other side (idx_1_r)", bt.between_joint(dst) == J("idx_1_r"))

_common.finish()
