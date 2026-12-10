# -*- coding: utf-8 -*-
# A00600_SceneCleanup v01.00 - 정리 항목 · runner · UI 시험 (mayapy 오프스크린) · v01.02 조인트 키프레임(11)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_scene_cleanup.py
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
APP = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.mel as mel   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from Framework.core import maya_cleanup as MC   # noqa: E402
from Framework.qt.qt import Qt   # noqa: E402
from tools.A00600_SceneCleanup.app.core import cleanup_items as CI   # noqa: E402
from tools.A00600_SceneCleanup.app.core import cleanup_runner as CR   # noqa: E402
from tools.A00600_SceneCleanup.app.ui import main_window as MW   # noqa: E402

R = []
TMP = tempfile.mkdtemp(prefix="a00600_")


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def build():
    """레이어 2 · 애니메이션 레이어(Base + AL1) · 쓰는/안 쓰는 셰이딩 네트워크."""
    cmds.file(new=True, force=True)
    cube = cmds.polyCube(name="box")[0]
    sph = cmds.polySphere(name="ball")[0]
    cmds.setKeyframe(cube, attribute="tx", time=1, value=0)
    cmds.setKeyframe(cube, attribute="tx", time=10, value=5)
    cmds.select(cube)
    cmds.createDisplayLayer(name="L_geo", noRecurse=True)
    cmds.select(sph)
    cmds.createDisplayLayer(name="L_ball", noRecurse=True)
    cmds.select(cube)
    cmds.animLayer("AL1", addSelectedObjects=True)
    cmds.setKeyframe(cube, attribute="tx", time=5, value=3, animLayer="AL1")
    used = cmds.shadingNode("lambert", asShader=True, name="usedM")
    sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name="usedSG")
    cmds.connectAttr(used + ".outColor", sg + ".surfaceShader")
    cmds.sets(cube, edit=True, forceElement=sg)
    unused = cmds.shadingNode("blinn", asShader=True, name="unusedM")
    tex = cmds.shadingNode("file", asTexture=True, name="unusedFile")
    cmds.connectAttr(tex + ".outColor", unused + ".color")
    usg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name="emptySG")
    cmds.shadingNode("multiplyDivide", asUtility=True, name="loneMD")
    # 네임스페이스 CHR · CHR:sub - 루트 box 와 이름이 겹치는 CHR:box, 중첩 CHR:sub:item
    cmds.namespace(add="CHR")
    cmds.namespace(add="sub", parent=":CHR")
    cmds.namespace(set=":CHR")
    cmds.spaceLocator(name="box")
    cmds.namespace(set=":CHR:sub")
    cmds.spaceLocator(name="item")
    cmds.namespace(set=":")
    cmds.select(clear=True)
    return cube, usg


def layers():
    return sorted(cmds.ls(type="displayLayer") or []), sorted(cmds.ls(type="animLayer") or [])


def namespaces():
    return sorted(ns for ns in (cmds.namespaceInfo(":", listOnlyNamespaces=True, recurse=True) or [])
                  if ns not in ("UI", "shared"))


# ---------------------------------------------------------------- 1. 레지스트리
check("1 registry order", [i.key for i in CI.ITEMS] == ["display_layers", "anim_layers", "namespaces", "joint_keys", "unused_nodes"])
check("1 every item default checked", all(i.default for i in CI.ITEMS))
check("1 labels are English ascii", all(i.label.isascii() and i.tooltip.isascii() for i in CI.ITEMS))

# ---------------------------------------------------------------- 2. 전부 실행
cube, _ = build()
before_nodes = set(cmds.ls())
logs = []
out = CR.run_items(list(CI.ITEMS), log=logs.append)
disp, anim = layers()
check("2 display layers -> defaultLayer only", disp == ["defaultLayer"], disp)
check("2 animation layers all gone (BaseAnimation too)", anim == [], anim)
check("2 unused nodes removed", not any(cmds.objExists(n) for n in ("unusedM", "unusedFile", "loneMD", "emptySG")))
check("2 used material + SG kept", cmds.objExists("usedM") and cmds.objExists("usedSG"))
check("2 default material kept", cmds.objExists("lambert1"))
check("2 objects kept", cmds.objExists("box") and cmds.objExists("ball"))
tx = cmds.getAttr("box.tx", time=10)
check("2 Base keys kept on tx (AL1 key gone)", abs(tx - 5.0) < 1e-6 and cmds.keyframe("box.tx", q=True, keyframeCount=True) == 2,
      (tx, cmds.keyframe("box.tx", q=True, timeChange=True)))
check("2 namespaces all gone", namespaces() == [], namespaces())
check("2 namespace nodes moved to root (clash renamed)", cmds.objExists("item") and cmds.objExists("box1")
      and cmds.nodeType(cmds.listRelatives("box1", shapes=True, fullPath=True)[0]) == "locator")
