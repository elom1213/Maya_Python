# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.33 - Paths 리스트 눈 아이콘 · Show All (사용자 요청 2026-12-07)
#   행마다 눈 = 그 오브젝트의 경로를 뷰포트에 그릴지. 숨긴 경로는 그리지도 고르지도 않는다(캐시는 그대로).
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_path_eye.py
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtCore import QEvent, QPoint, QPointF, Qt   # noqa: E402
from PySide2.QtGui import QMouseEvent   # noqa: E402
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import draw_bridge   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_manager as pm   # noqa: E402
from tools.A00630_MotionPathEditor.app.ui import main_window as mw   # noqa: E402

cmds.file(new=True, force=True)
objs = []
for i in range(4):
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
man = win.manager
uuid = {o: cmds.ls(o, uuid=True)[0] for o in objs}


def drawn(o):
    """그리기 데이터가 비어 있지 않으면 그려진다."""
    return bool(draw_bridge.DATA.get(uuid[o]))


def texts():
    return [lw.item(i).text() for i in range(lw.count())]


def click(item, where="eye", dbl=False):
    """뷰포트에 실제 마우스 누름을 보낸다."""
    r = tsl.eye_rect(item) if where == "eye" else lw.visualItemRect(item)
    pos = r.center() if where == "eye" else QPoint(r.right() - 4, r.center().y())
    kind = QEvent.MouseButtonDblClick if dbl else QEvent.MouseButtonPress
    ev = QMouseEvent(kind, QPointF(pos), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
    QApplication.sendEvent(lw.viewport(), ev)
    rel = QMouseEvent(QEvent.MouseButtonRelease, QPointF(pos), Qt.LeftButton, Qt.NoButton, Qt.NoModifier)
    QApplication.sendEvent(lw.viewport(), rel)
    app.processEvents()


cmds.select(objs[:3])
tsl._on_select()
app.processEvents()
check("setup: 3 paths, all drawn", len(man.caches) == 3 and all(drawn(o) for o in objs[:3]))
check("setup: every row shows an open eye, Show All ticked",
      all(lw.item(i).icon().cacheKey() == tsl._icons[(False, True)].cacheKey() for i in range(3)) and
      tsl.cb_show_all.checkState() == Qt.Checked)
check("setup: Show All sits in the title row of the list", tsl._header_layout() is not None and
      tsl._header_layout().indexOf(tsl.cb_show_all) == 1)
r_eye = tsl.eye_rect(lw.item(0))
r_row = lw.visualItemRect(lw.item(0))
check("E0 eye rect is inside the row, right of the box", r_eye.isValid() and r_row.contains(r_eye) and
      r_eye.left() > r_row.left() + 4, (r_eye, r_row))

# ---------------------------------------------------------------- E1 눈 클릭 = 그 경로만 숨김
lw.clearSelection()
click(lw.item(1))
check("E1 click on the eye hides that path only", not drawn("obj1") and drawn("obj0") and drawn("obj2"))
check("E1 manager knows it, cache kept (no re-bake to show it again)", man.hidden_keys == {uuid["obj1"]} and
      uuid["obj1"] in man.caches)
check("E1 closed-eye icon + Show All half ticked",
      lw.item(1).icon().cacheKey() == tsl._icons[(False, False)].cacheKey() and
      tsl.cb_show_all.checkState() == Qt.PartiallyChecked)
check("E1 eye click does not select the row", not lw.selectedItems())
check("E1 lock box untouched", tsl.locked_rows() == [])
check("E1 log line", any("hidden: obj1" in t for t in logs), logs[-2:])

# ---------------------------------------------------------------- E2 숨긴 경로는 고를 수 없다
picks = {c.key for c, _k in man.pickable()} | {c.key for c, _k in man.pickable_frames()}
man.set_view(list(man.caches), False)               # 창의 새 경로 기본 = View(고를 수 없음) -> Edit 로 바꿔서 본다
picks = {c.key for c, _k in man.pickable()} | {c.key for c, _k in man.pickable_frames()}
check("E2 hidden path has no pickable keys / frame points", uuid["obj1"] not in picks and uuid["obj0"] in picks,
      [c.is_view for c in man.cache_list()])
man.select([(man.caches[uuid["obj1"]], man.caches[uuid["obj1"]].keys[0])])
man.set_hidden([uuid["obj1"]], True)
check("E2 hiding drops that path's selected points", not man.selection.get(uuid["obj1"]))

# ---------------------------------------------------------------- E3 다시 클릭 = 보임, 더블클릭은 아무것도
click(lw.item(1))
check("E3 second click shows it again", drawn("obj1") and not man.hidden_keys and
      tsl.cb_show_all.checkState() == Qt.Checked)
click(lw.item(1), dbl=True)
check("E3 double click on the eye does not toggle twice", drawn("obj1"))
click(lw.item(2), where="text")
check("E3 click on the name only selects (no toggle)", drawn("obj2") and lw.item(2).isSelected())

# ---------------------------------------------------------------- E4 고른 행 위의 눈 = 고른 행 전부
lw.clearSelection()
lw.item(0).setSelected(True)
lw.item(2).setSelected(True)
click(lw.item(0))
check("E4 eye on a selected row hides every selected row", not drawn("obj0") and not drawn("obj2") and drawn("obj1"))
check("E4 selection kept", sorted(tsl.selected_rows()) == [0, 2])

# ---------------------------------------------------------------- E5 Show All
tsl.cb_show_all.click()
app.processEvents()
check("E5 Show All on a half state shows every path", all(drawn(o) for o in objs[:3]) and
      tsl.cb_show_all.checkState() == Qt.Checked)
tsl.cb_show_all.click()
app.processEvents()
check("E5 Show All again hides every path", not any(drawn(o) for o in objs[:3]) and
      tsl.cb_show_all.checkState() == Qt.Unchecked and len(man.hidden_keys) == 3)
tsl.cb_show_all.click()
app.processEvents()
check("E5 and back", all(drawn(o) for o in objs[:3]))

# ---------------------------------------------------------------- E6 숨김은 UUID 로 기억 (리스트 바꿔도)
tsl.set_rows_shown([0], False)                      # obj0 숨김
lw.clearSelection()
lw.item(0).setSelected(True)
tsl._on_del()                                       # obj0 줄을 빼고
app.processEvents()
cmds.select(objs[0])
tsl._on_add()                                       # 다시 넣으면
app.processEvents()
app.processEvents()
row0 = texts().index("obj0")
check("E6 re-added row remembers the hidden eye", not tsl.is_shown(lw.item(row0)) and not drawn("obj0") and
      lw.item(row0).icon().cacheKey() == tsl._icons[(False, False)].cacheKey(), texts())
lw.clearSelection()
lw.item(row0).setSelected(True)
tsl._on_up()
app.processEvents()
row0 = texts().index("obj0")
check("E6 Up keeps the eye state", not tsl.is_shown(lw.item(row0)) and
      lw.item(row0).icon().cacheKey() == tsl._icons[(False, False)].cacheKey())
check("E6 Show All half while one is hidden", tsl.cb_show_all.checkState() == Qt.PartiallyChecked)

# ---------------------------------------------------------------- E7 잠금 + 눈 함께
r = texts().index("obj1")
lw.item(r).setCheckState(Qt.Checked)
app.processEvents()
check("E7 locked + shown icon", lw.item(r).icon().cacheKey() == tsl._icons[(True, True)].cacheKey())
tsl.set_rows_shown([r], False)
check("E7 locked + hidden icon, still locked", lw.item(r).icon().cacheKey() == tsl._icons[(True, False)].cacheKey() and
      r in tsl.locked_rows())

# ---------------------------------------------------------------- E8 Show: Ghosts only 와 같이 / 기즈모 주인
tsl.cb_show_all.click()                              # 반쯤 -> 전부 보이기
app.processEvents()
first = man.cache_list()[0].key
man.set_hidden([first], True)
man.gizmo_on = True
man.select([(man.caches[man.cache_list()[1].key], man.cache_list()[1].keys[0])])
check("E8 gizmo is owned by a shown path (hidden draw node draws nothing)",
      draw_bridge.GIZMO.get("owner") in (None, man.shown_caches()[0].key) and
      draw_bridge.GIZMO.get("owner") != first, draw_bridge.GIZMO.get("owner"))
man.gizmo_on = False
man.set_hidden([first], False)
man.settings["show"] = pm.SHOW_GHOSTS
man.redraw()
check("E8 Ghosts only still hides everything", not any(drawn(o) for o in objs[:3]))
man.settings["show"] = pm.SHOW_BOTH if hasattr(pm, "SHOW_BOTH") else pm.DEFAULT_SETTINGS["show"]
man.redraw()
check("E8 back to paths: hidden set empty -> all drawn", all(drawn(o) for o in objs[:3]))

win.close()
app.processEvents()
for k in pm.DEFAULT_SETTINGS:
    cmds.optionVar(remove=mw.OPTVAR + k)
for k, v in saved_vars.items():
    (cmds.optionVar(sv=(mw.OPTVAR + k, v)) if isinstance(v, str) else
     cmds.optionVar(fv=(mw.OPTVAR + k, v)) if isinstance(v, float) else cmds.optionVar(iv=(mw.OPTVAR + k, v)))
_common.finish()
