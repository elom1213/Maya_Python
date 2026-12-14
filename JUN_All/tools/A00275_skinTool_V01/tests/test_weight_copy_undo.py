# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.56 - Weights > Copy Weights : Paste 뒤 Ctrl+Z 시험 (mayapy)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_weight_copy_undo.py
#
# v01.55 까지 Paste 는 `MFnSkinCluster.setWeights` 로 써서 undo 기록에 남지 않았다(사용자 보고).
# v01.56 은 구간 setAttr - UI 와 같이 `undo_chunk()` 안에서 부르고 undo 한 번으로 돌아오는지,
# 그리고 쓰는 값이 예전과 같은지(소스 행 그대로 · Blend 식)를 본다.
import os
import sys

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from Framework.core.maya_undo import undo_chunk   # noqa: E402
from Framework.core import maya_skin   # noqa: E402
from tools.A00275_skinTool_V01.app.core import weight_copy_manager as wc   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def build(normalize=1):
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    mesh = cmds.polyPlane(w=10, h=10, sx=10, sy=10, name="plane")[0]
    cmds.select(clear=True)
    joints = [cmds.joint(p=(x, 0, 0), name="jnt_{0}".format(i)) for i, x in enumerate((-5, -2, 2, 5))]
    cmds.select(clear=True)
    sc = cmds.skinCluster(joints, mesh, toSelectedBones=True, maximumInfluences=4,
                          normalizeWeights=normalize)[0]
    mesh = cmds.ls(mesh, long=True)[0]
    return mesh, sc, joints


def rows(sc, ids, n_inf=4):
    """weightList 를 플러그로 직접 읽는다(쓰는 쪽과 다른 길)."""
    out = {}
    for v in ids:
        out[v] = [cmds.getAttr("{0}.weightList[{1}].weights[{2}]".format(sc, v, c)) for c in range(n_inf)]
    return out


def same(a, b, tol=1e-12):
    return all(abs(x - y) <= tol for v in a for x, y in zip(a[v], b[v]))


N = 121
ALL = list(range(N))
SRC = [0, 1, 11, 12]            # 왼쪽 아래 모서리
TGT = [108, 109, 119, 120]      # 오른쪽 위 모서리

# ---------------------------------------------------------------- blend 1.0
mesh, sc, joints = build()
before = rows(sc, ALL)
check("setup: source and target rows differ", not same({t: before[t] for t in TGT},
                                                      {t: before[s] for t, s in zip(TGT, SRC)}, 1e-3))
cmds.flushUndo()
with undo_chunk():
    rep = wc.copy_weights(mesh, SRC, TGT, mode=wc.MODE_VOLUME, blend=1.0)
after = rows(sc, ALL)
check("paste: all targets written", rep["pasted"] == len(TGT), rep)
src_ids = set(SRC)
check("paste: every target row equals a source row exactly",
      all(any(after[t] == before[s] for s in src_ids) for t in TGT))
check("paste: vertices outside the targets untouched",
      same({v: after[v] for v in ALL if v not in TGT}, {v: before[v] for v in ALL if v not in TGT}, 0.0))
check("paste: target rows changed", not same({t: after[t] for t in TGT}, {t: before[t] for t in TGT}, 1e-3))

cmds.undo()
check("undo (one step): weights back exactly", same(rows(sc, ALL), before, 0.0))
check("undo: nothing else left on the queue from the paste",
      not cmds.undoInfo(query=True, undoName=True), cmds.undoInfo(query=True, undoName=True))
cmds.redo()
check("redo: pasted weights again", same(rows(sc, ALL), after, 0.0))
cmds.undo()

# skinCluster 가 실제로 그 값으로 변형하는지(플러그만이 아니라) - API 로 다시 읽는다
with undo_chunk():
    wc.copy_weights(mesh, SRC, TGT, mode=wc.MODE_VOLUME, blend=1.0)
