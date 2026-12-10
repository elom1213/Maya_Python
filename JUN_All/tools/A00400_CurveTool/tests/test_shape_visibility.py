# -*- coding: utf-8 -*-
# A00400_CurveTool v01.33 - Display > Shape Edit `Shape Visibility` (nurbsCurve.visibility) 시험 (mayapy 2024)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_shape_visibility.py
# 코어(set_shape_visibility / get_shape_visibility) + Shape Edit 탭 UI 스모크(오프스크린 Qt).
# QApplication 은 maya.standalone.initialize() 보다 먼저 만든다.
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

from tools.A00400_CurveTool.app.core import curve_manager as cm   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def vis(node):
    return bool(cmds.getAttr(node + ".visibility"))


def shapes_of(node):
    return cmds.listRelatives(node, s=True, f=True) or []


def scene():
    """a · b = 셰이프 하나, c = 커브 셰이프 둘(Combine 한 컨트롤), mixed = 커브 셰이프 + 메시 셰이프,
    cube = 커브 아님, a 아래에 자식 컨트롤 child."""
    cmds.file(new=True, force=True)
    a = cmds.circle(n="ctl_a", ch=False)[0]
    b = cmds.circle(n="ctl_b", ch=False)[0]
    c = cmds.circle(n="ctl_c", ch=False)[0]
    extra = cmds.circle(ch=False)[0]
    cmds.parent(shapes_of(extra)[0], c, s=True, r=True)
    cmds.delete(extra)

    mixed = cmds.circle(n="ctl_mixed", ch=False)[0]
    tmp = cmds.polyCube(ch=False)[0]
    cmds.parent(shapes_of(tmp)[0], mixed, s=True, r=True)
    cmds.delete(tmp)

    cube = cmds.polyCube(n="notACurve", ch=False)[0]
    child = cmds.circle(n="ctl_child", ch=False)[0]
    child = cmds.parent(child, a)[0]
    return a, b, c, mixed, cube, child


# ----------------------------------------------------------------------
# 1. 코어
# ----------------------------------------------------------------------
a, b, c, mixed, cube, child = scene()
sa = cmds.listRelatives(a, s=True, f=True, type="nurbsCurve")[0]
sb = shapes_of(b)[0]
sc = shapes_of(c)
mixed_curve = cmds.listRelatives(mixed, s=True, f=True, type="nurbsCurve")[0]
mixed_mesh = cmds.listRelatives(mixed, s=True, f=True, type="mesh")[0]
check("scene : c has two curve shapes", len(sc) == 2, sc)

changed, skipped = cm.set_shape_visibility([a, b, c, mixed, cube], False)
check("Hide : 5 curve shapes changed", len(changed) == 5 and all(v is False for _s, v in changed), changed)
check("Hide : every curve shape is hidden", not vis(sa) and not vis(sb) and not any(vis(s) for s in sc)
      and not vis(mixed_curve))
check("Hide : BOTH shapes of a multi-shape curve", [vis(s) for s in sc] == [False, False])
check("Hide : transform visibility untouched", all(vis(t) for t in (a, b, c, mixed)))
check("Hide : mesh shape under the same transform untouched", vis(mixed_mesh))
check("Hide : child control under a hidden-shape parent untouched", vis(child) and vis(shapes_of(child)[0]))
check("Hide : non-curve reported", skipped == [(cube, "not a curve")], skipped)
check("get_shape_visibility : per shape", cm.get_shape_visibility(c) == [False, False]
      and cm.get_shape_visibility(cube) == [])

changed, skipped = cm.set_shape_visibility([a, b, c, mixed], False)
check("Hide again : nothing written, all 'already hidden'",
      changed == [] and len(skipped) == 5 and all(why == "already hidden" for _n, why in skipped), skipped)

changed, skipped = cm.set_shape_visibility([a, b, c, mixed], True)
check("Show : 5 shapes shown", len(changed) == 5 and vis(sa) and vis(sb) and all(vis(s) for s in sc) and vis(mixed_curve))

