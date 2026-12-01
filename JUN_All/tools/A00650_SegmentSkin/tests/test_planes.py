# -*- coding: utf-8 -*-
# A00650_SegmentSkin S1 - plane 데이터 · Create · Add · Exclude Joints · 그룹 (합성 씬, 계획서 §10-1)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_planes.py
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scene_builder as sb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402


def world_m(node):
    return om.MMatrix(cmds.xform(node, q=True, ws=True, m=True))


def pos(node):
    return om.MVector(cmds.xform(node, q=True, ws=True, t=True))


def fresh():
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    a = sb.body("grpA")
    b = sb.duplicate_body("grpA", "grpB")
    return a, b


A, B = fresh()
check("scene: same short names in grpA and grpB", len(cmds.ls("legLeft_2", l=True)) == 2)

# ---- 그룹
g = sd.ensure_group("segPlanes_GRP")
check("ensure_group makes a marked group", sd.is_group(g) and g == "|segPlanes_GRP", g)
check("ensure_group again = same group", sd.ensure_group("segPlanes_GRP") == g)
cmds.createNode("transform", name="notAGroup")
try:
    sd.ensure_group("notAGroup")
    check("a plain node with the name is refused", False)
except ValueError:
    check("a plain node with the name is refused", True)
check("find_groups", sd.find_groups() == [g], sd.find_groups())

# ---- 모으기
hier = sd.expand_hierarchy([A["hipsA"]])
check("expand_hierarchy = all joints under hipsA (grpA only)",
      len(hier) == len(A) and all(j.startswith("|grpA|") for j in hier), len(hier))
check("expand_hierarchy keeps DAG order (parent first)", hier.index(A["hipsA"]) < hier.index(A["spineA"])
      < hier.index(A["chestA"]) < hier.index(A["armL_1"]))
ex = sd.expand_hierarchy([A["hipsA"]], exclude=[A["spineA"]])
check("expand_hierarchy exclude drops the joint, keeps its children",
      A["spineA"] not in ex and A["chestA"] in ex)

# ---- Create
before = set(cmds.ls())
res = pb.create_planes(hier, "segPlanes_GRP")
made = res["made"]
check("create_planes: one plane per joint", len(made) == len(A) and not res["skipped"], (len(made), res["skipped"]))
mapping, msgs = sd.joint_planes(g)
check("every plane links to its grpA joint (not the same-named grpB one)",
      sorted(mapping) == sorted(A.values()) and not msgs)
check("planes sit right under the group (flat)", all(cmds.listRelatives(p, p=True, f=True)[0] == g for p in made))

ok_m = all(world_m(mapping[j]).isEquivalent(world_m(j), 1e-5) for j in A.values())
check("plane world matrix = joint world matrix (offsetParentMatrix)", ok_m)
check("no utility nodes: offsetParentMatrix comes straight from joint.worldMatrix",
      all(cmds.listConnections(p + ".offsetParentMatrix", s=True, d=False, plugs=True)[0].endswith(".worldMatrix[0]")
          or cmds.listConnections(p + ".offsetParentMatrix", s=True, d=False, plugs=True)[0].endswith(".worldMatrix")
          for p in made))
check("t / r / s locked", all(cmds.getAttr(p + ".t", lock=True) and cmds.getAttr(p + ".r", lock=True)
                              and cmds.getAttr(p + ".s", lock=True) for p in made))
check("default 4 x 4 CVs", all(pb.cv_counts(p) == (4, 4) for p in made))


def dot_to(joint, target):
    d = (pos(target) - pos(joint)).normal()
    return pb.plane_normal(mapping[joint]) * d


check("Auto normal points to the child (X chain: legLeft_1 -> legLeft_2)",
      dot_to(A["legLeft_1"], A["legLeft_2"]) > 0.99, dot_to(A["legLeft_1"], A["legLeft_2"]))
