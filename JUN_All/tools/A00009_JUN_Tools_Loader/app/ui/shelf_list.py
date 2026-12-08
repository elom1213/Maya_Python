# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - 셸프 체크 리스트 (제목 줄 + All 3 상태 체크박스 + 체크 리스트)
#
# 셸프 이름은 마야 노드가 아니라 JUN_mod_tsl_qt 대신 QListWidget + JUN_mod_checkList_qt_v01
# (Shift/Ctrl 다중 선택 행 위 체크 = 고른 행 전부, Space = 뒤집기) 를 쓴다. 계획서 3-4 · 7-1.
# 행 글자 = "이름   (정보)", 실제 이름은 UserRole 에.

from Framework.qt.qt import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QCheckBox,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    Qt,
    Signal,
)
from Framework.qt.MOD_checkList_qt_v01 import JUN_mod_checkList_qt_v01

NAME_ROLE = Qt.UserRole


class ShelfCheckList(QWidget):

    checksChanged = Signal()

    def __init__(self, title, parent=None):
        super(ShelfCheckList, self).__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        head = QHBoxLayout()
        self.lbl_title = QLabel(title)
        head.addWidget(self.lbl_title)
        head.addStretch(1)
        self.cb_all = QCheckBox("All")
        self.cb_all.setTristate(True)
        self.cb_all.setToolTip("Check or uncheck every row.")
        self.cb_all.clicked.connect(self._on_all_clicked)
        head.addWidget(self.cb_all)
        layout.addLayout(head)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(self.list_widget, stretch=1)
        self.check_behavior = JUN_mod_checkList_qt_v01(self.list_widget)
        self.list_widget.itemChanged.connect(self._on_item_changed)
        self._update_all()

    # ------------------------------------------------------------------ 채우기

    def set_rows(self, rows):
        """rows = [{"name", "info", "tooltip", "checked", "enabled"(선택)}]."""
        lw = self.list_widget
        lw.blockSignals(True)
        lw.clear()
        for r in rows:
            text = r["name"] + ("    ({0})".format(r["info"]) if r.get("info") not in (None, "") else "")
            item = QListWidgetItem(text)
            item.setData(NAME_ROLE, r["name"])
            flags = item.flags() | Qt.ItemIsUserCheckable
            if r.get("enabled") is False:
                flags &= ~Qt.ItemIsEnabled
            item.setFlags(flags)
            item.setCheckState(Qt.Checked if r.get("checked") else Qt.Unchecked)
            if r.get("tooltip"):
                item.setToolTip(r["tooltip"])
            lw.addItem(item)
        lw.blockSignals(False)
        self._update_all()

    def names(self):
        return [self.list_widget.item(i).data(NAME_ROLE) for i in range(self.list_widget.count())]

    def checked_names(self):
        lw = self.list_widget
        return [lw.item(i).data(NAME_ROLE) for i in range(lw.count())
                if lw.item(i).checkState() == Qt.Checked and lw.item(i).flags() & Qt.ItemIsEnabled]

    def set_checked_names(self, names):
        wanted = set(n.lower() for n in names)
        lw = self.list_widget
        lw.blockSignals(True)
        for i in range(lw.count()):
            item = lw.item(i)
            item.setCheckState(Qt.Checked if item.data(NAME_ROLE).lower() in wanted else Qt.Unchecked)
        lw.blockSignals(False)
        self._update_all()
        self.checksChanged.emit()

    def item_by_name(self, name):
        for i in range(self.list_widget.count()):
            if self.list_widget.item(i).data(NAME_ROLE) == name:
                return self.list_widget.item(i)
        return None

    # ------------------------------------------------------------------ All

    def _on_item_changed(self, _item):
        self._update_all()
        self.checksChanged.emit()

    def _update_all(self):
        lw = self.list_widget
        states = [lw.item(i).checkState() == Qt.Checked for i in range(lw.count())
                  if lw.item(i).flags() & Qt.ItemIsEnabled]
        self.cb_all.blockSignals(True)
        if states and all(states):
            self.cb_all.setCheckState(Qt.Checked)
        elif any(states):
            self.cb_all.setCheckState(Qt.PartiallyChecked)
        else:
            self.cb_all.setCheckState(Qt.Unchecked)
        self.cb_all.setEnabled(bool(states))
        self.cb_all.blockSignals(False)

    def _on_all_clicked(self, *_args):
        """일부 / 해제 -> 전부 체크, 전부 -> 전부 해제 (A00630 Show All 과 같은 규칙)."""
        lw = self.list_widget
        states = [lw.item(i).checkState() == Qt.Checked for i in range(lw.count())
                  if lw.item(i).flags() & Qt.ItemIsEnabled]
        target = Qt.Unchecked if states and all(states) else Qt.Checked
        lw.blockSignals(True)
        for i in range(lw.count()):
            if lw.item(i).flags() & Qt.ItemIsEnabled:
                lw.item(i).setCheckState(target)
        lw.blockSignals(False)
        self._update_all()
        self.checksChanged.emit()
