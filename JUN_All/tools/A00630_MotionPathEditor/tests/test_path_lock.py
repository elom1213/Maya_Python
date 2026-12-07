# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.32 - Paths 리스트 행 잠금 (사용자 요청 2026-12-02)
#   잠긴 행은 Set Selected / Add / Del / Up / Down 에도 제자리 · 안 빠짐. 자물쇠 아이콘. 다중 체크.
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_path_lock.py
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtCore import Qt   # noqa: E402
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_manager as pm   # noqa: E402
from tools.A00630_MotionPathEditor.app.ui import path_list as pl   # noqa: E402
from tools.A00630_MotionPathEditor.app.ui import main_window as mw   # noqa: E402

# ---------------------------------------------------------------- P1 순서 규칙 (Qt 없이)
check("P1 place: locked keep their index", pl.place([(1, "L1"), (3, "L3")], ["a", "b", "c"]) ==
      ["a", "L1", "b", "L3", "c"])
check("P1 place: list shorter than a locked index -> nearest slot", pl.place([(4, "L")], ["a", "b"]) == ["a", "b", "L"])
check("P1 place: only locked", pl.place([(2, "L2"), (0, "L0")], []) == ["L0", "L2"])
check("P1 move_free up", pl.move_free(4, [2], -1) == ([0, 2, 1, 3], [1]))
check("P1 move_free down", pl.move_free(4, [1], 1) == ([0, 2, 1, 3], [2]))
check("P1 move_free top row stays, the one below it stays too", pl.move_free(4, [0, 1], -1) == ([0, 1, 2, 3], [0, 1]))
check("P1 move_free bottom row stays", pl.move_free(3, [2], 1) == ([0, 1, 2], [2]))

# ---------------------------------------------------------------- 씬 + 창
cmds.file(new=True, force=True)
objs = []
for i in range(6):
    o = cmds.polyCube(n="obj{0}".format(i))[0]
    cmds.setKeyframe(o, at="translateX", t=1, v=0)
    cmds.setKeyframe(o, at="translateX", t=10, v=i + 1)
    objs.append(o)
cmds.playbackOptions(minTime=1, maxTime=10)

saved_vars = {k: cmds.optionVar(q=mw.OPTVAR + k) for k in pm.DEFAULT_SETTINGS if cmds.optionVar(exists=mw.OPTVAR + k)}
win = mw.MainWindow()
logs = []
win.log = lambda text: logs.append(text)
win.manager.log = win.log
tsl = win.tsl_paths
tsl.log_callback = win.log
win.show()
app.processEvents()
lw = tsl.list_widget


def texts():
    return [lw.item(i).text() for i in range(lw.count())]


def select_rows(rows):
    lw.clearSelection()
    for r in rows:
        lw.item(r).setSelected(True)


def path_order():
    """경로 매니저의 대상 = 리스트와 같은가 (노드 짧은 이름)."""
    return sorted(cmds.ls(list(win.manager.caches)) or [])


cmds.select(objs[:4])
tsl._on_select()
app.processEvents()
check("setup: 4 rows, each with a box, unlocked", texts() == objs[:4] and
      all(lw.item(i).flags() & Qt.ItemIsUserCheckable and lw.item(i).checkState() == Qt.Unchecked
          for i in range(lw.count())))
check("setup: 4 paths", len(win.manager.caches) == 4)

# ---------------------------------------------------------------- P2 잠그기 = 자물쇠
lw.item(1).setCheckState(Qt.Checked)                        # 사용자가 박스를 누름 (itemChanged)
app.processEvents()
check("P2 ticked row is locked + lock icon (others blank)", tsl.locked_rows() == [1] and
      lw.item(1).icon().cacheKey() == tsl._icons[(True, True)].cacheKey() and
      lw.item(0).icon().cacheKey() == tsl._icons[(False, True)].cacheKey())

# ---------------------------------------------------------------- P3 Up / Down
select_rows([2])
tsl._on_up()                                                # obj2 위로 - 잠긴 obj1 을 건너뛰어 0 번 자리
check("P3 Up skips the locked row", texts() == ["obj2", "obj1", "obj0", "obj3"] and tsl.locked_rows() == [1],
      texts())
