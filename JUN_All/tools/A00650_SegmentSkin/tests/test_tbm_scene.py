# -*- coding: utf-8 -*-
# A00650_SegmentSkin - 테스트 씬 JP__TBM_Basic_1050.mb (계획서 §4 · §10-2). **씬을 저장하지 않는다.**
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_tbm_scene.py
# 경로 = 환경 변수 JUN_A00650_TBM, 없으면 아래 기본 경로. 파일이 없으면 건너뛴다(0/0).
# 단계별로 늘린다 - S1: T1 · T2 · T3 · T5(Delete) · T6(Add) · Exclude Joints 저장.
import os
import time

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402

DEFAULT = r"D:\D__02.Art\D__Asset\D__Character\D__TBM\D__Rig\D__Revision\JP__TBM_Basic_1050.mb"
PATH = os.environ.get("JUN_A00650_TBM", DEFAULT)
if not os.path.isfile(PATH):
    print("SKIP: test scene not found - " + PATH)
    _common.finish()

from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402

cmds.file(PATH, open=True, force=True, ignoreVersion=True, prompt=False)
cmds.undoInfo(state=True, infinity=True)
BODY = "|TBM_n_All_xx_grp|Root_Body"
HAIR = "|TBM_n_All_xx_grp|Root_Hair"
ROOT = BODY + "|root"


def J(*names):
    """Root_Body 아래 짧은 이름 → 풀패스 (같은 이름이 Root_Hair 에도 있다)."""
    out = []
    for n in names:
        hits = [x for x in cmds.ls(n, l=True) if x.startswith(BODY + "|")]
        assert len(hits) == 1, (n, hits)
        out.append(hits[0])
    return out if len(out) > 1 else out[0]


def pos(node):
    return om.MVector(cmds.xform(node, q=True, ws=True, t=True))


check("scene: Root_Body / Root_Hair share joint names", len(cmds.ls("thigh_l", l=True)) == 2)

# ---- T1: Add Hierarchy(root) + Exclude Joints(auxJnt 세트를 골라 Add)
aux, skipped = sd.joints_from_selection(["auxJnt"])
check("auxJnt set -> 50 joints, all under Root_Body", len(aux) == 50 and all(a.startswith(BODY + "|") for a in aux),
      (len(aux), skipped))
listed = sd.expand_hierarchy([ROOT], exclude=aux)
check("T1 list = 68 joints, all under Root_Body", len(listed) == 68 and all(j.startswith(BODY + "|") for j in listed),
      len(listed))

# ---- T2: Create Planes (Skip origin root)
t = time.time()
res = pb.create_planes(listed, "segPlanes_GRP", exclude=aux)
sec = time.time() - t
g = res["group"]
mapping, msgs = sd.joint_planes(g)
check("T2 67 planes, root skipped (origin)", len(res["made"]) == 67 and ROOT not in mapping
      and res["skipped"] == [(ROOT, "top joint at the world origin (Skip origin root)")], (len(res["made"]), res["skipped"][:3]))
check("T2 every plane links to a Root_Body joint (none to Root_Hair)",
      all(j.startswith(BODY + "|") for j in mapping) and not any(j.startswith(HAIR) for j in mapping) and not msgs)
check("T2 create time", sec < 30, "{0:.2f} s".format(sec))
print("create 67 planes: {0:.2f} s".format(sec))

# ---- T3: 조인트를 따라감 · 법선 = 자식 방향 (왼쪽 +X, 오른쪽 -X 축이어도)
ok = all(om.MMatrix(cmds.xform(p, q=True, ws=True, m=True)).isEquivalent(
    om.MMatrix(cmds.xform(j, q=True, ws=True, m=True)), 1e-4) for j, p in mapping.items())
check("T3 plane world matrix = joint world matrix", ok)
for a, b in (("calf_l", "foot_l"), ("calf_r", "foot_r"), ("upperarm_l", "lowerarm_l"), ("upperarm_r", "lowerarm_r"),
             ("spine_01", "spine_02"), ("index_02_r", "index_03_r")):
    ja, jb = J(a, b)
    d = pb.plane_normal(mapping[ja]) * (pos(jb) - pos(ja)).normal()
    check("T3 normal {0} -> {1}".format(a, b), d > 0.99, round(d, 4))

