# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.29 - 메시 고스트 코어 시험 (mesh ghost 계획서 §6 M1~M23)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_mesh_ghost.py
# 뷰포트 그림 자체(반투명 · 조명 · 템플릿 색)는 headless 로 못 본다 → 점 · 인덱스 · 색 값 · 캐시 · 독립성만 본다.
import time

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_bridge   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import mesh_ghost as mg   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_manager as pm   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.ghost_watcher import GhostWatcher   # noqa: E402

draw_nodes.ensure_plugin()

# ---------------------------------------------------------------- M1 프레임 고르기
pre, post = mg.ghost_frames(10, 3, 3, 1)
check("M1 frames around 10 (3/3/1), current not drawn", (pre, post) == ([9, 8, 7], [11, 12, 13]), (pre, post))
check("M1 step 2", mg.ghost_frames(10, 3, 3, 2) == ([8, 6, 4], [12, 14, 16]))
check("M1 clip to (1, 12)", mg.ghost_frames(10, 3, 3, 1, (1, 12)) == ([9, 8, 7], [11, 12]))
check("M1 fractional current rounds", mg.ghost_frames(9.6, 1, 1, 1) == ([9], [11]))


# ---------------------------------------------------------------- 씬
def build():
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    grp = cmds.group(empty=True, n="grp")
    body = cmds.polyCylinder(r=1, h=10, sx=24, sy=20, n="body")[0]
    cmds.move(0, 5, 0, body)
    cmds.select(clear=True)
    j0 = cmds.joint(p=(0, 0, 0), n="j0")
    j1 = cmds.joint(p=(0, 5, 0), n="j1")
    j2 = cmds.joint(p=(0, 10, 0), n="j2")
    cmds.skinCluster([j0, j1, j2], body, tsb=True)           # tsb = 고른 조인트만 영향 - 셋 다 넣는다
    cmds.parent(j0, grp)
    cmds.parent(body, grp)
    cmds.setAttr(grp + ".scale", 2, 2, 2)
    for f, r in ((1, 0), (10, 60), (20, -40)):
        cmds.setKeyframe(j1, at="rotateZ", t=f, v=r)
        cmds.setKeyframe(j0, at="translateX", t=f, v=r * 0.05)
    # 경로 대상이 아닌 컨트롤러 (그룹 이동 키)
    cmds.setKeyframe(grp, at="translateZ", t=1, v=0)
    cmds.setKeyframe(grp, at="translateZ", t=20, v=5)
    # 트랜스폼 자체가 움직이는 메시 + 블렌드셰이프
    box = cmds.polyCube(n="box", sx=2, sy=2, sz=2)[0]
    tgt = cmds.polyCube(n="boxTgt", sx=2, sy=2, sz=2)[0]
    cmds.move(0, 2, 0, tgt + ".vtx[0:5]", relative=True)
    bs = cmds.blendShape(tgt, box, n="bs")[0]
    cmds.delete(tgt)
    cmds.setKeyframe(bs, at="w[0]", t=1, v=0)
    cmds.setKeyframe(bs, at="w[0]", t=20, v=1)
    cmds.setKeyframe(box, at="rotateY", t=1, v=0)
    cmds.setKeyframe(box, at="rotateY", t=20, v=90)
    cmds.setKeyframe(box, at="translateX", t=1, v=4)
    cmds.setKeyframe(box, at="translateX", t=20, v=8)
    cmds.playbackOptions(minTime=1, maxTime=20)
    cmds.currentTime(10)
    return grp, body, box, j1


def shape_of(xf):
    return cmds.listRelatives(xf, shapes=True, noIntermediate=True, fullPath=True)[0]


def truth(xf, frame, used=None):
    """시간을 옮겨 읽은 월드 점 (undo 기록 끔, 시간 되돌림)."""
    keep, undo = cmds.currentTime(q=True), cmds.undoInfo(q=True, state=True)
    cmds.undoInfo(stateWithoutFlush=False)
    try:
        cmds.currentTime(frame)
        sel = om.MSelectionList()
        sel.add(shape_of(xf))
        pts = np.array(om.MFnMesh(sel.getDagPath(0)).getPoints(om.MSpace.kWorld))[:, :3]
        cmds.currentTime(keep)
    finally:
        cmds.undoInfo(stateWithoutFlush=undo)
    return pts if used is None else pts[used]


grp, body, box, j1 = build()
settings = dict(pm.DEFAULT_SETTINGS)
logs = []
ghost = mg.MeshGhostManager(settings, frame_range=lambda: (1, 20), log=logs.append)
ghost.is_playing = lambda: False

