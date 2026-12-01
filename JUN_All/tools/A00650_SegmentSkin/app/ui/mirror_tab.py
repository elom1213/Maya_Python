# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Mirror 탭 (계획서 §7-5, S5)
"""
짝 표(Source · Target · By) · Set Target(수동 지정, 창이 열린 동안) · Axis · Direction · Create missing planes ·
Mirror Selected(마야에서 고른 plane / 조인트, 없으면 표에서 고른 행) · Mirror All. plane 그룹은 Planes 탭 것.
"""

import maya.cmds as cmds

from Framework.qt.qt import *

from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import plane_mirror as pm
from tools.A00650_SegmentSkin.app.ui import settings as st

JOINT_ROLE = Qt.UserRole + 21


class MirrorTab(QWidget):

    def __init__(self, log, planes_tab, parent=None):
        super().__init__(parent)
        self.log = log
        self.planes_tab = planes_tab
        #: {원본 조인트: 대상 조인트} - Set Target 으로 지정 (창이 열린 동안만)
        self.overrides = {}
        self.build_ui()
        self.load_settings()
        planes_tab.cmb_group.currentTextChanged.connect(self.refresh)

    def build_ui(self):
        lay = QVBoxLayout(self)
        self.lbl_group = QLabel()
        lay.addWidget(self.lbl_group)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Source", "Target", "By"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setToolTip("Mirror pairs of the planes' joints.\n"
                              "Name: side tokens in the path (_l / _r ...). Position: the joint at the mirrored spot\n"
                              "under the same root joint. Middle: on the mirror axis. Manual: set with Set Target.")
        self.table.setMinimumHeight(180)
        lay.addWidget(self.table, 1)

        row = QHBoxLayout()
        b = QPushButton("Refresh Pairs")
        b.clicked.connect(self.refresh)
        row.addWidget(b)
        b = QPushButton("Set Target")
        b.setToolTip("Choose a row, select the target joint in Maya, press this (kept while the window is open).")
        b.clicked.connect(self.set_target)
        row.addWidget(b)
        b = QPushButton("Clear Manual")
        b.setToolTip("Forget the targets set by hand.")
        b.clicked.connect(self.clear_manual)
        row.addWidget(b)
        lay.addLayout(row)

        form = QHBoxLayout()
        form.addWidget(QLabel("Axis"))
        self.cmb_axis = QComboBox()
        self.cmb_axis.addItems(pm.AXES)
        self.cmb_axis.setToolTip("World mirror axis (X = left / right).")
        form.addWidget(self.cmb_axis)
        form.addWidget(QLabel("Direction"))
        self.dir_group = QButtonGroup(self)
        for i, label in enumerate(pm.DIRECTIONS):
            rb = QRadioButton(label)
            rb.setToolTip("Mirror All: which side is the source. Middle planes: which half is kept.\n"
                          "Left = + side of the axis.")
            self.dir_group.addButton(rb, i)
            form.addWidget(rb)
        self.chk_create = QCheckBox("Create missing planes")
        self.chk_create.setToolTip("If the mirror joint has no plane, make one (then copy the shape).")
        form.addWidget(self.chk_create)
        form.addStretch(1)
        lay.addLayout(form)

        row = QHBoxLayout()
        self.btn_sel = QPushButton("Mirror Selected")
        self.btn_sel.setMinimumHeight(30)
        self.btn_sel.setToolTip("Mirror the planes selected in Maya (or the chosen rows) to the other side.\n"
                                "Middle planes become symmetric.")
        self.btn_sel.clicked.connect(self.mirror_selected)
        row.addWidget(self.btn_sel, 1)
        self.btn_all = QPushButton("Mirror All")
        self.btn_all.setMinimumHeight(30)
        self.btn_all.setToolTip("Every plane of the Direction's source side to the other side; middles symmetric.")
        self.btn_all.clicked.connect(self.mirror_all)
        row.addWidget(self.btn_all, 1)
        lay.addLayout(row)

    # ---- 설정
    def load_settings(self):
        self.cmb_axis.setCurrentIndex(st.get("mirror_axis"))
        self.dir_group.button(st.get("mirror_direction")).setChecked(True)
        self.chk_create.setChecked(st.get("mirror_create_missing"))
        self.cmb_axis.currentIndexChanged.connect(self.save_settings)
        self.dir_group.buttonClicked.connect(self.save_settings)
        self.chk_create.toggled.connect(self.save_settings)

    def save_settings(self, *_):
        st.put("mirror_axis", self.cmb_axis.currentIndex())
        st.put("mirror_direction", max(0, self.dir_group.checkedId()))
        st.put("mirror_create_missing", self.chk_create.isChecked())

    # ---- 표
    def refresh(self, *_):
        self.lbl_group.setText("Plane Group: {0}  (from the Planes tab)".format(self.planes_tab.group_name()))
        self.table.setRowCount(0)
        group = self.planes_tab.group()
        if group is None:
            return
        rows = pm.pairs_for_group(group, self.cmb_axis.currentIndex(), self.overrides)
        rows.sort(key=lambda r: (r[2] != pm.BY_MIDDLE, pm.side_of(r[0], self.cmb_axis.currentIndex()) < 0, r[0]))
        self.table.setRowCount(len(rows))
        for i, (src, dst, by) in enumerate(rows):
            a = QTableWidgetItem(sd.short_name(src))
            a.setToolTip(src)
            a.setData(JOINT_ROLE, src)
            b = QTableWidgetItem(sd.short_name(dst) if dst else "(none)")
            b.setToolTip(dst or "No mirror joint found - use Set Target.")
            if not dst:
                b.setForeground(QBrush(QColor(220, 90, 90)))
            self.table.setItem(i, 0, a)
            self.table.setItem(i, 1, b)
            self.table.setItem(i, 2, QTableWidgetItem(by or "-"))
        self.table.resizeColumnsToContents()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def chosen_joints(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        return [self.table.item(r, 0).data(JOINT_ROLE) for r in rows]

    def set_target(self):
        joints = self.chosen_joints()
        sel = cmds.ls(sl=True, l=True, type="joint") or []
        if len(joints) != 1 or len(sel) != 1:
            self.log("[Warning] Choose one row and select one target joint in Maya.")
            return
        self.overrides[joints[0]] = sel[0]
        self.log("Manual target: {0} -> {1}".format(sd.short_name(joints[0]), sd.short_name(sel[0])))
        self.refresh()

    def clear_manual(self):
        self.overrides = {}
        self.refresh()

    # ---- 미러
    def _planes_of(self, joints):
        group = self.planes_tab.group()
        mapping, _ = sd.joint_planes(group) if group else ({}, [])
        return [mapping[j] for j in joints if j in mapping]

    def _run(self, planes, selected):
        if not planes:
            self.log("[Warning] No planes to mirror.")
            return
        out = pm.mirror_planes(planes, axis=self.cmb_axis.currentIndex(), direction=max(0, self.dir_group.checkedId()),
                               create_missing=self.chk_create.isChecked(), overrides=self.overrides, selected=selected,
                               u=self.planes_tab.spn_u.value(), v=self.planes_tab.spn_v.value(),
                               size=self.planes_tab.spn_size.value())
        for plane, why in out["skipped"]:
            self.log("Skipped {0}: {1}".format(sd.short_name(plane), why))
        self.log("Mirrored {0} plane(s), {1} middle, {2} created.".format(
            len(out["mirrored"]), len(out["middle"]), len(out["created"])))
        self.planes_tab.refresh_tree()
        self.refresh()

    def mirror_selected(self):
        sel = cmds.ls(sl=True, l=True) or []
        group = self.planes_tab.group()
        mapping, _ = sd.joint_planes(group) if group else ({}, [])
        planes = [s for s in sel if sd.is_plane(s)]
        planes += [mapping[s] for s in sel if s in mapping]
        if not planes:
            planes = self._planes_of(self.chosen_joints())
        self._run(list(dict.fromkeys(planes)), True)

    def mirror_all(self):
        group = self.planes_tab.group()
        self._run(sd.planes_in(group) if group else [], False)
