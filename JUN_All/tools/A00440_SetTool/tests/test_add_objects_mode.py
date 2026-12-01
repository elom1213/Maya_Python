# -*- coding: utf-8 -*-
# A00440_SetTool v01.08 - Edit > Add Objects to Sets 의 Mode (n -> n / 1 -> n)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_add_objects_mode.py
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))

from tools.A00440_SetTool.app.core import set_manager as sm   # noqa: E402
from tools.A00440_SetTool.app.ui.set_tab import SetTab   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra != "" else ""))


def scene():
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    objs = [cmds.polyCube(n=n)[0] for n in ("a", "b", "c")]
    sets = [cmds.sets(empty=True, n=n) for n in ("setA", "setB", "setC")]
    return objs, sets


def members(s):
    return sorted(cmds.sets(s, q=True) or [])


# ---- core 규칙
pairs, _n = sm.pair_objects_with_sets(["s1", "s2", "s3"], ["a"], sm.ADD_MODE_1_N)
check("1 -> n: one object goes into every set", pairs == [("s1", ["a"]), ("s2", ["a"]), ("s3", ["a"])], pairs)
pairs, _n = sm.pair_objects_with_sets(["s1", "s2"], ["a", "b"], sm.ADD_MODE_1_N)
check("1 -> n: several objects go into every set", pairs == [("s1", ["a", "b"]), ("s2", ["a", "b"])], pairs)
pairs, notes = sm.pair_objects_with_sets(["s1", "s2", "s3"], ["a"])
check("n -> n (default) unchanged: row order, shorter count + note", pairs == [("s1", ["a"])] and notes, pairs)
pairs, _n = sm.pair_objects_with_sets(["s1"], ["a", "b"])
check("n -> n unchanged: one set = every object into it", pairs == [("s1", ["a", "b"])])

# ---- 실제 씬
objs, sets = scene()
res = sm.run_add_objects_to_sets(sets, ["a"], mode=sm.ADD_MODE_1_N)
check("scene 1 -> n: 'a' is in setA, setB, setC", res.ok and all(members(s) == ["a"] for s in sets),
      [members(s) for s in sets])
cmds.undo()
check("one undo step removes it from every set", all(members(s) == [] for s in sets), [members(s) for s in sets])
res = sm.run_add_objects_to_sets(sets, ["a", "b", "c"])
check("scene n -> n: a->setA, b->setB, c->setC", [members(s) for s in sets] == [["a"], ["b"], ["c"]],
      [members(s) for s in sets])

# ---- UI : Mode 라디오 → 버튼
objs, sets = scene()
tab = SetTab()
logs = []
tab.log = lambda text: logs.append(text)
check("UI: Mode radios, n -> n is the default", tab.rb_add_nn.isChecked() and not tab.rb_add_1n.isChecked() and
      tab.add_mode() == sm.ADD_MODE_N_N)
tab.tsl.set_items(sets)
tab.tsl_objects.set_items(["a"])
tab.rb_add_1n.setChecked(True)
tab.btn_add_objects.click()
check("UI 1 -> n: the one object goes into all three sets", all(members(s) == ["a"] for s in sets),
      [members(s) for s in sets])
tab.rb_add_nn.setChecked(True)
tab.tsl_objects.set_items(["b", "c"])
tab.btn_add_objects.click()
check("UI n -> n: row order (b->setA, c->setB)", members(sets[0]) == ["a", "b"] and members(sets[1]) == ["a", "c"] and
      members(sets[2]) == ["a"], [members(s) for s in sets])

print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
sys.stdout.flush()
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