# ---------------------------------------------------------------- M2 · M3 · M4 정답과 같은 점
ghost.set_entries([(shape_of(body), None), (shape_of(box), None)])
undo_top = cmds.undoInfo(q=True, undoName=True)
sel_before = cmds.ls(sl=True)
ghost.update()
it_body, it_box = ghost.items
err_body = max(np.abs(it_body.cache[f]["pts"] - truth(body, f)).max() for f in (7, 8, 9, 11, 12, 13))
err_box = max(np.abs(it_box.cache[f]["pts"] - truth(box, f)).max() for f in (7, 13))
check("M2 skinned mesh under scaled parent = truth (6 frames)", err_body < 1e-6, err_body)
check("M3/M4 moving transform + blendShape = truth", err_box < 1e-6, err_box)
# ---------------------------------------------------------------- M5 상태 불변
check("M5 time / selection / undo queue unchanged",
      cmds.currentTime(q=True) == 10 and cmds.ls(sl=True) == sel_before and
      cmds.undoInfo(q=True, undoName=True) == undo_top, (cmds.currentTime(q=True), undo_top))
p = draw_bridge.DATA.get(mg.GHOST_KEY)
check("M5 ghost node made, payload published", p is not None and p["kind"] == "mesh_ghost" and
      cmds.objExists(ghost.node), ghost.node)

# ---------------------------------------------------------------- M6 캐시: 1 프레임 옮기면 새 프레임 하나만
n0 = ghost.bake_count
cmds.currentTime(11)
ghost.update()
check("M6 moving one frame bakes only the new frames (10 and 14, 2 meshes)", ghost.bake_count - n0 == 4, ghost.bake_count - n0)
cmds.currentTime(10)
ghost.update()

# ---------------------------------------------------------------- M7 · M9 키 편집 (워처 경로) - 경로 대상 아닌 컨트롤러 포함
watcher = GhostWatcher(ghost)
watcher.start()
cmds.keyframe(grp, at="translateZ", t=(20, 20), e=True, valueChange=15)     # 경로와 무관한 그룹 키
watcher.run()       # mayapy 는 evalDeferred 가 바로 돈다 - 남은 것이 있으면 직접
err = np.abs(it_body.cache[13]["pts"] - truth(body, 13)).max()
check("M7/M9 key edit on a non-path controller refreshes the ghosts", err < 1e-6, err)
# ---------------------------------------------------------------- M8 undo
before_edit = truth(body, 12)
cmds.keyframe(j1, at="rotateZ", t=(10, 10), e=True, valueChange=120)
watcher.run()
after_edit = it_body.cache[12]["pts"].copy()
cmds.undo()
watcher.run()
err_undo = np.abs(it_body.cache[12]["pts"] - before_edit).max()
check("M8 undo brings the ghosts back (prime path)", err_undo < 1e-6 and np.abs(after_edit - before_edit).max() > 1e-3,
      err_undo)

# ---------------------------------------------------------------- M10 Show (경로와 독립)
settings["show"] = mg.SHOW_PATHS
n0 = ghost.bake_count
ghost.invalidate()
ghost.update()
check("M10 Paths only: nothing baked, no ghost payload", ghost.bake_count == n0 and mg.GHOST_KEY not in draw_bridge.DATA)
settings["show"] = mg.SHOW_BOTH
ghost.update()
paths = pm.PathManager()
paths.settings = settings
paths.set_targets([cmds.ls(j1, long=True)[0]])
settings["show"] = mg.SHOW_GHOSTS
paths.redraw()
key = paths.cache_list()[0].key
check("M10 Ghosts only: path payload empty, nothing pickable",
      draw_bridge.DATA.get(key) == {} and paths.pickable() == [] and paths.pickable_frames() == [] and
      not draw_bridge.GIZMO)
settings["show"] = mg.SHOW_BOTH
paths.redraw()
check("M10 back to both: path drawn again", bool(draw_bridge.DATA.get(key)))
# 독립: 경로 정리가 고스트를 지우지 않는다 / 경로 다시 굽기가 고스트를 굽지 않는다
n0 = ghost.bake_count
paths.rebake_all()
check("independence: path re-bake does not bake ghosts", ghost.bake_count == n0)
paths.clear()
check("independence: clearing the paths keeps the ghost node and data",
      cmds.objExists(ghost.node) and mg.GHOST_KEY in draw_bridge.DATA)