check("2 five outcomes, no error", len(out) == 5 and all(e is None for _, _, e in out))
check("2 log has Done line", any(l.startswith("Done : ") for l in logs), logs[-1:])
cmds.undo()
check("2 one undo restores every node", set(cmds.ls()) == before_nodes, sorted(before_nodes ^ set(cmds.ls()))[:8])
disp, anim = layers()
check("2 undo restores layers", disp == ["L_ball", "L_geo", "defaultLayer"] and anim == ["AL1", "BaseAnimation"], (disp, anim))
check("2 undo restores namespaces", namespaces() == ["CHR", "CHR:sub"] and cmds.objExists("CHR:sub:item"), namespaces())

# ---------------------------------------------------------------- 3. 체크 안 한 항목은 안 돈다
build()
CR.run_items([CI.item_by_key("unused_nodes")], log=None)
disp, anim = layers()
check("3 only unused nodes ran", len(disp) == 3 and len(anim) == 2 and not cmds.objExists("unusedM"), (disp, anim))
logs = []
check("3 nothing checked -> no-op", CR.run_items([], log=logs.append) == [] and "Nothing checked" in logs[0])

# ---------------------------------------------------------------- 4. BaseAnimation 만 남은 씬
build()
cmds.delete("AL1")
check("4 setup: BaseAnimation alone", layers()[1] == ["BaseAnimation"])
res = MC.delete_animation_layers()
check("4 BaseAnimation alone is deleted", layers()[1] == [] and res.removed == ["BaseAnimation"], res)

# ---------------------------------------------------------------- 5. 중첩 · 잠긴 레이어
build()
cmds.select("box")
cmds.animLayer("AL2", addSelectedObjects=True, parent="AL1")
cmds.animLayer("AL1", edit=True, lock=True)
cmds.lockNode("AL2", lock=True)
res = MC.delete_animation_layers()
check("5 nested + locked layers gone", layers()[1] == [] and len(res.removed) == 3, res)

# ---------------------------------------------------------------- 6. Hypershade Delete Unused Nodes 와 같은 결과
build()
path = os.path.join(TMP, "hs_compare.ma")
cmds.file(rename=path)
cmds.file(save=True, type="mayaAscii", force=True)
tool_removed = sorted(MC.delete_unused_nodes().removed)
cmds.file(path, open=True, force=True)
b = set(cmds.ls())
mel.eval("MLdeleteUnused")
maya_removed = sorted(b - set(cmds.ls()))
check("6 same nodes as MLdeleteUnused", tool_removed == maya_removed and tool_removed, (tool_removed, maya_removed))

# ---------------------------------------------------------------- 7. 레퍼런스 레이어
build()
ref_path = os.path.join(TMP, "ref_layers.ma")
cmds.file(rename=ref_path)
cmds.file(save=True, type="mayaAscii", force=True)
cmds.file(new=True, force=True)
cmds.file(ref_path, reference=True, namespace="REF")
local = cmds.polyCube(name="localBox")[0]
cmds.select(local)
cmds.createDisplayLayer(name="L_local", noRecurse=True)
ref_anim_before = [l for l in cmds.ls(type="animLayer") if cmds.referenceQuery(l, isNodeReferenced=True)]
cmds.select(local)
local_layer = cmds.animLayer("ALlocal", addSelectedObjects=True)
res_a = MC.delete_animation_layers()
res_d = MC.delete_display_layers()
check("7 local anim layer removed", not cmds.objExists(local_layer), res_a)
check("7 referenced anim layers kept + warning", ref_anim_before and all(cmds.objExists(l) for l in ref_anim_before)
      and any("stays visible" in w for w in res_a.warnings), res_a.warnings)
check("7 local display layer removed, referenced kept + warning",
      not cmds.objExists("L_local") and cmds.objExists("REF:L_geo") and any("referenced display" in w for w in res_d.warnings),
      res_d)

# ---------------------------------------------------------------- 8. 한 항목 예외 -> 나머지는 돈다
class _Boom(CI.CleanupItem):
    key = "boom"
    label = "Boom"

    def run(self):
        raise RuntimeError("boom")


build()
logs = []
out = CR.run_items([_Boom(), CI.item_by_key("display_layers")], log=logs.append)
check("8 error logged, next item still ran", out[0][2] == "boom" and layers()[0] == ["defaultLayer"]
      and any(l.startswith("[ERROR] Boom") for l in logs), logs)

