# -*- coding: utf-8 -*-
# A00650_SegmentSkin S5 - Mirror (짝 찾기 이름 / 위치 / 가운데, 사이드 · 가운데 미러, 없는 plane 만들기, undo)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_mirror.py
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scene_builder as sb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_mirror as pm   # noqa: E402


def cvs(plane):
    return pm._world_cvs(plane).reshape(-1, 3)


def same_set(a, b, tol=1e-4):
    """점 집합이 같다 (순서 무관)."""
    if len(a) != len(b):
        return False
    return all(np.min(np.linalg.norm(b - p, axis=1)) < tol for p in a)


cmds.file(new=True, force=True)
cmds.undoInfo(state=True, infinity=True)
A = sb.body("grpA")
# 오른팔: 미러 behavior (축 -X), 이름 armL → armR
cmds.mirrorJoint(A["armL_1"], mirrorYZ=True, mirrorBehavior=True, searchReplace=("armL", "armR"))
A = sb.joints_under("|grpA")
B = sb.duplicate_body("grpA", "grpB")
res = pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")
g = res["group"]
mapping, _ = sd.joint_planes(g)

# ---- 짝
t, by = pm.mirror_pair(A["legLeft_1"])
check("pair by name: legLeft_1 -> legRight_1 in grpA (not the same-named grpB)", t == A["legRight_1"] and by == pm.BY_NAME, t)
t, by = pm.mirror_pair(A["armL_2"])
check("armL_2 -> armR_2 (shared tokens do not treat 'armL' as a side - position finds it)",
      t == A["armR_2"] and by in (pm.BY_NAME, pm.BY_POSITION), (t, by))
t, by = pm.mirror_pair(A["spineA"])
check("middle joint", t == A["spineA"] and by == pm.BY_MIDDLE)
t, by = pm.mirror_pair(B["legLeft_1"])
check("grpB pairs stay in grpB", t == B["legRight_1"])
cmds.rename(A["legRight_2"], "shinOther")
A = sb.joints_under("|grpA")
t, by = pm.mirror_pair(A["legLeft_2"])
check("no name match -> position match inside the same root joint (not grpB at the same spot)",
      t == A["shinOther"] and by == pm.BY_POSITION, (t, by))
t, by = pm.mirror_pair(A["legLeft_2"], overrides={A["legLeft_2"]: A["armR_3"]})
check("manual override wins", t == A["armR_3"] and by == pm.BY_MANUAL)
mapping, _ = sd.joint_planes(g)

# ---- 사이드 미러 (Mirror Selected)
src = mapping[A["legLeft_1"]]
dst = mapping[A["legRight_1"]]
shape = pb.plane_shape(src)
cmds.xform(shape + ".cv[0][0]", r=True, os=True, t=(0.3, 0.2, -0.4))
cmds.xform(shape + ".cv[3][1]", r=True, os=True, t=(-0.2, 0.5, 0.1))
cmds.setAttr(src + ".segPriority", 55)
out = pm.mirror_planes([src])
check("Mirror Selected: one side plane mirrored", out["mirrored"] == [(src, dst)], out)
check("target CVs = source CVs mirrored in X", same_set(pm._mirror_point(cvs(src), 0), cvs(dst)))
ns = np.array(list(pb.plane_normal(src)))
nd = np.array(list(pb.plane_normal(dst)))
check("target normal = mirrored source normal (V reversed)", nd @ pm._mirror_point(ns, 0) > 0.999, nd)
check("priority copied (original B7)", cmds.getAttr(dst + ".segPriority") == 55)
check("target still follows its own joint", np.allclose(cmds.xform(dst, q=True, ws=True, m=True),
                                                        cmds.xform(A["legRight_1"], q=True, ws=True, m=True), atol=1e-5))
cmds.undo()
check("Mirror is one undo step", not same_set(pm._mirror_point(cvs(src), 0), cvs(dst)))
cmds.redo()

# ---- CV 수가 다르면 대상도 맞춘다
pb.rebuild([src], 6, 3)
pm.mirror_planes([src])
check("different CV counts: target rebuilt to the source counts", pb.cv_counts(dst) == (6, 3)
      and same_set(pm._mirror_point(cvs(src), 0), cvs(dst)))

# ---- 대상 plane 이 없으면 만든다 (원본 B6)
cmds.delete(mapping[A["armR_1"]])
out = pm.mirror_planes([mapping[A["armL_1"]]])
mapping, _ = sd.joint_planes(g)
new = mapping.get(A["armR_1"])
check("missing mirror plane is created on the right joint, under the group", new is not None and out["created"] == [new]
      and sd.plane_group(new) == g)
check("... and it follows armR_1 (constraint, not a frozen duplicate)",
      cmds.listConnections(new + ".offsetParentMatrix", s=True, d=False)[0].endswith("armR_1"))
cmds.delete(new)
out = pm.mirror_planes([mapping[A["armL_1"]]], create_missing=False)
check("Create missing off: skipped with a reason", not out["mirrored"] and "Create missing is off" in out["skipped"][0][1])

# ---- 가운데 대칭
sp = mapping[A["spineA"]]
shape = pb.plane_shape(sp)
for k in range(4):
    cmds.xform("{0}.cv[{1}][0]".format(shape, k), r=True, ws=True, t=(0.4, 0.3 * k, 0))   # 한쪽만 휘게
before = cvs(sp)
out = pm.mirror_planes([sp])
after = cvs(sp)
check("middle plane: made symmetric (every CV has a mirror partner)", out["middle"] == [sp]
      and same_set(pm._mirror_point(after, 0), after, 1e-4))
check("middle plane: changed", not np.allclose(before, after))

# ---- Mirror All (L -> R) - 오른쪽 plane 들이 왼쪽을 따른다
mapping, _ = sd.joint_planes(g)
for j in (A["legLeft_2"], A["armL_2"]):
    cmds.xform(pb.plane_shape(mapping[j]) + ".cv[1][1]", r=True, os=True, t=(0.25, 0.1, 0.3))
out = pm.mirror_planes(list(mapping.values()), selected=False)
mapping, _ = sd.joint_planes(g)
ok = all(same_set(pm._mirror_point(cvs(mapping[a]), 0), cvs(mapping[b])) for a, b in (
    (A["legLeft_2"], A["shinOther"]), (A["armL_2"], A["armR_2"]), (A["legLeft_1"], A["legRight_1"])))
check("Mirror All L -> R: right planes follow the left ones", ok)
check("Mirror All does not use right planes as sources", all(pm.side_of(sd.plane_joint(s)) >= 0 for s, _ in out["mirrored"]))
cmds.xform(pb.plane_shape(mapping[A["armR_2"]]) + ".cv[0][0]", r=True, os=True, t=(0.5, 0, 0))
pm.mirror_planes(list(mapping.values()), direction=pm.RIGHT_TO_LEFT, selected=False)
check("Mirror All R -> L: left follows right", same_set(pm._mirror_point(cvs(mapping[A["armR_2"]]), 0), cvs(mapping[A["armL_2"]])))

# ---- 표
rows = pm.pairs_for_group(g)
by = {sd.short_name(a): (sd.short_name(b) if b else None, how) for a, b, how in rows}
check("pairs table rows", by["legLeft_1"] == ("legRight_1", "Name") and by["spineA"] == ("spineA", "Middle")
      and by["legLeft_2"] == ("shinOther", "Position"), by)

_common.finish()
