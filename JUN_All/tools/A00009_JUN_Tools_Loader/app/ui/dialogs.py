# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - 다이얼로그 (계획서 7-3 · 7-5 · 7-6). 문구는 영어.

from Framework.qt.qt import (
    QDialog,
    QDialogButtonBox,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QMessageBox,
    QInputDialog,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
)

ANSWER_YES = "yes"
ANSWER_NO = "no"


def _exec(dlg):
    run = getattr(dlg, "exec_", None) or getattr(dlg, "exec")
    return run()


def ask_text(parent, title, label, default=""):
    """(ok, text)."""
    text, ok = QInputDialog.getText(parent, title, label, QLineEdit.Normal, default)
    return bool(ok), (text or "").strip()


def ask_confirm(parent, title, message, yes_label, no_label="Cancel"):
    """yes_label 버튼을 누르면 True. Enter 기본 = 취소."""
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(message)
    box.setIcon(QMessageBox.Question)
    yes = box.addButton(yes_label, QMessageBox.AcceptRole)
    no = box.addButton(no_label, QMessageBox.RejectRole)
    box.setDefaultButton(no)
    box.setEscapeButton(no)
    _exec(box)
    return box.clickedButton() is yes


def ask_shelf_action(parent, step, show_apply_all):
    """덮어쓰기 / 생성 확인 (R8 · R9). 반환 (accepted: bool, apply_to_remaining: bool).
    Cancel = 이 셸프만 건너뜀, Esc / 닫기 = Cancel, Enter 기본 = Cancel."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Question)
    if step["action"] == "overwrite":
        box.setWindowTitle("Overwrite Shelf")
        cur = step.get("current")
        tail = "\n(Its current {0} button(s) will be replaced.)".format(cur) if cur is not None else ""
        box.setText("Shelf '{0}' already exists in Maya.\nOverwrite it with the profile's {1} button(s)?{2}".format(
            step["name"], step.get("buttons", 0), tail))
        yes = box.addButton("Overwrite", QMessageBox.AcceptRole)
    else:
        box.setWindowTitle("Create Shelf")
        box.setText("Shelf '{0}' does not exist in Maya.\nCreate a new shelf with {1} button(s)?".format(
            step["name"], step.get("buttons", 0)))
        yes = box.addButton("Create", QMessageBox.AcceptRole)
    no = box.addButton("Cancel", QMessageBox.RejectRole)
    box.setDefaultButton(no)
    box.setEscapeButton(no)
    cb = None
    if show_apply_all:
        cb = QCheckBox("Apply to the remaining shelves")
        box.setCheckBox(cb)
    _exec(box)
    return box.clickedButton() is yes, bool(cb and cb.isChecked())


class SettingsDialog(QDialog):
    """Remote URL · Branch · Path remap + Clone / Init (계획서 7-6). 저장소 위치는 고정(D1)."""

    def __init__(self, settings, repo, on_clone=None, on_init=None, parent=None):
        super(SettingsDialog, self).__init__(parent)
        self.setWindowTitle("JUN Tools Loader - Settings")
        self.settings = settings
        self.repo = repo
        self.on_clone = on_clone
        self.on_init = on_init

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.lbl_repo = QLabel(repo.repo_dir)
        self.lbl_repo.setToolTip("Fixed location of the profile repository.")
        form.addRow("Repository folder", self.lbl_repo)
        self.ed_url = QLineEdit(settings.get("remote_url") or "")
        self.ed_url.setPlaceholderText("https://github.com/<user>/<repo>.git")
        form.addRow("Remote URL", self.ed_url)
        self.ed_branch = QLineEdit(settings.get("branch") or "main")
        form.addRow("Branch", self.ed_branch)
        layout.addLayout(form)

        layout.addWidget(QLabel("Path remap (applied when loading - from -> to):"))
        self.tbl = QTableWidget(0, 2)
        self.tbl.setHorizontalHeaderLabels(["From", "To"])
        self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        for a, b in settings.get("path_remap") or []:
            self._add_row(a, b)
        layout.addWidget(self.tbl)
        row = QHBoxLayout()
        b_add = QPushButton("Add")
        b_add.clicked.connect(lambda *_: self._add_row("", ""))
        b_del = QPushButton("Remove")
        b_del.clicked.connect(self._remove_rows)
        row.addWidget(b_add)
        row.addWidget(b_del)
        row.addStretch(1)
        layout.addLayout(row)

        repo_row = QHBoxLayout()
        self.btn_clone = QPushButton("Clone")
        self.btn_clone.setToolTip("Clone the Remote URL into the repository folder (the folder must be empty).")
        self.btn_clone.clicked.connect(self._clone)
        self.btn_init = QPushButton("Init (local only)")
        self.btn_init.setToolTip("Make an empty local repository without cloning.")
        self.btn_init.clicked.connect(self._init)
        repo_row.addWidget(self.btn_clone)
        repo_row.addWidget(self.btn_init)
        repo_row.addStretch(1)
        layout.addLayout(repo_row)
        self.lbl_state = QLabel("")
        self.lbl_state.setWordWrap(True)
        layout.addWidget(self.lbl_state)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._update_repo_buttons()
        self.resize(560, 360)

    def _add_row(self, a, b):
        r = self.tbl.rowCount()
        self.tbl.insertRow(r)
        self.tbl.setItem(r, 0, QTableWidgetItem(a))
        self.tbl.setItem(r, 1, QTableWidgetItem(b))

    def _remove_rows(self, *_):
        for r in sorted(set(i.row() for i in self.tbl.selectedIndexes()), reverse=True):
            self.tbl.removeRow(r)

    def _update_repo_buttons(self):
        is_repo = self.repo.is_repo()
        self.btn_clone.setEnabled(not is_repo)
        self.btn_init.setEnabled(not is_repo)
        self.lbl_state.setText("Repository: " + self.repo.status_text())

    def values(self):
        remap = []
        for r in range(self.tbl.rowCount()):
            a = (self.tbl.item(r, 0).text() if self.tbl.item(r, 0) else "").strip()
            b = (self.tbl.item(r, 1).text() if self.tbl.item(r, 1) else "").strip()
            if a and b:
                remap.append([a, b])
        return {"remote_url": self.ed_url.text().strip(), "branch": self.ed_branch.text().strip() or "main",
                "path_remap": remap}

    def _clone(self, *_):
        if self.on_clone:
            self.on_clone(self.values())
        self._update_repo_buttons()

    def _init(self, *_):
        if self.on_init:
            self.on_init(self.values())
        self._update_repo_buttons()

    def run(self):
        return _exec(self) == QDialog.Accepted