check("P3 moved row stays selected", tsl.selected_rows() == [0], tsl.selected_rows())
select_rows([1])
tsl._on_down()
check("P3 locked row does not move on Down", texts() == ["obj2", "obj1", "obj0", "obj3"] and
      any("locked row(s) stay in place" in m for m in logs), texts())
select_rows([0, 1])
tsl._on_down()                                              # 잠기지 않은 obj2 만 아래로 (obj1 건너뜀)
check("P3 mixed pick: only the unlocked row moves", texts() == ["obj0", "obj1", "obj2", "obj3"], texts())

# ---------------------------------------------------------------- P4 Del
select_rows([0, 1])
tsl._on_del()
app.processEvents()
check("P4 Del keeps the locked row at its index", texts() == ["obj2", "obj1", "obj3"] and tsl.locked_rows() == [1],
      texts())
check("P4 paths follow the list", path_order() == ["obj1", "obj2", "obj3"], path_order())
select_rows([1])
tsl._on_del()
check("P4 Del on only a locked row: nothing removed", texts() == ["obj2", "obj1", "obj3"])

# ---------------------------------------------------------------- P5 Set Selected
cmds.select([objs[4], objs[5], objs[1]])                    # 잠긴 obj1 도 골랐다 - 두 번 넣지 않는다
tsl._on_select()
app.processEvents()
check("P5 Set Selected replaces only unlocked rows, locked stays at row 1",
      texts() == ["obj4", "obj1", "obj5"] and tsl.locked_rows() == [1], texts())
check("P5 paths = new list", path_order() == ["obj1", "obj4", "obj5"], path_order())
check("P5 new rows have UUIDs and boxes", all(tsl._uuid_of_item(lw.item(i)) for i in range(3)) and
      all(tsl._node_of(lw.item(i)) for i in range(3)) and
      all(lw.item(i).flags() & Qt.ItemIsUserCheckable for i in range(3)))
cmds.select(clear=True)
tsl._on_select()
check("P5 Set Selected with nothing selected keeps only the locked row", texts() == ["obj1"], texts())

# ---------------------------------------------------------------- P6 Add
cmds.select([objs[2], objs[3]])
tsl._on_add()
app.processEvents()
check("P6 Add appends after, locked row stays first and locked", texts() == ["obj1", "obj2", "obj3"] and
      tsl.locked_rows() == [0], texts())
check("P6 added rows have a box", all(lw.item(i).flags() & Qt.ItemIsUserCheckable for i in range(3)))

# ---------------------------------------------------------------- P7 잠금 풀기 = 예전 동작
lw.item(0).setCheckState(Qt.Unchecked)
check("P7 untick = unlocked, blank icon", not tsl.locked_rows() and
      lw.item(0).icon().cacheKey() == tsl._icons[(False, True)].cacheKey())
select_rows([0])
tsl._on_del()
check("P7 unlocked row is deleted again", texts() == ["obj2", "obj3"], texts())

# ---------------------------------------------------------------- P8 다중 체크 (공용 checkList: 고른 행 전부)
cmds.select(objs[:4])
tsl._on_select()
select_rows([0, 2, 3])
tsl.check_list.set_checked(tsl.check_list.visible_selected(), Qt.Checked)
check("P8 multi-check locks every selected row with the icon", tsl.locked_rows() == [0, 2, 3] and
      all(lw.item(r).icon().cacheKey() == tsl._icons[(True, True)].cacheKey() for r in (0, 2, 3)), tsl.locked_rows())
cmds.select(objs[5])
tsl._on_select()
check("P8 three locked + Set Selected", texts() == ["obj0", "obj5", "obj2", "obj3"], texts())

win.close()
app.processEvents()
for k in pm.DEFAULT_SETTINGS:
    cmds.optionVar(remove=mw.OPTVAR + k)
for k, v in saved_vars.items():
    (cmds.optionVar(sv=(mw.OPTVAR + k, v)) if isinstance(v, str) else
     cmds.optionVar(fv=(mw.OPTVAR + k, v)) if isinstance(v, float) else cmds.optionVar(iv=(mw.OPTVAR + k, v)))
_common.finish()
