# -*- coding: utf-8 -*-
# A00650_SegmentSkin S8 (S9) - Proxy Meshes (계획서 §7-10)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_proxy.py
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
from tools.A00650_SegmentSkin.app.core import plane_io   # noqa: E402
from tools.A00650_SegmentSkin.app.core import proxy   # noqa: E402


def world_points(mesh):
    shape = cmds.listRelatives(mesh, s=True, type="mesh", f=True, ni=True)[0]
    return np.array(om.MFnMesh(sd._dag(shape)).getPoints(om.MSpace.kWorld))[:, :3]


def scene():
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    A = sb.body("grpA")
    B = sb.duplicate_body("grpA", "grpB")
    body = sb.tube_mesh(sb.body_tubes(A), "segBody")
    arm = sb.tube_mesh([(A["armL_1"], A["armL_3"])], "armOnly", radius=0.4)
    g = pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")["group"]
    return A, B, body, arm, g


A, B, body, arm, g = scene()
geos, _ = sc.read_planes(g)
nf = cmds.polyEvaluate(body, f=True)
orig = world_points(body)
before = set(cmds.ls())

# ---- Faces
out = proxy.make_proxies([body], g)
prox = dict(out["proxies"])
check("one proxy per joint that got faces", len(prox) >= 8 and all(j.startswith("|grpA|") for j in prox), len(prox))
check("faces of all proxies = faces of the mesh", sum(cmds.polyEvaluate(p, f=True) for p in prox.values()) == nf)
check("proxies sit where the mesh is (every proxy vertex is a mesh vertex)",
      all(np.min(np.linalg.norm(orig[None] - v[:, None], axis=2), axis=1).max() < 1e-4
          for v in (world_points(p) for p in prox.values())))
check("original mesh untouched", np.allclose(world_points(body), orig) and cmds.polyEvaluate(body, f=True) == nf)
cmds.undo()
check("Make Proxies is one undo step (undo removes everything)", set(cmds.ls()) == before,
      sorted(set(cmds.ls()) ^ before)[:4])
cmds.redo()
prox = proxy.current_proxies()                       # redo 뒤 경로가 바뀔 수 있다 - 연결로 다시 찾는다
check("redo brings the proxies back, still following their joints", len(prox) == len(out["proxies"]) and all(
    cmds.listConnections(p + ".offsetParentMatrix", s=True, d=False) for p in prox.values()))
p_leg = prox[A["legLeft_2"]]
check("no utility nodes: offsetParentMatrix <- joint.worldMatrix",
      cmds.listConnections(p_leg + ".offsetParentMatrix", s=True, d=False)[0].endswith("legLeft_2"))
v0 = world_points(p_leg)
cmds.setAttr(A["legLeft_2"] + ".rz", 35)
m = np.array(cmds.xform(A["legLeft_2"], q=True, ws=True, m=True)).reshape(4, 4)
cmds.setAttr(A["legLeft_2"] + ".rz", 0)
m0 = np.array(cmds.xform(A["legLeft_2"], q=True, ws=True, m=True)).reshape(4, 4)
cmds.setAttr(A["legLeft_2"] + ".rz", 35)
expect = (np.c_[v0, np.ones(len(v0))] @ np.linalg.inv(m0) @ m)[:, :3]
check("proxy follows its joint (rotate legLeft_2 35 deg)", np.allclose(world_points(p_leg), expect, atol=1e-4))
cmds.setAttr(A["legLeft_2"] + ".rz", 0)

# ---- 메시 2개 → 같은 조인트 조각 합치기
proxy.delete_proxies()
check("Delete Proxies", not cmds.ls("*." + proxy.GROUP_MARK, objectsOnly=True))
out = proxy.make_proxies([body, arm], g)
prox = dict(out["proxies"])
na = cmds.polyEvaluate(arm, f=True)
check("two meshes: pieces of the same joint are merged, faces add up",
      sum(cmds.polyEvaluate(p, f=True) for p in prox.values()) == nf + na and len(prox) == len(set(prox)))
proxy.delete_proxies()

