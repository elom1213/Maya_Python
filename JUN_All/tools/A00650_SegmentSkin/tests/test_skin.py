# -*- coding: utf-8 -*-
# A00650_SegmentSkin S4 - Bind (새 · 기존 skinCluster, 스무딩, Max Influences, Joint Locks, Blend, 컴포넌트, 바인드 포즈, undo)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_skin.py
import time

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scene_builder as sb   # noqa: E402
from Framework.core import maya_skin   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_classify as sc   # noqa: E402
from tools.A00650_SegmentSkin.app.core import skin_writer as sw   # noqa: E402
from tools.A00650_SegmentSkin.app.core import bind_pose as bp   # noqa: E402


def weights(mesh):
    skin = sw.skin_clusters(mesh)[0]
    shape = sw.mesh_shape(mesh)
    n = cmds.polyEvaluate(mesh, v=True)
    return sw.read_weights(skin, shape, np.arange(n)), maya_skin.influence_paths(maya_skin.skin_fn(skin))


def scene():
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    A = sb.body("grpA")
    B = sb.duplicate_body("grpA", "grpB")
    body = sb.tube_mesh(sb.body_tubes(A), "segBody")
    arm = sb.tube_mesh([(A["armL_1"], A["armL_3"])], "armOnly", radius=0.4)
    res = pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")
    return A, B, body, arm, res["group"]


A, B, body, arm, g = scene()
geos, _ = sc.read_planes(g)

# ---- 이웃 · 스무딩 단위
cmds.polyCube(name="unitCube", ch=False)
ip, ix = sw.neighbors(sw.mesh_shape("unitCube"))
check("neighbors: cube vertex has 3 neighbours", list(np.diff(ip)) == [3] * 8)
w = np.zeros((8, 2))
w[:4, 0] = 1
w[4:, 1] = 1
s = sw.smooth(w, ip, ix, 1)
check("smooth keeps rows summing to 1", np.allclose(s.sum(1), 1.0))
check("cap_influences keeps the top n and renormalises",
      np.allclose(sw.cap_influences(np.array([[0.5, 0.3, 0.2]]), 2), [[0.625, 0.375, 0.0]]))
cmds.delete("unitCube")

# ---- New, 메시 2개 (정점 수 다름 - 원본 B1 은 여기서 죽는다), 스무딩 0
before = set(cmds.ls())
out = sw.bind([(body, None), (arm, None)], g, smooth_iterations=0)
check("New bind on two meshes with different vertex counts", len(out["meshes"]) == 2
      and all(sw.skin_clusters(m) for m in (body, arm)), out["messages"])
W, infl = weights(body)
owner, _ = sw.compute(body, geos)
expect = [geos[o].joint for o in owner]
got = [infl[i] for i in np.argmax(W, 1)]
check("smooth 0: one-hot weights = the split", np.allclose(W.max(1), 1.0) and got == expect)
check("influences = only the joints that got vertices, all in grpA (not the same-named grpB)",
      sorted(infl) == sorted(set(expect)) and all(j.startswith("|grpA|") for j in infl))
check("weights sum to 1", np.allclose(W.sum(1), 1.0))
check("counts returned for the tree (empty planes listed)", out["counts"][A["tailZ_1"]] == 0 and
      sum(out["counts"].values()) == len(W) + cmds.polyEvaluate(arm, v=True))
cmds.undo()
check("Bind is one undo step (both skinClusters gone)", set(cmds.ls()) == before and not sw.skin_clusters(body))

# ---- New, 스무딩 2 · Max Influences 2
out = sw.bind([(body, None)], g, smooth_iterations=2, max_influences=2)
W, infl = weights(body)
check("smooth 2: boundaries blend (some rows < 1), rows still sum to 1",
      (W.max(1) < 0.999).sum() > 20 and np.allclose(W.sum(1), 1.0), int((W.max(1) < 0.999).sum()))
check("Max Influences 2 respected", ((W > 1e-9).sum(1) <= 2).all())
mid = sc.mesh_points(body)
far = np.linalg.norm(mid - np.array(cmds.xform(A["legLeft_1"], q=True, ws=True, t=True)) - np.array([0, -2, 0]), axis=1) < 0.7
check("mid-bone vertices stay rigid after smoothing", np.allclose(W[far].max(1), 1.0))

# ---- New 가 이미 스킨된 메시면 거절
out = sw.bind([(body, None)], g)
check("New on a skinned mesh is refused with a message", not out["meshes"] and "already has a skinCluster" in out["messages"][0])