# ---------------------------------------------------------------- 9. UI
build()
w = MW.MainWindow()
w.confirm_before_run = False
lw = w.lw_items
check("9 rows = ITEMS order", [lw.item(i).text() for i in range(lw.count())] == [i.label for i in CI.ITEMS])
check("9 all checked on open", all(lw.item(i).checkState() == Qt.Checked for i in range(lw.count())))
w.set_all_checked(False)
check("9 Uncheck All", w.checked_items() == [])
w.run_cleanup()
check("9 run with nothing checked does nothing", layers()[1] == ["AL1", "BaseAnimation"])
w.set_all_checked(True)
check("9 Check All", [i.key for i in w.checked_items()] == [i.key for i in CI.ITEMS])
lw.item(1).setCheckState(Qt.Unchecked)
check("9 checked_items skips unchecked", [i.key for i in w.checked_items()] == ["display_layers", "namespaces", "joint_keys", "unused_nodes"])
w.run_cleanup()
disp, anim = layers()
check("9 run: anim layers untouched, others cleaned", disp == ["defaultLayer"] and anim == ["AL1", "BaseAnimation"]
      and not cmds.objExists("unusedM"), (disp, anim))
check("9 log shows Done", "Done : " in w.log_view.toPlainText())
w2 = MW.MainWindow()
check("9 reopened window is all checked again", all(w2.lw_items.item(i).checkState() == Qt.Checked
                                                     for i in range(w2.lw_items.count())))

# ---------------------------------------------------------------- 10. 네임스페이스
cmds.file(new=True, force=True)
check("10 empty scene -> nothing", MC.delete_namespaces().removed == [])
cmds.namespace(add="EMPTY")
cmds.namespace(add="A")
cmds.namespace(add="B", parent=":A")
cmds.namespace(set=":A:B")
lk = cmds.polyCube(name="lockedBox")[0]
cmds.lockNode(lk, lock=True)
cmds.namespace(set=":")
res = MC.delete_namespaces()
check("10 nested + empty removed deepest first", namespaces() == [] and sorted(res.removed) == ["A", "A:B", "EMPTY"]
      and res.removed.index("A:B") < res.removed.index("A"), res)
check("10 locked node moved to root, still locked", cmds.objExists("lockedBox") and cmds.lockNode("lockedBox", q=True, lock=True)[0])

# 레퍼런스: REF2(루트) · OUT:REF(로컬 부모 아래) · 로컬 LOC
small = os.path.join(TMP, "ns_ref.ma")
cmds.file(new=True, force=True)
cmds.polyCube(name="rb")
cmds.file(rename=small)
cmds.file(save=True, type="mayaAscii", force=True)
cmds.file(new=True, force=True)
cmds.namespace(add="OUT")
cmds.file(small, reference=True, namespace=":OUT:REF")
cmds.file(small, reference=True, namespace="REF2")
cmds.namespace(add="LOC")
cmds.namespace(set=":LOC")
cmds.spaceLocator(name="loc")
cmds.namespace(set=":")
res = MC.delete_namespaces()
check("10 local namespace removed", "LOC" in res.removed and cmds.objExists("loc"), res)
check("10 referenced + their parent kept", namespaces() == ["OUT", "OUT:REF", "REF2"]
      and cmds.objExists("OUT:REF:rb") and cmds.objExists("REF2:rb"), namespaces())
check("10 warnings for referenced + parent", any("referenced namespace" in w for w in res.warnings)
      and any("Kept namespace OUT" in w for w in res.warnings), res.warnings)

# ---------------------------------------------------------------- 11. 조인트 키프레임 (v01.02)
def joint_scene():
    """j_one(키 1개) · j_many(tx 2키 + rz 2키) · j_layer(Base + AL1 키) · j_sdk(드리븐 키만) · j_none · box(조인트 아님, 키)."""
    cmds.file(new=True, force=True)
    for name in ("j_one", "j_many", "j_layer", "j_sdk", "j_none"):
        cmds.select(clear=True)
        cmds.joint(name=name)
    cmds.polyCube(name="box")
    cmds.setKeyframe("j_one", attribute="tx", time=7, value=2)
    cmds.setKeyframe("j_many", attribute="tx", time=1, value=0)
    cmds.setKeyframe("j_many", attribute="tx", time=10, value=5)
    cmds.setKeyframe("j_many", attribute="rz", time=1, value=0)
    cmds.setKeyframe("j_many", attribute="rz", time=10, value=90)
    cmds.setKeyframe("box", attribute="ty", time=1, value=0)
    cmds.setKeyframe("box", attribute="ty", time=10, value=4)
    cmds.setKeyframe("j_layer", attribute="ty", time=1, value=1)
    cmds.setDrivenKeyframe("j_sdk.rx", currentDriver="box.tz", driverValue=0, value=0)
    cmds.setDrivenKeyframe("j_sdk.rx", currentDriver="box.tz", driverValue=10, value=45)
    cmds.select(clear=True)


