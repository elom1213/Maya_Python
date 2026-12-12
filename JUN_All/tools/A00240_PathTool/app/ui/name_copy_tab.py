# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-13
# A00240_PathTool - "Copy Names" tab (Qt, standalone, v01.41)
#
# 트리에서 **체크한 폴더들의 이름**으로 목적지에 **빈 폴더**를 만든다(파일은 복사하지 않는다).
# 이름은 A00330_NamingTool Quick Rename 처럼 바꿀 수 있다 - Replace -> Trim(앞 / 뒤 n 글자) -> Insert 순서.
#
#   좌 : 공용 `JUN_mod_fileTree_qt_v01(checkable_folders=True)` - Junction 의 Tree... 팝업과 같은 트리.
#        처음 보일 때 경로 칸이 비면 Tree 탭의 경로로 시작한다.
#   우 : 미리보기 표(Source | New folder | Status) - 넣은 글자는 초록으로 칠한다(A00330 Insert 와 같은 모양).
#   아래 : Rules(Replace · Trim · Insert) · Destination · Keep hierarchy · Create Folders · 로그
#
# 로직은 core/name_copy.py (UI 비의존). 디스크는 **Create Folders 를 눌러야** 바뀐다.

import html
import os

from Framework.qt.qt import (
    Qt,
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QAbstractItemView,
    QHeaderView,
    QFileDialog,
    QMessageBox,
    QColor,
    QBrush,
)
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_fileTree_qt_v01 import JUN_mod_fileTree_qt_v01
from Framework.core import log_levels
from Framework.themes.theme_manager import ThemeManager

from ..core import name_copy
from ..core import path_opener


POSITION_TIP = (
    "Where the Insert text goes, counted in characters of the name\n"
    "(after Replace and Trim).\n"
    "  0 = front, 3 = after the 3rd character\n"
    " -1 = end,  -4 = before the last 3 characters\n"
    "e.g. 'arm_jnt' + 'X' :  0 -> Xarm_jnt,  3 -> armX_jnt,  -1 -> arm_jntX\n"
    "A position past the name puts the text at the end (or the front).")


def _color(level):
    return log_levels.color(level, ThemeManager.is_dark_theme()) or "#ffffff"


