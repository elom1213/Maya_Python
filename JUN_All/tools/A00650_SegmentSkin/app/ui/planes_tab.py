# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Planes 탭 (계획서 §7-1 · §7-3, S2)
"""
위: Plane Group · Joints 리스트 · Exclude Joints 리스트 · 옵션 · Create Planes / Add Planes to Selected
아래: plane 트리 (계층은 조인트 기준으로 계산해 보여 준다 - 아웃라이너는 평평) · 고치기 버튼

삭제 버튼은 없다 - Delete 키(계획서 §4-3). plane 이 지워지면 노드 삭제 콜백으로 트리를 다시 읽는다.
모든 UI 문자열은 영어.
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds

from Framework.qt.qt import *
from Framework.qt.MOD_treeExpand_qt_v01 import JUN_mod_treeExpand_qt_v01

from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import plane_builder as pb
from tools.A00650_SegmentSkin.app.core import plane_io
from tools.A00650_SegmentSkin.app.core import between as bt
from tools.A00650_SegmentSkin.app.core import skin_writer as sw
from tools.A00650_SegmentSkin.app.ui import settings as st
from tools.A00650_SegmentSkin.app.ui.joint_lists import JointList, ExcludeList, list_joints

COL_PLANE, COL_JOINT, COL_PRIORITY, COL_NORMAL, COL_CV, COL_VERTS, COL_SKIN = range(7)
N_COLS = 7
PLANE_ROLE = Qt.UserRole + 11


class PlanesTab(QWidget):

    def __init__(self, log, parent=None):
        super().__init__(parent)
        self.log = log
        #: 마지막 Bind / Preview 의 조인트별 버텍스 수 (S4 가 채운다) {조인트 풀패스: n}
        self.vert_counts = {}
        self._loading = False
        self._callbacks = []
        self._refresh_pending = False
        self.build_ui()
        self.reload_groups()
        self._install_callbacks()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        lay = QVBoxLayout(self)

        row = QHBoxLayout()
        row.addWidget(QLabel("Plane Group"))
        self.cmb_group = QComboBox()
        self.cmb_group.setEditable(True)
        self.cmb_group.setToolTip(
            "Planes live in this group. Pick an existing plane group or type a new name\n"
            "(made on Create). Use different groups for different skeletons.")
        self.cmb_group.currentTextChanged.connect(self._on_group_changed)
        row.addWidget(self.cmb_group, 1)
        btn = QPushButton("Reload")
        btn.setToolTip("Read the plane groups in the scene again.")
        btn.clicked.connect(self.reload_groups)
        row.addWidget(btn)
        lay.addLayout(row)

        lists = QHBoxLayout()
        self.tsl_joints = JointList(
            title="Joints", select_label="Set Selected", show_order=False, show_sort=False, show_up=False,
            show_down=False, name_display=True, list_hint_height=150, log_callback=self.log)
        self.tsl_joints.setToolTip("Joints that get a plane on Create Planes.")
        self.tsl_joints.add_button("Add Hierarchy", self.add_hierarchy)
        lists.addWidget(self.tsl_joints, 1)
        self.tsl_exclude = ExcludeList(
            title="Exclude Joints", select_label="Set Selected", show_order=False, show_sort=False, show_up=False,
            show_down=False, name_display=True, list_hint_height=150, log_callback=self.log)
        self.tsl_exclude.setToolTip(
            "Joints that never get a plane (Add Hierarchy and Create skip them).\n"
            "Select a set (e.g. auxJnt) and press Add: its member joints are added.\n"
            "Saved on the plane group.")
        model = self.tsl_exclude.list_widget.model()
        for sig in (model.rowsInserted, model.rowsRemoved, model.modelReset):
            sig.connect(self._on_exclude_changed)
        lists.addWidget(self.tsl_exclude, 1)
        lay.addLayout(lists)

        opt = QGridLayout()
        self.chk_skip_root = QCheckBox("Skip origin root")
        self.chk_skip_root.setToolTip("A top joint of the list that sits at the world origin gets no plane\n"
                                      "(a floor root would take the legs).")
        self.chk_recreate = QCheckBox("Recreate existing")
        self.chk_recreate.setToolTip("Joints that already have a plane get a fresh flat plane.")
        opt.addWidget(self.chk_skip_root, 0, 0, 1, 2)
        opt.addWidget(self.chk_recreate, 0, 2, 1, 2)
        opt.addWidget(QLabel("U"), 1, 0)
        self.spn_u = QSpinBox()
        self.spn_u.setRange(2, 20)
        self.spn_u.setToolTip("CVs in U.")
        opt.addWidget(self.spn_u, 1, 1)
        opt.addWidget(QLabel("V"), 1, 2)
        self.spn_v = QSpinBox()
        self.spn_v.setRange(2, 20)
        self.spn_v.setToolTip("CVs in V.")
        opt.addWidget(self.spn_v, 1, 3)
        opt.addWidget(QLabel("Size"), 2, 0)
        self.spn_size = QDoubleSpinBox()
        self.spn_size.setRange(0.05, 5.0)
        self.spn_size.setSingleStep(0.1)
        self.spn_size.setToolTip("Plane width as a ratio of the bone length (display only for flat planes).")
        opt.addWidget(self.spn_size, 2, 1)
        opt.addWidget(QLabel("Normal"), 2, 2)
        self.cmb_normal = QComboBox()
        self.cmb_normal.addItems(sd.NORMAL_MODES)
        self.cmb_normal.setToolTip("Auto: toward the child joints (works with mirrored axes).\n"
                                   "+X ... -Z: a fixed local axis of the joint.")
        opt.addWidget(self.cmb_normal, 2, 3)
        lay.addLayout(opt)

        row = QHBoxLayout()
        self.btn_create = QPushButton("Create Planes")
        self.btn_create.setMinimumHeight(30)
        self.btn_create.setToolTip("A plane on every joint of the Joints list (minus Exclude Joints).")
        self.btn_create.clicked.connect(self.create_planes)
        row.addWidget(self.btn_create, 1)
        self.btn_add = QPushButton("Add Planes to Selected")
        self.btn_add.setMinimumHeight(30)
        self.btn_add.setToolTip("A plane on each joint selected in Maya (ignores the lists).\n"
                                "To remove a plane, select it and press Delete.")
        self.btn_add.clicked.connect(self.add_planes)
        row.addWidget(self.btn_add, 1)
        lay.addLayout(row)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Plane", "Joint", "Priority", "Normal", "CV", "Verts", "Skin Joint"])
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setToolTip("Planes of the group, nested by joint hierarchy. Click = select the plane.\n"
                             "Delete a plane with the Delete key in Maya.")
        self.tree.itemSelectionChanged.connect(self._on_tree_selection)
        self.tree.setMinimumHeight(160)
        self.tree_expand = JUN_mod_treeExpand_qt_v01(self.tree)
        lay.addWidget(self.tree, 1)

        grid = QGridLayout()
        for i, (label, tip, slot) in enumerate((
                ("Select Joint", "Select the joints of the chosen planes.", self.select_joints),
                ("Select Plane", "Select the chosen planes.", self.select_planes),
                ("Rebuild", "Set the CV counts of the chosen planes to U x V (keeps the shape).", self.rebuild),
                ("Reset Shape", "Make the chosen planes flat again.", self.reset_shape),
                ("Flip Normal", "Reverse the normal of the chosen planes.", self.flip),
                ("Select Empty Planes", "Select planes that got no vertices in the last Bind / Preview.",
                 self.select_empty),
                ("Refresh", "Read the planes again.", self.refresh_tree),
                ("Set Skin Joint", "Bind the chosen planes' vertices to the joint selected in Maya instead of\n"
                                   "the plane's own joint (e.g. plane on an FK joint, skin to the bind joint).",
                 self.set_skin_joint),
                ("Clear Skin Joint", "The chosen planes skin to their own joints again.", self.clear_skin_joint),
                ("Export...", "Save the planes of the group to a JSON file (CVs in joint space).", self.export_planes),
                ("Import...", "Load planes from a JSON file onto the joints of this scene.", self.import_planes),
                ("Place Between Chains", "Select two chain roots in Maya, A then B (e.g. index_01 then middle_01):\n"
                                         "B's plane becomes a curved sheet between the two chains (up to 5 joints).\n"
                                         "Auto split: vertices near both chains go to B in front of it, to A behind it.",
                 self.place_between),
                ("Clear Between", "Forget the Between pair of the chosen planes (shape stays; Reset Shape to flatten).",
                 self.clear_between))):
            b = QPushButton(label)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            grid.addWidget(b, i // 4, i % 4)
        lay.addLayout(grid)
        self.load_settings()

    # ==================================================================
    # 설정
    # ==================================================================

    def load_settings(self):
        self.chk_skip_root.setChecked(st.get("skip_origin_root"))
        self.chk_recreate.setChecked(st.get("recreate"))
        self.spn_u.setValue(st.get("u"))
        self.spn_v.setValue(st.get("v"))
        self.spn_size.setValue(st.get("size"))
        self.cmb_normal.setCurrentIndex(st.get("normal"))
        for w in (self.chk_skip_root, self.chk_recreate):
            w.toggled.connect(self.save_settings)
        for w in (self.spn_u, self.spn_v, self.spn_size):
            w.valueChanged.connect(self.save_settings)
        self.cmb_normal.currentIndexChanged.connect(self.save_settings)

    def save_settings(self, *_):
        st.put("skip_origin_root", self.chk_skip_root.isChecked())
        st.put("recreate", self.chk_recreate.isChecked())
        st.put("u", self.spn_u.value())
        st.put("v", self.spn_v.value())
        st.put("size", self.spn_size.value())
        st.put("normal", self.cmb_normal.currentIndex())

    # ==================================================================
    # 그룹
    # ==================================================================

    def group_name(self):
        return self.cmb_group.currentText().strip() or sd.DEFAULT_GROUP

    def group(self):
        """지금 그룹 풀패스 (아직 없으면 None)."""
        return sd.find_group(self.group_name())

    def reload_groups(self):
        keep = self.cmb_group.currentText().strip() or st.get("group")
        names = [sd.short_name(g) for g in sd.find_groups()]
        self.cmb_group.blockSignals(True)
        self.cmb_group.clear()
        self.cmb_group.addItems(names)
        self.cmb_group.setEditText(keep if keep else (names[0] if names else sd.DEFAULT_GROUP))
        self.cmb_group.blockSignals(False)
        self._on_group_changed(self.cmb_group.currentText())

    def _on_group_changed(self, _text=None):
        st.put("group", self.group_name())
        group = self.group()
        self._loading = True
        try:
            if group is not None:
                self.tsl_exclude.set_items(sd.get_exclude(group))
        finally:
            self._loading = False
        self.refresh_tree()

    def _on_exclude_changed(self, *_):
        if self._loading:
            return
        group = self.group()
        if group is not None:
            sd.set_exclude(group, self.tsl_exclude.joints())

    # ==================================================================
    # 만들기
    # ==================================================================

    def add_hierarchy(self):
        sel = [s for s in cmds.ls(sl=True, l=True, type="joint") or []]
        if not sel:
            self.log("[Warning] Select root joints first.")
            return
        joints = sd.expand_hierarchy(sel, exclude=self.tsl_exclude.joints())
        self.tsl_joints.append_unique(joints)
        self.log("Added {0} joint(s) (Exclude Joints skipped).".format(len(joints)))

    def _params(self):
        return dict(u=self.spn_u.value(), v=self.spn_v.value(), size=self.spn_size.value(),
                    normal_mode=self.cmb_normal.currentIndex())

    def create_planes(self):
        joints = list_joints(self.tsl_joints)
        if not joints:
            self.log("[Warning] The Joints list is empty.")
            return
        exclude = self.tsl_exclude.joints()
        was_new = self.group() is None
        try:
            res = pb.create_planes(joints, self.group_name(), exclude=exclude,
                                   skip_origin_root=self.chk_skip_root.isChecked(),
                                   recreate=self.chk_recreate.isChecked(), **self._params())
        except ValueError as e:
            self.log("[Error] {0}".format(e))
            return
        self._after(res, exclude if was_new else None)

    def add_planes(self):
        joints = cmds.ls(sl=True, l=True, type="joint") or []
        if not joints:
            self.log("[Warning] Select joints in Maya first.")
            return
        exclude = self.tsl_exclude.joints()
        was_new = self.group() is None
        try:
            res = pb.add_planes(joints, self.group_name(), **self._params())
        except ValueError as e:
            self.log("[Error] {0}".format(e))
            return
        self._after(res, exclude if was_new else None)

    def _after(self, res, new_group_exclude=None):
        """new_group_exclude: 이번에 그룹이 새로 생겼으면 창에 들고 있던 Exclude 목록 - 그룹을 다시 읽기 **전에** 저장한다
        (다시 읽으면 빈 그룹의 목록이 창 목록을 덮는다)."""
        if new_group_exclude and res["group"]:
            sd.set_exclude(res["group"], new_group_exclude)
        for m in res["messages"]:
            self.log(m)
        reasons = {}
        for joint, why in res["skipped"]:
            reasons.setdefault(why, []).append(sd.short_name(joint))
        for why, names in reasons.items():
            self.log("Skipped {0} ({1}): {2}".format(len(names), why, ", ".join(names[:10]) + (" ..." if len(names) > 10 else "")))
        self.log("Planes: {0} made, {1} reset in '{2}'.".format(len(res["made"]), len(res["reset"]),
                                                                  sd.short_name(res["group"])))
        if self.cmb_group.findText(sd.short_name(res["group"])) < 0:
            self.reload_groups()
        else:
            self.refresh_tree()

    # ==================================================================
    # 트리
    # ==================================================================

    def refresh_tree(self):
        self._refresh_pending = False
        self.tree.clear()
        group = self.group()
        if group is None:
            return
        infos, messages = sd.collect(group)
        items = []
        for info in infos:
            it = QTreeWidgetItem()
            it.setText(COL_PLANE, sd.short_name(info.plane))
            it.setData(COL_PLANE, PLANE_ROLE, info.plane)
            it.setText(COL_JOINT, sd.short_name(info.joint))
            it.setToolTip(COL_JOINT, info.joint)
            try:
                nu, nv = pb.cv_counts(info.plane)
                it.setText(COL_CV, "{0}x{1}".format(nu, nv))
            except Exception:                              # noqa: BLE001
                it.setText(COL_CV, "?")
            n = self.vert_counts.get(info.joint)
            it.setText(COL_VERTS, "" if n is None else str(n))
            skin = sw.plane_skin_joint(info.plane, info.joint)
            partner = bt.between_joint(info.plane)
            if partner:
                it.setText(COL_PLANE, "{0}  (between {1})".format(sd.short_name(info.plane), sd.short_name(partner)))
            it.setText(COL_SKIN, "" if skin == info.joint else sd.short_name(skin))
            it.setToolTip(COL_SKIN, "" if skin == info.joint else skin)
            if n == 0:
                for c in range(N_COLS):
                    it.setForeground(c, QBrush(QColor(130, 130, 130)))
            items.append(it)
        for i, info in enumerate(infos):
            if info.parent < 0:
                self.tree.addTopLevelItem(items[i])
        for i, info in enumerate(infos):
            if info.parent >= 0:
                items[info.parent].addChild(items[i])
        for i, info in enumerate(infos):
            self._row_widgets(items[i], info)
        self.tree.expandAll()
        for c in range(N_COLS):
            self.tree.resizeColumnToContents(c)

    def _row_widgets(self, item, info):
        spin = QSpinBox()
        spin.setRange(-9999, 9999)
        spin.setValue(int(info.priority))
        spin.setToolTip("Priority among siblings: higher cuts first (Kangaroo mode).")
        spin.valueChanged.connect(lambda v, p=info.plane: self._set_priority(p, v))
        self.tree.setItemWidget(item, COL_PRIORITY, spin)
        combo = QComboBox()
        combo.addItems(sd.NORMAL_MODES)
        combo.setCurrentIndex(int(cmds.getAttr(info.plane + "." + sd.NORMAL_ATTR)))
        combo.setToolTip("Normal of this plane. Changing it re-aims the plane.")
        combo.currentIndexChanged.connect(lambda m, p=info.plane: self._set_normal(p, m))
        self.tree.setItemWidget(item, COL_NORMAL, combo)

    def _set_priority(self, plane, value):
        if cmds.objExists(plane):
            cmds.setAttr(plane + "." + sd.PRIORITY_ATTR, value)

    def _set_normal(self, plane, mode):
        if cmds.objExists(plane):
            pb.reaim([plane], mode)
            self.log("Re-aimed '{0}' to {1}.".format(sd.short_name(plane), sd.NORMAL_MODES[mode]))

    def chosen_planes(self):
        out = []
        for it in self.tree.selectedItems():
            p = it.data(COL_PLANE, PLANE_ROLE)
            if p and cmds.objExists(p):
                out.append(p)
        return out

    def _on_tree_selection(self):
        planes = self.chosen_planes()
        if planes:
            cmds.select(planes, replace=True)

    def _need(self):
        planes = self.chosen_planes()
        if not planes:
            self.log("[Warning] Choose planes in the tree first.")
        return planes

    def select_joints(self):
        planes = self._need()
        joints = [sd.plane_joint(p) for p in planes]
        joints = [j for j in joints if j]
        if joints:
            cmds.select(joints, replace=True)

    def select_planes(self):
        planes = self._need()
        if planes:
            cmds.select(planes, replace=True)

    def rebuild(self):
        planes = self._need()
        if planes:
            pb.rebuild(planes, self.spn_u.value(), self.spn_v.value())
            self.log("Rebuilt {0} plane(s) to {1} x {2} CVs.".format(len(planes), self.spn_u.value(), self.spn_v.value()))
            self.refresh_tree()

    def reset_shape(self):
        planes = self._need()
        if planes:
            pb.reset_shape(planes, size=self.spn_size.value())
            self.log("Reset {0} plane(s).".format(len(planes)))

    def flip(self):
        planes = self._need()
        if planes:
            pb.flip(planes)
            self.log("Flipped {0} plane(s).".format(len(planes)))

    def select_empty(self):
        group = self.group()
        if group is None or not self.vert_counts:
            self.log("[Info] Run Bind or Preview first - vertex counts come from there.")
            return
        mapping, _ = sd.joint_planes(group)
        empty = [p for j, p in mapping.items() if self.vert_counts.get(j, 0) == 0]
        if empty:
            cmds.select(empty, replace=True)
        self.log("{0} empty plane(s) selected - press Delete to remove them.".format(len(empty)))

    def place_between(self):
        sel = cmds.ls(sl=True, l=True, type="joint") or []
        if len(sel) != 2:
            self.log("[Warning] Select two chain root joints in Maya - A first, then B.")
            return
        try:
            plane, messages = bt.place_between(sel[0], sel[1], self.group_name())
        except ValueError as e:
            self.log("[Error] {0}".format(e))
            return
        for m in messages:
            self.log(m)
        if self.cmb_group.findText(self.group_name()) < 0:
            self.reload_groups()
        else:
            self.refresh_tree()

    def clear_between(self):
        planes = self._need()
        if planes:
            bt.clear_between(planes)
            self.log("Cleared the Between pair of {0} plane(s).".format(len(planes)))
            self.refresh_tree()

    def set_skin_joint(self):
        planes = self._need()
        sel = cmds.ls(sl=True, l=True, type="joint") or []
        if not planes:
            return
        if len(sel) != 1:
            self.log("[Warning] Choose planes in the tree, then select one joint in Maya.")
            return
        plane_io.set_skin_joint(planes, sel[0])
        self.log("{0} plane(s) now skin to '{1}'.".format(len(planes), sd.short_name(sel[0])))
        self.refresh_tree()

    def clear_skin_joint(self):
        planes = self._need()
        if planes:
            plane_io.set_skin_joint(planes, None)
            self.log("{0} plane(s) skin to their own joints.".format(len(planes)))
            self.refresh_tree()

    def export_planes(self, path=None):
        group = self.group()
        if group is None:
            self.log("[Warning] No plane group to export.")
            return
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, "Export Planes", sd.short_name(group) + ".json", "JSON (*.json)")
        if not path:
            return
        n, messages = plane_io.export_planes(group, path)
        for m in messages:
            self.log(m)
        self.log("Exported {0} plane(s) to {1}".format(n, path))

    def import_planes(self, path=None):
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, "Import Planes", "", "JSON (*.json)")
        if not path:
            return
        out = plane_io.import_planes(path, self.group_name())
        for joint, why in out["skipped"]:
            self.log("Skipped {0}: {1}".format(joint, why))
        self.log("Imported: {0} made, {1} updated in '{2}'.".format(len(out["made"]), len(out["updated"]),
                                                                    sd.short_name(out["group"])))
        self.reload_groups()

    def set_vert_counts(self, counts):
        self.vert_counts = dict(counts)
        self.refresh_tree()

    # ==================================================================
    # 콜백 (Delete 키 · 새 씬)
    # ==================================================================

    def _install_callbacks(self):
        try:
            self._callbacks.append(om.MDGMessage.addNodeRemovedCallback(self._on_node_removed, "transform"))
            self._callbacks.append(om.MSceneMessage.addCallback(om.MSceneMessage.kAfterOpen, self._on_scene))
            self._callbacks.append(om.MSceneMessage.addCallback(om.MSceneMessage.kAfterNew, self._on_scene))
        except Exception:                                  # noqa: BLE001
            pass

    def _on_node_removed(self, mobj, *_):
        try:
            fn = om.MFnDependencyNode(mobj)
            if not fn.hasAttribute(sd.JOINT_ATTR) and not fn.hasAttribute(sd.GROUP_MARK):
                return
        except Exception:                                  # noqa: BLE001
            return
        if not self._refresh_pending:
            self._refresh_pending = True
            QTimer.singleShot(0, self.refresh_tree)

    def _on_scene(self, *_):
        self.vert_counts = {}
        QTimer.singleShot(0, self.reload_groups)

    def shutdown(self):
        for cb in self._callbacks:
            try:
                om.MMessage.removeCallback(cb)
            except Exception:                              # noqa: BLE001
                pass
        self._callbacks = []