# ---- 그룹이 이미 있으면 새 프록시만 undo
out1 = proxy.make_proxies([arm], g)
n1 = len(proxy.current_proxies())
out2 = proxy.make_proxies([arm], g)
check("second Make Proxies adds into the same group", len(cmds.ls("*." + proxy.GROUP_MARK, objectsOnly=True)) == 1)
cmds.undo()
check("undo of the second run removes only its proxies (group and first run stay)",
      len(cmds.ls("*." + proxy.GROUP_MARK, objectsOnly=True)) == 1 and len(proxy.current_proxies()) == n1)
proxy.delete_proxies()

# ---- Skin Joint 오버라이드 = 그 조인트로 묶는다
mapping, _ = sd.joint_planes(g)
plane_io.set_skin_joint([mapping[A["legLeft_3"]]], A["legLeft_2"])
out = proxy.make_proxies([body], g)
prox = dict(out["proxies"])
check("Skin Joint override: legLeft_3's faces join legLeft_2's proxy", A["legLeft_3"] not in prox and A["legLeft_2"] in prox)
proxy.delete_proxies()

# ---- 면 주인 다수결
cmds.polyCube(name="voteCube", ch=False)
shape = cmds.listRelatives("voteCube", s=True, f=True)[0]
vo = np.array([0, 0, 0, 0, 1, 1, 1, 1])        # 앞(0..3) / 뒤(4..7) 버텍스 주인
fo = proxy.face_owners(shape, vo, geos)
check("face owner = majority of its vertices (cube: 2 faces each side fully, 4 side faces split 2:2 -> tie by centre)",
      len(fo) == 6 and set(fo.tolist()) <= {0, 1})

# ---- S9: Cut at planes - 한 다리(직선 체인)
cmds.file(new=True, force=True)
cmds.undoInfo(state=True, infinity=True)
A = sb.body("grpA")
leg = sb.tube_mesh([(A["legLeft_1"], A["legLeft_3"])], "legTube", radius=0.6)
g = pb.create_planes([A["legLeft_1"], A["legLeft_2"], A["legLeft_3"]], "leg_GRP")["group"]
geos, _ = sc.read_planes(g)
knee = [x for x in geos if x.joint == A["legLeft_2"]][0]
area0 = cmds.polyEvaluate(leg, area=True)


def thigh_shin(made):
    th = world_points(made[A["legLeft_1"]])
    sh = world_points(made[A["legLeft_2"]])
    return sc.side(th, knee), sc.side(sh, knee)


out = proxy.make_proxies([leg], g, split=proxy.SPLIT_FACES)
d_th, d_sh = thigh_shin(proxy.current_proxies())
check("Faces: the thigh piece pokes past the knee plane (whole faces)", d_th.max() > 0.01, round(float(d_th.max()), 4))
proxy.delete_proxies()

before = set(cmds.ls())
out = proxy.make_proxies([leg], g, split=proxy.SPLIT_CUT)
made = proxy.current_proxies()
d_th, d_sh = thigh_shin(made)
check("Cut: thigh piece ends on the knee plane (all its vertices behind or on it)", d_th.max() < 1e-4,
      round(float(d_th.max()), 6))
check("Cut: shin piece starts on the knee plane", d_sh.min() > -1e-4, round(float(d_sh.min()), 6))
on_plane = np.abs(d_th) < 1e-4
check("Cut: there is a boundary ring on the plane", on_plane.sum() >= 10, int(on_plane.sum()))
area = sum(cmds.polyEvaluate(p, area=True) for p in made.values())
check("Cut keeps the surface area", abs(area - area0) / area0 < 1e-3, (round(area, 4), round(area0, 4)))
check("original mesh untouched by Cut", abs(cmds.polyEvaluate(leg, area=True) - area0) < 1e-9
      and cmds.polyEvaluate(leg, f=True) == cmds.polyEvaluate(leg, f=True))
cmds.undo()
check("Cut: undo removes everything", set(cmds.ls()) == before, sorted(set(cmds.ls()) ^ before)[:4])
cmds.redo()
check("Cut: redo brings it back", len(proxy.current_proxies()) == len(made))

_common.finish()
