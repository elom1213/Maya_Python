# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.37 - Weights > Move 탭 UI 시험 (mayapy 오프스크린, v01.55 진행률 팝업)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_move_ui.py
# QApplication 은 maya.standalone.initialize() 보다 먼저 만든다 (메모리 qapplication-before-maya-standalone).
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication, QMessageBox   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from tools.A00275_skinTool_V01.app.ui import move_tab as mt   # noqa: E402
from tools.A00275_skinTool_V01.app.ui.main_window import MainWindow   # noqa: E402
from tools.A00275_skinTool_V01.app.core import weight_move_manager as mv   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


logs = []
win = MainWindow()
pages = [win.weights_tabs.tabText(i) for i in range(win.weights_tabs.count())]
check("Weights sub tabs : no Classic (v01.43), Move then Flood last",
      pages == ["Transfer", "Migrate A -> B", "Copy Weights", "Layer", "Smooth", "Move", "Flood"], pages)
check("main window keeps a MoveTab", isinstance(win.move_tab, mt.MoveTab))

tab = mt.MoveTab(log_callback=logs.append)
o = tab.options()
expect = dict(mt.DEFAULTS)
check("defaults = Kangaroo defaults (+ respect / soft on)", o == expect, o)
check("engine default Native", tab.rb_native.isChecked())
check("button disabled with empty lists", not tab.btn_move.isEnabled() and tab.btn_move.text() == "Move")
check("border mask steps disabled while Everything", not tab.sb_border_steps.isEnabled())
tab.border_buttons.button(mv.BORDER_IGNORE).click()
check("border mask steps enabled for Ignore", tab.sb_border_steps.isEnabled())
tab.cb_respect.setChecked(False)
check("soft selection follows Respect selection", not tab.cb_soft.isEnabled()
      and tab.options()["use_soft_selection"] is False)
tab.sb_smooth.setValue(40)
check("smooth steps above slider range kept", tab.sb_smooth.value() == 40 and tab.sl_smooth.value() == 20)
tab.reset_options()
check("Reset Options", tab.options() == expect, tab.options())

# 씬 + 실제 클릭
cmds.file(new=True, force=True)
cmds.polyPlane(name="m", w=10, h=2, sx=20, sy=4)
cmds.select(clear=True)
cmds.joint(name="fA", position=(-5, 0, 0))
cmds.joint(name="fB", position=(5, 0, 0))
cmds.select(clear=True)
cmds.joint(name="t1", position=(-5, 0.5, 0))
cmds.joint(name="t2", position=(0, 0.5, 0))
cmds.joint(name="t3", position=(5, 0.5, 0))
skin = cmds.skinCluster(["fA", "fB"], "m", toSelectedBones=True)[0]

tab.tsl_from.set_items(["fA", "fB"])
tab.tsl_to.set_items(["t1", "t2", "t3"])
app.processEvents()
check("button text follows the lists", tab.btn_move.isEnabled() and tab.btn_move.text() == "Move weights  2 -> 3",
      tab.btn_move.text())

# ---- v01.51 Swap : From <-> To
check("swap disabled with empty lists", not mt.MoveTab().btn_swap.isEnabled())
check("swap enabled with items", tab.btn_swap.isEnabled())
tab.resize(700, 700)                 # v01.52 - Swap 은 두 리스트의 Sort 버튼 밑, 두 리스트 폭에 걸친다
tab.show()
app.processEvents()
_top = lambda w: w.mapTo(tab, w.rect().topLeft())
_sorts = (tab.tsl_from.btn_sort, tab.tsl_to.btn_sort)
check("swap sits below both Sort buttons", all(_top(tab.btn_swap).y() >= _top(b).y() + b.height() for b in _sorts)
      and _top(tab.btn_swap).y() < _top(tab.sb_smooth).y(), (_top(tab.btn_swap).y(), [_top(b).y() for b in _sorts]))
check("swap spans both lists", _top(tab.btn_swap).x() == _top(_sorts[0]).x()
      and _top(tab.btn_swap).x() + tab.btn_swap.width() == _top(_sorts[1]).x() + _sorts[1].width(),
      (_top(tab.btn_swap).x(), tab.btn_swap.width(), _top(_sorts[1]).x(), _sorts[1].width()))
