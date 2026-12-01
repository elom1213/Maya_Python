# -*- coding: utf-8 -*-
# A00650_SegmentSkin S3 - 분할 (Auto · Kangaroo, 평평 · 휜 plane) 합성 시험 (계획서 §5 · §10-1)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_classify.py
import time

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scene_builder as sb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_classify as sc   # noqa: E402

rng = np.random.default_rng(7)


def P(j):
    return np.array(cmds.xform(j, q=True, ws=True, t=True))


def around(a, b, n, t0=0.25, t1=0.75, radius=0.6):
    """a→b 뼈 둘레의 점 (뼈 방향 t 구간, 반지름 안)."""
    a, b = P(a), P(b)
    d = (b - a) / np.linalg.norm(b - a)
    helper = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(d, helper)
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    t = rng.uniform(t0, t1, n)
    ang = rng.uniform(0, 2 * np.pi, n)
    r = rng.uniform(0.05, radius, n)
    return a + np.outer(t, b - a) + np.outer(r * np.cos(ang), u) + np.outer(r * np.sin(ang), v)


cmds.file(new=True, force=True)
A = sb.body("grpA")
B = sb.duplicate_body("grpA", "grpB")
res = pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")
g = res["group"]
geos, msgs = sc.read_planes(g)
gi = {x.joint: x.index for x in geos}
check("read_planes: 15 planes, all flat", len(geos) == 15 and all(x.flat for x in geos) and not msgs)
check("flat plane normal = surface normal", all(
    abs(x.normal @ np.array(list(pb.plane_normal(x.plane))) - 1) < 1e-6 for x in geos))

# ---- Auto: 뼈 가운데는 그 뼈의 조인트
cases = [("legLeft_1", "legLeft_2"), ("legLeft_2", "legLeft_3"), ("legRight_1", "legRight_2"),
         ("spineA", "chestA"), ("armL_1", "armL_2"), ("armL_2", "armL_3"), ("tailZ_1", "tailZ_2")]
ok = True
detail = []
for a, b in cases:
    pts = around(A[a], A[b], 60)
    own = sc.classify(pts, geos, sc.MODE_AUTO)
    frac = float(np.mean(own == gi[A[a]]))
    detail.append((a, round(frac, 2)))
    ok = ok and frac == 1.0
check("Auto: points around a bone's middle go to that bone's joint", ok, detail)

# 관절을 조금 넘어선 점 (부모 뼈 쪽에 더 가깝지만 자식 plane 앞) → 자식
knee = P(A["legLeft_2"])
pts = knee + np.array([[0.0, -0.15, 0.3], [0.2, -0.1, -0.2], [-0.25, -0.2, 0.1]])
own = sc.classify(pts, geos, sc.MODE_AUTO)
check("Auto: just past the knee plane -> the lower leg joint", all(o == gi[A["legLeft_2"]] for o in own),
      [geos[o].joint.split("|")[-1] for o in own])
pts = knee + np.array([[0.0, 0.15, 0.3], [0.2, 0.1, -0.2]])
own = sc.classify(pts, geos, sc.MODE_AUTO)
check("Auto: just above the knee plane -> the upper leg joint", all(o == gi[A["legLeft_1"]] for o in own))

# 좌우 섞이지 않음
pts = np.vstack([around(A["legLeft_1"], A["legLeft_3"], 200, 0, 1, 0.9), around(A["legRight_1"], A["legRight_3"], 200, 0, 1, 0.9)])
own = sc.classify(pts, geos, sc.MODE_AUTO)
names = np.array([geos[o].joint.split("|")[-1] for o in own])
check("Auto: left leg points never go to right joints and back", not any("Right" in n for n in names[:200])
      and not any("Left" in n for n in names[200:]))

# 0 이 아닌 결과 · counts
cnt = sc.counts(own, geos)
check("counts: every plane listed (0 too)", len(cnt) == 15 and cnt[A["headA"]] == 0)

# ---- Delete 한 plane → 그 영역은 부모로
mapping, _ = sd.joint_planes(g)
cmds.delete(mapping[A["legLeft_2"]])
geos2, _ = sc.read_planes(g)
gi2 = {x.joint: x.index for x in geos2}
pts = around(A["legLeft_2"], A["legLeft_3"], 40)
own = sc.classify(pts, geos2, sc.MODE_AUTO)
check("deleted lower-leg plane: its region goes to legLeft_1", all(o == gi2[A["legLeft_1"]] for o in own))
cmds.undo()

