# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.60 - Weights > Transfer : 버텍스를 고르면 **그 버텍스만** 계산하는지 (mayapy)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_transfer_partial_scope.py
#
# 예전엔 선택이 있어도 copySkinWeights 를 메시 전체에 돌리고 전체 웨이트를 두 번 읽어 선택 밖을 되돌려 썼다.
# 결과 웨이트는 같아야 하고(선택 = 전이, 선택 밖 = 그대로), copySkinWeights 에 넘어가는 대상이 버텍스 컴포넌트여야 한다.
import os
import sys
import time

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from tools.A00275_skinTool_V01.app.core import weight_transfer_manager as wt   # noqa: E402

R = []
TOL = 1e-6
VI = wt.ASSOC_VERTEX_INDEX
CP = wt.ASSOC_CLOSEST_POINT


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def sc_of(mesh):
    found = cmds.ls(cmds.listHistory(mesh), type="skinCluster")
    return found[0] if found else None


def w(mesh, v, joint):
    sc = sc_of(mesh)
    if joint not in (cmds.skinCluster(sc, q=True, inf=True) or []):
        return 0.0
    return cmds.skinPercent(sc, "{0}.vtx[{1}]".format(mesh, v), q=True, transform=joint)


def build(div=4, second_source=False, tgt_y=0.0):
    """src (jA 0.25 / jB 0.75) 와 같은 자리의 tgt (전부 jC). second_source = y 5 에 떨어진 src2 (전부 jA).

    메시는 **바인드 전에 버텍스를** 옮긴다 - 바인드된 메시의 트랜스폼을 옮기면 최근접 계산에 안 잡힌다.
    """
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    for name, x in (("jA", 0), ("jB", 2), ("jC", 4)):
        cmds.select(clear=True)
        cmds.joint(name=name, p=(x, 0, 0))
    cmds.polyPlane(name="src", w=4, h=4, sx=div, sy=div)
    cmds.select(clear=True)
    sc = cmds.skinCluster(["jA", "jB"], "src", toSelectedBones=True)[0]
    cmds.skinPercent(sc, "src.vtx[*]", transformValue=[("jA", 0.25), ("jB", 0.75)])
    if second_source:
        cmds.polyPlane(name="src2", w=4, h=4, sx=div, sy=div)
        cmds.move(0, 5, 0, "src2.vtx[*]", r=True)
        cmds.delete("src2", ch=True)
        cmds.select(clear=True)
        sc2 = cmds.skinCluster(["jA", "jB"], "src2", toSelectedBones=True)[0]
        cmds.skinPercent(sc2, "src2.vtx[*]", transformValue=[("jA", 1.0)])
    cmds.polyPlane(name="tgt", w=4, h=4, sx=div, sy=div)
    if tgt_y:
        cmds.move(0, tgt_y, 0, "tgt.vtx[*]", r=True)
        cmds.delete("tgt", ch=True)
    cmds.select(clear=True)
    sc_t = cmds.skinCluster(["jC", "jB", "jA"], "tgt", toSelectedBones=True)[0]
    cmds.skinPercent(sc_t, "tgt.vtx[*]", transformValue=[("jC", 1.0)])
    cmds.softSelect(softSelectEnabled=False)
    cmds.flushUndo()


def row(mesh, v):
    return [w(mesh, v, j) for j in ("jA", "jB", "jC")]


def is_row(mesh, verts, f):
    """verts 가 (1 - f) * [jC 1] + f * [jA .25, jB .75] 인지."""
    want = [0.25 * f, 0.75 * f, 1.0 - f]
    return all(max(abs(a - b) for a, b in zip(row(mesh, v), want)) < TOL for v in verts)


# ------------------------------------------------------------ copySkinWeights 에 무엇이 넘어가나
calls = []
real_copy = cmds.copySkinWeights


def spy(*args, **kwargs):
    calls.append(cmds.ls(sl=True, fl=True) or [])
    return real_copy(*args, **kwargs)


cmds.copySkinWeights = spy

N = 25
SEL = [0, 1, 2, 3, 4, 12]
REST = [v for v in range(N) if v not in SEL]

build()
cmds.select(["tgt.vtx[0:4]", "tgt.vtx[12]"])
ok, msg = wt.transfer_to_mesh(["src"], association=CP)
check("S1 hard selection: selected = transferred, the rest untouched",
      ok and is_row("tgt", SEL, 1.0) and is_row("tgt", REST, 0.0), msg)
dest = [s for s in calls[-1] if "tgt" in s]
check("S2 copySkinWeights got only the 6 selected vertices as destination",
      len(calls) == 1 and len(dest) == 6 and all(".vtx[" in s for s in dest), calls[-1])
check("S3 message says 6v", "tgt(6v)" in msg, msg)
cmds.undo()
check("S4 one undo restores", is_row("tgt", range(N), 0.0))
cmds.redo()
check("S5 redo = selected transferred, rest untouched", is_row("tgt", SEL, 1.0) and is_row("tgt", REST, 0.0))

# ------------------------------------------------------------ 메시 전체 weight 를 읽지 않는다
read_sizes = []
real_rows = wt._get_rows


def spy_rows(sc, mesh, ids):
    read_sizes.append(len(ids))
    return real_rows(sc, mesh, ids)


wt._get_rows = spy_rows

build()
cmds.select("tgt.vtx[0:4]")
ok, msg = wt.transfer_to_mesh(["src"], association=CP)
check("S6 hard selection, blend 1: no weight read at all", ok and read_sizes == [], read_sizes)