# ---- T4 (분할 부분, S3): Body 메시 Auto 분할
from tools.A00650_SegmentSkin.app.core import segment_classify as sc   # noqa: E402
import numpy as np   # noqa: E402

body_mesh = "|TBM_n_All_xx_grp|TBM_n_Body_xx_grp|TBM_n_Body_xx_geo"
pts = sc.mesh_points(body_mesh)
t = time.time()
geos, _ = sc.read_planes(g)
owner = sc.classify(pts, geos, sc.MODE_AUTO)
sec = time.time() - t
cnt = sc.counts(owner, geos)
owning = sum(1 for v in cnt.values() if v)
names = [geos[o].joint.split("|")[-1] for o in owner]
cross = sum(1 for n, p in zip(names, pts) if (n.endswith("_l") and p[0] < -2) or (n.endswith("_r") and p[0] > 2))
check("T4 Auto split of Body (19,709 vtx): >= 60 of 67 planes get vertices", len(pts) == 19709 and owning >= 60,
      "{0} owning, {1:.2f} s".format(owning, sec))
check("T4 no left/right mixing", cross == 0, cross)
check("T4 split time < 1 s", sec < 1.0, "{0:.2f} s".format(sec))
check("T4 all owners are Root_Body joints", all(geos[o].joint.startswith(BODY + "|") for o in set(owner.tolist())))
zero = sorted(sd.short_name(j) for j, v in cnt.items() if v == 0)
print("Auto split: {0} owning, {1:.2f} s, empty: {2}".format(owning, sec, zero))
t = time.time()
owner_k = sc.classify(pts, geos, sc.MODE_KANGAROO)
print("Kangaroo split (untouched planes): {0} owning, {1:.2f} s".format(
    sum(1 for v in sc.counts(owner_k, geos).values() if v), time.time() - t))

# ---- T5: Delete 키
infos, _ = sd.collect(g)
by_joint = {i.joint: i for i in infos}
check("hand_l plane parent = lowerarm_l", infos[by_joint[J("hand_l")].parent].joint == J("lowerarm_l"))
nodes = set(cmds.ls())
cmds.delete(mapping[J("lowerarm_l")])
check("T5 Delete lowerarm_l plane: 2 nodes gone (transform + shape), nothing new",
      len(nodes - set(cmds.ls())) == 2 and not (set(cmds.ls()) - nodes))
infos, _ = sd.collect(g)
by_joint = {i.joint: i for i in infos}
check("T5 hand_l plane parent is now upperarm_l", infos[by_joint[J("hand_l")].parent].joint == J("upperarm_l"))

# ---- T6: Add Planes to Selected (auxJnt 의 twist 조인트)
tw = J("thigh_twist_01_l")
res = pb.add_planes([tw], "segPlanes_GRP")
check("T6 Add Planes: thigh_twist_01_l (in auxJnt) gets a plane on the Root_Body joint",
      len(res["made"]) == 1 and sd.plane_joint(res["made"][0]) == tw)
tw_n = pb.plane_normal(res["made"][0]) * (pos(tw) - pos(J("thigh_l"))).normal()
check("T6 leaf twist plane normal = thigh -> twist", tw_n > 0.99, round(tw_n, 4))
infos, _ = sd.collect(g)
by_joint = {i.joint: i for i in infos}
check("T6 twist plane parent = thigh_l", infos[by_joint[tw].parent].joint == J("thigh_l"))

# ---- Exclude Joints 를 그룹에 저장
sd.set_exclude(g, aux)
check("Exclude Joints saved on the group (50, Root_Body paths)", sd.get_exclude(g) == aux)

# ---- T4 (바인드, S4): 복제한 Body 에 New
from tools.A00650_SegmentSkin.app.core import skin_writer as sw   # noqa: E402
from Framework.core import maya_skin   # noqa: E402

dup = cmds.duplicate(body_mesh, name="segTestBody")[0]
dup = cmds.ls(dup, l=True)[0]
cmds.delete(dup, ch=True)
for a in ("t", "r", "s", "tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz"):
    cmds.setAttr("{0}.{1}".format(dup, a), lock=False)