# ---- Kangaroo: 손으로 계산되는 체인
cmds.file(new=True, force=True)
cmds.select(clear=True)
j0 = cmds.joint(p=(0, 0, 0), name="kA")
j1 = cmds.joint(p=(4, 0, 0), name="kB")
j2 = cmds.joint(p=(8, 0, 0), name="kC")
cmds.select(clear=True)
cmds.joint("kA", e=True, oj="xyz", secondaryAxisOrient="yup", ch=True, zso=True)
J = [cmds.ls(x, l=True)[0] for x in ("kA", "kB", "kC")]
res = pb.create_planes(J, "k_GRP", skip_origin_root=False)
geos, _ = sc.read_planes(res["group"])
gi = {x.joint: x.index for x in geos}
pts = np.array([[-1.0, 0, 0], [2.0, 0.3, 0], [5.0, -0.2, 0.1], [9.0, 0, 0]])
own = sc.classify(pts, geos, sc.MODE_KANGAROO)
check("Kangaroo: chain x=2 -> kA, x=5 -> kB, x=9 -> kC",
      [geos[o].joint.split("|")[-1] for o in own[1:]] == ["kA", "kB", "kC"],
      [geos[o].joint.split("|")[-1] for o in own])
check("Kangaroo: leftover (behind every root) -> nearest bone joint (kA)", geos[own[0]].joint == J[0])
own = sc.classify(pts, geos, sc.MODE_KANGAROO, original_leftover=True)
check("Kangaroo: Original leftover -> lowest-priority root (kA)", geos[own[0]].joint == J[0])

# 형제 priority: 높은 쪽이 먼저 가져간다
cmds.select(J[0])
s1 = cmds.joint(p=(0, 4, 0), name="sibUp")
cmds.select(J[0])
s2 = cmds.joint(p=(0, 6, 0), name="sibUp2")
cmds.select(clear=True)
S1, S2 = cmds.ls("sibUp", l=True)[0], cmds.ls("sibUp2", l=True)[0]
pb.add_planes([S1, S2], "k_GRP", normal_mode=3)
mapping, _ = sd.joint_planes(res["group"])
for j in (S1, S2):
    pb.reaim([mapping[j]], 0)
cmds.setAttr(mapping[S1] + ".segPriority", 100)
cmds.setAttr(mapping[S2] + ".segPriority", 1)
geos, _ = sc.read_planes(res["group"])
gi = {x.joint: x.index for x in geos}
pt = np.array([[0.5, 7.0, 0.0]])
o_hi = sc.classify(pt, geos, sc.MODE_KANGAROO)[0]
cmds.setAttr(mapping[S1] + ".segPriority", 1)
cmds.setAttr(mapping[S2] + ".segPriority", 100)
geos, _ = sc.read_planes(res["group"])
o_lo = sc.classify(pt, geos, sc.MODE_KANGAROO)[0]
check("Kangaroo: overlapping siblings - the higher priority takes it",
      geos[o_hi].joint == S1 and geos[o_lo].joint == S2, (geos[o_hi].joint, geos[o_lo].joint))

# ---- 휜 plane: 근사 + 띠 정밀 = 전수 closestPoint
cmds.file(new=True, force=True)
cmds.select(clear=True)
cmds.joint(p=(0, 0, 0), name="cA")
cmds.joint(p=(0, 5, 0), name="cB")
cmds.select(clear=True)
cmds.joint("cA", e=True, oj="xyz", secondaryAxisOrient="yup", ch=True, zso=True)
J = [cmds.ls(x, l=True)[0] for x in ("cA", "cB")]
res = pb.create_planes(J, "c_GRP", skip_origin_root=False, u=5, v=5, size=1.0)
mapping, _ = sd.joint_planes(res["group"])
plane = mapping[J[1]]
shape = pb.plane_shape(plane)
ln = pb.plane_normal(plane, world=False)                 # 로컬 법선 방향으로 휘게
for u in range(5):
    for v in range(5):
        k = ((u - 2) ** 2) * 0.12
        cmds.xform("{0}.cv[{1}][{2}]".format(shape, u, v), r=True, os=True, t=(ln.x * k, ln.y * k, ln.z * k))
geos, _ = sc.read_planes(res["group"])
cg = [x for x in geos if x.joint == J[1]][0]
check("bent plane is read as curved (samples)", not cg.flat and cg.samples is not None)
pts = rng.uniform([-4, 2, -4], [4, 8, 4], (3000, 3))
d = sc.side(pts, cg, exact=True)
fn = om.MFnNurbsSurface(sd._dag(shape))
brute = np.empty(len(pts))
t = time.time()
for i, p in enumerate(pts):
    mp = om.MPoint(*p)
    cp, uu, vv = fn.closestPoint(mp, space=om.MSpace.kWorld)
    brute[i] = (mp - cp) * fn.normal(uu, vv, om.MSpace.kWorld).normal()
brute_sec = time.time() - t
t = time.time()
d = sc.side(pts, cg, exact=True)
ours_sec = time.time() - t
same = np.mean(np.sign(d) == np.sign(brute)) if True else 0
check("curved side(): same front/back as brute-force closestPoint for every point", same == 1.0,
      "match {0:.4f}, ours {1:.3f} s vs brute {2:.3f} s".format(same, ours_sec, brute_sec))
d0 = sc.side(pts, cg, exact=False)
check("approximation alone already mostly right (refine only fixes the band)", np.mean(np.sign(d0) == np.sign(brute)) > 0.95)

_common.finish()
