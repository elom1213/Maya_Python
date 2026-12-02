# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.31 - 카메라 조작을 놓아도 메시 고스트를 다시 굽지 않는다 + 다시 굽는 동안 예전 그림 유지
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_ghost_camera_release.py
# 사용자 보고 (2026-12-02, Maya 2023 · Parallel · Vivian 씬): 카메라를 돌리고 놓을 때마다 고스트가 사라졌다 다시 생기며 느려짐.
# DragRelease 이벤트 자체는 headless 로 못 낸다 → 워처의 DragRelease 처리(_dirty)를 직접 부른다.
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


def build():
    cmds.file(new=True, force=True)
    rig = cmds.group(empty=True, n="rig")                    # 키 없는 컨트롤러 (DragRelease 로만 알 수 있는 수정)
    body = cmds.polyCylinder(r=1, h=10, sx=24, sy=20, n="body")[0]
    cmds.move(0, 5, 0, body)
    cmds.select(clear=True)
    j0 = cmds.joint(p=(0, 0, 0), n="j0")
    j1 = cmds.joint(p=(0, 5, 0), n="j1")
    cmds.joint(p=(0, 10, 0), n="j2")
    cmds.skinCluster(["j0", "j1", "j2"], body, tsb=True)
    cmds.parent(j0, rig)
    for f, r in ((1, 0), (10, 60), (20, -40)):
        cmds.setKeyframe(j1, at="rotateZ", t=f, v=r)
    cmds.playbackOptions(minTime=1, maxTime=20)
    cmds.currentTime(10)
    return rig, body


def shape_of(xf):
    return cmds.listRelatives(xf, shapes=True, noIntermediate=True, fullPath=True)[0]


def truth(xf, frame):
    keep = cmds.currentTime(q=True)
    cmds.currentTime(frame)
    sel = om.MSelectionList()
    sel.add(shape_of(xf))
    pts = np.array(om.MFnMesh(sel.getDagPath(0)).getPoints(om.MSpace.kWorld))[:, :3]
    cmds.currentTime(keep)
    return pts


rig, body = build()
settings = dict(pm.DEFAULT_SETTINGS)
ghost = mg.MeshGhostManager(settings, frame_range=lambda: (1, 20))
ghost.is_playing = lambda: False
ghost.set_entries([(shape_of(body), None)])
watcher = GhostWatcher(ghost)
watcher.start()
watcher.run()                                               # 굽기 + 자세 기준 기록
it = ghost.items[0]
check("setup: 6 ghosts baked, pose recorded", len(it.cache) == 6 and ghost._pose is not None, len(it.cache))

# ---------------------------------------------------------------- C1 카메라 조작 놓기 = 굽지 않는다
n0 = ghost.bake_count
cache_ids = {f: id(e) for f, e in it.cache.items()}
cmds.xform("persp", ws=True, t=(40, 30, 60))
cmds.xform("persp", ws=True, ro=(-20, 35, 0))
cmds.setAttr("perspShape.focalLength", 50)
watcher._dirty()
check("C1 camera release: no re-bake, cache kept, ghost payload intact",
      ghost.bake_count == n0 and {f: id(e) for f, e in it.cache.items()} == cache_ids and
      len(draw_bridge.DATA[mg.GHOST_KEY]["items"]) == 6 and watcher.skipped_releases == 1,
      (ghost.bake_count - n0, watcher.skipped_releases))
watcher._dirty()
watcher._dirty()
check("C1 repeated camera releases: still nothing baked", ghost.bake_count == n0 and watcher.skipped_releases == 3)

# ---------------------------------------------------------------- C2 키 없는 컨트롤러 이동 놓기 = 다시 굽는다 (예전 동작 유지)
cmds.setAttr(rig + ".translateX", 7)                        # 키 없음 - 커브 편집 알림이 오지 않는다
watcher._dirty()
watcher.run()
err = max(np.abs(it.cache[f]["pts"] - truth(body, f)).max() for f in (7, 8, 9, 11, 12, 13))
check("C2 un-keyed controller moved: re-baked, matches the scene", ghost.bake_count > n0 and err < 1e-6, err)
n1 = ghost.bake_count
watcher._dirty()
check("C2 release again without changes: nothing baked", ghost.bake_count == n1)

# ---------------------------------------------------------------- C3 시간 바꾼 뒤 카메라 놓기 = 굽지 않는다 (기준이 새 시간으로)
cmds.currentTime(12)                                        # timeChanged → 있는 프레임 그리기 + 자세 기준 예약(mayapy 는 바로)
watcher.run()
n2 = ghost.bake_count
cmds.xform("persp", ws=True, t=(-20, 10, 50))
watcher._dirty()
check("C3 after a time change, camera release still bakes nothing", ghost.bake_count == n2 and
      ghost._pose is not None and abs(ghost._pose[0] - 12.0) < 1e-6, (ghost.bake_count - n2))

# ---------------------------------------------------------------- C4 다시 굽는 동안 예전 그림을 그린다 (사라졌다 생기지 않게)
ghost.invalidate()
ghost.update(budget=1e-9)                                   # 한 프레임만 굽고 멈춤
p = draw_bridge.DATA[mg.GHOST_KEY]
check("C4 mid re-bake: all 6 ghosts still drawn (1 new + 5 old)",
      len(p["items"]) == 6 and len(it.cache) == 1 and len(it.stale) == 5, (len(p["items"]), len(it.cache), len(it.stale)))
check("C4 status still says computing", "computing 1 / 6" in ghost.status(), ghost.status())
rounds = 0
while ghost.update(budget=1e-9) and rounds < 20:
    rounds += 1
check("C4 re-bake done: old pictures all replaced", len(it.cache) == 6 and not it.stale, (len(it.cache), len(it.stale)))

# 낡은 그림은 지금 그릴 프레임 것만 남는다
ghost.invalidate()
cmds.currentTime(3)                                         # 9..15 → 0..6 (클립 1..20) - 겹치지 않는 예전 그림은 버린다
ghost.update(budget=1e-9)
drawn = sorted(i["frame"] for i in draw_bridge.DATA[mg.GHOST_KEY]["items"])
check("C4 old pictures of frames no longer wanted are not drawn", all(f in (1, 2, 4, 5, 6) for f in drawn) and
      all(f in (1, 2, 4, 5, 6) for f in it.stale), (drawn, sorted(it.stale)))
while ghost.update(budget=None):
    pass

# ---------------------------------------------------------------- C5 위상이 바뀌면 낡은 그림도 버린다
ghost.invalidate()
check("C5 before retopo: stale kept", len(it.stale) > 0)
it.read_topology()
check("C5 topology re-read drops old pictures", not it.stale and not it.cache)

watcher.stop()
ghost.clear()
_common.finish()