t = time.time()
out = sw.bind([(dup, None)], g, smooth_iterations=2)
sec = time.time() - t
skin = sw.skin_clusters(dup)[0]
infl = maya_skin.influence_paths(maya_skin.skin_fn(skin))
W = sw.read_weights(skin, sw.mesh_shape(dup), np.arange(19709))
check("T4 Bind New on the Body copy (19,709 vtx)", len(out["meshes"]) == 1 and np.allclose(W.sum(1), 1.0),
      "{0:.2f} s, {1} joints".format(sec, len(infl)))
check("T4 influences all Root_Body joints (same names in Root_Hair untouched)", all(j.startswith(BODY + "|") for j in infl))
check("T4 bind time < 10 s", sec < 10, "{0:.2f} s".format(sec))
print("bind Body copy: {0:.2f} s, {1} influences".format(sec, len(infl)))

# ---- T7: Root_Hair plane 이 다른 그룹에 있어도 Body 결과는 같다
hair_root = HAIR + "|root|pelvis|spine_01"
res_h = pb.create_planes(sd.expand_hierarchy([hair_root])[:20], "segPlanesHair_GRP")
check("T7 Root_Hair planes in their own group", len(res_h["made"]) > 0
      and all(sd.plane_joint(p).startswith(HAIR + "|") for p in res_h["made"]))
cmds.undo()                                  # T7 그룹 만들기는 그대로 두고 바인드만 되돌리면 순서가 꼬이므로 다시 한다
res_h = pb.create_planes(sd.expand_hierarchy([hair_root])[:20], "segPlanesHair_GRP")
cmds.delete(dup)
dup2 = cmds.duplicate(body_mesh, name="segTestBody2")[0]
dup2 = cmds.ls(dup2, l=True)[0]
cmds.delete(dup2, ch=True)
sw.bind([(dup2, None)], g, smooth_iterations=2)
skin2 = sw.skin_clusters(dup2)[0]
W2 = sw.read_weights(skin2, sw.mesh_shape(dup2), np.arange(19709))
infl2 = maya_skin.influence_paths(maya_skin.skin_fn(skin2))
check("T7 Body bind is the same with the Hair group in the scene", infl2 == infl and np.allclose(W2, W, atol=1e-9))
cmds.delete(dup2)

# ---- T12: 원래 Body skinCluster(92 인플루언스)에 Existing
skin0 = sw.skin_clusters(body_mesh)[0]
n0 = len(maya_skin.influence_paths(maya_skin.skin_fn(skin0)))
t = time.time()
out = sw.bind([(body_mesh, None)], g, target=sw.TARGET_EXISTING, smooth_iterations=2)
sec = time.time() - t
W0 = sw.read_weights(skin0, sw.mesh_shape(body_mesh), np.arange(19709))
n1 = len(maya_skin.influence_paths(maya_skin.skin_fn(skin0)))
check("T12 Existing on the original Body skinCluster: no error, rows sum to 1",
      len(out["meshes"]) == 1 and np.allclose(W0.sum(1), 1.0), "{0} -> {1} influences, {2:.2f} s".format(n0, n1, sec))
cmds.undo()
check("T12 undo restores the influence count", len(maya_skin.influence_paths(maya_skin.skin_fn(skin0))) == n0)

# ---- T8: upperarm_r plane 을 지우고 Mirror All L -> R
from tools.A00650_SegmentSkin.app.core import plane_mirror as pm   # noqa: E402
mapping, _ = sd.joint_planes(g)
up_l, up_r = J("upperarm_l", "upperarm_r")
cmds.xform(pb.plane_shape(mapping[up_l]) + ".cv[1][2]", r=True, os=True, t=(0.0, 1.5, 0.8))
cmds.delete(mapping[up_r])
out = pm.mirror_planes(sd.planes_in(g), selected=False)
mapping, _ = sd.joint_planes(g)
check("T8 upperarm_r plane recreated on the Root_Body joint", up_r in mapping and any(
    sd.plane_joint(c) == up_r for c in out["created"]), len(out["created"]))