fn = maya_skin.skin_fn(sc)
import maya.api.OpenMaya as om   # noqa: E402
sel = om.MSelectionList()
sel.add(mesh)
dag = sel.getDagPath(0)
dag.extendToShape()
api = list(fn.getWeights(dag, wc._component(TGT))[0])
check("API read agrees with the plugs",
      all(abs(api[i * 4 + c] - after[t][c]) < 1e-12 for i, t in enumerate(TGT) for c in range(4)))
cmds.undo()

# ---------------------------------------------------------------- blend 0.5 / 0.0
with undo_chunk():
    rep = wc.copy_weights(mesh, SRC, TGT, mode=wc.MODE_VOLUME, blend=0.5)
half = rows(sc, TGT)
ok = True
for t in TGT:
    ok = ok and any(all(abs(half[t][c] - (before[t][c] + (before[s][c] - before[t][c]) * 0.5)) < 1e-12
                        for c in range(4)) for s in src_ids)
check("blend 0.5: (1 - b) * old + b * source", ok)
check("blend 0.5: rows still sum to 1", all(abs(sum(half[t]) - 1.0) < 1e-9 for t in TGT))
cmds.undo()
check("blend 0.5: undo restores", same(rows(sc, ALL), before, 0.0))

cmds.flushUndo()
with undo_chunk():
    rep = wc.copy_weights(mesh, SRC, TGT, mode=wc.MODE_VOLUME, blend=0.0)
check("blend 0: nothing changed", same(rows(sc, ALL), before, 0.0))

# ---------------------------------------------------------------- surface 모드 + 큰 목표 집합
cmds.flushUndo()
big = [v for v in ALL if v not in src_ids]
with undo_chunk():
    rep = wc.copy_weights(mesh, SRC, big, mode=wc.MODE_SURFACE, blend=1.0)
check("surface: all 117 targets pasted", rep["pasted"] == len(big) and rep["unreached"] == 0, rep)
cmds.undo()
check("surface: one undo restores all 117", same(rows(sc, ALL), before, 0.0))

# ---------------------------------------------------------------- 정규화가 안 깨진 행을 "그대로" (normalizeWeights 켜짐)
mesh, sc, joints = build(normalize=1)
# 소스 행을 합이 1 이 아닌 값으로 만든다 - 붙여넣은 뒤 마야가 다시 정규화하면 값이 달라진다
cmds.setAttr("{0}.normalizeWeights".format(sc), 0)
for c, val in enumerate((0.2, 0.1, 0.0, 0.3)):
    cmds.setAttr("{0}.weightList[0].weights[{1}]".format(sc, c), val)
cmds.setAttr("{0}.normalizeWeights".format(sc), 1)
before = rows(sc, ALL)
with undo_chunk():
    wc.copy_weights(mesh, [0], [120], mode=wc.MODE_VOLUME, blend=1.0)
got = rows(sc, [120])[120]
check("row copied as is (sum 0.6 kept, no re-normalise)", got == before[0], got)
cmds.undo()
check("as-is paste: undo restores", same(rows(sc, ALL), before, 0.0))

# ---------------------------------------------------------------- 인플루언스 인덱스가 듬성한 skinCluster
mesh, sc, joints = build()
cmds.skinCluster(sc, edit=True, removeInfluence=joints[1])
cmds.skinCluster(sc, edit=True, addInfluence=joints[1], weight=0.0)
logical = maya_skin.logical_indices(maya_skin.skin_fn(sc))
check("setup: sparse logical indices", sorted(logical) != list(range(len(logical))), logical)


def rows_l(ids):
    return {v: [cmds.getAttr("{0}.weightList[{1}].weights[{2}]".format(sc, v, c)) for c in sorted(logical)]
            for v in ids}


before = rows_l(ALL)
with undo_chunk():
    wc.copy_weights(mesh, SRC, TGT, mode=wc.MODE_VOLUME, blend=1.0)
after = rows_l(ALL)
check("sparse: target rows equal a source row",
      all(any(after[t] == before[s] for s in src_ids) for t in TGT))
cmds.undo()
check("sparse: undo restores", same(rows_l(ALL), before, 0.0))

print("\n{0} / {1} passed".format(sum(R), len(R)))
sys.stdout.flush()
os._exit(0 if all(R) else 1)
