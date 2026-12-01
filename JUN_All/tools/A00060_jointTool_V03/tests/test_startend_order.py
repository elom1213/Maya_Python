# -*- coding: utf-8 -*-
# A00060_jointTool_V03 v03.17 - Select / Add Start End 가 찍은 순서대로 (사용자 보고 2026-12-01)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_startend_order.py
# 예전: cmds.ls(sl=True) 가 버텍스를 인덱스 순서로 줘서 vtx[12] → vtx[5] 로 찍어도 Start=vtx[5], End=vtx[12] (조인트가 반대로).
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, JUN_ALL)

from tools.A00060_jointTool_V03.app.ui import main_window as mw   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra != "" else ""))


pref_before = cmds.selectPref(q=True, trackSelectionOrder=True)
cmds.selectPref(trackSelectionOrder=False)          # 마야 기본값 (꺼짐) 에서 시작

cmds.file(new=True, force=True)
cube = cmds.polyCube(n="body", sx=4, sy=4, sz=4)[0]
a, b, c = "body.vtx[12]", "body.vtx[5]", "body.vtx[6]"

win = mw.MainWindow()
logs = []
win.log = lambda text: logs.append(text)
check("opening the tool turns Track Selection Order on", cmds.selectPref(q=True, trackSelectionOrder=True))


def pick(*names):
    cmds.select(clear=True)
    for n in names:
        cmds.select(n, add=True)


def items(tsl):
    return [i.split(".")[-1] for i in tsl.get_all_items()]


# ---- Divide : 높은 인덱스를 먼저 찍는다 (예전에 뒤바뀌던 경우)
pick(a, b)
check("plain ls(sl) gives index order (the old bug)", [x.split(".")[-1] for x in cmds.ls(sl=True)] == ["vtx[5]", "vtx[12]"],
      cmds.ls(sl=True))
win.on_div_select_startend()
check("Divide Select Start End: start = first picked, end = second",
      items(win.tsl_div_start) == ["vtx[12]"] and items(win.tsl_div_end) == ["vtx[5]"],
      (items(win.tsl_div_start), items(win.tsl_div_end)))
pick(b, a)
win.on_div_select_startend()
check("Divide Select Start End: the other order too",
      items(win.tsl_div_start) == ["vtx[5]"] and items(win.tsl_div_end) == ["vtx[12]"])
# 이웃 인덱스 (ls(sl) 는 vtx[5:6] 한 줄로 준다) + 셋 = 두 쌍
pick(c, b, a)
win.on_div_select_startend()
check("neighbour indices are not merged, 3 picks = 2 pairs in picked order",
      items(win.tsl_div_start) == ["vtx[6]", "vtx[5]"] and items(win.tsl_div_end) == ["vtx[5]", "vtx[12]"],
      (items(win.tsl_div_start), items(win.tsl_div_end)))
win.tsl_div_start.set_items([])
win.tsl_div_end.set_items([])
pick(a, b)
win.on_div_add_startend()
check("Divide Add Start End: picked order",
      items(win.tsl_div_start) == ["vtx[12]"] and items(win.tsl_div_end) == ["vtx[5]"])

# ---- Orient (Aim) · Chain (IK) 도 같은 규칙
pick(a, b)
win.on_aim_select_startend()
check("Orient Select Start End: picked order",
      items(win.tsl_aim_start) == ["vtx[12]"] and items(win.tsl_aim_end) == ["vtx[5]"])
win.tsl_aim_start.set_items([])
win.tsl_aim_end.set_items([])
win.on_aim_add_startend()
check("Orient Add Start End: picked order",
      items(win.tsl_aim_start) == ["vtx[12]"] and items(win.tsl_aim_end) == ["vtx[5]"])
pick(a, b)
win.on_ikc_select_startend()
check("Chain Select Start End: picked order",
      items(win.tsl_ikc_start) == ["vtx[12]"] and items(win.tsl_ikc_end) == ["vtx[5]"])

# ---- 오브젝트 선택은 예전과 같다
j1 = cmds.joint(p=(0, 0, 0), n="jA")
cmds.select(clear=True)
j2 = cmds.joint(p=(0, 5, 0), n="jB")
pick(j2, j1)
win.on_div_select_startend()
check("objects keep the picked order as before", win.tsl_div_start.get_all_items() == ["jB"] and
      win.tsl_div_end.get_all_items() == ["jA"], (win.tsl_div_start.get_all_items(), win.tsl_div_end.get_all_items()))

# ---- 창을 닫으면 pref 를 원래대로 (공용 리스트 위젯이 destroyed 에서 되돌린다)
win.close()
win.deleteLater()
del win
for _ in range(5):
    app.processEvents()
from PySide2.QtCore import QCoreApplication, QEvent   # noqa: E402
QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
app.processEvents()
check("closing the tool puts Track Selection Order back (off)", not cmds.selectPref(q=True, trackSelectionOrder=True))

cmds.selectPref(trackSelectionOrder=pref_before)
print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
sys.stdout.flush()
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
