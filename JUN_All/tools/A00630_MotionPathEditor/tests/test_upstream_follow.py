# -*- coding: utf-8 -*-
# A00630_MotionPathEditor - 위쪽 컨트롤러 편집에 경로가 따라온다 (live upstream 계획서 G1, v01.16)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_upstream_follow.py
# 헤드리스에는 idle 이 없어 커브 편집 콜백이 오지 않는다 - GUI 처럼 watcher.note_curves(바뀐 커브) 후 flush() 를 직접 부른다.
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check, world_pivot   # noqa: E402
import scenes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_nodes   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_cache as pc   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import upstream   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.path_manager import PathManager   # noqa: E402
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher   # noqa: E402

draw_nodes.ensure_plugin()
cmds.undoInfo(state=True, infinity=True)

SAMPLE = list(range(1, 121, 7)) + [120]


def obj(name):
    sel = om.MSelectionList()
    sel.add(name)
    return sel.getDependNode(0)


def curve_of(plug):
    src = cmds.listConnections(plug, s=True, d=False, type="animCurve") or []
    return src[0]


def err(cache, frames=SAMPLE):
    """경로 점과 마야 실측(xform -ws -rp)의 최대 차이."""
    worst = 0.0
    for f in frames:
        p = cache.point_at(f)
        worst = max(worst, float(np.abs(p - np.array(world_pivot(cache.node, f))).max()))
    return worst


FOLLOW = []         # refresh_all 마다 last_follow - mayapy 에서도 keyframe -e 는 커브 편집 콜백이 바로 오고
                    # evalDeferred 가 즉시 돈다(실측) → 감시자가 스스로 한 번 갱신한다. 그 뒤 시험의 flush 는 "바뀐 것 없음".


def spy(manager):
    orig = manager.refresh_all

    def wrapped(edited=(), **kw):
        orig(edited, **kw)
        FOLLOW.append(manager.last_follow)
    manager.refresh_all = wrapped


def follow():
    """이번 편집에서 실제로 한 다시 굽기 (모든 refresh_all 합)."""
    out = tuple(sum(f[i] for f in FOLLOW) for i in range(3))
    del FOLLOW[:]
    return out


def edit(w, curve, **kw):
    del FOLLOW[:]
    cmds.keyframe(curve, edit=True, relative=True, **kw)
    w.note_curves([obj(curve)])         # GUI 에서는 콜백이 하는 일 (헤드리스에서 이미 왔으면 바뀐 것 없음으로 끝난다)
    w.flush()


names = scenes.hierarchy(120)
other = cmds.group(empty=True, name="unrelated")
for f, v in ((1, 0.0), (60, 3.0), (120, 1.0)):
    cmds.setKeyframe(other, attribute="translateX", time=f, value=v)
mgr = PathManager()
spy(mgr)
w = Watcher(mgr)
w.start()
mgr.set_targets([names["ctrl"]])
ctrl = mgr.cache_list()[0]
N = len(ctrl.times)
check("path starts exact", err(ctrl) < 1e-6, err(ctrl))
check("upstream knows the driver curve (through the constraint)", ctrl.up is not None and
      upstream._hash(obj(curve_of("driver.translateX"))) in ctrl.up.curves)
check("upstream does not hold the target's own translate curve",
      upstream._hash(obj(curve_of(names["ctrl"] + ".translateY"))) not in ctrl.up.curves)
check("upstream does not hold an unrelated object's curve",
      upstream._hash(obj(curve_of("unrelated.translateX"))) not in ctrl.up.curves)

# ---- 1. 컨스트레인트 대상(driver) 키 편집 → 그 구간만 다시 굽고 경로가 맞다
before = ctrl.points.copy()
edit(w, curve_of("driver.translateX"), index=(1, 1), valueChange=3.0)
parts, rows, fulls = follow()
check("driver edit -> partial rebake, not full", parts == 1 and 0 < rows <= N and fulls == 0, (parts, rows, fulls, N))
check("driver edit -> path follows (Maya measured)", err(ctrl) < 1e-6, err(ctrl))
check("driver edit really moved the path", np.abs(ctrl.points - before).max() > 0.1)

