# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - 상위 컨트롤러 편집 추종 진단 벤치 (live upstream 계획서 §1 · §6)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u bench_upstream.py [scene.mb] [node]
# 실제 씬을 열어 읽기만 한다(저장하지 않는다). 씬이 없으면 건너뛴다.
# 재는 것: 상류 걷기 · 전 범위 굽기 · 부분 굽기 · 마야 Motion Trail 재계산 · 체인 분할 시제품(L2) 정확도
#          · (G1 뒤) 툴의 상위 키 편집 → 갱신 시간
import os
import sys
import time

SCENE = r"C:\JUN\A000010_PortFolio\A000020_Vivian\A000030_ANI\0020_vivian_attack_0110.mb"
NODE = "knifEnd_loc"
args = [a for a in sys.argv[1:] if not a.startswith("-")]
if args:
    SCENE = args[0]
if len(args) > 1:
    NODE = args[1]
if not os.path.exists(SCENE):
    print("SKIP scene not found:", SCENE)
    sys.exit(0)

import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import maya.api.OpenMayaAnim as oma   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402,F401  (sys.path)
from tools.A00630_MotionPathEditor.app.core import upstream   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import parent_space   # noqa: E402


def row(name, value):
    print("{0:<58} {1}".format(name, value))
    sys.stdout.flush()


t0 = time.time()
cmds.file(SCENE, open=True, force=True)
row("open scene s", round(time.time() - t0, 2))
node = [n for n in cmds.ls("*" + NODE, long=True, recursive=True) if cmds.objectType(n, isAType="transform")][0]
f0 = int(cmds.playbackOptions(q=True, minTime=True))
f1 = int(cmds.playbackOptions(q=True, maxTime=True))
frames = [float(f) for f in range(f0, f1 + 1)]
row("node", node.split("|")[-1])
row("frames", len(frames))

t0 = time.time()
up = upstream.walk(node)
row("upstream walk s / nodes / curves", (round(time.time() - t0, 3), len(up.nodes), len(up.curves)))
row("scene curves", len(cmds.ls(type="animCurve")))

t0 = time.time()
prints = upstream.Fingerprint(up, frames)
row("sample all upstream curves s", round(time.time() - t0, 4))


def full_bake():
    return parent_space.bake([node], frames)[0][node]


t0 = time.time()
before = full_bake()
row("full parentMatrix bake s (= old Refresh)", round(time.time() - t0, 3))
t0 = time.time()
parent_space.bake([node], frames[30:45])
row("partial bake 15 frames s", round(time.time() - t0, 3))

# 상위 커브 하나 편집 → dirty 프레임 = 실제 바뀐 프레임 ?
ctl = cmds.listRelatives(node, parent=True, fullPath=True)[0]
curves = [c for c in (cmds.listConnections(ctl, s=True, d=False, type="animCurve") or [])
          if (cmds.keyframe(c, q=True, keyframeCount=True) or 0) > 3]