del logs[:]
tab.btn_swap.click()
app.processEvents()
check("swap exchanges the lists (order kept)", tab.tsl_from.get_all_items() == ["t1", "t2", "t3"]
      and tab.tsl_to.get_all_items() == ["fA", "fB"], (tab.tsl_from.get_all_items(), tab.tsl_to.get_all_items()))
check("swap : button text + Number labels follow", tab.btn_move.text() == "Move weights  3 -> 2"
      and tab.tsl_from.lbl_number.text() == "Number: 3" and tab.tsl_to.lbl_number.text() == "Number: 2",
      (tab.btn_move.text(), tab.tsl_from.lbl_number.text(), tab.tsl_to.lbl_number.text()))
check("swap logs [OK]", len(logs) == 1 and logs[0].startswith("[OK] Swapped"), logs)
cmds.rename("t1", "t1x")            # 담은 뒤 리네임 -> UUID 가 따라와야 한다
tab.btn_swap.click()
app.processEvents()
check("swap keeps UUIDs (renamed joint still resolves)", tab.tsl_to.get_all_nodes() == ["|t1x", "|t1x|t2", "|t1x|t2|t3"]
      and tab.tsl_from.get_all_nodes() == ["|fA", "|fA|fB"], (tab.tsl_from.get_all_nodes(), tab.tsl_to.get_all_nodes()))
cmds.rename("t1x", "t1")
check("swap twice = back", tab.tsl_from.get_all_items() == ["fA", "fB"]
      and tab.tsl_to.get_all_items() == ["t1", "t2", "t3"] and tab.btn_move.text() == "Move weights  2 -> 3")
tab.tsl_to.clear()
app.processEvents()
tab.btn_swap.click()
app.processEvents()
check("swap with one empty side", tab.tsl_from.get_all_items() == [] and tab.tsl_to.get_all_items() == ["fA", "fB"]
      and not tab.btn_move.isEnabled() and tab.btn_swap.isEnabled())
tab.tsl_from.set_items(["fA", "fB"])
tab.tsl_to.set_items(["t1", "t2", "t3"])
app.processEvents()

before = [cmds.skinPercent(skin, "m.vtx[{0}]".format(v), q=True, v=True) for v in range(5)]
cmds.select("m")
del logs[:]
tab.btn_move.click()
infl = cmds.skinCluster(skin, q=True, influence=True)
row = dict(zip(infl, cmds.skinPercent(skin, "m.vtx[0]", q=True, v=True)))
check("click moves (To added as influences, From emptied)", set(infl) >= {"t1", "t2", "t3"}
      and row.get("fA", 0) < 1e-9 and abs(row.get("t1", 0) - 1.0) < 1e-6, row)
check("log has [OK] line", any(m.startswith("[OK]") for m in logs), logs[-2:])
cmds.undo()
after_undo = [cmds.skinPercent(skin, "m.vtx[{0}]".format(v), q=True, v=True)[:2] for v in range(5)]
check("one click = one undo step", all(abs(a[0] - b[0]) < 1e-9 for a, b in zip(after_undo, before)),
      (after_undo[0], before[0]))

# 섬 검사 -> 대화상자 (No)
mt.QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.No)
cmds.select(["m.vtx[0:1]", "m.vtx[100:101]"])
del logs[:]
tab.btn_move.click()
check("island check asks (No = skip)", any("island check" in m for m in logs), logs)

# ---------------------------------------------------------------- v01.55 진행률 팝업
from Framework.qt.MOD_progress_qt_v01 import JUN_mod_progress_qt_v01   # noqa: E402

from Framework.core.maya_undo import undo_chunk   # noqa: E402


def core_move(**kwargs):
    """core 를 UI 처럼 undo 덩어리 하나로 돌리고 (결과, 웨이트) 를 돌려준 뒤 되돌린다."""
    cmds.select("m")
    with undo_chunk():
        result = mv.move_weights(["fA", "fB"], ["t1", "t2", "t3"], **kwargs)
    weights = [cmds.skinPercent(skin, "m.vtx[{0}]".format(v), q=True, v=True) for v in range(105)]
    cmds.undo()
    return result, weights


