# Python Script by Ji Hun Park
# last Update date : 2026-12-13
# A00210_FileManager - 프로파일 대화상자 (v01.68)
#
# New Profile : 이름 + 종류(Local = 이 PC 만 / Shared = 모든 PC 같은 값, 데이터 저장소의 shared_profiles/).
# 공유 저장소를 모르면(이 PC 에 없음) Shared 는 고를 수 없고 안내 글이 보인다.

from Framework.qt.qt import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from ..core import prefs as prefs_mod

SCOPE_LABELS = (
    (prefs_mod.SCOPE_LOCAL, "Local - this PC only"),
    (prefs_mod.SCOPE_SHARED, "Shared - same settings on every PC"),
)


def scope_label(scope):
    return dict(SCOPE_LABELS).get(scope, scope)


class NewProfileDialog(QDialog):

    def __init__(self, shared_repo, default_scope=prefs_mod.SCOPE_LOCAL, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New Profile")
        self._shared_repo = shared_repo or ""

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.ipf_name = QLineEdit()
        self.ipf_name.setPlaceholderText("Profile name")
        self.cmb_scope = QComboBox()
        for scope, label in SCOPE_LABELS:
            self.cmb_scope.addItem(label, scope)
        form.addRow("Name", self.ipf_name)
        form.addRow("Type", self.cmb_scope)
        layout.addLayout(form)

        self.lbl_hint = QLabel("")
        self.lbl_hint.setWordWrap(True)
        layout.addWidget(self.lbl_hint)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        self.cmb_scope.currentIndexChanged.connect(self._update_hint)
        idx = self.cmb_scope.findData(default_scope)
        self.cmb_scope.setCurrentIndex(max(idx, 0))
        self._update_hint()
        self.resize(420, self.sizeHint().height())

    def _update_hint(self, *args):
        if self.scope() == prefs_mod.SCOPE_SHARED:
            text = ("Saved in {0}/{1} - other PCs get it after you Push and they Pull.\n"
                    "Store Repo, mayapy and Sync paths stay per PC.").format(
                        self._shared_repo or "(the current Store Repo)", prefs_mod.SHARED_PROFILES_REL)
        else:
            text = "Saved in ~/.jun_filemanager/profiles - only this PC sees it."
        self.lbl_hint.setText(text)

    def name(self):
        return prefs_mod.sanitize_name(self.ipf_name.text())

    def scope(self):
        return self.cmb_scope.currentData() or prefs_mod.SCOPE_LOCAL