target = curves[0]
times = cmds.keyframe(target, q=True, timeChange=True)
k = times[len(times) // 2]
cmds.keyframe(target, edit=True, time=(k,), relative=True, valueChange=10)
sel = om.MSelectionList()
sel.add(target)
rows, rewalk = prints.dirty_rows([sel.getDependNode(0)])
after = full_bake()
real = [i for i in range(len(frames)) if np.abs(before[i] - after[i]).max() > 1e-9]
row("edited curve / key", (target, k))
row("dirty rows / really changed rows", (len(rows), len(real)))
row("dirty covers every changed row", set(real) <= set(rows))
t0 = time.time()
parent_space.bake([node], [frames[i] for i in rows])
row("partial rebake of dirty rows s (L1)", round(time.time() - t0, 3))

# 마야 Motion Trail
cmds.select(node)
t0 = time.time()
mt = [x for x in cmds.snapshot(node, motionTrail=True, increment=1, startTime=f0, endTime=f1)
      if cmds.nodeType(x) == "motionTrail"][0]
cmds.getAttr(mt + ".points")
row("Maya motion trail create s", round(time.time() - t0, 3))
cmds.keyframe(target, edit=True, time=(k,), relative=True, valueChange=-10)
t0 = time.time()
cmds.getAttr(mt + ".points")
row("Maya motion trail recompute after one key edit s", round(time.time() - t0, 3))

# 체인 분할 시제품 (L2): PM = L(ctl) . OPM(ctl) . ctl.parentMatrix
unit = om.MTime.uiUnit()
boundary = parent_space.bake([ctl], frames)[0][ctl]
sel = om.MSelectionList()
sel.add(ctl)
obj = sel.getDependNode(0)
fn = om.MFnDependencyNode(obj)
tf = om.MFnTransform(obj)
base = tf.transformation()
order = tf.rotationOrder() - 1           # MTransformationMatrix 는 1 부터, MEulerRotation 은 0 부터 (틀리면 오차 1.42)
tms = [om.MTime(f, unit) for f in frames]
vals = []
for a in ("translateX", "translateY", "translateZ", "rotateX", "rotateY", "rotateZ", "scaleX", "scaleY", "scaleZ"):
    p = fn.findPlug(a, False)
    src = p.source()
    if src.isNull:
        vals.append(np.full(len(frames), p.asDouble()))
    else:
        cf = oma.MFnAnimCurve(src.node())
        vals.append(np.array([cf.evaluate(t) for t in tms]))
vals = np.array(vals).T
opm = om.MFnMatrixData(fn.findPlug("offsetParentMatrix", False).asMObject()).matrix()
opm = np.array([[opm.getElement(r, c) for c in range(4)] for r in range(4)])
before = full_bake()
t0 = time.time()
mats = np.zeros((len(frames), 4, 4))
for i in range(len(frames)):
    m = om.MTransformationMatrix(base)
    m.setTranslation(om.MVector(*vals[i, 0:3]), om.MSpace.kTransform)
    m.setRotation(om.MEulerRotation(vals[i, 3], vals[i, 4], vals[i, 5], order))
    m.setScale(vals[i, 6:9].tolist(), om.MSpace.kTransform)
    a = m.asMatrix()
    mats[i] = [[a.getElement(r, c) for c in range(4)] for r in range(4)]
pm = np.einsum("nij,jk,nkl->nil", mats, opm, boundary)
row("L2 chain split compose s", round(time.time() - t0, 4))
row("L2 chain split max error vs Maya", float(np.abs(pm - before).max()))

# G1 (v01.16) 툴 자체: 경로 올리기 → 위쪽 키 편집 → refresh_all(바뀐 커브) 시간
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
draw_nodes.ensure_plugin()
mgr = PathManager()
t0 = time.time()
mgr.set_targets([node])
row("tool: add path (bake + upstream walk + fingerprint) s", round(time.time() - t0, 3))
cache = mgr.cache_list()[0]
row("tool: chain (v01.18) depth / boundary / bake plug",
    (cache.chain.depth if cache.chain else 0, cache.chain.boundary.split("|")[-1] if cache.chain and cache.chain.boundary
     else None, cache.bake_plug.split("|")[-1]))
for label, crv, idx in (("weight key (space switch)", target, len(times) // 2),
                        ("ctl translateY key", (cmds.listConnections(ctl + ".translateY", s=True, d=False,
                                                                     type="animCurve") or [None])[0], 2)):
    if crv is None:
        continue
    cmds.keyframe(crv, edit=True, index=(idx, idx), relative=True, valueChange=5.0)
    s = om.MSelectionList()
    s.add(crv)
    t0 = time.time()
    mgr.refresh_all(edited=[s.getDependNode(0)])
    dt = time.time() - t0
    real_pm = full_bake()
    row("tool: " + label + " -> refresh s / baked rows / recomposed / exact",
        (round(dt, 4), mgr.last_follow[1], mgr.last_chain[0], float(np.abs(cache.PM - real_pm).max()) < 1e-9))
s = om.MSelectionList()
s.add(cmds.ls(type="animCurve")[0])
t0 = time.time()
mgr.refresh_all(edited=None)
row("tool: undo-style compare all (nothing changed) s", round(time.time() - t0, 3))
# V3 (v01.26) 나눠 굽기: 가중치 키 편집 → 편집 직후 막는 시간 · idle 조각 수 · 조각 최대 · 전부 끝까지
mgr.clear()
mgr.progressive = True
mgr.set_targets([node])
cache = mgr.cache_list()[0]
cmds.currentTime(times[len(times) // 2])
cmds.keyframe(target, edit=True, index=(len(times) // 2, len(times) // 2), relative=True, valueChange=-7.0)
s = om.MSelectionList()
s.add(target)
t0 = time.time()
mgr.refresh_all(edited=[s.getDependNode(0)])
t_first = time.time() - t0
queued = len(mgr.queued_rows(cache.key))
slices, worst, t_all = 0, 0.0, t_first
while mgr.queue:
    t1 = time.time()
    mgr.process_queue()
    dt = time.time() - t1
    slices += 1
    worst = max(worst, dt)
    t_all += dt
row("V3: edit -> blocking first update s (nearest rows) / rows queued", (round(t_first, 3), queued))
row("V3: idle slices / longest slice s / total s", (slices, round(worst, 3), round(t_all, 3)))
row("V3: after the queue == full bake", float(np.abs(cache.PM - full_bake()).max()) < 1e-9)

# V4 (v01.27) 끄는 중 idle 한 번 = check_live(curve_pass=True): API 로 키 값만 (알림 없음 = 그래프 에디터 끄는 중)
def api_drag(curve_name, index, delta):
    s_ = om.MSelectionList()
    s_.add(curve_name)
    fn_ = oma.MFnAnimCurve(s_.getDependNode(0))
    fn_.setValue(index, fn_.value(index) + delta)


tx = [c_ for c_ in (cmds.listConnections(ctl + ".translateY", s=True, d=False, type="animCurve") or [])][:1]
arm = [c_ for c_ in (cmds.listConnections("Vivi:cage:CH_r_LowerArm_xx_ctl.rotateX", s=True, d=False, type="animCurve") or [])][:1]
for label, crvs in (("chain control (spear_xx_ctl translateY)", tx), ("arm control (CH_r_LowerArm rotateX)", arm)):
    if not crvs:
        continue
    kc = cmds.keyframe(crvs[0], q=True, keyframeCount=True)
    api_drag(crvs[0], kc // 2, 3.0)
    t0 = time.time()
    mgr.check_live(curve_pass=True)
    dt = time.time() - t0
    mgr.finish_queue()
    row("V4: drag idle (curve pass) " + label + " s / baked rows / recomposed / exact",
        (round(dt, 4), mgr.last_follow[1], mgr.last_chain[0], float(np.abs(cache.PM - full_bake()).max()) < 1e-9))
t0 = time.time()
mgr.check_live(curve_pass=True)
row("V4: idle with nothing changed (curve pass) s", round(time.time() - t0, 4))
t0 = time.time()
mgr.check_live(curve_pass=False)
row("V4: scrub tick (no curve pass) s", round(time.time() - t0, 4))
mgr.clear()

sys.stdout.flush()
os._exit(0)