# 부분 굽기 결과 = 새로 전부 구운 결과
fresh = pc.PathCache(ctrl.node, ctrl.start, ctrl.end)
fresh.rebake()
check("partial rebake == full rebake", np.abs(fresh.points - ctrl.points).max() < 1e-9,
      np.abs(fresh.points - ctrl.points).max())

# ---- 2. 위쪽 계층(mid 회전 키) 편집 - 지금 컨스트레인트가 월드를 덮으므로 경로는 안 바뀌어도 맞아야 한다
edit(w, curve_of("mid.rotateY"), index=(1, 1), valueChange=20.0)
check("ancestor edit under a constraint -> path still exact", err(ctrl) < 1e-6, err(ctrl))

# ---- 3. 상관없는 커브 편집 → 아무것도 다시 굽지 않는다
edit(w, curve_of("unrelated.translateX"), index=(1, 1), valueChange=2.0)
check("unrelated curve edit -> no rebake", follow() == (0, 0, 0))

# ---- 4. 자기 커브 편집 → 다시 굽지 않고 따라온다 (예전 동작 유지)
edit(w, curve_of(names["ctrl"] + ".translateY"), index=(1, 1), valueChange=1.0)
check("own curve edit -> no rebake", follow() == (0, 0, 0))
check("own curve edit -> path follows", err(ctrl) < 1e-6, err(ctrl))

# ---- 5. undo / redo (무엇이 바뀌었는지 모름 → 상류 전부 비교)
cmds.keyframe(curve_of("driver.translateZ"), edit=True, index=(1, 1), relative=True, valueChange=-2.5)
w.note_curves([obj(curve_of("driver.translateZ"))])
w.flush()
moved = ctrl.points.copy()
cmds.undo()
w._undo_redo()
w.flush()
check("undo of a driver edit -> path follows", err(ctrl) < 1e-6 and np.abs(ctrl.points - moved).max() > 0.1, err(ctrl))
cmds.redo()
w._undo_redo()
w.flush()
check("redo -> path follows", err(ctrl) < 1e-6 and np.abs(ctrl.points - moved).max() < 1e-9, err(ctrl))

# ---- 6. 정적 채널에 처음 키를 찍음 (새 상류 커브) → 다시 걷고 전부 굽기, 그 뒤엔 그 커브도 부분 굽기
cmds.setKeyframe("driver", attribute="rotateZ", time=40, value=0.0)
cmds.setKeyframe("driver", attribute="rotateZ", time=80, value=45.0)
new_curve = curve_of("driver.rotateZ")
w.note_curves([obj(new_curve)])
w.flush()
check("new upstream curve -> full rebake", follow()[2] >= 1)
check("new upstream curve -> path exact", err(ctrl) < 1e-6, err(ctrl))
check("new upstream curve is now watched", upstream._hash(obj(new_curve)) in ctrl.up.curves)
edit(w, new_curve, index=(1, 1), valueChange=30.0)
f = follow()
check("then editing it -> partial rebake", f[0] >= 1 and f[2] == 0, f)
check("then editing it -> path exact", err(ctrl) < 1e-6, err(ctrl))