# 토글은 셰이프마다 - c 의 두 셰이프가 서로 다른 상태여도 각자 뒤집힌다
cmds.setAttr(sc[0] + ".visibility", False)
cmds.setAttr(sa + ".visibility", False)
changed, skipped = cm.set_shape_visibility([a, b, c], None)
check("Toggle : each shape flips on its own",
      vis(sa) and not vis(sb) and [vis(s) for s in sc] == [True, False], (vis(sa), vis(sb), [vis(s) for s in sc]))
check("Toggle : 4 changes, none skipped", len(changed) == 4 and skipped == [], (changed, skipped))
cm.set_shape_visibility([a, b, c], True)

# 셰이프를 직접 담아도 된다 (그 셰이프 하나만)
changed, _ = cm.set_shape_visibility([sc[1]], False)
check("Shape listed directly : only that shape", [vis(s) for s in sc] == [True, False] and len(changed) == 1)
cm.set_shape_visibility([c], True)

# 잠긴 셰이프 · 연결된 셰이프는 건너뛴다
cmds.setAttr(sb + ".visibility", lock=True)
changed, skipped = cm.set_shape_visibility([a, b], False)
check("Locked : skipped with a reason, the other one changed",
      vis(sb) and not vis(sa) and [why for _n, why in skipped] == ["locked or connected"], skipped)
cmds.setAttr(sb + ".visibility", lock=False)
drv = cmds.createNode("transform", n="drv")
cmds.connectAttr(drv + ".visibility", sb + ".visibility")
changed, skipped = cm.set_shape_visibility([b], False)
check("Connected : skipped with a reason", vis(sb) and [why for _n, why in skipped] == ["locked or connected"], skipped)
cmds.disconnectAttr(drv + ".visibility", sb + ".visibility")
cm.set_shape_visibility([a, b], True)

# intermediate(orig) 셰이프는 건드리지 않는다
tmp_orig = cmds.circle(ch=False)[0]
cmds.parent(shapes_of(tmp_orig)[0], b, s=True, r=True)
cmds.delete(tmp_orig)
orig = [s for s in shapes_of(b) if s != sb][0]
cmds.setAttr(orig + ".intermediateObject", True)
changed, _ = cm.set_shape_visibility([b], False)
check("Intermediate shape is left alone", vis(orig) and not vis(sb) and len(changed) == 1, changed)
cm.set_shape_visibility([b], True)

# 트랜스폼이 숨겨져 있어도 셰이프 값은 쓴다 (트랜스폼은 그대로 숨김)
cmds.setAttr(b + ".visibility", False)
cm.set_shape_visibility([b], False)
check("Hidden transform : shape still written, transform stays hidden", not vis(sb) and not vis(b))
cmds.setAttr(b + ".visibility", True)
cm.set_shape_visibility([b], True)

check("empty / None input", cm.set_shape_visibility([], True) == ([], []) and cm.set_shape_visibility(None, False) == ([], []))
check("missing node -> 'not a curve'", cm.set_shape_visibility(["no_such_node"], False) == ([], [("no_such_node", "not a curve")]))

# ----------------------------------------------------------------------
# 2. 레퍼런스 커브 - 값이 써지고 저장 → 다시 열어도 남는다 (레퍼런스 edit)
# ----------------------------------------------------------------------
tmp_dir = tempfile.mkdtemp(prefix="curvetool_vis_")
asset = os.path.join(tmp_dir, "asset.ma").replace("\\", "/")
cmds.file(new=True, force=True)
cmds.circle(n="ref_ctl", ch=False)
cmds.file(rename=asset)
cmds.file(save=True, type="mayaAscii")
cmds.file(new=True, force=True)
cmds.file(asset, reference=True, namespace="R")
ref_shape = cmds.listRelatives("R:ref_ctl", s=True, f=True)[0]
changed, skipped = cm.set_shape_visibility(["R:ref_ctl"], False)
check("Referenced curve : hidden", len(changed) == 1 and not vis(ref_shape), (changed, skipped))
shot = os.path.join(tmp_dir, "shot.ma").replace("\\", "/")
cmds.file(rename=shot)
cmds.file(save=True, type="mayaAscii")
cmds.file(new=True, force=True)
cmds.file(shot, open=True, force=True)
check("Referenced curve : still hidden after save + reopen",
      not vis(cmds.listRelatives("R:ref_ctl", s=True, f=True)[0]))

