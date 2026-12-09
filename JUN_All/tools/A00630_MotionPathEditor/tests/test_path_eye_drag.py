# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.34 - Paths 리스트 : 눈 아이콘 · 잠금 박스를 누르는 동안 손이 조금 움직여도 범위가 골라지지 않는다 (2026-12-09)
#   증상(A00210 File Date 와 같은 원인): 행 a 를 고른 뒤 다른 행 r 의 눈 / 박스를 누르는 동안 마우스가 1~2px 움직이면
#   a ~ r 이 전부 골라지고, 눈 · 박스의 "고른 행 전부" 규칙 때문에 그 범위가 통째로 바뀐다.
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_path_eye_drag.py
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtCore import QEvent, QPoint, QPointF, Qt   # noqa: E402
from PySide2.QtGui import QMouseEvent   # noqa: E402
from PySide2.QtWidgets import QApplication, QStyle, QStyleOptionViewItem   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
from tools.A00630_MotionPathEditor.app.core import path_manager as pm   # noqa: E402
from tools.A00630_MotionPathEditor.app.ui import main_window as mw   # noqa: E402

N = 8
cmds.file(new=True, force=True)
objs = []
for i in range(N):
    o = cmds.polyCube(n="obj{0}".format(i))[0]
    cmds.setKeyframe(o, at="translateX", t=1, v=0)
    cmds.setKeyframe(o, at="translateX", t=10, v=i + 1)
    objs.append(o)
cmds.playbackOptions(minTime=1, maxTime=10)

saved_vars = {k: cmds.optionVar(q=mw.OPTVAR + k) for k in pm.DEFAULT_SETTINGS if cmds.optionVar(exists=mw.OPTVAR + k)}
win = mw.MainWindow()
win.log = lambda text: None
win.manager.log = win.log
tsl = win.tsl_paths
tsl.log_callback = win.log
win.resize(700, 900)
win.show()
app.processEvents()
lw = tsl.list_widget
vp = lw.viewport()
cmds.select(objs)
tsl._on_select()
app.processEvents()


def send(kind, pos, buttons):
    button = Qt.NoButton if kind == QEvent.MouseMove else Qt.LeftButton
    QApplication.sendEvent(vp, QMouseEvent(kind, QPointF(pos), button, buttons, Qt.NoModifier))


def click(pos, jitter=0, release_at=None):
    """누르고 (손이 조금 움직이고) 놓는다."""
    send(QEvent.MouseButtonPress, pos, Qt.LeftButton)
    if jitter:
        for d in (QPoint(jitter, 0), QPoint(jitter, 1), QPoint(0, 0)):
            send(QEvent.MouseMove, pos + d, Qt.LeftButton)
    send(QEvent.MouseButtonRelease, release_at or pos, Qt.NoButton)
    app.processEvents()


def text_pos(row):
    r = lw.visualItemRect(lw.item(row))
    return QPoint(r.right() - 6, r.center().y())


def eye_pos(row):
    return tsl.eye_rect(lw.item(row)).center()


def box_pos(row):
    opt = QStyleOptionViewItem()
    opt.initFrom(lw)
    opt.rect = lw.visualItemRect(lw.item(row))
    opt.features = QStyleOptionViewItem.HasCheckIndicator | QStyleOptionViewItem.HasDisplay
    return lw.style().subElementRect(QStyle.SE_ItemViewItemCheckIndicator, opt, lw).center()


def selected():
    return [i for i in range(lw.count()) if lw.item(i).isSelected()]


def hidden():
    return [i for i in range(lw.count()) if not tsl.is_shown(lw.item(i))]


def locked():
    return tsl.locked_rows()


check("setup: {0} rows, all shown, none locked".format(N), lw.count() == N and not hidden() and not locked())

