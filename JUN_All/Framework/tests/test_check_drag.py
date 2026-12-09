# -*- coding: utf-8 -*-
# Framework - 공용 다중 체크(checkTree / checkList) : 체크박스를 누르는 동안 손이 조금 움직여도 범위가 체크되지 않는다 (2026-12-09)
#   python test_check_drag.py        (오프스크린 PySide6)
#
# 증상(A00210 File Date 에서 보고): 행 a 를 고르고 체크한 뒤 다른 행 r 의 체크박스를 누르면 **가끔** a ~ r 이 전부 체크된다.
# 원인: 체크박스 위 누르기는 eventFilter 가 먹는데 이동은 뷰로 넘어갔다 -> 뷰는 지난번 누른 자리(a)부터 드래그 선택 ->
#       놓을 때 "고른 행 전부" 규칙이 그 범위를 체크. 누르는 동안 1px 만 움직여도 생긴다.
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, JUN_ALL)
from Framework.qt.qt import *  # noqa: E402,F401,F403
try:
    from PySide6.QtTest import QTest  # noqa: E402
except ImportError:
    from PySide2.QtTest import QTest  # noqa: E402

app = QApplication.instance() or QApplication([])
from Framework.qt.MOD_checkTree_qt_v01 import JUN_mod_checkTree_qt_v01  # noqa: E402
from Framework.qt.MOD_checkList_qt_v01 import JUN_mod_checkList_qt_v01  # noqa: E402

R = []
NAMES = [chr(c) for c in range(ord("a"), ord("r") + 1)]        # a ... r


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if str(extra) else ""))


def indicator_center(view, rect):
    opt = QStyleOptionViewItem()
    opt.initFrom(view)
    opt.rect = rect
    opt.features = QStyleOptionViewItem.HasCheckIndicator | QStyleOptionViewItem.HasDisplay
    return view.style().subElementRect(QStyle.SE_ItemViewItemCheckIndicator, opt, view).center()


def make_tree():
    tw = QTreeWidget()
    tw.setHeaderHidden(True)
    items = {}
    for n in NAMES:
        it = QTreeWidgetItem([n + ".fbx"])
        it.setCheckState(0, Qt.Unchecked)
        tw.addTopLevelItem(it)
        items[n] = it
    beh = JUN_mod_checkTree_qt_v01(tw)
    return tw, items, beh, (lambda it: tw.visualItemRect(it)), (lambda it: it.checkState(0) == Qt.Checked)


def make_list():
    lw = QListWidget()
    items = {}
    for n in NAMES:
        it = QListWidgetItem(n + ".fbx")
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
        it.setCheckState(Qt.Unchecked)
        lw.addItem(it)
        items[n] = it
    beh = JUN_mod_checkList_qt_v01(lw)
    return lw, items, beh, (lambda it: lw.visualItemRect(it)), (lambda it: it.checkState() == Qt.Checked)


def run(label, factory):
    view, items, beh, rect_of, is_on = factory()
    view.resize(400, 900)
    view.show()
    app.processEvents()
    vp = view.viewport()
    checked = lambda: [n for n in NAMES if is_on(items[n])]            # noqa: E731
    selected = lambda: [n for n in NAMES if items[n].isSelected()]     # noqa: E731
    box = lambda n: indicator_center(view, rect_of(items[n]))          # noqa: E731
    text = lambda n: QPoint(rect_of(items[n]).left() + 60, rect_of(items[n]).center().y())  # noqa: E731

    def click_box(n, jitter=0):
        p = box(n)
        QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, p)
        if jitter:                                   # 누르고 있는 동안 손이 조금 움직인다
            QTest.mouseMove(vp, p + QPoint(jitter, 0))
            QTest.mouseMove(vp, p + QPoint(jitter, 1))
            QTest.mouseMove(vp, p)
        QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, p)
        app.processEvents()

    # ---- 보고된 순서 : a 를 고르고 체크 -> r 체크 (손이 움직임)
    QTest.mouseClick(vp, Qt.LeftButton, Qt.NoModifier, text("a"))
    click_box("a")
    check(label + ": a selected and checked", checked() == ["a"] and selected() == ["a"], (checked(), selected()))
    click_box("r", jitter=2)
    check(label + ": checking r with a moving hand checks r only (not a..r)", checked() == ["a", "r"], checked())
    check(label + ": the selection is still just a (no drag selection)", selected() == ["a"], selected())
    click_box("h", jitter=3)
    check(label + ": again on h - only h is added", checked() == ["a", "h", "r"] and selected() == ["a"],
          (checked(), selected()))
    click_box("r", jitter=2)
    check(label + ": unchecking r with a moving hand unchecks r only", checked() == ["a", "h"], checked())

    # ---- 고른 행 전부 규칙은 그대로 : Shift 로 c ~ f 를 고르고 체크박스 하나
    QTest.mouseClick(vp, Qt.LeftButton, Qt.NoModifier, text("c"))
    QTest.mouseClick(vp, Qt.LeftButton, Qt.ShiftModifier, text("f"))
    check(label + ": Shift click selects c..f", selected() == ["c", "d", "e", "f"], selected())
    click_box("d", jitter=2)
    check(label + ": one check box of the selection checks all selected rows",
          checked() == ["a", "c", "d", "e", "f", "h"] and selected() == ["c", "d", "e", "f"], (checked(), selected()))

    # ---- 누르지 않은 채의 이동 · 체크박스 밖 드래그 선택은 뷰가 그대로 한다
    QTest.mouseMove(vp, text("k"))
    check(label + ": a plain move is not eaten (no press held)", beh._pressed is None)
    QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, text("j"))
    QTest.mouseMove(vp, text("k"))
    QTest.mouseMove(vp, text("l"))
    QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, text("l"))
    app.processEvents()
    check(label + ": drag selection on the row text still works", selected() == ["j", "k", "l"], selected())
    check(label + ": drag selection does not change any check", checked() == ["a", "c", "d", "e", "f", "h"], checked())

    # ---- 체크박스에서 누르고 밖에서 놓으면 아무 일도 없다
    p = box("p")
    QTest.mousePress(vp, Qt.LeftButton, Qt.NoModifier, p)
    QTest.mouseMove(vp, text("q"))
    QTest.mouseRelease(vp, Qt.LeftButton, Qt.NoModifier, text("q"))
    app.processEvents()
    check(label + ": press on a check box, release elsewhere - nothing changes",
          checked() == ["a", "c", "d", "e", "f", "h"] and selected() == ["j", "k", "l"] and beh._pressed is None,
          (checked(), selected()))
    view.close()


run("tree", make_tree)
run("list", make_list)

print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
sys.exit(0 if all(R) else 1)