def time_curves(node):
    return sorted(MC._joint_time_curves(node))


joint_scene()
cmds.currentTime(10)
check("11 setup: joints have time curves", len(time_curves("j_one")) == 1 and len(time_curves("j_many")) == 2
      and time_curves("j_sdk") == [] and time_curves("j_none") == [])
res = MC.delete_joint_keys()
check("11 joints with keys reported (one key counts)", sorted(res.removed) == ["j_layer", "j_many", "j_one"]
      and res.warnings == [], res)
check("11 no keys left on any joint", not any(cmds.keyframe(j, q=True, keyframeCount=True)
                                              for j in ("j_one", "j_many", "j_layer")))
check("11 joints keep the current pose", abs(cmds.getAttr("j_many.tx") - 5.0) < 1e-6
      and abs(cmds.getAttr("j_many.rz") - 90.0) < 1e-4 and abs(cmds.getAttr("j_one.tx") - 2.0) < 1e-6,
      (cmds.getAttr("j_many.tx"), cmds.getAttr("j_many.rz"), cmds.getAttr("j_one.tx")))
check("11 keys on a non-joint kept", cmds.keyframe("box.ty", q=True, keyframeCount=True) == 2)
cmds.setAttr("box.tz", 10)
check("11 driven key kept and still drives", cmds.listConnections("j_sdk.rx", source=True, type="animCurve")
      and abs(cmds.getAttr("j_sdk.rx") - 45.0) < 1e-4, cmds.getAttr("j_sdk.rx"))
check("11 second run -> nothing", MC.delete_joint_keys().removed == [])

# 애니메이션 레이어에 얹힌 키 (레이어 항목을 안 돌렸을 때)
joint_scene()
cmds.select("j_layer")
cmds.animLayer("AL1", addSelectedObjects=True)
cmds.setKeyframe("j_layer", attribute="ty", time=5, value=3, animLayer="AL1")
cmds.select(clear=True)
check("11 setup: layered joint has Base + AL1 curves", len(time_curves("j_layer")) >= 2, time_curves("j_layer"))
res = MC.delete_joint_keys()
check("11 layered keys removed on every layer", "j_layer" in res.removed and time_curves("j_layer") == []
      and layers()[1] == ["AL1", "BaseAnimation"], (res, time_curves("j_layer")))

# 컨스트레인트 + 키 (pairBlend 뒤의 커브) · 잠긴 커브
joint_scene()
cmds.parentConstraint("box", "j_many")
check("11 setup: pairBlend sits between curve and joint", cmds.ls(type="pairBlend") and len(time_curves("j_many")) == 2)
cmds.lockNode(time_curves("j_one")[0], lock=True)
res = MC.delete_joint_keys()
check("11 curves behind pairBlend + locked curve removed, constraint kept",
      time_curves("j_many") == [] and time_curves("j_one") == [] and cmds.ls(type="parentConstraint"), res)

# undo (runner 가 청크 하나로 묶는다)
joint_scene()
before_nodes = set(cmds.ls())
logs = []
CR.run_items([CI.item_by_key("joint_keys")], log=logs.append)
check("11 runner log names the joints", any(l.startswith("Delete all keyframes on joints : removed 3") for l in logs), logs)
check("11 runner removed joint keys only", time_curves("j_many") == [] and cmds.keyframe("box.ty", q=True, keyframeCount=True) == 2)
cmds.undo()
check("11 one undo restores the keys", set(cmds.ls()) == before_nodes and len(time_curves("j_many")) == 2
      and cmds.keyframe("j_one.tx", q=True, keyframeCount=True) == 1)

# 레퍼런스: 파일 안의 커브는 남기고 경고, 레퍼런스 조인트에 이 씬에서 찍은 키는 지운다
joint_scene()
ref_j = os.path.join(TMP, "ref_joints.ma")
cmds.file(rename=ref_j)
cmds.file(save=True, type="mayaAscii", force=True)
cmds.file(new=True, force=True)
cmds.file(ref_j, reference=True, namespace="RJ")
cmds.setKeyframe("RJ:j_none", attribute="tx", time=3, value=1)
cmds.select(clear=True)
cmds.joint(name="localJ")
cmds.setKeyframe("localJ", attribute="tx", time=3, value=1)
res = MC.delete_joint_keys()
check("11 local keys on local + referenced joints removed", sorted(res.removed) == ["RJ:j_none", "localJ"]
      and time_curves("RJ:j_none") == [] and time_curves("localJ") == [], res)
check("11 referenced curves kept + warning", len(time_curves("RJ:j_many")) == 2
      and any("referenced file" in w and "RJ:j_many" in w for w in res.warnings), res.warnings)

print("\n{0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
