# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - 체인 분할 골든 (live upstream 계획서 §3-3, G2-1)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_local_chain.py
# local 조상을 커브로 직접 합성한 parentMatrix = 마야가 계산한 parentMatrix (1e-9).
import math

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scenes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import local_chain as lc   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import parent_space   # noqa: E402

TIMES = [float(f) for f in range(1, 61, 3)] + [17.5, 60.0]


def key3(node, attr, frames, fn):
    for f in frames:
        x, y, z = fn(f)
        for ax, v in zip("XYZ", (x, y, z)):
            cmds.setKeyframe(node, attribute=attr + ax, time=f, value=v)


def golden(node):
    """(chain, 최대 오차)."""
    full = cmds.ls(node, long=True)[0]
    chain = lc.Chain(full)
    truth = parent_space.bake([full], TIMES)[0][full]
    wb = None
    if chain.boundary:
        wb = parent_space.bake_plugs([chain.boundary + ".worldMatrix[0]"], TIMES)[0][chain.boundary + ".worldMatrix[0]"]
    got = chain.compose(TIMES, wb)
    return chain, float(np.abs(got - truth).max())


scenes.new(60)

# ---- 1. transform 6 회전 순서 x 피벗 · shear · rotateAxis · OPM · 비균일 스케일
for order in range(6):
    top = cmds.group(empty=True, name="top{0}".format(order))
    mid = cmds.group(empty=True, name="mid{0}".format(order), parent=top)
    tgt = cmds.spaceLocator(name="tgt{0}".format(order))[0]
    cmds.parent(tgt, mid)
    for n in (top, mid):
        cmds.setAttr(n + ".rotateOrder", order)
        cmds.xform(n, rotatePivot=(0.5, -1.0, 2.0), scalePivot=(-0.3, 0.7, 0.2))
        cmds.setAttr(n + ".rotatePivotTranslate", 0.2, 0.1, -0.4)
        cmds.setAttr(n + ".scalePivotTranslate", -0.1, 0.3, 0.05)
        cmds.setAttr(n + ".shear", 0.2, -0.1, 0.3)
        cmds.setAttr(n + ".rotateAxis", 10, -25, 40)
    cmds.setAttr(mid + ".offsetParentMatrix", [1, 0, 0, 0, 0, 0.8, 0.6, 0, 0, -0.6, 0.8, 0, 1, 2, 3, 1], type="matrix")
    cmds.setAttr(tgt + ".offsetParentMatrix", [0.9, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1.1, 0, -2, 0.5, 1, 1], type="matrix")
    key3(top, "translate", (1, 30, 60), lambda f: (f * 0.1, math.sin(f * 0.1) * 2, -f * 0.05))
    key3(top, "rotate", (1, 25, 60), lambda f: (f * 3.0, -f * 2.0, f * 1.3 + 7))
    key3(top, "scale", (1, 60), lambda f: (1 + f * 0.01, 1.0 - f * 0.005, 1.3))
    key3(mid, "rotate", (1, 40, 60), lambda f: (-f, f * 4.0, 20.0))
    cmds.setKeyframe(mid, attribute="translateY", time=1, value=0.5)
    cmds.setKeyframe(mid, attribute="translateY", time=60, value=-2.0)
    chain, e = golden(tgt)
    check("transform chain order {0} ({1}) == Maya".format(order, lc.ORDERS[order]),
          e < 1e-9 and chain.depth == 2 and chain.boundary is None, (e, chain.depth, chain.boundary))