# core : 콜백 규약 (done 은 메시 번호 + 안쪽 단계, 끝은 total)
calls = []
(done, msgs), with_progress = core_move(progress=lambda d, t, m=None: calls.append((d, t, m)))
fractions = [d / float(t) for d, t, _m in calls]
check("core progress : starts at 0, ends at total, never goes back", done == 1 and fractions[0] == 0.0
      and fractions[-1] == 1.0 and fractions == sorted(fractions), fractions)
check("core progress : stages inside one mesh", len(set(f for f in fractions if 0.0 < f < 1.0)) >= 4, fractions)
texts = [str(m) for _d, _t, m in calls]
check("core progress : one report per From joint + stage names", any("moving fA (1/2)" in m for m in texts)
      and any("moving fB (2/2)" in m for m in texts) and any("writing" in m for m in texts), texts)
(done, msgs), plain = core_move()
check("core progress : same weights with or without progress", done == 1 and plain == with_progress)


def _boom(*_a):
    raise RuntimeError("gauge broke")


(done, msgs), broken = core_move(progress=_boom)
check("core progress : a failing callback does not stop the move", done == 1 and broken == plain, msgs)

# UI : 팝업이 뜨고 닫히는가
shown = []


class SpyDialog(JUN_mod_progress_qt_v01):
    def start(self):
        shown.append({"title": self.windowTitle(), "values": [], "messages": [], "closed": False})
        return super().start()

    def step(self, done, total, message=None, force=False):
        super().step(done, total, message, force=force)
        shown[-1]["values"].append(self.bar.value())
        shown[-1]["messages"].append(message)

    def finish(self):
        shown[-1]["closed"] = True
        super().finish()


mt.JUN_mod_progress_qt_v01 = SpyDialog
cmds.select("m")
del logs[:]
tab.btn_move.click()
last = shown[-1] if shown else {}
check("UI Move : popup shown and closed", len(shown) == 1 and last.get("closed")
      and last.get("title") == "Skin Tool - Move" and tab._progress_dlg is None, shown)
check("UI Move : gauge passes values between 0 and 100 for one mesh",
      len(set(v for v in last.get("values", []) if 0 < v < 100)) >= 4 and last.get("values", [0])[-1] == 100,
      last.get("values"))
check("UI Move : log has result + time", any(m.startswith("[OK]") for m in logs)
      and any("Move took" in m for m in logs), logs)
cmds.undo()
after_undo = [cmds.skinPercent(skin, "m.vtx[{0}]".format(v), q=True, v=True)[:2] for v in range(5)]
check("UI Move : still one undo step with the popup", all(abs(a[0] - b[0]) < 1e-9 for a, b in zip(after_undo, before)),
      (after_undo[0], before[0]))

# 섬 검사 질문창은 팝업을 부모로 (팝업 뒤에 깔리지 않게)
parents = []
mt.QMessageBox.question = staticmethod(lambda parent, *a, **k: parents.append(parent) or QMessageBox.No)
cmds.select(["m.vtx[0:1]", "m.vtx[100:101]"])
del shown[:], logs[:]
tab.btn_move.click()
check("UI Move : island question is parented to the popup, popup closes after No",
      len(parents) == 1 and isinstance(parents[0], SpyDialog) and shown[-1]["closed"]
      and not any("Move took" in m for m in logs), (parents, logs))

# 실패해도 팝업이 남지 않는다
_real_move = mv.move_weights
mv.move_weights = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
del shown[:], logs[:]
tab.btn_move.click()
mv.move_weights = _real_move
check("UI Move : exception path still closes the popup", len(shown) == 1 and shown[-1]["closed"]
      and tab._progress_dlg is None and any("[FAIL] Move failed : boom" in m for m in logs), logs)

# Kangaroo 엔진 (플러그인 없음) : 팝업은 뜨고 닫히고, 실패 메시지만 남는다
tab.rb_kangaroo.setChecked(True)
del shown[:], logs[:]
tab.btn_move.click()
tab.rb_native.setChecked(True)
check("UI Move (Kangaroo, not loaded) : popup closes, no time line", len(shown) == 1 and shown[-1]["closed"]
      and not any("Move took" in m for m in logs), logs)

print("\n{0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