a = pm._mirror_point(pm._world_cvs(mapping[up_l]).reshape(-1, 3), 0)
b = pm._world_cvs(mapping[up_r]).reshape(-1, 3)
check("T8 its CVs = upperarm_l CVs mirrored (1e-4)", all(np.min(np.linalg.norm(b - p, axis=1)) < 1e-4 for p in a))
pairs = pm.pairs_for_group(g)
check("T8 every pair stays in Root_Body", all((t is None) or t.startswith(BODY + "|") for _, t, _ in pairs),
      [sd.short_name(s) for s, t, _ in pairs if t is None])

# ---- T10: 검지 · 중지 사이 Place Between Chains
from tools.A00650_SegmentSkin.app.core import between as bt   # noqa: E402
geos0, _ = sc.read_planes(g)
own0 = sc.classify(pts, geos0)
names0 = [geos0[o].joint for o in own0]
ix, md = J("index_01_l", "middle_01_l")
plane, msgs = bt.place_between(ix, md, "segPlanes_GRP")
check("T10 Place Between index_01_l / middle_01_l", bt.between_joint(plane) == ix and pb.cv_counts(plane)[1] == 3, msgs)
shift = (np.array(cmds.xform(ix, q=True, ws=True, t=True)) - np.array(cmds.xform(md, q=True, ws=True, t=True))) * 0.3
nu_, nv_ = pb.cv_counts(plane)
for u_ in range(nu_):
    for v_ in range(nv_):
        cmds.xform("{0}.cv[{1}][{2}]".format(pb.plane_shape(plane), u_, v_), r=True, ws=True, t=list(shift))   # 검지 쪽으로 30%
geos1, _ = sc.read_planes(g)
own1 = sc.classify(pts, geos1)
names1 = [geos1[o].joint for o in own1]
fingers = set(x for x in (cmds.listRelatives(ix, ad=True, type="joint", f=True) or []) + [ix]
              + (cmds.listRelatives(md, ad=True, type="joint", f=True) or []) + [md])
changed = [i for i, (a, b) in enumerate(zip(names0, names1)) if a != b]
check("T10 sheet moved toward the index: some index vertices go to the middle finger, nothing else changes",
      len(changed) > 0 and all(names0[i] in fingers and names1[i] in fingers for i in changed), len(changed))
print("T10 between index/middle: {0} vertices changed".format(len(changed)))
cmds.undo()

# ---- T11: Proxy Faces (Body)
from tools.A00650_SegmentSkin.app.core import proxy   # noqa: E402
nf = cmds.polyEvaluate(body_mesh, f=True)
t = time.time()
out = proxy.make_proxies([body_mesh], g)
sec = time.time() - t
made = proxy.current_proxies()
check("T11 Proxy Faces on Body: faces add up, all Root_Body joints",
      sum(cmds.polyEvaluate(p, f=True) for p in made.values()) == nf and all(j.startswith(BODY + "|") for j in made),
      "{0} proxies, {1:.2f} s".format(len(made), sec))
ua = J("upperarm_l")
p0 = np.array(cmds.xform(made[ua], q=True, ws=True, bb=True))
cmds.setAttr(ua + ".rz", cmds.getAttr(ua + ".rz") + 30)
p1 = np.array(cmds.xform(made[ua], q=True, ws=True, bb=True))
check("T11 the upperarm proxy follows the joint", not np.allclose(p0, p1, atol=1e-3))
print("T11 proxies: {0} meshes, {1:.2f} s".format(len(made), sec))
cmds.setAttr(ua + ".rz", cmds.getAttr(ua + ".rz") - 30)
proxy.delete_proxies()
area0 = cmds.polyEvaluate(body_mesh, area=True)
t = time.time()
out = proxy.make_proxies([body_mesh], g, split=proxy.SPLIT_CUT)
sec = time.time() - t
made = proxy.current_proxies()
area = sum(cmds.polyEvaluate(p, area=True) for p in made.values())
check("T11 Cut on Body: surface area kept, no warnings", abs(area - area0) / area0 < 1e-3
      and not [m for m in out["messages"] if "[Warning]" in m], "{0} proxies, {1:.2f} s, {2}".format(
          len(made), sec, [m for m in out["messages"] if "Cut" in m][:1]))
print("T11 Cut proxies: {0} meshes, {1:.2f} s".format(len(made), sec))

cmds.file(new=True, force=True)          # 테스트 씬은 저장하지 않는다
_common.finish()