# ----------------------------------------------------------------------
# 3. UI - Shape Edit 탭 버튼이 코어를 부르고 한 번 누름이 undo 한 스텝
# ----------------------------------------------------------------------
from Framework.qt.qt import *   # noqa: E402,F401
from tools.A00400_CurveTool.app.ui.shape_edit_tab import ShapeEditTab   # noqa: E402

logs = []
tab = ShapeEditTab(log_callback=logs.append)
for name in ("btn_vis_show", "btn_vis_hide", "btn_vis_toggle"):
    check("UI : widget %s exists" % name, isinstance(getattr(tab, name, None), QPushButton))
check("UI : button labels are English",
      (tab.btn_vis_show.text(), tab.btn_vis_hide.text(), tab.btn_vis_toggle.text()) == ("Show", "Hide", "Toggle"))
check("UI : Always Draw On Top buttons still there",
      all(isinstance(getattr(tab, n, None), QPushButton) for n in ("btn_top_on", "btn_top_off", "btn_top_toggle")))

a, b, c, mixed, cube, child = scene()
sa = cmds.listRelatives(a, s=True, f=True, type="nurbsCurve")[0]
sb = shapes_of(b)[0]
sc = shapes_of(c)

tab.btn_vis_hide.click()
check("UI : empty list -> warning, nothing done", logs and logs[-1].startswith("[WARN] Curve list is empty"), logs[-1:])

tab.tsl.set_items([a, b, c, cube])
cmds.undoInfo(state=True, infinity=True)
cmds.flushUndo()
tab.btn_vis_hide.click()
check("UI : Hide -> all 4 shapes hidden", not vis(sa) and not vis(sb) and not any(vis(s) for s in sc))
check("UI : Hide log", any("Shape Visibility : 4 curve shape(s) hidden." in m for m in logs), logs[-2:])
check("UI : non-curve reported in log", any("Skipped 1: notACurve (not a curve)" in m for m in logs), logs[-1:])
check("UI : transforms still visible", vis(a) and vis(b) and vis(c))
cmds.undo()
check("UI : one Ctrl+Z undoes the whole press (4 shapes)", vis(sa) and vis(sb) and all(vis(s) for s in sc))
cmds.redo()
check("UI : redo", not vis(sa) and not vis(sb) and not any(vis(s) for s in sc))

tab.btn_vis_show.click()
check("UI : Show -> all shown", vis(sa) and vis(sb) and all(vis(s) for s in sc))
check("UI : Show log", any("Shape Visibility : 4 curve shape(s) shown." in m for m in logs), logs[-2:])
cmds.setAttr(sa + ".visibility", False)
tab.btn_vis_toggle.click()
check("UI : Toggle -> a shown, others hidden", vis(sa) and not vis(sb) and not any(vis(s) for s in sc))
check("UI : Toggle log counts", any("toggled on 4 curve shape(s): 1 now shown, 3 now hidden." in m for m in logs), logs[-2:])
tab.btn_vis_hide.click()
check("UI : Hide when 3 already hidden -> 1 changed + 'already' count",
      any("Shape Visibility : 1 curve shape(s) hidden." in m for m in logs)
      and any("3 shape(s) were already hidden." in m for m in logs), logs[-3:])

# 리네임 뒤에도 UUID 로 같은 커브를 잡는다
cmds.rename(a, "ctl_a_renamed")
sa2 = cmds.ls(cmds.listRelatives("ctl_a_renamed", s=True, f=True, type="nurbsCurve")[0], l=True)[0]
tab.btn_vis_show.click()
check("UI : renamed curve still found by UUID", vis(sa2))

n_fail = R.count(False)
print("\n%d checks, %d failed" % (len(R), n_fail))
maya.standalone.uninitialize()
sys.exit(1 if n_fail else 0)