check("Auto normal points to the child (Y chain: armL_1 -> armL_2)", dot_to(A["armL_1"], A["armL_2"]) > 0.99)
check("Auto normal points to the child (Z chain: tailZ_1 -> tailZ_2)", dot_to(A["tailZ_1"], A["tailZ_2"]) > 0.99)
leaf_dot = pb.plane_normal(mapping[A["legLeft_3"]]) * (pos(A["legLeft_3"]) - pos(A["legLeft_2"])).normal()
check("leaf joint: normal = parent -> joint", leaf_dot > 0.99, leaf_dot)
hips_n = pb.plane_normal(mapping[A["hipsA"]])
check("joint with several children: mean direction (hips -> up-ish)", hips_n * om.MVector(0, 1, 0) > 0.3, hips_n)
w = cmds.xform(pb.plane_shape(mapping[A["legLeft_1"]]) + ".cv[*][*]", q=True, ws=True, t=True)
xs = [w[i] for i in range(0, len(w), 3)]
zs = [w[i + 2] for i in range(0, len(w), 3)]
check("size = 0.6 x bone length (leg bone 4 -> width 2.4)", abs((max(zs) - min(zs)) - 2.4) < 1e-3 or
      abs((max(xs) - min(xs)) - 2.4) < 1e-3, (max(xs) - min(xs), max(zs) - min(zs)))

# priority: hips 의 자식 중 위(spine)가 다리보다 높다 (부모 법선 방향으로 더 멀다)
pr = {k: cmds.getAttr(mapping[A[k]] + "." + sd.PRIORITY_ATTR) for k in ("spineA", "legLeft_1", "legRight_1")}
check("auto priority: farther along the parent normal = higher", pr["spineA"] > pr["legLeft_1"], pr)

infos, _ = sd.collect(g)
by_joint = {i.joint: i for i in infos}
par = lambda k: infos[by_joint[A[k]].parent].joint if by_joint[A[k]].parent >= 0 else None   # noqa: E731
check("collect: hierarchy from joints (legLeft_2 -> legLeft_1, armL_1 -> chestA, hips = root)",
      par("legLeft_2") == A["legLeft_1"] and par("armL_1") == A["chestA"] and par("hipsA") is None)

# ---- 두 번째 Create = 그대로 · Recreate
res2 = pb.create_planes(hier, "segPlanes_GRP")
check("Create again: nothing new, all 'already has a plane'",
      not res2["made"] and len(res2["skipped"]) == len(A) and len(sd.planes_in(g)) == len(A))
res3 = pb.create_planes([A["armL_1"]], "segPlanes_GRP", recreate=True, u=5, v=3)
check("Recreate existing: reset shape with new CV counts", res3["reset"] == [mapping[A["armL_1"]]]
      and pb.cv_counts(mapping[A["armL_1"]]) == (5, 3))

# ---- plane 이 조인트를 따라간다
cmds.setAttr(A["legLeft_1"] + ".rz", 40)
check("plane follows the joint when it rotates", world_m(mapping[A["legLeft_1"]]).isEquivalent(world_m(A["legLeft_1"]), 1e-5))
cmds.setAttr(A["legLeft_1"] + ".rz", 0)

# ---- 고치기
p = mapping[A["spineA"]]
pb.rebuild([p], 5, 3)
check("Rebuild 5 x 3", pb.cv_counts(p) == (5, 3))
n0 = pb.plane_normal(p)
pb.flip([p])
check("Flip Normal reverses the normal", pb.plane_normal(p) * n0 < -0.99)
pb.flip([p])
pb.reaim([p], 3)
yax = om.MVector(world_m(A["spineA"]).getElement(1, 0), world_m(A["spineA"]).getElement(1, 1),
                 world_m(A["spineA"]).getElement(1, 2)).normal()
check("Re-aim +Y: normal = joint Y axis", pb.plane_normal(p) * yax > 0.999 and cmds.getAttr(p + ".segNormal") == 3)
pb.reaim([p], 0)
check("Re-aim Auto: back to the child direction", dot_to(A["spineA"], A["chestA"]) > 0.999)
cmds.xform(pb.plane_shape(p) + ".cv[0][0]", os=True, r=True, t=(0, 0.5, 0))
pb.reset_shape([p])
check("Reset Shape: flat again, same CV counts", pb.cv_counts(p) == (5, 3) and dot_to(A["spineA"], A["chestA"]) > 0.999)

# ---- Delete 키 = 남는 노드 없음
nodes = set(cmds.ls())
victim = mapping[A["armL_2"]]
shape = pb.plane_shape(victim)
cmds.delete(victim)
gone = nodes - set(cmds.ls())
check("Delete a plane: only its transform + shape go, nothing left behind",
      set(cmds.ls()) == nodes - gone and len(gone) == 2 and not (set(cmds.ls()) - nodes))