class NameCopyTab(QWidget):

    COL_SOURCE, COL_NEW, COL_STATUS = range(3)

    def __init__(self, parent=None, tree_path_getter=None):
        """tree_path_getter : Tree 탭의 현재 경로를 돌려주는 함수 - 처음 보일 때 트리의 첫 경로로 쓴다."""
        super().__init__(parent)
        self._tree_path_getter = tree_path_getter
        self._seeded = False
        self._last_dir = os.path.expanduser("~")
        self._build_ui()
        self._refresh()

    # ================================================================ build

    def _build_ui(self):
        root = QVBoxLayout(self)

        # ---- 좌: 체크 트리 / 우: 미리보기 ----
        self.tree = JUN_mod_fileTree_qt_v01(
            checkable_folders=True, tree_hint_height=260, zoom_key="A00240_PathTool/name_copy")
        # 폴더 이름만 쓰므로 파일은 기본으로 감춘다(필요하면 Show files 로 켤 수 있다).
        self.tree.chk_show_files.setChecked(False)
        self.tree.checksChanged.connect(self._refresh)

        preview = QWidget()
        pv = QVBoxLayout(preview)
        pv.setContentsMargins(2, 2, 2, 2)
        head = QHBoxLayout()
        lbl = QLabel("Preview")
        font = lbl.font()
        font.setBold(True)
        lbl.setFont(font)
        head.addWidget(lbl)
        head.addStretch(1)
        self.lbl_checked = QLabel("")
        head.addWidget(self.lbl_checked)
        btn_clear = QPushButton("Clear Checks")
        btn_clear.setToolTip("Uncheck every folder in the tree.")
        btn_clear.clicked.connect(self.tree.clear_checks)
        head.addWidget(btn_clear)
        pv.addLayout(head)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Source", "New folder", "Status"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(self.COL_SOURCE, QHeaderView.Interactive)
        hdr.setSectionResizeMode(self.COL_NEW, QHeaderView.Stretch)
        hdr.setSectionResizeMode(self.COL_STATUS, QHeaderView.ResizeToContents)
        self.table.setToolTip(
            "What 'Create Folders' will make. Only 'ready' rows are created.\n"
            "Inserted text is shown in green. Double-click a row: open its source folder.")
        self.table.itemDoubleClicked.connect(self._on_row_double_clicked)
        pv.addWidget(self.table, 1)

        # v01.42 : 트리 폭이 위쪽 컨트롤 줄의 최소 폭에서 멈추지 않게 한다 (사용자 요청).
        #   QSplitter 는 위젯의 minimumSizeHint 아래로 줄이지 않는다 - 최소 폭을 명시로 1 로 걸면 그 값을 따르고,
        #   그보다 좁아지면 트리 내용은 제 최소 폭으로 그려진 채 오른쪽부터 잘린다(= Preview 가 덮는다).
        #   0 은 "지정 안 함" 으로 읽혀 minimumSizeHint 로 돌아가므로 1. 접혀 사라지지 않게 collapsible 은 끈다.
        self.tree.setMinimumWidth(1)
        self.split = QSplitter(Qt.Horizontal)
        self.split.addWidget(self.tree)
        self.split.addWidget(preview)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 1)
        self.split.setChildrenCollapsible(False)
        root.addWidget(self.split, stretch=1)

        # ---- Rules ----
        rules = QGroupBox("Rules  (applied in order: Replace -> Trim -> Insert)")
        grid = QGridLayout(rules)

        grid.addWidget(QLabel("Replace"), 0, 0)
        self.le_search = QLineEdit()
        self.le_search.setPlaceholderText("search")
        self.le_search.setToolTip("Every occurrence of this text in the folder name is replaced\n"
                                  "(plain text, not a regular expression).")
        grid.addWidget(self.le_search, 0, 1)
        grid.addWidget(QLabel("->"), 0, 2)
        self.le_replace = QLineEdit()
        self.le_replace.setPlaceholderText("replace with (empty = delete)")
        grid.addWidget(self.le_replace, 0, 3)
        self.chk_case = QCheckBox("Match case")
        self.chk_case.setChecked(True)
        grid.addWidget(self.chk_case, 0, 4)

        grid.addWidget(QLabel("Trim"), 1, 0)
        trim_row = QHBoxLayout()
        self.sb_trim_front = QSpinBox()
        self.sb_trim_front.setRange(0, 255)
        self.sb_trim_front.setPrefix("Front ")
        self.sb_trim_front.setToolTip("Delete this many characters from the start of the name.")
        trim_row.addWidget(self.sb_trim_front)
        btn_front = QPushButton("-1 Front")
        btn_front.setToolTip("Delete one more character from the front.")
        btn_front.clicked.connect(lambda: self.sb_trim_front.stepUp())
        trim_row.addWidget(btn_front)
        trim_row.addSpacing(12)
        btn_rear = QPushButton("-1 Rear")
        btn_rear.setToolTip("Delete one more character from the end.")
        btn_rear.clicked.connect(lambda: self.sb_trim_rear.stepUp())
        trim_row.addWidget(btn_rear)
        self.sb_trim_rear = QSpinBox()
        self.sb_trim_rear.setRange(0, 255)
        self.sb_trim_rear.setPrefix("Rear ")
        self.sb_trim_rear.setToolTip("Delete this many characters from the end of the name.")
        trim_row.addWidget(self.sb_trim_rear)
        trim_row.addStretch(1)
        grid.addLayout(trim_row, 1, 1, 1, 4)

        grid.addWidget(QLabel("Insert"), 2, 0)
        self.le_insert = QLineEdit()
        self.le_insert.setPlaceholderText("text to insert")
        grid.addWidget(self.le_insert, 2, 1)
        grid.addWidget(QLabel("at"), 2, 2)
        pos_row = QHBoxLayout()
        self.sb_position = QSpinBox()
        self.sb_position.setRange(-999, 999)
        self.sb_position.setValue(0)
        self.sb_position.setFixedWidth(78)
        self.sb_position.setToolTip(POSITION_TIP)
        pos_row.addWidget(self.sb_position)
        self.lbl_position = QLabel("")
        self.lbl_position.setToolTip(POSITION_TIP)
        pos_row.addWidget(self.lbl_position, 1)
        grid.addLayout(pos_row, 2, 3)
        btn_reset = QPushButton("Reset Rules")
        btn_reset.setToolTip("Clear every rule - the folders keep their original names.")
        btn_reset.clicked.connect(self.reset_rules)
        grid.addWidget(btn_reset, 2, 4)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        root.addWidget(rules)

        # ---- Destination ----
        dest = QGroupBox("Destination")
        d = QHBoxLayout(dest)
        self.le_dest = QLineEdit()
        self.le_dest.setPlaceholderText("Folder to create the new (empty) folders in")
        self.le_dest.setToolTip("The new folders are created here. A missing folder is created too.")
        d.addWidget(self.le_dest, 1)
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._on_browse_dest)
        d.addWidget(btn_browse)
        btn_paste = QPushButton("Paste")
        btn_paste.setToolTip("Use the path on the clipboard.")
        btn_paste.clicked.connect(self._on_paste_dest)
        d.addWidget(btn_paste)
        btn_open = QPushButton("Open")
        btn_open.setToolTip("Open the destination folder in File Explorer.")
        btn_open.clicked.connect(self._on_open_dest)
        d.addWidget(btn_open)
        root.addWidget(dest)

        # ---- 실행 행 ----
        run_row = QHBoxLayout()
        self.chk_hierarchy = QCheckBox("Keep hierarchy")
        self.chk_hierarchy.setToolTip(
            "Off : every checked folder is created directly in the destination.\n"
            "On  : checked folders keep their places relative to each other - a checked\n"
            "      folder inside another checked folder is created inside its (renamed)\n"
            "      copy. Unchecked folders in between are created with their original names.")
        run_row.addWidget(self.chk_hierarchy)
        self.lbl_summary = QLabel("")
        run_row.addWidget(self.lbl_summary, 1)
        self.btn_create = QPushButton("Create Folders")
        self.btn_create.setMinimumHeight(32)
        self.btn_create.setToolTip(
            "Create an empty folder for every 'ready' row. Files are not copied.\n"
            "Folders that already exist are left untouched.")
        self.btn_create.clicked.connect(self.on_create)
        run_row.addWidget(self.btn_create)
        root.addLayout(run_row)

        self.log_widget = JUN_mod_log_qt_v01(
            window_title="Path Tool - Copy Names Log",
            object_name="JUN_A00240_PathTool_name_copy_log_window")
        self.log_widget.setMaximumHeight(110)
        root.addWidget(self.log_widget)

        # 규칙 · 목적지가 바뀌면 미리보기를 다시 만든다
        for le in (self.le_search, self.le_replace, self.le_insert, self.le_dest):
            le.textChanged.connect(self._refresh)
        for sb in (self.sb_trim_front, self.sb_trim_rear, self.sb_position):
            sb.valueChanged.connect(self._refresh)
        for chk in (self.chk_case, self.chk_hierarchy):
            chk.toggled.connect(self._refresh)

    # ================================================================ events

    def showEvent(self, event):
        super().showEvent(event)
        # 처음 보일 때 트리 경로가 비면 Tree 탭의 경로로 시작한다 (Junction Tree... 팝업과 같은 규칙)
        if self._seeded:
            return
        self._seeded = True
        if not self.tree.ipf_path.text().strip() and callable(self._tree_path_getter):
            start = (self._tree_path_getter() or "").strip()
            if start and os.path.isdir(start):
                self.tree.ipf_path.setText(start)
                self.tree.on_build()

    def _log(self, message):
        self.log_widget.log(message)

    # ================================================================ rules

    def rules(self):
        return {
            "search": self.le_search.text(),
            "replace": self.le_replace.text(),
            "case_sensitive": self.chk_case.isChecked(),
            "trim_front": self.sb_trim_front.value(),
            "trim_rear": self.sb_trim_rear.value(),
            "insert_text": self.le_insert.text(),
            "insert_pos": self.sb_position.value(),
        }

    def reset_rules(self):
        widgets = (self.le_search, self.le_replace, self.le_insert,
                   self.sb_trim_front, self.sb_trim_rear, self.sb_position, self.chk_case)
        for w in widgets:
            w.blockSignals(True)
        self.le_search.clear()
        self.le_replace.clear()
        self.le_insert.clear()
        self.sb_trim_front.setValue(0)
        self.sb_trim_rear.setValue(0)
        self.sb_position.setValue(0)
        self.chk_case.setChecked(True)
        for w in widgets:
            w.blockSignals(False)
        self._refresh()

    @staticmethod
    def _position_hint(position):
        if position == 0:
            return "front"
        if position == -1:
            return "end"
        if position > 0:
            return "after the first {0} character(s)".format(position)
        return "before the last {0} character(s)".format(-position - 1)

    # ================================================================ preview

    def _plan(self):
        return name_copy.plan(self.tree.checked_paths(), self.le_dest.text(), self.rules(),
                              keep_hierarchy=self.chk_hierarchy.isChecked())

    def _refresh(self, *_args):
        if not hasattr(self, "log_widget"):
            return      # 빌드 중
        self.lbl_position.setText(self._position_hint(self.sb_position.value()))

        rows = self._plan()
        self.lbl_checked.setText("Checked: {0}".format(len(rows)))
        ok_color = _color("OK")
        colors = {
            name_copy.READY: ok_color,
            name_copy.EXISTS: _color("SKIP"),
            name_copy.DUPLICATE: _color("WARN"),
        }
        bad_color = _color("ERROR")

        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            src = QTableWidgetItem(row["name"] or row["source"])
            src.setToolTip(row["source"])
            self.table.setItem(r, self.COL_SOURCE, src)

            status = row["status"] if not row["note"] else "{0} - {1}".format(row["status"], row["note"])
            st = QTableWidgetItem(status)
            st.setToolTip(status)
            st.setForeground(QBrush(QColor(colors.get(row["status"], bad_color))))
            self.table.setItem(r, self.COL_STATUS, st)

            self._set_new_cell(r, row, ok_color)

        ready = sum(1 for row in rows if row["status"] == name_copy.READY)
        self.lbl_summary.setText(
            "{0} ready / {1} folder(s)".format(ready, len(rows)) if rows
            else "Check folders in the tree.")
        self.btn_create.setEnabled(ready > 0)

    def _set_new_cell(self, r, row, insert_color):
        """New folder 칸 - 넣은 글자만 초록으로 (A00330 Insert 미리보기와 같은 방식: 칸 위에 리치 텍스트 라벨)."""
        self.table.removeCellWidget(r, self.COL_NEW)
        name = row["new_name"]
        tip = row["target"] or name
        if row["target"] and self.chk_hierarchy.isChecked():
            # 구조 유지면 목적지 아래 상대 경로를 보여 준다(어느 폴더 안에 생기는지)
            dest = os.path.normpath(self.le_dest.text().strip().strip('"'))
            shown = os.path.relpath(row["target"], dest)
            prefix = shown[:len(shown) - len(name)] if shown.endswith(name) else ""
        else:
            prefix = ""
        item = QTableWidgetItem("")
        item.setToolTip(tip)
        self.table.setItem(r, self.COL_NEW, item)
        if not name:
            return
        start, end = row["insert_span"] or (0, 0)
        text = "{0}{1}<span style='color:{4};'>{2}</span>{3}".format(
            html.escape(prefix), html.escape(name[:start]), html.escape(name[start:end]),
            html.escape(name[end:]), insert_color)
        label = QLabel(text)
        label.setTextFormat(Qt.RichText)
        label.setContentsMargins(3, 0, 3, 0)
        label.setAttribute(Qt.WA_TransparentForMouseEvents)
        label.setToolTip(tip)
        self.table.setCellWidget(r, self.COL_NEW, label)

    def _on_row_double_clicked(self, item):
        rows = self._plan()
        if 0 <= item.row() < len(rows):
            self._reveal(rows[item.row()]["source"])

    # ================================================================ destination

    def _on_browse_dest(self):
        start = self.le_dest.text().strip() or self._last_dir
        path = QFileDialog.getExistingDirectory(self, "Select Destination Folder", start)
        if path:
            path = os.path.normpath(path)
            self._last_dir = path
            self.le_dest.setText(path)

    def _on_paste_dest(self):
        clipboard = QApplication.clipboard()
        text = (clipboard.text() if clipboard is not None else "") or ""
        lines = [l.strip().strip('"') for l in text.splitlines() if l.strip()]
        if not lines:
            self._log("[WARN] Clipboard is empty.")
            return
        self.le_dest.setText(os.path.normpath(lines[0]))

    def _on_open_dest(self):
        path = self.le_dest.text().strip().strip('"')
        if not path or not os.path.isdir(path):
            self._log("[WARN] The destination folder does not exist yet.")
            return
        self._reveal(path)

    def _reveal(self, path):
        try:
            path_opener.open_path(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Copy Names", "Could not open path:\n{0}".format(exc))

    # ================================================================ create

    def on_create(self):
        # 미리보기 뒤에 디스크가 바뀌었을 수 있으니 누르는 순간 다시 계산한다
        rows = self._plan()
        if not rows:
            self._log("[WARN] Check one or more folders in the tree first.")
            return
        counts = name_copy.summarize(rows)
        if not counts.get(name_copy.READY):
            self._log("[WARN] Nothing to create ({0}).".format(
                ", ".join("{0} {1}".format(v, k) for k, v in sorted(counts.items()))))
            return

        results = name_copy.create_folders(rows)
        made = 0
        for target, ok, message in results:
            if ok:
                made += 1
                self._log("[OK] {0}".format(target))
            else:
                self._log("[ERROR] {0} - {1}".format(target, message))
        skipped = {k: v for k, v in counts.items() if k != name_copy.READY}
        if skipped:
            self._log("[SKIP] {0}".format(
                ", ".join("{0} {1}".format(v, k) for k, v in sorted(skipped.items()))))
        self._log("[INFO] Created {0} of {1} folder(s) in {2}".format(
            made, len(results), os.path.normpath(self.le_dest.text().strip().strip('"'))))
        self._refresh()