# ---- 7. 드리븐 키(입력이 시간이 아닌 커브)가 상류에 있으면 그 커브 편집 → 전 행
cmds.addAttr("driver", longName="lift", attributeType="double", keyable=True)
cmds.setDrivenKeyframe("top.translateY", currentDriver="driver.lift", driverValue=0, value=0)
cmds.setDrivenKeyframe("top.translateY", currentDriver="driver.lift", driverValue=1, value=5)
cmds.setKeyframe("driver", attribute="lift", time=1, value=0.0)
cmds.setKeyframe("driver", attribute="lift", time=120, value=1.0)
w.flush()           # 아무 목록 없음 = 전부 비교(새 커브 → 다시 걷기)
check("driven-key setup -> path exact", err(ctrl) < 1e-6, err(ctrl))
mgr.set_targets([])
mgr.set_targets(["j3"])         # 조인트 체인 - 위 holder · j2 · j1 . 컨스트레인트 없음
j3 = mgr.cache_list()[0]
cmds.setDrivenKeyframe("holder.rotateY", currentDriver="driver.lift", driverValue=0, value=0)
cmds.setDrivenKeyframe("holder.rotateY", currentDriver="driver.lift", driverValue=1, value=60)
w.flush()
check("joint chain + new driven key -> exact", err(j3) < 1e-6, err(j3))
dk = cmds.listConnections("holder.rotateY", s=True, d=False, skipConversionNodes=True)[0]
check("driven key curve is unitless input", cmds.nodeType(dk) == "animCurveUA", cmds.nodeType(dk))
edit(w, dk, index=(1, 1), valueChange=-30.0)
f = follow()
check("driven key edit -> every row re-baked", f[1] == len(j3.times) and f[2] == 0, (f, len(j3.times)))
check("driven key edit -> path exact", err(j3) < 1e-6, err(j3))

# ---- 8. Follow upstream edits 끄기 → 따라오지 않는다, 다시 켜고 전부 비교 → 따라잡는다
mgr.set_targets([names["ctrl"]])
ctrl = mgr.cache_list()[0]
mgr.settings["follow_upstream"] = False
edit(w, curve_of("driver.translateX"), index=(2, 2), valueChange=4.0)
check("follow off -> path stays (stale)", err(ctrl) > 0.1, err(ctrl))
mgr.settings["follow_upstream"] = True
mgr.refresh_all(edited=None)
check("follow on again + compare all -> catches up", err(ctrl) < 1e-6, err(ctrl))

# ---- 9. refresh_all() 기본값(편집 세션 뒤) 은 상류를 보지 않는다
mgr.settings["follow_upstream"] = False          # 헤드리스에서 바로 오는 콜백이 따라가지 않게
cmds.keyframe(curve_of("driver.translateX"), edit=True, index=(2, 2), relative=True, valueChange=-4.0)
mgr.settings["follow_upstream"] = True
del FOLLOW[:]
mgr.refresh_all()
check("refresh_all() default ignores upstream", follow() == (0, 0, 0) and err(ctrl) > 0.1)
mgr.refresh_all(edited=None)
check("compare all fixes it", err(ctrl) < 1e-6, err(ctrl))

# ---- 9b. v01.17 undo / redo 안전판 (사용자 GUI 보고: Ctrl+Z 뒤 안 따라오고 Refresh 하면 맞음)
logs = []
mgr.log = logs.append
cmds.currentTime(60)
row60 = ctrl.row_of(60)
ctrl.PM[row60][3, 0] += 5.0                      # 감지가 빠졌거나 시간 문맥 굽기가 낡았던 상황을 흉내 (현재 프레임 캐시가 틀림)
ctrl._points()
check("stale cache is wrong before the check", err(ctrl, [60]) > 1.0)
del FOLLOW[:]
w._undo_redo()                                    # Undo 이벤트 → (mayapy 는 evalDeferred 가 바로) flush(after_undo)
check("after undo the current-frame check re-bakes the stale path", err(ctrl) < 1e-6, err(ctrl))
check("... and logs it", any("did not match the scene after undo" in m for m in logs), logs)
check("... as a full rebake", follow()[2] >= 1)
del logs[:]
w._undo_redo()
check("nothing stale -> no warning", not logs, logs)
# 바뀐 커브는 굽기 전에 dgdirty (fp.changed 에 남는다)
cmds.keyframe(curve_of("driver.translateY"), edit=True, index=(1, 1), relative=True, valueChange=1.5)
w.note_curves([obj(curve_of("driver.translateY"))])
state, rows = ctrl.upstream_dirty(None)
check("changed curves are remembered for dgdirty", state == "rows" and len(ctrl.changed_curves()) >= 1 or state == "none",
      (state, len(ctrl.changed_curves())))