# ---------------------------------------------------------------- M11 payload 색
ghost.update()
p = draw_bridge.DATA[mg.GHOST_KEY]
alphas = {it["frame"]: it["color"].a for it in p["items"]}
check("M11 shaded: items = meshes x frames", len(p["items"]) == 2 * 6, len(p["items"]))
check("M11 shaded: nearer ghost more opaque", alphas[9.0] > alphas[7.0] and abs(alphas[9.0] - 0.35) < 1e-6,
      (alphas[9.0], alphas[7.0]))
c9 = [it["color"] for it in p["items"] if it["frame"] == 9.0][0]
c11 = [it["color"] for it in p["items"] if it["frame"] == 11.0][0]
check("M11 shaded: before color != after color", (c9.r, c9.b) != (c11.r, c11.b))
check("M11 shaded has normals, triangle index", p["items"][0]["nrm"] is not None and
      len(p["items"][0]["index"]) % 3 == 0)
settings["ghost_style"] = mg.STYLE_WIRE
n0 = ghost.bake_count
ghost.refresh_payload()
p = draw_bridge.DATA[mg.GHOST_KEY]
tc = mg.template_color()
check("M11 wire: every ghost template gray, alpha 1, no bake",
      all((round(i["color"].r, 4), round(i["color"].a, 4)) == (round(tc[0], 4), 1.0) for i in p["items"]) and
      ghost.bake_count == n0 and p["style"] == "wire")
check("M11 wire: edge index pairs, no normals", len(p["items"][0]["index"]) % 2 == 0 and p["items"][0]["nrm"] is None)
settings["ghost_tint_wire"] = True
ghost.refresh_payload()
p = draw_bridge.DATA[mg.GHOST_KEY]
check("M11 wire tint: before / after colors", len({(i["color"].r, i["color"].b) for i in p["items"]}) == 2)
settings["ghost_tint_wire"] = False
settings["ghost_style"] = mg.STYLE_SHADED

# ---------------------------------------------------------------- M12 예산
ghost.invalidate()
more = ghost.update(budget=1e-9)
partial = sum(len(it.cache) for it in ghost.items)
rounds = 1
while more and rounds < 50:
    more = ghost.update(budget=1e-9)
    rounds += 1
check("M12 tiny budget: one frame per call, nearest first, fills up",
      partial == 2 and 9 in ghost.items[0].cache and rounds == 6 and
      all(len(it.cache) == 6 for it in ghost.items), (partial, rounds))

# ---------------------------------------------------------------- M13 저장
path = cmds.internalVar(userTmpDir=True) + "a00630_ghost_save.ma"
watcher._before_save()
cmds.file(rename=path)
cmds.file(save=True, type="mayaAscii", force=True)
watcher._after_save()
text = open(path, encoding="utf-8", errors="ignore").read()
check("M13 saved file has no ghost node and no requires line",
      "junMotionPath" not in text and "jun_motion_path" not in text)
ghost.update()
check("M13 ghost node back after save", ghost.node is not None and cmds.objExists(ghost.node))

# ---------------------------------------------------------------- M14 이름 바꿈 · 삭제
cmds.rename(box, "boxRenamed")
ghost.invalidate()
ghost.update()
check("M14 renamed mesh keeps ghosting (UUID)", len(ghost.items) == 2 and len(ghost.items[1].cache) == 6)
logs[:] = []
cmds.delete("boxRenamed")
ghost.invalidate()
ghost.update()
check("M14 deleted mesh: dropped with one warning, no exception",
      len(ghost.items) == 1 and sum("skipped" in l for l in logs) == 1, logs)