# ---- 2. 조인트: jointOrient · rotateAxis · SSC + inverseScale (부모 scale 연결) · 비균일 스케일 부모
cmds.select(clear=True)
holder = cmds.group(empty=True, name="jholder")
key3(holder, "scale", (1, 60), lambda f: (1.0 + f * 0.01, 2.0, 0.5))
cmds.select(clear=True)
j1 = cmds.joint(name="cj1", position=(0, 0, 0))
j2 = cmds.joint(name="cj2", position=(2, 1, 0))
j3 = cmds.joint(name="cj3", position=(4, 0, 1))
cmds.parent(j1, holder)
cmds.setAttr(j1 + ".jointOrient", 15, -30, 45)
cmds.setAttr(j2 + ".jointOrient", -5, 20, 10)
cmds.setAttr(j2 + ".rotateAxis", 12, 0, -8)
cmds.setAttr(j2 + ".rotateOrder", 4)
key3(j1, "rotate", (1, 30, 60), lambda f: (f, -f * 0.5, f * 2.0))
key3(j1, "scale", (1, 60), lambda f: (1.0, 1.0 + f * 0.02, 0.8))
key3(j2, "rotate", (1, 60), lambda f: (0, f * 1.5, 0))
key3(j2, "scale", (1, 60), lambda f: (1.2, 1.0, 1.0 - f * 0.004))
cmds.setAttr(j3 + ".segmentScaleCompensate", 0)
jt = cmds.spaceLocator(name="jtgt")[0]
cmds.parent(jt, j3, relative=True)
cmds.setAttr(jt + ".translate", 0.3, 0.2, 0.1)
check("joint j2 inverseScale comes from j1.scale (Maya default)",
      cmds.listConnections(j2 + ".inverseScale", s=True, d=False, plugs=True) == [j1 + ".scale"],
      cmds.listConnections(j2 + ".inverseScale", s=True, d=False, plugs=True))
chain, e = golden(jt)
# 비균일 스케일 그룹 아래로 조인트를 parent 하면 마야가 보정 transform 을 하나 끼워 넣는다 (cj1 위 transform1) → 깊이 5
check("joint chain (JO, rotateAxis, SSC on/off, inverseScale) == Maya", e < 1e-9 and chain.depth == 5,
      (e, [lo.name for lo in chain.locals_]))

# ---- 3. 경계: 컨스트레인트 그룹 아래 키 컨트롤 → 경계 = 그 그룹, 합성 = local × 구운 경계
drv = cmds.spaceLocator(name="cdriver")[0]
key3(drv, "translate", (1, 30, 60), lambda f: (math.cos(f * 0.1) * 3, f * 0.05, math.sin(f * 0.1) * 3))
key3(drv, "rotate", (1, 60), lambda f: (0, f * 3, 0))
grp_top = cmds.group(empty=True, name="ctop")
key3(grp_top, "translate", (1, 60), lambda f: (f * 0.02, 0, 0))
follow = cmds.group(empty=True, name="cfollow", parent=grp_top)
cmds.parentConstraint(drv, follow, maintainOffset=False)
ctl = cmds.circle(name="cctl")[0]
cmds.parent(ctl, follow)
key3(ctl, "translate", (1, 20, 60), lambda f: (0, math.sin(f * 0.2), f * 0.01))
key3(ctl, "rotate", (1, 60), lambda f: (f * 2, 0, 0))
end_loc = cmds.spaceLocator(name="cend")[0]
cmds.parent(end_loc, ctl, relative=True)
cmds.setAttr(end_loc + ".translate", 0, 0, 2)
chain, e = golden(end_loc)
check("constraint group is the boundary", chain.boundary and chain.boundary.endswith("|cfollow") and chain.depth == 1,
      (chain.boundary, chain.depth, chain.reason))
check("boundary reason names the driven channel", "driven" in chain.reason, chain.reason)
check("local x baked boundary == Maya", e < 1e-9, e)