infos, _ = sd.collect(g)
by_joint = {i.joint: i for i in infos}
check("after Delete: armL_3's plane parent becomes armL_1", infos[by_joint[A["armL_3"]].parent].joint == A["armL_1"])

# ---- Add Planes to Selected (같은 이름, grpB 쪽)
res = pb.add_planes([B["armL_2"]], "segPlanes_GRP")
added = res["made"][0] if res["made"] else None
check("Add Planes: the same-named grpB joint gets its own plane", added is not None
      and sd.plane_joint(added) == B["armL_2"] and sd.plane_joint(added).startswith("|grpB|"))
res = pb.add_planes([A["armL_2"]], "segPlanes_GRP")
check("Add Planes back on the deleted grpA joint", len(res["made"]) == 1 and sd.plane_joint(res["made"][0]) == A["armL_2"])
names = sorted(sd.short_name(x) for x in sd.planes_in(g) if sd.short_name(x).startswith("armL_2_segPlane"))
check("same-named joints: Maya numbers the sibling plane name, the link is the message",
      len(names) == 2 and len(set(names)) == 2, names)

# ---- 제외 · 원점 root
cmds.delete(g)
res = pb.create_planes(hier, "segPlanes_GRP", exclude=[A["spineA"], A["headA"]])
g = res["group"]
mapping, _ = sd.joint_planes(g)
check("Exclude Joints: no plane on them", A["spineA"] not in mapping and A["headA"] not in mapping
      and (A["spineA"], "in Exclude Joints") in res["skipped"])
infos, _ = sd.collect(g)
by_joint = {i.joint: i for i in infos}
check("excluded joint is passed through (chest -> hips)", infos[by_joint[A["chestA"]].parent].joint == A["hipsA"])
cmds.delete(g)
oc = sb.origin_chain()
res = pb.create_planes(oc, "segPlanes_GRP")
check("Skip origin root: the top joint at the origin gets no plane",
      [sd.plane_joint(x) for x in res["made"]] == [oc[1]] and res["skipped"][0][0] == oc[0])
res = pb.create_planes(oc, "segPlanes_GRP", skip_origin_root=False)
check("Skip origin root off: it gets a plane", [sd.plane_joint(x) for x in res["made"]] == [oc[0]])

# ---- 네임스페이스
ns = sb.namespaced_chain()
res = pb.create_planes(ns, "nsPlanes_GRP")
check("namespaced joints work", len(res["made"]) == 3 and sd.plane_joint(res["made"][0]) == ns[0])

# ---- Exclude Joints 저장 (그룹 노드) · 세트 펼치기
g = sd.ensure_group("segPlanes_GRP")
inner = cmds.sets([A["legLeft_2"], A["legLeft_3"]], name="innerSet")
cube = cmds.polyCube(name="notJoint")[0]
outer = cmds.sets([A["armL_1"], inner, cube], name="auxLike")
joints, skipped = sd.joints_from_selection([outer])
check("joints_from_selection: set -> member joints (nested set too), mesh skipped",
      sorted(joints) == sorted([A["armL_1"], A["legLeft_2"], A["legLeft_3"]]) and skipped == [], (joints, skipped))
cmds.select([outer, A["headA"], cube], noExpand=True)
joints, skipped = sd.joints_from_selection()
check("joints_from_selection from the Maya selection (set + joint + mesh)",
      A["headA"] in joints and A["armL_1"] in joints and any("notJoint" in s for s in skipped), skipped)
sd.set_exclude(g, [A["legLeft_2"], B["legLeft_2"], A["armL_1"]])
got = sd.get_exclude(g)
check("set_exclude / get_exclude round trip with same-named joints",
      got == [A["legLeft_2"], B["legLeft_2"], A["armL_1"]], got)
sd.set_exclude(g, [B["legLeft_2"]])
check("set_exclude replaces the list", sd.get_exclude(g) == [B["legLeft_2"]])
cmds.undo()
check("set_exclude is one undo step", sd.get_exclude(g) == [A["legLeft_2"], B["legLeft_2"], A["armL_1"]])

# ---- undo
cmds.file(new=True, force=True)
cmds.undoInfo(state=True, infinity=True)
A, B = sb.body("grpA"), None
before = set(cmds.ls())
pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")
check("Create made nodes", len(set(cmds.ls()) - before) > 0)
cmds.undo()
check("Create Planes is one undo step", set(cmds.ls()) == before, sorted(set(cmds.ls()) ^ before)[:5])

_common.finish()