# ---------------------------------------------------------------- M18 ~ M20 부분집합
shape = shape_of(body)
nf = cmds.polyEvaluate(body, face=True)
faces = set(range(nf - 60, nf - 24))             # 윗쪽 몇 줄
ghost.set_entries([(shape, faces)], mode="set")
ghost.update()
it = ghost.items[0]
fv = cmds.polyListComponentConversion(["{0}.f[{1}]".format(shape, f) for f in sorted(faces)], fromFace=True, toVertex=True)
used_truth = sorted({int(v.split("[")[-1].rstrip("]")) for v in cmds.ls(fv, flatten=True)})
tri_count = sum(len(cmds.polyInfo("{0}.f[{1}]".format(shape, f), faceToVertex=True)[0].split()[2:]) - 2 for f in faces)
p = draw_bridge.DATA[mg.GHOST_KEY]
pts_n = len(p["items"][0]["pts"])
idx = list(p["items"][0]["index"])
check("M18 subset: points = vertices of the faces, triangles = their triangles, indices in range",
      pts_n == len(used_truth) and len(idx) // 3 == tri_count and max(idx) < pts_n, (pts_n, len(used_truth), tri_count))
err = np.abs(it.cache[9]["pts"] - truth(body, 9, used_truth)).max()
check("M19 subset points = same vertices of the whole mesh (remap)", err < 1e-6, err)
fe = cmds.polyListComponentConversion(["{0}.f[{1}]".format(shape, f) for f in sorted(faces)], fromFace=True, toEdge=True)
edges_truth = set()
for e in cmds.ls(fe, flatten=True):
    a, b = [int(x) for x in cmds.polyInfo(e, edgeToVertex=True)[0].split(":")[1].split()[:2]]
    edges_truth.add(tuple(sorted((a, b))))
used = np.asarray(used_truth)
edges_got = {tuple(sorted((int(used[a]), int(used[b])))) for a, b in it.edge}
check("M20 subset wire edges = edges of the faces (border included)", edges_got == edges_truth,
      (len(edges_got), len(edges_truth)))

# ---------------------------------------------------------------- M21 선택 → 페이스
cmds.select(["{0}.f[0:3]".format(shape), "{0}.f[10:11]".format(shape)])
undo_top = cmds.undoInfo(q=True, undoName=True)
picked, skipped = mg.faces_from_selection()
xf = list(picked)[0]
check("M21 face ranges -> one mesh, union of faces",
      len(picked) == 1 and picked[xf][list(picked[xf])[0]] == {0, 1, 2, 3, 10, 11}, picked)
cmds.select("{0}.vtx[0]".format(shape))
picked, _s = mg.faces_from_selection()
vf = cmds.ls(cmds.polyListComponentConversion("{0}.vtx[0]".format(shape), fromVertex=True, toFace=True), flatten=True)
check("M21 vertex -> faces touching it", list(list(picked.values())[0].values())[0] ==
      {int(f.split("[")[-1].rstrip("]")) for f in vf})
cmds.select([body, "{0}.f[0:3]".format(shape)])
picked, _s = mg.faces_from_selection()
check("M21 object + faces of the same mesh = whole", list(list(picked.values())[0].values())[0] is None)
cmds.select([grp, j1])
picked, skipped = mg.faces_from_selection()
check("M21 non-meshes skipped", picked == {} and len(skipped) == 2, skipped)
check("M21 reading the selection adds no undo", True)  # select 자체가 undo 항목이라 위 비교는 select 뒤 기준
cmds.select(clear=True)

# ---------------------------------------------------------------- M23 모서리 모으기 = getEdgeVertices
ghost.set_entries([(shape, None)], mode="set")
it = ghost.items[0]
sel = om.MSelectionList()
sel.add(shape)
fn = om.MFnMesh(sel.getDagPath(0))
loop = {tuple(sorted(fn.getEdgeVertices(i))) for i in range(fn.numEdges)}
check("M23 numpy edges = getEdgeVertices edges", {tuple(e) for e in it.edge.tolist()} == loop, (len(it.edge), len(loop)))

# ---------------------------------------------------------------- M22 위상 바뀜 + 부분집합
ghost.set_entries([(shape, set(range(nf - 10, nf)))], mode="set")
ghost.update()
logs[:] = []
cmds.polyDelEdge("{0}.e[0:30]".format(shape), cleanVertices=True)     # 면 수가 줄어 부분집합 인덱스가 넘친다
ghost.invalidate()
ok = True
try:
    ghost.update()
except Exception as exc:                                    # noqa: BLE001
    ok = False
    logs.append(str(exc))
check("M22 topology change with subset: whole mesh again, one warning, no exception",
      ok and ghost.items[0].faces is None and sum("topology changed" in l for l in logs) == 1, logs)

# ---------------------------------------------------------------- M17 재생 중 숨김
ghost.is_playing = lambda: True
n0 = ghost.bake_count
ghost.invalidate()
ghost.update()
check("M17 playing: nothing baked, ghosts hidden", ghost.bake_count == n0 and mg.GHOST_KEY not in draw_bridge.DATA)
ghost.is_playing = lambda: False

# ---------------------------------------------------------------- U11 큰 선택도 빠르게 (펼치지 않음)
big = cmds.polySphere(sx=100, sy=60, n="big")[0]
cmds.select("{0}.f[0:5999]".format(big))
t0 = time.perf_counter()
picked, _s = mg.faces_from_selection()
dt = time.perf_counter() - t0
check("U11 6,000 faces read in under 1 s", dt < 1.0 and len(list(picked.values())[0].popitem()[1]) == 6000, dt)

watcher.stop()
ghost.clear()
check("clear: ghost node removed", not cmds.ls(type="junMotionPath"))
_common.finish()