# ---- Existing: 컴포넌트만 · Joint Locks · Blend
W0, infl0 = weights(body)
ids = set(range(0, 60))
skin = sw.skin_clusters(body)[0]
chosen_owners = {geos[o].joint for o in owner[sorted(ids)]}
flat_j = [j for j in infl0 if j not in chosen_owners][0]                  # 고른 버텍스의 주인이 아닌 조인트
cmds.skinPercent(skin, body + ".vtx[0:{0}]".format(len(W0) - 1), transformValue=[(flat_j, 1.0)])     # 전부 그 조인트로
Wf, _ = weights(body)
out = sw.bind([(body, ids)], g, target=sw.TARGET_EXISTING, smooth_iterations=0)
W1, infl1 = weights(body)
rest = np.setdiff1d(np.arange(len(W1)), sorted(ids))
check("Existing + components: only the chosen vertices change", np.allclose(W1[rest], Wf[rest]) and
      not np.allclose(W1[sorted(ids)], Wf[sorted(ids)]))
cmds.undo()
locked = flat_j
cmds.setAttr(locked + ".liw", 1)
out = sw.bind([(body, None)], g, target=sw.TARGET_EXISTING, smooth_iterations=0, joint_locks=sw.LOCKS_KEEP)
W2, infl2 = weights(body)
c = infl2.index(locked)
check("Joint Locks Keep Locked: the locked joint keeps its weights", np.allclose(W2[:, c], Wf[:, infl0.index(locked)]),
      float(np.abs(W2[:, c] - Wf[:, infl0.index(locked)]).max()))
cmds.undo()
cmds.setAttr(locked + ".liw", 0)
out = sw.bind([(body, None)], g, target=sw.TARGET_EXISTING, smooth_iterations=0, blend=0.25)
W3, infl3 = weights(body)
Wn = np.zeros_like(W3)
for v, o in enumerate(owner):
    Wn[v, infl3.index(geos[o].joint)] = 1.0
Wf3 = np.zeros_like(W3)
Wf3[:, infl3.index(flat_j)] = 1.0
check("Blend 0.25 = 0.25 new + 0.75 old", np.allclose(W3, 0.25 * Wn + 0.75 * Wf3, atol=1e-6))
cmds.undo()

# ---- 웨이트 쓰기 명령(segSkinSetWeights)의 undo / redo
check("weight-write plugin loaded", sw.ensure_plugin())
Wb, _ = weights(body)
sw.bind([(body, None)], g, target=sw.TARGET_EXISTING, smooth_iterations=0, max_influences=1)
Wa, _ = weights(body)
cmds.undo()
Wu, _ = weights(body)
cmds.redo()
Wr, _ = weights(body)
check("undo restores the old weights, redo the new ones", np.allclose(Wu, Wb) and np.allclose(Wr, Wa)
      and not np.allclose(Wa, Wb))
cmds.undo()

# ---- 바인드 포즈
moved = bp.moved_joints([body])
check("bind pose: nothing moved", moved == [])
cmds.setAttr(A["legLeft_1"] + ".rz", 30)
cmds.setAttr(A["spineA"] + ".ry", 15)
moved = bp.moved_joints([body])
check("bind pose: moved joints found (and their children)", A["legLeft_1"] in moved and A["spineA"] in moved)
done, msgs = bp.go_to_bind_pose([body])
check("Go to Bind Pose restores them", bp.moved_joints([body]) == [] and not msgs, (len(done), msgs))
cmds.undo()
check("Go to Bind Pose is one undo step", abs(cmds.getAttr(A["legLeft_1"] + ".rz") - 30) < 1e-6)
cmds.setAttr(A["legLeft_1"] + ".rz", 0)
cmds.setAttr(A["spineA"] + ".ry", 0)
cmds.setAttr(A["armL_2"] + ".rx", lock=True)
cmds.setAttr(A["armL_2"] + ".rx", lock=False)

# ---- 컴포넌트 입력
cmds.select([body + ".f[0:5]", arm], replace=True)
entries, skipped = sw.entries_from_selection()
d = dict(entries)
check("entries_from_selection: faces -> vertex ids, whole mesh -> None", d.get(arm, 1) is None
      and isinstance(d.get(body), set) and len(d[body]) > 0 and not skipped)
cmds.select([A["hipsA"]], replace=True)
entries, skipped = sw.entries_from_selection()
check("entries_from_selection: a joint is skipped", not entries and skipped)

# ---- 속도 (참고): 큰 메시
cmds.file(new=True, force=True)
A = sb.body("grpA")
big = sb.tube_mesh(sb.body_tubes(A), "bigBody", radius=0.6)
cmds.polySmooth(big, dv=2, ch=False)
res = pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")
t = time.time()
out = sw.bind([(big, None)], res["group"], smooth_iterations=2)
sec = time.time() - t
n = cmds.polyEvaluate(big, v=True)
print("bind {0} verts: {1:.2f} s".format(n, sec))
check("bind speed (info) - {0} verts".format(n), sec < 60, "{0:.2f} s".format(sec))

_common.finish()