build()
cmds.select("tgt.vtx[0:4]")
ok, msg = wt.transfer_to_mesh(["src"], association=CP, blend=0.5)
check("S7 blend 0.5: reads only the 5 selected rows (before + after)", ok and read_sizes == [5, 5], read_sizes)
check("S8 blend 0.5 result", is_row("tgt", range(5), 0.5) and is_row("tgt", range(5, N), 0.0))
cmds.undo()
check("S9 blend: one undo restores", is_row("tgt", range(N), 0.0))
cmds.redo()
check("S10 blend: redo", is_row("tgt", range(5), 0.5) and is_row("tgt", range(5, N), 0.0))

# ------------------------------------------------------------ 소프트 falloff : 0 인 버텍스는 계산에서 빠진다
del read_sizes[:]
del calls[:]
build()
soft = {3: 1.0, 7: 0.5, 9: 0.0}
note = wt._transfer_one_native(["src"], ["jA", "jB"], "tgt", [3, 7, 9], soft)
check("S11 soft: 1.0 / 0.5 / 0 and the rest untouched",
      is_row("tgt", [3], 1.0) and is_row("tgt", [7], 0.5) and is_row("tgt", [9], 0.0)
      and is_row("tgt", [v for v in range(N) if v not in soft], 0.0), note)
dest = sorted(s for s in calls[-1] if "tgt" in s)
check("S12 soft: falloff 0 vertex is not sent to copySkinWeights", len(dest) == 2 and read_sizes == [2, 2],
      (dest, read_sizes))
note = wt._transfer_one_native(["src"], ["jA", "jB"], "tgt", [9], {9: 0.0})
check("S13 soft: all falloff 0 = nothing done", "left as is" in note and is_row("tgt", [9], 0.0), note)

# ------------------------------------------------------------ 실제 소프트 셀렉션
build(div=10)
cmds.softSelect(softSelectEnabled=True, softSelectDistance=0.9, softSelectFalloff=0)
cmds.select("tgt.vtx[60]")
picked = wt.parse_target_selections()
soft_map = picked[0][2] or {}
ok, msg = wt.transfer_to_mesh(["src"], association=CP)
inside = [v for v, f in soft_map.items() if f > 0.0]
outside = [v for v in range(121) if v not in inside]
good = all(max(abs(a - b) for a, b in zip(row("tgt", v), [0.25 * soft_map[v], 0.75 * soft_map[v], 1 - soft_map[v]])) < 1e-5
           for v in inside)
check("S14 real soft selection: falloff vertices lerp, the rest untouched",
      ok and len(inside) > 1 and good and is_row("tgt", outside, 0.0), (len(inside), msg))
cmds.softSelect(softSelectEnabled=False)

# ------------------------------------------------------------ 소스 여럿 + 부분 선택 (버텍스별 가까운 소스)
build(second_source=True, tgt_y=4.0)      # src2 (y 5) 가 더 가깝다 -> 전부 jA
cmds.select("tgt.vtx[0:4]")
ok, msg = wt.transfer_to_mesh(["src", "src2"], association=CP)
check("S15 two sources, partial: nearest source wins, rest untouched",
      ok and all(abs(w("tgt", v, "jA") - 1.0) < TOL for v in range(5)) and is_row("tgt", range(5, N), 0.0), msg)

# ------------------------------------------------------------ skinCluster 없는 타겟 + 부분 선택
build()
cmds.polyPlane(name="bare", w=4, h=4, sx=4, sy=4)
cmds.select("bare.vtx[0:4]")
ok, msg = wt.transfer_to_mesh(["src"], association=CP)
check("S16 target without skinCluster, partial: bound, selected rows = source",
      ok and sc_of("bare") is not None
      and all(abs(w("bare", v, "jA") - 0.25) < TOL and abs(w("bare", v, "jB") - 0.75) < TOL for v in range(5)), msg)

# ------------------------------------------------------------ Vertex Index : 옮길 행만 읽는다
del read_sizes[:]
build()
cmds.select("tgt.vtx[0:4]")
ok, msg = wt.transfer_to_mesh(["src"], association=VI)
check("S17 Vertex Index partial: result", ok and is_row("tgt", range(5), 1.0) and is_row("tgt", range(5, N), 0.0), msg)
check("S18 Vertex Index partial: reads 5 source rows + 5 target rows", read_sizes == [5, 5], read_sizes)
cmds.undo()
check("S19 Vertex Index partial: undo", is_row("tgt", range(N), 0.0))

# ------------------------------------------------------------ 메시 전체는 예전 그대로
del calls[:]
build()
cmds.select("tgt")
ok, msg = wt.transfer_to_mesh(["src"], association=CP)
check("S20 whole mesh: unchanged path (mesh as destination)",
      ok and is_row("tgt", range(N), 1.0) and "whole" in msg and not any(".vtx[" in s for s in calls[-1]), msg)

# ------------------------------------------------------------ 속도 : 큰 메시의 작은 선택
wt._get_rows = real_rows
cmds.copySkinWeights = real_copy
DIV = 400
build(div=DIV)
total = (DIV + 1) ** 2
cmds.select("tgt")
t = time.time()
wt.transfer_to_mesh(["src"], association=CP, blend=0.5)
whole_time = time.time() - t
cmds.undo()
cmds.select("tgt.vtx[0:99]")
t = time.time()
ok, msg = wt.transfer_to_mesh(["src"], association=CP, blend=0.5)
part_time = time.time() - t
print("TIME {0} verts : whole + blend {1:.2f}s, 100 selected + blend {2:.2f}s".format(total, whole_time, part_time))
check("S21 100 of {0} vertices is far faster than the whole mesh".format(total),
      ok and part_time < whole_time * 0.25, (part_time, whole_time))

print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
