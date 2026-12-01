# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.29 - 메시 고스트 비용 실측 (mesh ghost 계획서 §5 G0-a)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u bench_mesh_ghost.py [씬.mb]
# 씬을 주면 그 씬의 스킨 메시 중 가장 큰 3 개, 없으면 합성 씬(스킨 실린더). 결과는 계획서 §7 에 적는다.
import sys
import time

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402,F401  (sys.path)
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import mesh_ghost as mg   # noqa: E402

draw_nodes.ensure_plugin()

scene = sys.argv[1] if len(sys.argv) > 1 else None
if scene:
    cmds.file(scene, open=True, force=True, prompt=False)
    shapes = []
    for sc in cmds.ls(type="skinCluster") or []:
        for g in cmds.skinCluster(sc, q=True, geometry=True) or []:
            full = cmds.ls(g, long=True)
            if full and cmds.nodeType(full[0]) == "mesh":
                shapes.append(full[0])
    shapes = sorted(set(shapes), key=lambda s: -cmds.polyEvaluate(s, vertex=True))[:3]
else:
    cmds.file(new=True, force=True)
    body = cmds.polyCylinder(r=1, h=10, sx=120, sy=200, n="body")[0]
    cmds.select(clear=True)
    j = [cmds.joint(p=(0, y, 0)) for y in (0, 5, 10)]
    cmds.skinCluster(j, body, tsb=True)
    cmds.setKeyframe(j[1], at="rotateZ", t=1, v=0)
    cmds.setKeyframe(j[1], at="rotateZ", t=30, v=90)
    shapes = cmds.listRelatives(body, shapes=True, fullPath=True)
start, end = cmds.playbackOptions(q=True, minTime=True), cmds.playbackOptions(q=True, maxTime=True)
cur = int((start + end) / 2)
cmds.currentTime(cur)
print("B scene", scene or "synthetic", "frames", start, end, "current", cur)

settings = {"ghost_before": 3, "ghost_after": 3, "ghost_step": 1, "ghost_clip": True, "show": "both",
            "ghost_style": "shaded", "ghost_opacity": 0.35, "ghost_hide_playing": True}
for shape in shapes:
    t0 = time.perf_counter()
    item = mg.MeshItem(mg._dag(shape))
    topo = time.perf_counter() - t0
    t0 = time.perf_counter()
    fn0 = om.MFnMesh(mg._dag(shape))
    fn0.getTriangles()
    fn0.getVertices()
    api = time.perf_counter() - t0
    print("B   (of topology: getTriangles + getVertices API {0:.1f} ms)".format(api * 1000))
    frames = [cur - 3, cur - 2, cur - 1, cur + 1, cur + 2, cur + 3]
    t0 = time.perf_counter()
    got, err, _r = mg.bake_frames([item], frames)
    bake = (time.perf_counter() - t0) / len(frames)
    pts = got[(item.uuid, frames[0])]
    t0 = time.perf_counter()
    mg._point_array(pts)
    conv = time.perf_counter() - t0
    t0 = time.perf_counter()
    mg.vertex_normals(pts, item.tri)
    nrm = time.perf_counter() - t0
    t0 = time.perf_counter()
    sel = om.MSelectionList()
    sel.add(shape)
    fn = om.MFnMesh(sel.getDagPath(0))
    _loop = [fn.getEdgeVertices(i) for i in range(fn.numEdges)]
    loop = time.perf_counter() - t0
    print("B {0}: {1:,} verts {2:,} faces | topology {3:.1f} ms (getEdgeVertices loop {4:.1f} ms) | bake {5:.1f} ms/frame | "
          "MPointArray {6:.1f} ms | normals {7:.1f} ms | errors {8}".format(
              shape.split("|")[-1], item.num_vertices, item.num_faces, topo * 1000, loop * 1000, bake * 1000,
              conv * 1000, nrm * 1000, err or "none"))

ghost = mg.MeshGhostManager(settings, frame_range=lambda: (start, end))
ghost.is_playing = lambda: False
ghost.set_entries([(s, None) for s in shapes])
frames = [cur - 3, cur - 2, cur - 1, cur + 1, cur + 2, cur + 3]
items = list(ghost.items)
t0 = time.perf_counter()
mg.bake_frames(items, frames)
print("B all meshes in one frame context: {0:.0f} ms/frame".format((time.perf_counter() - t0) * 1000 / len(frames)))
ghost.invalidate()
t0 = time.perf_counter()
ghost.update()
print("B all meshes, 6 ghosts: first update {0:.0f} ms (bake + payload)".format((time.perf_counter() - t0) * 1000))
cmds.currentTime(cur + 1)
t0 = time.perf_counter()
ghost.update()
print("B one frame later: {0:.0f} ms".format((time.perf_counter() - t0) * 1000))
t0 = time.perf_counter()
ghost.update(compute=False)
print("B publish only (cached): {0:.0f} ms".format((time.perf_counter() - t0) * 1000))
_common.finish()