# ---- 4. 분류: 레이어 · 드리븐 키 · inheritsTransform · 대상 OPM 연결
p4 = cmds.group(empty=True, name="lp4")
c4 = cmds.spaceLocator(name="lc4")[0]
cmds.parent(c4, p4)
key3(p4, "translate", (1, 60), lambda f: (f * 0.1, 0, 0))
cmds.select(p4)
lay = cmds.animLayer("chainLay", addSelectedObjects=True)
cmds.setKeyframe(p4, attribute="translateX", time=30, value=1.0, animLayer=lay)
chain, e = golden(c4)
check("anim layer on a parent -> that parent is the boundary (still exact)",
      chain.depth == 0 and chain.boundary.endswith("|lp4") and e < 1e-9, (chain.depth, chain.boundary, e))

p5 = cmds.group(empty=True, name="dk5")
c5 = cmds.spaceLocator(name="dkc5")[0]
cmds.parent(c5, p5)
cmds.addAttr(p5, longName="lift", attributeType="double", keyable=True)
cmds.setDrivenKeyframe(p5 + ".translateY", currentDriver=p5 + ".lift", driverValue=0, value=0)
cmds.setDrivenKeyframe(p5 + ".translateY", currentDriver=p5 + ".lift", driverValue=1, value=4)
chain, e = golden(c5)
check("driven key on a parent -> boundary", chain.depth == 0 and chain.boundary.endswith("|dk5") and e < 1e-9,
      (chain.depth, chain.reason))

p6 = cmds.group(empty=True, name="it6")
q6 = cmds.group(empty=True, name="it6b", parent=p6)
c6 = cmds.spaceLocator(name="itc6")[0]
cmds.parent(c6, q6)
cmds.setAttr(q6 + ".inheritsTransform", 0)
key3(p6, "translate", (1, 60), lambda f: (f * 0.1, 0, 0))
chain, e = golden(c6)
check("inheritsTransform off -> boundary", chain.depth == 0 and "inheritsTransform" in chain.reason and e < 1e-9,
      (chain.reason, e))

c7 = cmds.spaceLocator(name="opm7")[0]
m7 = cmds.createNode("composeMatrix", name="cm7")
cmds.connectAttr(m7 + ".outputMatrix", c7 + ".offsetParentMatrix")
chain = lc.Chain(cmds.ls(c7, long=True)[0])
check("target OPM connected -> chain not usable", not chain.usable)

# 월드 바로 아래 대상: 체인 없음 · 경계 없음 · 합성 = 자기 OPM
w8 = cmds.spaceLocator(name="w8")[0]
cmds.setAttr(w8 + ".offsetParentMatrix", [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 3, 0, 0, 1], type="matrix")
chain, e = golden(w8)
check("world child: no locals, no boundary, = own OPM", chain.depth == 0 and chain.boundary is None and e < 1e-12, e)

# ---- 5. 속도 : 1,000 프레임 · 조상 5개
scenes.new(1000)
prev = None
nodes = []
for i in range(5):
    g = cmds.group(empty=True, name="sp{0}".format(i), parent=prev) if prev else cmds.group(empty=True, name="sp0")
    key3(g, "translate", (1, 300, 700, 1000), lambda f, i=i: (f * 0.001 * i, math.sin(f * 0.01 + i), 0))
    key3(g, "rotate", (1, 500, 1000), lambda f, i=i: (f * 0.1, i * 5.0, -f * 0.05))
    nodes.append(g)
    prev = g
leaf = cmds.spaceLocator(name="spleaf")[0]
cmds.parent(leaf, prev)
import time   # noqa: E402
full = cmds.ls(leaf, long=True)[0]
chain = lc.Chain(full)
times = [float(f) for f in range(1, 1001)]
t0 = time.time()
got = chain.compose(times, None)
dt = time.time() - t0
t0 = time.time()
truth = parent_space.bake([full], times)[0][full]
db = time.time() - t0
check("1,000 frames x 5 ancestors: compose == Maya", float(np.abs(got - truth).max()) < 1e-9)
print("INFO compose 1,000 frames x 5 ancestors: {0:.3f} s  vs Maya bake {1:.3f} s".format(dt, db))
check("compose is faster than baking", dt < db, (dt, db))

_common.finish()
