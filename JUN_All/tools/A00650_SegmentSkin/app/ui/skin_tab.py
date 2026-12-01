# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Skin 탭 (계획서 §7-4 · §7-6, S4)
"""
Meshes 리스트 · Mode(Auto / Kangaroo) · Smooth · Max Influences · Target(New / Existing + Joint Locks · Blend) ·
바인드 포즈 줄 · Bind. plane 그룹은 Planes 탭의 그룹을 쓴다(라벨로 보여 준다).
Bind 뒤 조인트별 버텍스 수를 Planes 탭 트리의 Verts 열로 넘긴다(Select Empty Planes).
"""

import maya.cmds as cmds

from Framework.qt.qt import *

from tools.A00650_SegmentSkin.app.core import segment_classify as sc
from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import skin_writer as sw
from tools.A00650_SegmentSkin.app.core import bind_pose as bp
from tools.A00650_SegmentSkin.app.core import preview
from tools.A00650_SegmentSkin.app.ui import settings as st
from tools.A00650_SegmentSkin.app.ui.mesh_list import MeshList


class SkinTab(QWidget):

    def __init__(self, log, planes_tab, parent=None):
        super().__init__(parent)
        self.log = log
        self.planes_tab = planes_tab
        self.build_ui()
        self.load_settings()
        planes_tab.cmb_group.currentTextChanged.connect(self._show_group)
        self._show_group()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        lay = QVBoxLayout(self)
        self.lbl_group = QLabel()
        self.lbl_group.setToolTip("The plane group chosen on the Planes tab.")
        lay.addWidget(self.lbl_group)

        self.tsl_meshes = MeshList(title="Meshes", select_label="Set Selected", show_order=False, show_sort=False,
                                   show_up=False, show_down=False, name_display=True, list_hint_height=110,
                                   log_callback=self.log)
        self.tsl_meshes.setToolTip("Meshes to bind. Select components and press Add / Set to bind only those vertices\n"
                                   "(Existing skinCluster).")
        lay.addWidget(self.tsl_meshes)

        form = QGridLayout()
        form.addWidget(QLabel("Mode"), 0, 0)
        self.mode_group = QButtonGroup(self)
        row = QHBoxLayout()
        for i, (label, tip) in enumerate((
                ("Auto (nearest bone + planes)", "Each vertex goes to its nearest bone, then the planes cut the joints\n"
                                                 "cleanly. Works with untouched planes (default)."),
                ("Kangaroo (nested planes)", "Same as Kangaroo Segments: each plane takes what is in front of it, child\n"
                                             "planes cut inside their parent. Needs planes shaped by hand."))):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            self.mode_group.addButton(rb, i)
            row.addWidget(rb)
        row.addStretch(1)
        form.addLayout(row, 0, 1, 1, 3)
        self.chk_leftover = QCheckBox("Original leftover")
        self.chk_leftover.setToolTip("Kangaroo mode: vertices no plane takes go to the lowest-priority root plane\n"
                                     "(like the original). Off = to the nearest bone's joint.")
        form.addWidget(self.chk_leftover, 1, 1, 1, 3)

        form.addWidget(QLabel("Smooth"), 2, 0)
        self.spn_smooth = QSpinBox()
        self.spn_smooth.setRange(0, 20)
        self.spn_smooth.setToolTip("Neighbour-average passes after the split (0 = hard segments).")
        form.addWidget(self.spn_smooth, 2, 1)
        form.addWidget(QLabel("Max Influences"), 2, 2)
        self.spn_max = QSpinBox()
        self.spn_max.setRange(0, 16)
        self.spn_max.setToolTip("Keep only the strongest n joints per vertex (0 = no limit).")
        form.addWidget(self.spn_max, 2, 3)

        form.addWidget(QLabel("Target"), 3, 0)
        self.target_group = QButtonGroup(self)
        row = QHBoxLayout()
        for i, (label, tip) in enumerate((
                ("New skinCluster", "Bind meshes that have no skinCluster yet (whole mesh)."),
                ("Existing skinCluster", "Overwrite the weights of the mesh's skinCluster (chosen vertices only if\n"
                                         "components were added). Missing joints are added with weight 0."))):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            self.target_group.addButton(rb, i)
            row.addWidget(rb)
        row.addStretch(1)
        form.addLayout(row, 3, 1, 1, 3)
        form.addWidget(QLabel("Joint Locks"), 4, 0)
        self.cmb_locks = QComboBox()
        self.cmb_locks.addItems(sw.LOCK_MODES)
        self.cmb_locks.setToolTip("Existing skinCluster: what to do with locked joints (Lock Weights).")
        form.addWidget(self.cmb_locks, 4, 1)
        form.addWidget(QLabel("Blend"), 4, 2)
        self.spn_blend = QDoubleSpinBox()
        self.spn_blend.setRange(0.0, 1.0)
        self.spn_blend.setSingleStep(0.1)
        self.spn_blend.setToolTip("Existing skinCluster: 1 = new weights, 0 = keep the old ones.")
        form.addWidget(self.spn_blend, 4, 3)
        lay.addLayout(form)

        row = QHBoxLayout()
        self.lbl_pose = QLabel("Bind pose: -")
        self.lbl_pose.setToolTip("The split uses the current pose. Bind in the bind pose.")
        row.addWidget(self.lbl_pose, 1)
        b = QPushButton("Check")
        b.setToolTip("Compare the joints with the bind pose of the meshes' skinClusters.")
        b.clicked.connect(self.check_pose)
        row.addWidget(b)
        self.btn_pose = QPushButton("Go to Bind Pose")
        self.btn_pose.setToolTip("Put the moved joints back to the bind pose (one undo step).")
        self.btn_pose.clicked.connect(self.go_to_bind_pose)
        row.addWidget(self.btn_pose)
        lay.addLayout(row)

        row = QHBoxLayout()
        self.btn_preview = QPushButton("Preview")
        self.btn_preview.setCheckable(True)
        self.btn_preview.setMinimumHeight(32)
        self.btn_preview.setToolTip("Show the split as vertex colours on temporary copies (no skinCluster, nothing left\n"
                                    "in the scene). Press again after editing planes to update; turns off before saving.")
        self.btn_preview.toggled.connect(self.set_preview)
        row.addWidget(self.btn_preview)
        self.btn_unassigned = QPushButton("Select Unassigned")
        self.btn_unassigned.setMinimumHeight(32)
        self.btn_unassigned.setToolTip("Kangaroo mode: select the vertices no plane takes (they go to the leftover joint).")
        self.btn_unassigned.clicked.connect(self.select_unassigned)
        row.addWidget(self.btn_unassigned)
        self.btn_bind = QPushButton("Bind")
        self.btn_bind.setMinimumHeight(32)
        self.btn_bind.setToolTip("Split the meshes by the planes and write the skin weights (one undo step).")
        self.btn_bind.clicked.connect(self.bind)
        row.addWidget(self.btn_bind, 1)
        lay.addLayout(row)
        lay.addStretch(1)

        self.mode_group.buttonClicked.connect(self._sync)
        self.target_group.buttonClicked.connect(self._sync)

    def _sync(self, *_):
        self.chk_leftover.setEnabled(self.mode_group.checkedId() == sc.MODE_KANGAROO)
        existing = self.target_group.checkedId() == sw.TARGET_EXISTING
        self.cmb_locks.setEnabled(existing)
        self.spn_blend.setEnabled(existing)
        self.save_settings()

    def _show_group(self, *_):
        self.lbl_group.setText("Plane Group: {0}  (from the Planes tab)".format(self.planes_tab.group_name()))

    # ==================================================================
    # 설정
    # ==================================================================

    def load_settings(self):
        self.mode_group.button(st.get("skin_mode")).setChecked(True)
        self.chk_leftover.setChecked(st.get("original_leftover"))
        self.spn_smooth.setValue(st.get("smooth"))
        self.spn_max.setValue(st.get("max_influences"))
        self.target_group.button(st.get("skin_target")).setChecked(True)
        self.cmb_locks.setCurrentIndex(st.get("joint_locks"))
        self.spn_blend.setValue(st.get("blend"))
        self._sync()
        self.chk_leftover.toggled.connect(self.save_settings)
        for w in (self.spn_smooth, self.spn_max, self.spn_blend):
            w.valueChanged.connect(self.save_settings)
        self.cmb_locks.currentIndexChanged.connect(self.save_settings)

    def save_settings(self, *_):
        st.put("skin_mode", max(0, self.mode_group.checkedId()))
        st.put("original_leftover", self.chk_leftover.isChecked())
        st.put("smooth", self.spn_smooth.value())
        st.put("max_influences", self.spn_max.value())
        st.put("skin_target", max(0, self.target_group.checkedId()))
        st.put("joint_locks", self.cmb_locks.currentIndex())
        st.put("blend", self.spn_blend.value())

    # ==================================================================
    # 동작
    # ==================================================================

    def meshes(self):
        return [m for m, _ in self.tsl_meshes.entries()]

    def check_pose(self):
        moved = bp.moved_joints(self.meshes())
        if moved:
            self.lbl_pose.setText("Bind pose: {0} joint(s) moved".format(len(moved)))
            self.log("[Warning] Not in the bind pose: {0}".format(
                ", ".join(sd.short_name(m) for m in moved[:10]) + (" ..." if len(moved) > 10 else "")))
        else:
            self.lbl_pose.setText("Bind pose: OK")
        return moved

    def go_to_bind_pose(self):
        done, messages = bp.go_to_bind_pose(self.meshes())
        for m in messages:
            self.log(m)
        self.log("Moved {0} joint(s) back to the bind pose.".format(len(done)))
        self.check_pose()

    def set_preview(self, on):
        if not on:
            preview.hide()
            self.log("Preview off.")
            return
        group = self.planes_tab.group()
        meshes = self.meshes()
        if group is None or not meshes:
            self.log("[Warning] Need a plane group and meshes for Preview.")
            self.btn_preview.blockSignals(True)
            self.btn_preview.setChecked(False)
            self.btn_preview.blockSignals(False)
            return
        counts, messages = preview.show(meshes, group, self.mode_group.checkedId(), self.chk_leftover.isChecked())
        for m in messages:
            self.log(m)
        if counts:
            self.planes_tab.set_vert_counts(counts)

    def preview_off(self):
        """저장 · 새 씬 · 창 닫기 전에 (창이 부른다)."""
        if preview.is_active() or self.btn_preview.isChecked():
            self.btn_preview.blockSignals(True)
            self.btn_preview.setChecked(False)
            self.btn_preview.blockSignals(False)
            preview.hide()

    def select_unassigned(self):
        group = self.planes_tab.group()
        if group is None:
            return
        geos, _ = sc.read_planes(group)
        comps = []
        for mesh, _ids in self.tsl_meshes.entries():
            pts = sc.mesh_points(mesh)
            _owner, left = sc.classify(pts, geos, sc.MODE_KANGAROO, return_leftover=True)
            comps += ["{0}.vtx[{1}]".format(mesh, i) for i in sc.np.where(left)[0]]
        if comps:
            cmds.select(comps, replace=True)
        else:
            cmds.select(clear=True)
        self.log("{0} unassigned vertex(es) (Kangaroo mode - Auto has none).".format(len(comps)))

    def bind(self):
        entries = self.tsl_meshes.entries()
        if not entries:
            self.log("[Warning] The Meshes list is empty.")
            return
        group = self.planes_tab.group()
        if group is None:
            self.log("[Error] Plane group '{0}' does not exist - create planes first.".format(self.planes_tab.group_name()))
            return
        if self.check_pose():
            self.log("[Warning] Binding in the current pose (joints are not in the bind pose).")
        out = sw.bind(entries, group, mode=self.mode_group.checkedId(), smooth_iterations=self.spn_smooth.value(),
                      max_influences=self.spn_max.value(), target=self.target_group.checkedId(),
                      joint_locks=self.cmb_locks.currentIndex(), blend=self.spn_blend.value(),
                      original_leftover=self.chk_leftover.isChecked())
        for m in out["messages"]:
            self.log(m)
        if out["counts"]:
            self.planes_tab.set_vert_counts(out["counts"])
