# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Proxy 탭 (계획서 §7-10, S8 · S9)
"""
Meshes(Skin 탭과 따로) · Mode(Auto / Kangaroo) · Split(Faces / Cut at planes) · Make Proxies · Delete Proxies.
plane 그룹은 Planes 탭 것. 프록시는 segProxy_GRP 밑, 조인트를 유틸 노드 없이 따라간다.
"""

from Framework.qt.qt import *

from tools.A00650_SegmentSkin.app.core import proxy
from tools.A00650_SegmentSkin.app.core import segment_classify as sc
from tools.A00650_SegmentSkin.app.ui import settings as st
from tools.A00650_SegmentSkin.app.ui.mesh_list import MeshList

#: S9 에서 True (Cut at planes)
CUT_READY = False


class ProxyTab(QWidget):

    def __init__(self, log, planes_tab, parent=None):
        super().__init__(parent)
        self.log = log
        self.planes_tab = planes_tab
        self.build_ui()
        self.load_settings()
        planes_tab.cmb_group.currentTextChanged.connect(self._show_group)
        self._show_group()

    def build_ui(self):
        lay = QVBoxLayout(self)
        self.lbl_group = QLabel()
        lay.addWidget(self.lbl_group)
        self.tsl_meshes = MeshList(title="Meshes", select_label="Set Selected", show_order=False, show_sort=False,
                                   show_up=False, show_down=False, name_display=True, list_hint_height=110,
                                   log_callback=self.log)
        self.tsl_meshes.setToolTip("Meshes to cut into one proxy mesh per joint (the originals are not changed).")
        lay.addWidget(self.tsl_meshes)

        form = QGridLayout()
        form.addWidget(QLabel("Mode"), 0, 0)
        self.mode_group = QButtonGroup(self)
        row = QHBoxLayout()
        for i, label in enumerate(sc.MODES):
            rb = QRadioButton(label)
            rb.setToolTip("Same split as the Skin tab.")
            self.mode_group.addButton(rb, i)
            row.addWidget(rb)
        row.addStretch(1)
        form.addLayout(row, 0, 1)
        form.addWidget(QLabel("Split"), 1, 0)
        self.split_group = QButtonGroup(self)
        row = QHBoxLayout()
        for i, (label, tip) in enumerate((
                (proxy.SPLITS[0], "Whole faces: a face goes to the joint most of its vertices belong to."),
                (proxy.SPLITS[1], "Cut the mesh along the plane boundaries first, so each piece ends on its plane."))):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            self.split_group.addButton(rb, i)
            row.addWidget(rb)
        row.addStretch(1)
        form.addLayout(row, 1, 1)
        lay.addLayout(form)
        self.split_group.button(1).setEnabled(CUT_READY)

        row = QHBoxLayout()
        self.btn_make = QPushButton("Make Proxies")
        self.btn_make.setMinimumHeight(32)
        self.btn_make.setToolTip("One mesh per joint in segProxy_GRP, following its joint (one undo step).")
        self.btn_make.clicked.connect(self.make)
        row.addWidget(self.btn_make, 1)
        b = QPushButton("Delete Proxies")
        b.setMinimumHeight(32)
        b.setToolTip("Delete segProxy_GRP.")
        b.clicked.connect(self.delete)
        row.addWidget(b)
        lay.addLayout(row)
        lay.addStretch(1)

    def _show_group(self, *_):
        self.lbl_group.setText("Plane Group: {0}  (from the Planes tab)".format(self.planes_tab.group_name()))

    def load_settings(self):
        self.mode_group.button(st.get("proxy_mode")).setChecked(True)
        split = st.get("proxy_split") if CUT_READY else 0
        self.split_group.button(split).setChecked(True)
        self.mode_group.buttonClicked.connect(self.save_settings)
        self.split_group.buttonClicked.connect(self.save_settings)

    def save_settings(self, *_):
        st.put("proxy_mode", max(0, self.mode_group.checkedId()))
        st.put("proxy_split", max(0, self.split_group.checkedId()))

    def make(self):
        meshes = [m for m, _ in self.tsl_meshes.entries()]
        group = self.planes_tab.group()
        if not meshes or group is None:
            self.log("[Warning] Need a plane group (Planes tab) and meshes.")
            return
        out = proxy.make_proxies(meshes, group, mode=self.mode_group.checkedId(), split=self.split_group.checkedId())
        for m in out["messages"]:
            self.log(m)

    def delete(self):
        n = proxy.delete_proxies()
        self.log("Deleted {0} proxy group(s).".format(n))