# ---------------------------------------------------------------- D1 눈 : 0 행을 고른 뒤 6 행의 눈 (손이 움직임)
click(text_pos(0))
check("D1 row 0 selected", selected() == [0], selected())
click(eye_pos(6), jitter=2)
check("D1 eye of row 6 with a moving hand hides row 6 only", hidden() == [6], hidden())
check("D1 the selection is still row 0 (no drag selection 0..6)", selected() == [0], selected())
click(eye_pos(3), jitter=3)
check("D1 eye of row 3 next - only row 3 is added (not the rows in between)", hidden() == [3, 6] and selected() == [0],
      (hidden(), selected()))
click(eye_pos(6), jitter=2)
click(eye_pos(3), jitter=2)
check("D1 clicking them again shows them, nothing else changed", hidden() == [] and selected() == [0], (hidden(), selected()))

# ---------------------------------------------------------------- D2 잠금 박스 (공용 checkList) 도 같은 순서
click(box_pos(0))
check("D2 row 0 locked", locked() == [0], locked())
click(box_pos(5), jitter=2)
check("D2 box of row 5 with a moving hand locks row 5 only (not 0..5)", locked() == [0, 5], locked())
check("D2 the selection is still row 0", selected() == [0], selected())
click(box_pos(5), jitter=2)
click(box_pos(0))
check("D2 unlocked again", locked() == [], locked())

# ---------------------------------------------------------------- D3 "고른 행 전부" 규칙은 그대로
click(text_pos(2))
QApplication.sendEvent(vp, QMouseEvent(QEvent.MouseButtonPress, QPointF(text_pos(4)), Qt.LeftButton, Qt.LeftButton,
                                       Qt.ShiftModifier))
QApplication.sendEvent(vp, QMouseEvent(QEvent.MouseButtonRelease, QPointF(text_pos(4)), Qt.LeftButton, Qt.NoButton,
                                       Qt.ShiftModifier))
app.processEvents()
check("D3 Shift click selects rows 2..4", selected() == [2, 3, 4], selected())
click(eye_pos(3), jitter=2)
check("D3 eye on a selected row toggles every selected row", hidden() == [2, 3, 4] and selected() == [2, 3, 4],
      (hidden(), selected()))
click(eye_pos(3), jitter=2)
check("D3 and back", hidden() == [] and selected() == [2, 3, 4], (hidden(), selected()))

# ---------------------------------------------------------------- D4 행 글자 위 드래그 선택은 뷰가 그대로 한다
send(QEvent.MouseButtonPress, text_pos(5), Qt.LeftButton)
send(QEvent.MouseMove, text_pos(6), Qt.LeftButton)
send(QEvent.MouseMove, text_pos(7), Qt.LeftButton)
send(QEvent.MouseButtonRelease, text_pos(7), Qt.NoButton)
app.processEvents()
check("D4 drag selection on the row text still works", selected() == [5, 6, 7], selected())
check("D4 and changes no eye / lock", hidden() == [] and locked() == [])

# ---------------------------------------------------------------- D5 눈에서 누르고 다른 행에서 놓아도 선택은 그대로
click(text_pos(1))
click(eye_pos(6), jitter=2, release_at=text_pos(7))
check("D5 press on an eye, release on another row - selection unchanged", selected() == [1], selected())
check("D5 the eye that was pressed toggled once", hidden() == [6], hidden())
send(QEvent.MouseMove, text_pos(3), Qt.NoButton)
check("D5 a plain move afterwards is not held back", not getattr(tsl, "_eye_pressed", False))
click(text_pos(4))
check("D5 a normal click right after still selects", selected() == [4], selected())

win.close()
app.processEvents()
for k in pm.DEFAULT_SETTINGS:
    cmds.optionVar(remove=mw.OPTVAR + k)
for k, v in saved_vars.items():
    (cmds.optionVar(sv=(mw.OPTVAR + k, v)) if isinstance(v, str) else
     cmds.optionVar(fv=(mw.OPTVAR + k, v)) if isinstance(v, float) else cmds.optionVar(iv=(mw.OPTVAR + k, v)))
_common.finish()