mgr.refresh_all(edited=None)
check("path exact after that", err(ctrl) < 1e-6, err(ctrl))

# ---- 10. 애니메이션 레이어 - 같은 레이어의 다른 오브젝트 커브를 상류로 잡지 않는다
mgr.clear()
w.stop()
scenes.new(60)
p = cmds.group(empty=True, name="par")
c = cmds.group(empty=True, name="chi", parent=p)
o = cmds.group(empty=True, name="oth")
for n in (p, o):
    cmds.setKeyframe(n, attribute="translateX", time=1, value=0)
    cmds.setKeyframe(n, attribute="translateX", time=60, value=5)
cmds.select(p, o)
L = cmds.animLayer("lay1", addSelectedObjects=True)
cmds.setKeyframe(p, attribute="translateX", time=30, value=3, animLayer=L)
cmds.setKeyframe(o, attribute="translateX", time=30, value=3, animLayer=L)
cmds.setKeyframe(L, attribute="weight", time=1, value=1)
cmds.setKeyframe(L, attribute="weight", time=60, value=0.3)
mgr2 = PathManager()
spy(mgr2)
w2 = Watcher(mgr2)
mgr2.set_targets([c])
cc = mgr2.cache_list()[0]
held = {om.MFnDependencyNode(h.object()).name() for h in cc.up.curves.values()}
check("layer: parent's layer curve + layer weight are upstream", {"par_translateX_lay1_inputB", "lay1_weight"} <= held, held)
check("layer: another member's curves are not upstream", not any(n.startswith("oth") for n in held), held)
lay_curve = "par_translateX_lay1_inputB"
cmds.keyframe(lay_curve, edit=True, index=(0, 0), relative=True, valueChange=2.0)
w2.note_curves([obj(lay_curve)])
w2.flush()
check("layer curve edit -> path exact", err(cc, list(range(1, 61, 6))) < 1e-6, err(cc, list(range(1, 61, 6))))
cmds.keyframe("lay1_weight", edit=True, index=(1, 1), relative=True, valueChange=0.5)
w2.note_curves([obj("lay1_weight")])
w2.flush()
check("layer weight edit -> path exact", err(cc, list(range(1, 61, 6))) < 1e-6, err(cc, list(range(1, 61, 6))))
mgr2.clear()

# ---- 11. v01.18 체인 분할 - knifEnd_loc 모양: 컨스트레인트 그룹(경계) > 키 컨트롤(local) > 키 컨트롤(local) > 대상
scenes.new(90)
drv = cmds.spaceLocator(name="wrist")[0]
for f, v in ((1, 0.0), (45, 4.0), (90, 1.0)):
    cmds.setKeyframe(drv, attribute="translateX", time=f, value=v)
    cmds.setKeyframe(drv, attribute="rotateY", time=f, value=v * 20)
con = cmds.group(empty=True, name="spear_con")
cmds.parentConstraint(drv, con, maintainOffset=False)
ctl = cmds.group(empty=True, name="spear_ctl", parent=con)
sub = cmds.group(empty=True, name="spear_sub", parent=ctl)
tip = cmds.spaceLocator(name="tip_loc")[0]
cmds.parent(tip, sub)
cmds.setAttr(tip + ".translate", 0, 0, 3)
for f, v in ((1, 0.0), (30, 2.0), (60, -1.0), (90, 0.5)):
    cmds.setKeyframe(ctl, attribute="rotateZ", time=f, value=v * 15)
    cmds.setKeyframe(ctl, attribute="translateY", time=f, value=v)
    cmds.setKeyframe(sub, attribute="rotateX", time=f, value=-v * 10)
mgr3 = PathManager()
spy(mgr3)
w3 = Watcher(mgr3)
w3.start()
mgr3.set_targets([tip])
tc = mgr3.cache_list()[0]
F3 = list(range(1, 91, 5)) + [90]
check("chain: two keyed controls are local, the constrained group is the boundary",
      tc.chain is not None and tc.chain.depth == 2 and tc.chain.boundary.endswith("|spear_con"),
      (tc.chain and tc.chain.depth, tc.chain and tc.chain.boundary))
check("chain: path exact", err(tc, F3) < 1e-6, err(tc, F3))
check("chain: bakes the boundary worldMatrix, not the target", tc.bake_plug.endswith("spear_con.worldMatrix[0]"), tc.bake_plug)

# 체인 컨트롤 키 편집 → 굽기 0 행, 재합성만
del FOLLOW[:]
cmds.keyframe(curve_of(ctl + ".rotateZ"), edit=True, index=(1, 1), relative=True, valueChange=25.0)
w3.note_curves([obj(curve_of(ctl + ".rotateZ"))])
w3.flush()
check("chain control edit -> nothing baked", follow() == (0, 0, 0))
check("chain control edit -> recomposed (not baked)", mgr3.last_chain[0] == 1, mgr3.last_chain)
check("chain control edit -> path exact", err(tc, F3) < 1e-6, err(tc, F3))
del FOLLOW[:]
edit(w3, curve_of(sub + ".rotateX"), index=(2, 2), valueChange=-12.0)
check("lower chain control edit -> nothing baked, exact", follow() == (0, 0, 0) and err(tc, F3) < 1e-6, err(tc, F3))

# 경계 상류(손목) 키 편집 → 경계만 그 행 다시 굽기
edit(w3, curve_of(drv + ".translateX"), index=(1, 1), valueChange=2.0)
f = follow()
check("boundary upstream edit -> partial boundary rebake", f[0] == 1 and 0 < f[1] and f[2] == 0, f)
check("boundary upstream edit -> path exact", err(tc, F3) < 1e-6, err(tc, F3))

# undo / redo (전부 비교 + 재합성)
cmds.undo()
w3._undo_redo()
check("chain: undo -> exact", err(tc, F3) < 1e-6, err(tc, F3))
cmds.redo()
w3._undo_redo()
check("chain: redo -> exact", err(tc, F3) < 1e-6, err(tc, F3))

# 체인 컨트롤의 정적 채널에 처음 키 → 다시 분류 + 전부 굽기, 그 뒤 그 커브 = 재합성
cmds.setKeyframe(ctl, attribute="scaleX", time=1, value=1.0)
cmds.setKeyframe(ctl, attribute="scaleX", time=90, value=1.6)
w3.note_curves([obj(curve_of(ctl + ".scaleX"))])
w3.flush()
check("new curve on a chain control -> path exact", err(tc, F3) < 1e-6, err(tc, F3))
check("... and it is a chain curve now", upstream._hash(obj(curve_of(ctl + ".scaleX"))) in tc.chain.curve_hashes())
del FOLLOW[:]
edit(w3, curve_of(ctl + ".scaleX"), index=(1, 1), valueChange=0.3)
check("... editing it -> nothing baked, exact", follow() == (0, 0, 0) and err(tc, F3) < 1e-6, err(tc, F3))

# 체인 위로 레이어 · 컨스트레인트가 생기면 Refresh(rebake_all) 로 다시 분류
cmds.pointConstraint(drv, sub, maintainOffset=True)
mgr3.rebake_all()
check("Refresh re-classifies (sub is now driven -> boundary)", tc.chain is None or tc.chain.boundary.endswith("|spear_sub"),
      tc.chain and tc.chain.boundary)
check("after re-classify -> path exact", err(tc, F3) < 1e-6, err(tc, F3))
mgr3.clear()
w3.stop()

_common.finish()
