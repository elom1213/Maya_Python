# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00630_MotionPathEditor - 툴 창 (계획서 §4-9)
"""
고른 오브젝트 · 조인트의 프레임별 월드 위치를 뷰포트에 경로로 그리고, 경로 위 키를 끌어 애니메이션을 고친다.
블렌더 애드온 Editable Motion Paths 의 아이디어를 **독자 구현**한 것(원본은 GPL-3.0 - 코드는 쓰지 않았다).
계획서 docs/plans/A00630_MotionPathEditor_plan.md.

모든 UI 문자열은 영어. (한국어는 주석/독스트링만)
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds

from Framework.qt.qt import *
from Framework.qt import JUN_mod_tsl_qt
from Framework.qt import JUN_mod_timeRange_qt
from Framework.qt import JUN_mod_falloffCurve_qt
from Framework.qt.pin_style import apply_pin_style
from Framework.qt.maya_window import maya_main_window
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.MOD_progress_qt_v01 import JUN_mod_progress_qt_v01
from Framework.qt.MOD_sliderStyle_qt_v01 import JUN_mod_sliderStyle_qt_v01
from Framework.qt.MOD_tabFit_qt_v01 import JUN_mod_tabFit_qt_v01

from tools.A00630_MotionPathEditor.app.config.version import VERSION, LAST_UPDATE
from tools.A00630_MotionPathEditor.app.core import anim_channels as ch
from tools.A00630_MotionPathEditor.app.core import draw_nodes
from tools.A00630_MotionPathEditor.app.core import falloff
from tools.A00630_MotionPathEditor.app.core import mesh_ghost
from tools.A00630_MotionPathEditor.app.core.ghost_watcher import GhostWatcher
from tools.A00630_MotionPathEditor.app.core import path_manager as pm
from tools.A00630_MotionPathEditor.app.core import picking
from tools.A00630_MotionPathEditor.app.core import undo_probe
from tools.A00630_MotionPathEditor.app.core.watcher import Watcher
from tools.A00630_MotionPathEditor.app.ui.speed_graph import SpeedPanel
from tools.A00630_MotionPathEditor.app.ui.ghost_mesh_list import GhostMeshList
from tools.A00630_MotionPathEditor.app.ui.path_list import PathList, LOCK_TOOLTIP

WINDOW_OBJECT_NAME = "JUN_A00630_MotionPathEditor_window"
OPTVAR = "JUN_A00630_"
# v01.24 - 툴 창에서만 다른 기본값 (코어 PathManager 기본은 그대로 - 헤드리스 · 다른 호출부는 Edit 로 시작)
UI_DEFAULTS = {"new_paths_view": True}
#: 진행 팝업을 띄울 굽기 크기 (대상 수 x 프레임 수)
PROGRESS_THRESHOLD = 2000

#: v01.13 Path 탭 `Drag in` 줄 보이기 (사용자 요청으로 숨김 - True 로 돌리면 다시 보인다)
SHOW_DRAG_IN = False

_PLANE_ITEMS = (
    ("View", picking.PLANE_VIEW, "Move in the plane facing the camera (default)."),
    ("Ground", picking.PLANE_GROUND, "Move on the horizontal plane (world XZ) through the key."),
    ("X", picking.AXIS_X, "Move along world X only."),
    ("Y", picking.AXIS_Y, "Move along world Y only."),
    ("Z", picking.AXIS_Z, "Move along world Z only."),
)


class MainWindow(QWidget):

    def __init__(self):
        super().__init__(maya_main_window())
        self.setObjectName(WINDOW_OBJECT_NAME)
        self.setWindowTitle("Motion Path Editor v{0}".format(VERSION))
        self.setWindowFlags(Qt.Window)
        self.resize(480, 760)

        draw_nodes.ensure_plugin()
        draw_nodes.delete_all()                 # 이전 세션이 남긴 그리기 노드
        self.manager = pm.PathManager(log=self.log)
        self.manager.settings.update(UI_DEFAULTS)           # v01.24 새 경로는 View 로 (사용자 요청) - 저장값이 있으면 그것
        self.manager.progressive = True                     # v01.26 무거운 다시 굽기는 idle 에 나눠서 (계획서 §9 V3)
        self._load_settings()
        self.watcher = Watcher(self.manager, on_scene_change=self._on_scene_change)
        # v01.29 메시 고스트 - 경로와 독립(사용자 결정): 따로 계산 · 캐시 · 콜백. 같이 보는 것은 설정 dict 와 Range 뿐.
        # 경로 편집 세션(드래그 · 획) 중에는 고스트 굽기를 미룬다 - 경로 Watcher 의 busy 를 읽기만 한다.
        self.ghost = mesh_ghost.MeshGhostManager(self.manager.settings, frame_range=self.manager.frame_range,
                                                 log=self.log)
        self.ghost_watcher = GhostWatcher(self.ghost, is_busy=lambda: self.watcher.busy)
        self.context = None                     # 편집 컨텍스트 (Edit Path 를 처음 켤 때 만든다)
        self.curve_dialog = None                # v01.09 폴오프 커브 팝업 (처음 열 때 만든다)
        self._syncing = False

        self.build_ui()
        self._show_modes()                                  # v01.24 View / Edit 버튼 처음 상태
        self.manager.view_refresh = self._refresh_view
        self.watcher.start()
        self.ghost.view_refresh = self._refresh_ghost_view
        self.ghost.listeners.append(self._show_ghost_status)
        self.ghost_watcher.start()
        self._sync_show()
        # v01.01 - Q 를 누르거나 다른 마야 툴로 바꾸면 편집 모드가 꺼진다 → 버튼(빨강)도 따라 끈다
        self._tool_cb = om.MEventMessage.addEventCallback("ToolChanged", self._on_tool_changed)
        self.slider_style = JUN_mod_sliderStyle_qt_v01(self)
        if draw_nodes.replaced_plugin:              # v01.07 - 마야에 남아 있던 옛 플러그인을 새것으로 바꿨다
            self.log("[Info] Replaced the old Motion Path plugin (v{0}) loaded in this Maya session.{1}".format(
                draw_nodes.replaced_plugin,
                " The undo queue was cleared once to do it." if draw_nodes.replaced_flushed_undo else ""))
            draw_nodes.replaced_plugin = None

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        root = QVBoxLayout(self)

        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        help_menu = self.menu_bar.addMenu("Help")
        help_menu.addAction("About").triggered.connect(self.show_about)
        # v01.19 - 진단 메뉴 (live upstream 계획서 §10-3 U0). 켠 동안만, 저장하지 않는다.
        debug_menu = self.menu_bar.addMenu("Debug")
        self.act_undo_probe = debug_menu.addAction("Undo probe (log)")
        self.act_undo_probe.setCheckable(True)
        self.act_undo_probe.setToolTip(
            "After every undo / redo, log how the path compares with the scene at a few frames\n"
            "(tool value, time-context bake, time move, viewport) right away, after 100 ms and 500 ms,\n"
            "and once more after marking every upstream node dirty. For finding why a path does not follow Ctrl+Z.")
        self.act_undo_probe.toggled.connect(self.set_undo_probe)
        root.addWidget(self.menu_bar)

        desc = QLabel(
            "Draw the motion of objects / joints as a path, then drag the keys\n"
            "on the path to change the animation. Speed tab: see and smooth the timing.\n"
            "Ctrl+Z undoes a drag or a stroke in one step.")
        desc.setAlignment(Qt.AlignCenter)
        root.addWidget(desc)

        # ---- 경로 목록 (공용 TSL : Set / Add / Del 로 대상을 고르면 경로가 맞춰진다)
        # v01.32 - 행 잠금 (사용자 요청): 박스를 켠 행은 Set Selected / Add / Del / Up / Down 에도 제자리 (app/ui/path_list.py)
        self.tsl_paths = PathList(
            title="Paths", select_label="Set Selected", show_order=False, show_sort=False,
            list_hint_height=120, log_callback=self.log)
        self.tsl_paths.list_widget.setToolTip(LOCK_TOOLTIP)
        # v01.33 - 행의 눈 아이콘 · 제목 줄 Show All = 그 오브젝트의 경로를 뷰포트에 그릴지 (사용자 요청)
        self.tsl_paths.visibilityChanged.connect(self._on_path_visibility)
        model = self.tsl_paths.list_widget.model()
        for sig in (model.rowsInserted, model.rowsRemoved, model.modelReset):
            sig.connect(self._on_paths_changed)
        # v01.30 - 탭을 바꿔도 Paths 리스트 높이는 그대로 (사용자 요청). tabFit 이 탭마다 창 높이를 맞추고(화면보다 길면 잘린다)
        # stretch 를 가진 위젯이 그 차이를 나눠 가져 리스트가 194 / 240 / 210 px 로 바뀌었다 → 세로 고정(자기 sizeHint), stretch 0.
        # 탭 차이는 탭 영역 · 로그창이 받는다.
        self.tsl_paths.setSizePolicy(self.tsl_paths.sizePolicy().horizontalPolicy(), QSizePolicy.Fixed)
        root.addWidget(self.tsl_paths, 0)
        root.addLayout(self._build_mode_row())
        # v01.28 - 경로 Range 는 탭 밖 (사용자 요청: Path · Speed 어느 탭에서든 보이게)
        root.addWidget(self._build_range_group())
        # v01.29 - 무엇을 그릴지 (경로 / 메시 고스트) - Range 처럼 어느 탭에서든 보이게
        root.addLayout(self._build_show_row())

        # v01.04 - 탭: Path (기존 설정 · 편집) / Speed (속도 그래프 · Smooth)
        self.tabs = QTabWidget()
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.addWidget(self._build_layer_group())
        lay.addWidget(self._build_display_group())
        lay.addStretch(1)
        self.tabs.addTab(page, "Path")
        self.tabs.setTabToolTip(0, "Animation layer and display of the paths.")
        self.speed_panel = SpeedPanel(self.manager, self.watcher, self.log, self._save)
        # v01.12 - Speed 탭 위쪽 Edit Path. 두 버튼은 같은 편집 툴 하나를 켜고 끄며 늘 같은 상태다
        self.speed_panel.btn_edit.toggled.connect(self.set_edit_mode)
        # v01.15 - Path 탭의 Edit 묶음(Edit Path · Refresh · Manipulator · Falloff · 선택)을 Speed 탭 맨 아래로 (사용자 요청).
        # 같은 탭에 Edit Path 가 둘이 되므로 위쪽 버튼은 숨긴다(동기화 코드는 그대로 - 다시 보이게 해도 맞는다).
        self.speed_panel.layout().addWidget(self._build_edit_group())
        self.speed_panel.btn_edit.setVisible(False)
        self.tabs.addTab(self.speed_panel, "Speed")
        # v01.29 - 메시 고스트 (어니언 스킨) 탭
        self.tabs.addTab(self._build_ghost_tab(), "Ghost")
        self.tabs.setTabToolTip(2, "Ghost meshes before / after the current frame (onion skin).")
        self.tabs.setTabToolTip(1, "Speed graph (timing, smoothing) and Edit Path: edit the paths in the viewport "
                                   "(points, falloff, manipulator) while the graph follows.")
        root.addWidget(self.tabs, 2)

        self.log_view = JUN_mod_log_qt_v01(window_title="Motion Path Editor - Log",
                                           object_name="JUN_A00630_MotionPathEditor_log_window")
        self.log_view.setMinimumHeight(90)
        root.addWidget(self.log_view, 1)
        self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs)

    # ---------------------------------------------------------------- v01.29 Show · Ghost 탭 (mesh ghost 계획서 §3-8)
    def _build_show_row(self):
        row = QHBoxLayout()
        row.addWidget(QLabel("Show"))
        self.show_buttons = QButtonGroup(self)
        for label, value, tip in (
                ("Paths + Ghosts", mesh_ghost.SHOW_BOTH, "Draw the motion paths and the ghost meshes."),
                ("Paths only", mesh_ghost.SHOW_PATHS, "Draw the motion paths only. Ghosts are not computed."),
                ("Ghosts only", mesh_ghost.SHOW_GHOSTS,
                 "Draw the ghost meshes only. Paths are hidden and Edit Path is turned off.")):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            rb.setProperty("show", value)
            rb.setChecked(self.manager.settings.get("show", mesh_ghost.SHOW_BOTH) == value)
            self.show_buttons.addButton(rb)
            row.addWidget(rb)
        row.addStretch(1)
        self.show_buttons.buttonClicked.connect(self._on_show_changed)
        return row

    def _build_ghost_tab(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 2, 2, 2)
        s = self.manager.settings
        self.tsl_ghost = GhostMeshList(
            title="Ghost Meshes", select_label="Set Selected", show_order=False, show_sort=False,
            list_hint_height=80, log_callback=self.log)
        self.tsl_ghost.list_widget.setToolTip(
            "Meshes to ghost. Select faces (or vertices / edges) to ghost only that part of a mesh.")
        self.tsl_ghost.on_picked = self._on_ghost_picked
        model = self.tsl_ghost.list_widget.model()
        model.rowsRemoved.connect(self._on_ghost_rows_removed)
        self.tsl_ghost.list_widget.itemSelectionChanged.connect(self._show_ghost_status)
        lay.addWidget(self.tsl_ghost, 1)

        faces = QHBoxLayout()
        faces.addWidget(QLabel("Faces"))
        self.btn_ghost_whole = QPushButton("Whole Mesh")
        self.btn_ghost_whole.setToolTip("Ghost the whole mesh again (the picked meshes, or all).")
        self.btn_ghost_whole.clicked.connect(lambda *_: self.on_ghost_whole())
        self.btn_ghost_faces = QPushButton("Select Faces")
        self.btn_ghost_faces.setToolTip("Select in Maya the faces that are ghosted (the picked meshes, or all).")
        self.btn_ghost_faces.clicked.connect(lambda *_: self.on_ghost_select_faces())
        faces.addWidget(self.btn_ghost_whole)
        faces.addWidget(self.btn_ghost_faces)
        self.lbl_ghost_faces = QLabel("")
        faces.addWidget(self.lbl_ghost_faces, 1)
        lay.addLayout(faces)

        frames = QHBoxLayout()
        frames.addWidget(QLabel("Frames"))
        self.sp_ghost_before = self._ghost_spin(frames, "Before", "ghost_before", 0, mesh_ghost.MAX_COUNT,
                                                "Ghosts before the current frame.")
        self.sp_ghost_after = self._ghost_spin(frames, "After", "ghost_after", 0, mesh_ghost.MAX_COUNT,
                                               "Ghosts after the current frame.")
        self.sp_ghost_step = self._ghost_spin(frames, "Step", "ghost_step", 1, mesh_ghost.MAX_STEP,
                                              "Frames between ghosts.")
        self.cb_ghost_clip = QCheckBox("Clip to Range")
        self.cb_ghost_clip.setToolTip("No ghosts outside the Range above.")
        self.cb_ghost_clip.setChecked(bool(s.get("ghost_clip", True)))
        self.cb_ghost_clip.toggled.connect(lambda on: self._set_ghost("ghost_clip", bool(on)))
        frames.addWidget(self.cb_ghost_clip)
        frames.addStretch(1)
        lay.addLayout(frames)

        style = QHBoxLayout()
        style.addWidget(QLabel("Style"))
        self.ghost_style_buttons = QButtonGroup(self)
        for label, value, tip in (
                ("Shaded", mesh_ghost.STYLE_SHADED, "See-through shaded meshes - blue before, orange after."),
                ("Wireframe (template)", mesh_ghost.STYLE_WIRE,
                 "Gray wireframe, like an object in a display layer set to T (template).")):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            rb.setProperty("ghostStyle", value)
            rb.setChecked(s.get("ghost_style", mesh_ghost.STYLE_SHADED) == value)
            self.ghost_style_buttons.addButton(rb)
            style.addWidget(rb)
        style.addStretch(1)
        self.ghost_style_buttons.buttonClicked.connect(self._on_ghost_style)
        lay.addLayout(style)

        opacity = QHBoxLayout()
        title = QLabel("Opacity")
        title.setMinimumWidth(80)
        self.sl_ghost_opacity = QSlider(Qt.Horizontal)
        self.sl_ghost_opacity.setRange(5, 100)
        self.sl_ghost_opacity.setValue(int(round(float(s.get("ghost_opacity", 0.35)) * 100)))
        self.sl_ghost_opacity.setToolTip("Opacity of the nearest shaded ghost (farther ones fade).")
        self.lbl_ghost_opacity = QLabel("{0:.2f}".format(self.sl_ghost_opacity.value() / 100.0))
        self.lbl_ghost_opacity.setMinimumWidth(32)
        self.sl_ghost_opacity.valueChanged.connect(self._on_ghost_opacity)
        opacity.addWidget(title)
        opacity.addWidget(self.sl_ghost_opacity, 1)
        opacity.addWidget(self.lbl_ghost_opacity)
        lay.addLayout(opacity)

        checks = QHBoxLayout()
        self.cb_ghost_tint = QCheckBox("Tint wireframe")
        self.cb_ghost_tint.setToolTip("Color the wireframe ghosts blue before / orange after instead of gray.")
        self.cb_ghost_tint.setChecked(bool(s.get("ghost_tint_wire", False)))
        self.cb_ghost_tint.toggled.connect(lambda on: self._set_ghost("ghost_tint_wire", bool(on), bake=False))
        self.cb_ghost_playing = QCheckBox("Hide while playing")
        self.cb_ghost_playing.setToolTip("No ghosts during playback (keeps playback fast).")
        self.cb_ghost_playing.setChecked(bool(s.get("ghost_hide_playing", True)))
        self.cb_ghost_playing.toggled.connect(lambda on: self._set_ghost("ghost_hide_playing", bool(on)))
        self.btn_ghost_refresh = QPushButton("Refresh")
        self.btn_ghost_refresh.setToolTip("Compute the ghosts again (after a change the tool did not notice, "
                                          "e.g. an unkeyed value typed in the Channel Box).")
        self.btn_ghost_refresh.clicked.connect(lambda *_: self.on_ghost_refresh())
        checks.addWidget(self.cb_ghost_tint)
        checks.addWidget(self.cb_ghost_playing)
        checks.addStretch(1)
        checks.addWidget(self.btn_ghost_refresh)
        lay.addLayout(checks)

        self.lbl_ghost_status = QLabel("")
        lay.addWidget(self.lbl_ghost_status)
        self._sync_ghost_style_enabled()
        return page

    def _ghost_spin(self, layout, label, key, lo, hi, tip):
        layout.addWidget(QLabel(label))
        sp = QSpinBox()
        sp.setRange(lo, hi)
        sp.setValue(int(self.manager.settings.get(key, lo)))
        sp.setToolTip(tip)
        sp.valueChanged.connect(lambda v, k=key: self._set_ghost(k, int(v)))
        layout.addWidget(sp)
        return sp

    def _build_range_group(self):
        box = QGroupBox("Range")
        outer = QVBoxLayout(box)
        lay = QHBoxLayout()
        self.range_buttons = QButtonGroup(self)
        for label, value, tip in (("Playback", pm.RANGE_PLAYBACK, "The playback range of the time slider."),
                                  ("Scene", pm.RANGE_SCENE, "The animation start / end of the scene."),
                                  ("Custom", pm.RANGE_CUSTOM, "The frames set below.")):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            rb.setProperty("rangeMode", value)
            rb.setChecked(self.manager.settings["range"] == value)
            self.range_buttons.addButton(rb)
            lay.addWidget(rb)
        lay.addStretch(1)
        outer.addLayout(lay)
        # v01.01 - Custom 시작 · 끝 = A00110 과 같은 공용 위젯 (Get Current 칸마다 + Get Sel Range 두 칸 함께)
        self.range_edit = JUN_mod_timeRange_qt.JUN_mod_timeRange_qt_v01(
            start_value=int(self.manager.settings["custom_start"]),
            end_value=int(self.manager.settings["custom_end"]), log_callback=self.log)
        self.range_edit.setToolTip("Custom range. Get Current: the current frame. "
                                   "Get Sel Range: the first and last selected keyframe.")
        self.range_edit.changed.connect(self._on_range_changed)
        outer.addWidget(self.range_edit)
        self.range_buttons.buttonClicked.connect(lambda *_: self._on_range_changed())
        self._sync_range_enabled()
        return box

    def _build_layer_group(self):
        """v01.03 - 편집할 애니메이션 레이어. 경로는 늘 모든 레이어를 합친 실제 움직임, 키 점 · 끌기는 고른 레이어만."""
        box = QGroupBox("Animation Layer")
        lay = QVBoxLayout(box)
        self.layer_list = QListWidget()
        self.layer_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.layer_list.setMaximumHeight(96)
        self.layer_list.setToolTip(
            "The layer whose keys are shown and dragged. Dragging changes only this layer's keys.\n"
            "The path always shows the motion of every layer combined (what really moves).\n"
            "A greyed path: the object is not in this layer, or the layer is locked / muted / weight 0.")
        self.layer_list.itemSelectionChanged.connect(self._on_layer_picked)
        lay.addWidget(self.layer_list)
        row = QHBoxLayout()
        self.lbl_layer = QLabel("")
        row.addWidget(self.lbl_layer, 1)
        btn = QPushButton("Reload Layers")
        btn.setToolTip("Read the animation layers of the scene again (after adding / deleting / renaming one).")
        btn.clicked.connect(self.reload_layers)
        row.addWidget(btn)
        lay.addLayout(row)
        self._layer_syncing = False
        self.reload_layers()
        return box

    def reload_layers(self, *args):
        """씬의 레이어로 목록을 다시 채우고, 편집 레이어를 고른다(없으면 Base)."""
        current = self.manager.edit_layer()
        self._layer_syncing = True
        try:
            self.layer_list.clear()
            for name in ch.scene_layers():
                item = QListWidgetItem(name)
                self.layer_list.addItem(item)
                if name == current:
                    item.setSelected(True)
            if not self.layer_list.selectedItems() and self.layer_list.count():
                self.layer_list.item(0).setSelected(True)
        finally:
            self._layer_syncing = False
        self._show_layer()

    def _show_layer(self):
        self.lbl_layer.setText("Editing: {0}".format(self.manager.edit_layer()))

    def _on_layer_picked(self):
        if self._layer_syncing:
            return
        items = self.layer_list.selectedItems()
        if not items:
            return
        name = items[0].text()
        if name == self.manager.edit_layer():
            return
        try:
            if self.context is not None:
                self.context._finalize()                # 끄는 중인 드래그가 있으면 취소
            self._with_progress(lambda prog: self.manager.set_edit_layer(name, progress=prog),
                                len(self.manager.caches))
            self._save("edit_layer")
            self.log("[OK] Editing the animation layer {0} - the path stays the combined motion.".format(
                self.manager.edit_layer()))
        except Exception as exc:                           # noqa: BLE001
            self.log("[FAIL] Layer change failed : {0}".format(exc))
        self._show_layer()

    # ---------------------------------------------------------------- v01.23 Mode (View / Edit) - live upstream 계획서 §9 V1
    def _build_mode_row(self):
        row = QHBoxLayout()
        row.addWidget(QLabel("Mode"))
        self.btn_view = QPushButton("View")
        self.btn_view.setToolTip(
            "Selected paths (or all, if none is selected) become view only: drawn and kept up to date,\n"
            "but their keys are hidden and cannot be picked, dragged or brushed.\n"
            "Paths whose translate is driven (constraint, expression ...) are always view only.")
        self.btn_view.clicked.connect(lambda *_: self.set_path_mode(True))   # clicked 는 checked 를 넘긴다
        self.btn_edit_mode = QPushButton("Edit")
        self.btn_edit_mode.setToolTip("Selected paths (or all, if none is selected) can be edited again.")
        self.btn_edit_mode.clicked.connect(lambda *_: self.set_path_mode(False))
        # v01.24 - 지금 대상(고른 경로, 없으면 전부)의 모드를 연한 빨강으로 (섞여 있으면 둘 다 끔). 상태는 _show_modes 가 맞춘다
        for btn in (self.btn_view, self.btn_edit_mode):
            btn.setCheckable(True)
            apply_pin_style(btn)
        self.cb_new_view = QCheckBox("New paths: View")
        self.cb_new_view.setToolTip("Paths added to the list from now on start as view only.")
        self.cb_new_view.setChecked(bool(self.manager.settings.get("new_paths_view", False)))
        self.cb_new_view.toggled.connect(self._on_new_view_toggled)
        self.lbl_mode = QLabel("")
        self.tsl_paths.list_widget.itemSelectionChanged.connect(self._show_modes)
        for wdg in (self.btn_view, self.btn_edit_mode):
            row.addWidget(wdg)
        row.addWidget(self.cb_new_view)
        row.addStretch(1)
        row.addWidget(self.lbl_mode)
        return row

    def _on_new_view_toggled(self, on):
        self._set("new_paths_view", bool(on), redraw=False)
        self._show_modes()

    def _mode_targets(self):
        """Mode 버튼이 바꿀 경로 키 - 목록에서 고른 것, 없으면 전부."""
        nodes = self.tsl_paths.selected_nodes() or self.tsl_paths.get_all_nodes()
        keys = []
        for n in nodes:
            uuid = (cmds.ls(n, uuid=True) or [""])[0]
            if uuid in self.manager.caches:
                keys.append(uuid)
        return keys

    def set_path_mode(self, view):
        keys = self._mode_targets()
        if not keys:                                        # 경로가 없으면 새 경로의 모드를 바꾼다 (v01.24)
            self.cb_new_view.setChecked(bool(view))
            self.log("[OK] New paths will start as {0}.".format("View" if view else "Edit"))
            self._show_modes()
            return
        changed = self.manager.set_view(keys, view)
        stuck = [self.manager.caches[k].label for k in keys if not view and self.manager.caches[k].t_baked]
        self.log("[OK] {0} path(s) set to {1}.".format(changed, "View" if view else "Edit") +
                 (" Still view only (translate is driven): {0}.".format(", ".join(stuck)) if stuck else ""))
        self._show_modes()
        self._refresh_view()

    def _show_modes(self):
        """상태 글 + 목록 항목 표시 (View 경로 = 기울임, 툴팁)."""
        try:
            caches = self.manager.cache_list()
            n_view = sum(1 for c in caches if c.is_view)
            self.lbl_mode.setText("{0} of {1} view only".format(n_view, len(caches)) if caches else "")
            targets = [self.manager.caches[k] for k in self._mode_targets()]
            all_view = bool(targets) and all(c.is_view for c in targets)
            all_edit = bool(targets) and all(not c.is_view for c in targets)
            if not targets:                                  # 경로가 없으면 새 경로가 될 모드를 보여 준다
                all_view = bool(self.manager.settings.get("new_paths_view"))
                all_edit = not all_view
            for btn, on in ((self.btn_view, all_view), (self.btn_edit_mode, all_edit)):
                btn.blockSignals(True)
                btn.setChecked(on)
                btn.blockSignals(False)
            lw = self.tsl_paths.list_widget
            for i in range(lw.count()):
                item = lw.item(i)
                data = item.data(JUN_mod_tsl_qt.UUID_ROLE)
                uuid = data[0] if isinstance(data, (tuple, list)) and data else data
                cache = self.manager.caches.get(uuid)
                font = item.font()                           # 툴팁은 TSL 이 전체 경로로 쓴다 - 건드리지 않는다
                font.setItalic(bool(cache is not None and cache.is_view))
                item.setFont(font)
        except RuntimeError:
            pass                                            # 창이 닫히는 중

    def _build_display_group(self):
        box = QGroupBox("Display")
        lay = QVBoxLayout(box)
        checks = QHBoxLayout()
        s = self.manager.settings
        self.cb_dots = QCheckBox("Frame dots")
        self.cb_dots.setToolTip("A dot on every frame - their spacing shows the speed.")
        self.cb_keys = QCheckBox("Keys")
        self.cb_keys.setToolTip("Big dots on the keys - drag them in Edit Path.")
        self.cb_numbers = QCheckBox("Frame numbers")
        self.cb_numbers.setToolTip("The frame number next to every key.")
        for cb, key in ((self.cb_dots, "show_dots"), (self.cb_keys, "show_keys"), (self.cb_numbers, "show_numbers")):
            cb.setChecked(bool(s[key]))
            cb.toggled.connect(lambda on, k=key: self._set(k, bool(on)))
            checks.addWidget(cb)
        checks.addStretch(1)
        lay.addLayout(checks)
        self.sl_line = self._slider_row(lay, "Line width", "line_width", 1, 8)
        self.sl_dot = self._slider_row(lay, "Dot size", "dot_size", 1, 12)
        self.sl_key = self._slider_row(lay, "Key size", "key_size", 4, 20)
        return box

    def _slider_row(self, layout, label, key, lo, hi):
        row = QHBoxLayout()
        title = QLabel(label)
        title.setMinimumWidth(80)
        slider = QSlider(Qt.Horizontal)
        slider.setRange(lo, hi)
        slider.setValue(int(round(self.manager.settings[key])))
        value = QLabel(str(slider.value()))
        value.setMinimumWidth(24)
        slider.valueChanged.connect(lambda v, k=key, lbl=value: (lbl.setText(str(v)), self._set(k, float(v))))
        row.addWidget(title)
        row.addWidget(slider, 1)
        row.addWidget(value)
        layout.addLayout(row)
        return slider

    def _build_edit_group(self):
        box = QGroupBox("Edit")
        lay = QVBoxLayout(box)
        row = QHBoxLayout()
        self.btn_edit = QPushButton("Edit Path")
        self.btn_edit.setCheckable(True)
        self.btn_edit.setMinimumHeight(34)
        self.btn_edit.setToolTip(
            "Turn the path edit tool on / off.\n"
            "Click a key or a frame dot: select it (Shift: add / remove, Ctrl: remove). Drag on empty space: box select.\n"
            "Drag a selected key: move it (and the other selected keys) - the animation follows.\n"
            "Tap b: falloff on / off. Hold b and drag left / right: falloff radius (Ctrl+Shift + drag works too).\n"
            "The manipulator on the selection moves / rotates it (w / e switch).\n"
            "Right mouse while dragging: cancel. Alt + drag: Maya camera. Q: back to the select tool.")
        self.btn_edit.toggled.connect(self.set_edit_mode)
        # v01.01 - 켜져 있으면 연한 빨강 (공용 pin_style : 체크형 토글 = 켜짐 연한 빨강)
        apply_pin_style(self.btn_edit)
        row.addWidget(self.btn_edit, 2)
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setMinimumHeight(34)
        self.btn_refresh.setToolTip(
            "Bake the paths again from scratch (frame range, layers, new parents / constraints).\n"
            "Key edits of the path's own keys - and, with 'Follow upstream edits', of parents / constraint targets /\n"
            "drivers - show at once without it.")
        self.btn_refresh.clicked.connect(self.on_refresh)
        row.addWidget(self.btn_refresh, 1)
        lay.addLayout(row)

        # v01.16 - 위쪽 컨트롤러(부모 · 컨스트레인트 대상 · 드라이버) 키를 고치면 그 프레임만 다시 굽는다 (live upstream 계획서)
        self.cb_follow = QCheckBox("Follow upstream edits")
        self.cb_follow.setToolTip(
            "When a key of a controller that moves this path from above changes (parent, constraint target, driver,\n"
            "animation layer weight), re-bake only the frames whose value changed.\n"
            "Off: the path keeps its old parent motion until you press Refresh (for very heavy scenes).")
        self.cb_follow.setChecked(bool(self.manager.settings.get("follow_upstream", True)))
        self.cb_follow.toggled.connect(self.on_follow_toggled)
        lay.addWidget(self.cb_follow)

        # v01.13 - Drag in 줄은 숨긴다(사용자: 필요 없다 - 매니퓰레이터 축 · 평면이 대신한다). 코드 · 설정은 남겨 두고,
        # 숨긴 동안은 기본 View 로 움직인다(예전에 고른 Y · Ground 가 보이지 않게 계속 먹지 않도록 - 저장값은 그대로).
        self.plane_row = QWidget()
        plane = QHBoxLayout(self.plane_row)
        plane.setContentsMargins(0, 0, 0, 0)
        plane.addWidget(QLabel("Drag in"))
        self.plane_buttons = QButtonGroup(self)
        for label, value, tip in _PLANE_ITEMS:
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            rb.setProperty("plane", value)
            rb.setChecked(self.manager.settings["plane"] == value)
            self.plane_buttons.addButton(rb)
            plane.addWidget(rb)
        plane.addStretch(1)
        self.plane_buttons.buttonClicked.connect(
            lambda btn: self._set("plane", btn.property("plane"), redraw=False))
        lay.addWidget(self.plane_row)
        self.plane_row.setVisible(SHOW_DRAG_IN)
        if not SHOW_DRAG_IN:
            self.manager.settings["plane"] = picking.PLANE_VIEW
        lay.addLayout(self._build_manip_row())
        lay.addLayout(self._build_falloff_row())
        self.lbl_selection = QLabel("")
        lay.addWidget(self.lbl_selection)
        return box

    def _build_manip_row(self):
        """v01.11 매니퓰레이터 - Move / Rotate (뷰포트에서 w / e), 축 World / Path."""
        s = self.manager.settings
        row = QHBoxLayout()
        row.addWidget(QLabel("Manipulator"))
        self.manip_buttons = QButtonGroup(self)
        for label, value, tip in (("Move", "move", "Arrows, planes and the centre square move the selected points (w)."),
                                  ("Rotate", "rotate", "Rings turn the selected points around their centre (e).")):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            rb.setProperty("manip", value)
            rb.setChecked(s["manip_mode"] == value)
            self.manip_buttons.addButton(rb)
            row.addWidget(rb)
        self.manip_buttons.buttonClicked.connect(lambda btn: self._set("manip_mode", btn.property("manip")))
        row.addSpacing(12)
        row.addWidget(QLabel("Axes"))
        self.axes_buttons = QButtonGroup(self)
        for label, value, tip in (("World", "world", "World X / Y / Z."),
                                  ("Path", "path", "Along the path (X), up (Y) and side (Z) at the selected points.")):
            rb = QRadioButton(label)
            rb.setToolTip(tip)
            rb.setProperty("axes", value)
            rb.setChecked(s["manip_axes"] == value)
            self.axes_buttons.addButton(rb)
            row.addWidget(rb)
        self.axes_buttons.buttonClicked.connect(lambda btn: self._set("manip_axes", btn.property("axes")))
        row.addStretch(1)
        return row

    def _build_falloff_row(self):
        """v01.09 폴오프 - 켜기 · 반경(프레임) · 커브. 뷰포트에서 b 톡 = 켜기 / 끄기, b + 끌기 = 반경."""
        s = self.manager.settings
        row = QHBoxLayout()
        self.cb_falloff = QCheckBox("Falloff")
        self.cb_falloff.setChecked(bool(s["falloff_on"]))
        self.cb_falloff.setToolTip(
            "Points around the selected ones follow too, less the farther they are (soft selection). "
            "The distance is measured along the path in frames, so a loop never pulls in far frames. "
            "In the viewport (Edit Path on): tap b = on / off, hold b + drag left / right = radius.")
        self.cb_falloff.toggled.connect(lambda on: self._set("falloff_on", bool(on)))
        row.addWidget(self.cb_falloff)
        row.addWidget(QLabel("Radius"))
        self.sp_falloff = QDoubleSpinBox()
        self.sp_falloff.setRange(0.0, 2000.0)
        self.sp_falloff.setDecimals(1)
        self.sp_falloff.setSingleStep(1.0)
        self.sp_falloff.setSuffix(" fr")
        self.sp_falloff.setKeyboardTracking(False)
        self.sp_falloff.setValue(float(s["falloff_radius"]))
        self.sp_falloff.setToolTip("Falloff radius in frames along the path (b + drag in the viewport sets it too).")
        self.sp_falloff.valueChanged.connect(lambda v: self._set("falloff_radius", float(v)))
        row.addWidget(self.sp_falloff)
        btn = QPushButton("Curve...")
        btn.setToolTip("The shape of the falloff: left = the selected point, right = the end of the radius.")
        btn.clicked.connect(self.show_falloff_curve)
        row.addWidget(btn)
        row.addStretch(1)
        return row

    def show_falloff_curve(self, *args):
        if self.curve_dialog is None:
            curve = falloff.curve_from_text(self.manager.settings["falloff_curve"])
            base = falloff.default_curve()
            self.curve_dialog = JUN_mod_falloffCurve_qt.JUN_mod_falloffCurveDialog_qt_v01(
                self, title="Falloff curve", points=curve["points"], interp=curve["interp"],
                tangents=curve.get("tangents"), reset_points=base["points"], reset_interp=base["interp"],
                info="X = from the selected point (left) to the end of the radius (right). Y = how much a point follows.")
            self.curve_dialog.changed.connect(self._on_falloff_curve)
        self.curve_dialog.show()
        self.curve_dialog.raise_()

    def _on_falloff_curve(self):
        dlg = self.curve_dialog
        self._set("falloff_curve", falloff.curve_to_text(dlg.points(), dlg.interpolation(), dlg.tangents()))

    def _on_context_setting(self, key):
        """편집 컨텍스트가 설정을 바꿨다 (b 톡 · b 끌기) - 저장하고 칸을 맞춘다 (v01.09)."""
        self._save(key)
        s = self.manager.settings
        self.cb_falloff.blockSignals(True)
        self.cb_falloff.setChecked(bool(s["falloff_on"]))
        self.cb_falloff.blockSignals(False)
        self.sp_falloff.blockSignals(True)
        self.sp_falloff.setValue(float(s["falloff_radius"]))
        self.sp_falloff.blockSignals(False)
        for btn in self.manip_buttons.buttons():                # v01.11 w / e
            btn.setChecked(btn.property("manip") == s["manip_mode"])
        self._show_selection()

    # ==================================================================
    # 설정
    # ==================================================================

    def _load_settings(self):
        s = self.manager.settings
        for key, default in pm.DEFAULT_SETTINGS.items():
            name = OPTVAR + key
            if not cmds.optionVar(exists=name):
                continue
            raw = cmds.optionVar(q=name)
            try:
                s[key] = type(default)(raw) if not isinstance(default, bool) else bool(int(raw))
            except (TypeError, ValueError):
                s[key] = default

    def _save(self, key):
        value = self.manager.settings[key]
        name = OPTVAR + key
        if isinstance(value, bool) or isinstance(value, int):
            cmds.optionVar(intValue=(name, int(value)))
        elif isinstance(value, float):
            cmds.optionVar(floatValue=(name, value))
        else:
            cmds.optionVar(stringValue=(name, str(value)))

    # ---------------------------------------------------------------- v01.29 메시 고스트 동작
    def _refresh_ghost_view(self):
        try:
            cmds.refresh(currentView=True, force=True)
        except Exception:                                  # noqa: BLE001
            pass

    def _set_ghost(self, key, value, bake=True):
        """고스트 설정 - 경로는 다시 그리지 않는다 (독립). bake=False 면 그리기 데이터만."""
        self.manager.settings[key] = value
        self._save(key)
        if bake:
            self.ghost_watcher.schedule()
        else:
            self.ghost.refresh_payload()
        self._show_ghost_status()

    def _on_ghost_style(self, button):
        self._set_ghost("ghost_style", button.property("ghostStyle"), bake=False)
        self._sync_ghost_style_enabled()

    def _on_ghost_opacity(self, value):
        self.lbl_ghost_opacity.setText("{0:.2f}".format(value / 100.0))
        self._set_ghost("ghost_opacity", value / 100.0, bake=False)

    def _sync_ghost_style_enabled(self):
        wire = self.manager.settings.get("ghost_style") == mesh_ghost.STYLE_WIRE
        self.sl_ghost_opacity.setEnabled(not wire)
        self.cb_ghost_tint.setEnabled(wire)

    def _on_show_changed(self, button):
        value = button.property("show")
        self.manager.settings["show"] = value
        self._save("show")
        self._sync_show()
        self.manager.redraw()                              # 경로: Ghosts only 면 안 그림
        self.ghost_watcher.schedule()                      # 고스트: Paths only 면 숨김 (계산 안 함)
        self._show_ghost_status()

    def _sync_show(self):
        """Ghosts only 면 Edit Path 를 끄고 막는다 (안 보이는 경로를 끌 수 없게)."""
        hidden = self.manager.paths_hidden()
        if hidden and any(b.isChecked() for b in self._edit_buttons()):
            self.set_edit_mode(False)
        for btn in self._edit_buttons():
            if not hasattr(btn, "_jun_tip"):
                btn._jun_tip = btn.toolTip()               # 원래 툴팁 (다시 켤 때 되돌린다)
            btn.setEnabled(not hidden)
            btn.setToolTip("Paths are hidden (Show: Ghosts only)." if hidden else btn._jun_tip)

    def _on_ghost_picked(self, action, entries, skipped):
        """GhostMeshList Set Selected / Add 직후 - 메시 한 줄 + 페이스 부분집합 (계획서 §3-10)."""
        for name in skipped:
            self.log("[WARN] Ghost: {0} has no mesh - skipped.".format(name))
        try:
            count, warnings = self.ghost.set_entries(entries, mode="add" if action == "add" else "set")
        except Exception as exc:                           # noqa: BLE001
            self.log("[FAIL] Ghost meshes : {0}".format(exc))
            return
        for w in warnings:
            self.log("[WARN] Ghost: {0}".format(w))
        parts = [it.label() + (" ({0})".format(it.describe()) if it.faces is not None else "") for it in self.ghost.items]
        if count:
            self.log("[OK] Ghost meshes: {0}.".format(", ".join(parts)))
        self.ghost_watcher.schedule()
        self._show_ghost_status()

    def _on_ghost_rows_removed(self, *args):
        """Del - 리스트에 남은 메시만 둔다 (Set Selected 가 리스트를 비우는 중이면 곧 on_picked 가 다시 맞춘다)."""
        self.ghost.keep_transforms(self.tsl_ghost.get_all_nodes())
        self.ghost_watcher.schedule()
        self._show_ghost_status()

    def on_ghost_whole(self):
        n = self.ghost.set_whole(self.tsl_ghost.selected_nodes())
        self.log("[OK] Ghost: {0} mesh(es) back to the whole mesh.".format(n) if n else
                 "[Info] Ghost: already whole meshes.")
        if n:
            self.ghost_watcher.schedule()
        self._show_ghost_status()

    def on_ghost_select_faces(self):
        names = self.ghost.face_selection(self.tsl_ghost.selected_nodes())
        if not names:
            self.log("[WARN] Ghost: no ghost meshes.")
            return
        cmds.select(names, replace=True)
        self.log("[OK] Selected the ghosted part ({0} item(s)).".format(len(names)))

    def on_ghost_refresh(self):
        if not self.ghost.items:
            self.log("[WARN] Ghost: add meshes to the Ghost Meshes list first.")
            return
        self.ghost.invalidate()
        self.ghost_watcher.schedule()
        self.log("[OK] Ghosts recomputed.")

    def _show_ghost_status(self):
        try:
            self.lbl_ghost_status.setText(self.ghost.status())
            picked = self.ghost.items_of(self.tsl_ghost.selected_nodes())
            if len(picked) == 1:
                self.lbl_ghost_faces.setText("{0}: {1}".format(picked[0].label(), picked[0].describe()))
            elif picked:
                n_part = sum(1 for it in picked if it.faces is not None)
                self.lbl_ghost_faces.setText("{0} mesh(es), {1} partial".format(len(picked), n_part))
            else:
                self.lbl_ghost_faces.setText("")
            lw = self.tsl_ghost.list_widget
            for i in range(lw.count()):
                item = lw.item(i)
                its = self.ghost.items_of([item.text()]) if item.text() else []
                if its:
                    item.setToolTip(", ".join(it.describe() for it in its))
        except RuntimeError:
            pass                                            # 창이 닫히는 중
        except Exception:                                  # noqa: BLE001
            pass

    def _set(self, key, value, redraw=True):
        self.manager.settings[key] = value
        self._save(key)
        if redraw:
            self.manager.redraw()

    # ==================================================================
    # 동작
    # ==================================================================

    def log(self, text):
        try:
            self.log_view.appendPlainText(text)
        except Exception:                                  # noqa: BLE001
            print(text)

    def _refresh_view(self):
        try:
            cmds.refresh(currentView=True, force=True)
        except Exception:                                  # noqa: BLE001
            pass
        self._show_selection()

    def _show_selection(self):
        n = self.manager.selected_count()
        if not n:
            self.lbl_selection.setText("Nothing selected")
            return
        text = "{0} point(s) selected".format(n)
        if self.manager.falloff_radius() > 0:
            parts = []
            for _cache, spans in self.manager.falloff_spans():
                parts += ["[{0:g}, {1:g}]".format(a, b) for a, b in spans]
            if parts:
                text += " - falloff " + ", ".join(parts[:4]) + (" ..." if len(parts) > 4 else "")
        self.lbl_selection.setText(text)

    def _with_progress(self, work, count):
        """굽기 - 크면 진행 팝업. work(progress) 를 부른다."""
        start, end = self.manager.frame_range()
        if count * (end - start + 1) < PROGRESS_THRESHOLD:
            return work(None)
        dlg = JUN_mod_progress_qt_v01(self, title="Motion Path Editor", message="Baking the paths...",
                                      phases=[("Baking", 100)])
        dlg.start()
        dlg.begin_phase()
        try:
            return work(dlg.callback())
        finally:
            dlg.finish()

    def _on_paths_changed(self, *args):
        if self._syncing:
            return
        self._syncing = True
        try:
            nodes = self.tsl_paths.get_all_nodes()
            new = [n for n in nodes if (cmds.ls(n, uuid=True) or [""])[0] not in self.manager.caches]
            added = self._with_progress(lambda prog: self.manager.set_targets(nodes, progress=prog), len(new))
            if added:
                self.log("[OK] Baked {0} path(s), frames {1}-{2}.".format(added, *self.manager.frame_range()))
            # 행 추가 신호가 TSL 이 항목 데이터(UUID)를 넣기 전에 온다 → 표시는 다음 이벤트 차례에
            QTimer.singleShot(0, self._show_modes)
        except Exception as exc:                           # noqa: BLE001
            self.log("[FAIL] Could not make the paths : {0}".format(exc))
        finally:
            self._syncing = False

    def _on_path_visibility(self, uuids, shown):
        """v01.33 눈 토글 - 경로를 그리기 / 안 그리기 (굽기 · 캐시는 그대로)."""
        try:
            self.manager.set_hidden(uuids, not shown)           # redraw 가 뷰도 다시 그린다
            names = []
            for u in uuids:
                names.extend(cmds.ls(u) or [])
            self.log("[OK] {0} path(s) {1}: {2}".format(len(uuids), "shown" if shown else "hidden",
                                                       ", ".join(names[:6]) + (" ..." if len(names) > 6 else "")))
        except Exception as exc:                           # noqa: BLE001
            self.log("[FAIL] Could not change path visibility : {0}".format(exc))

    def on_refresh(self, *args):
        if not self.manager.caches:
            self.log("[WARN] Add objects / joints to the Paths list first.")
            return
        try:
            self.reload_layers()                        # 레이어를 만들거나 지웠을 수 있다
            self._with_progress(lambda prog: self.manager.rebake_all(progress=prog), len(self.manager.caches))
            self.reload_layers()                        # 지워진 레이어였으면 Base 로 돌아왔다
            self.log("[OK] Re-baked {0} path(s), frames {1}-{2}.".format(len(self.manager.caches),
                                                                       *self.manager.frame_range()))
        except Exception as exc:                           # noqa: BLE001
            self.log("[FAIL] Refresh failed : {0}".format(exc))

    def on_follow_toggled(self, on):
        self._set("follow_upstream", bool(on), redraw=False)
        if not on or not self.manager.caches:
            return
        try:
            self.manager.refresh_all(edited=None)          # 꺼져 있던 동안의 위쪽 편집을 따라잡는다 (바뀐 프레임만)
            parts, rows, fulls = self.manager.last_follow
            if parts or fulls:
                self.log("[OK] Caught up with upstream edits : {0} frame(s) re-baked{1}.".format(
                    rows, ", {0} path(s) fully".format(fulls) if fulls else ""))
        except Exception as exc:                           # noqa: BLE001
            self.log("[WARN] Could not follow upstream edits : {0}".format(exc))

    # ---------------------------------------------------------------- v01.19 Debug > Undo probe
    def set_undo_probe(self, on):
        self.watcher.on_after_undo = self._run_undo_probe if on else None
        self.log("[Info] Undo probe {0}.{1}".format(
            "on" if on else "off",
            " Edit a controller key, press Ctrl+Z, then copy the [UndoProbe] lines." if on else ""))

    def _run_undo_probe(self):
        """undo 뒤 툴 갱신 직후 - idle · +100 ms · +500 ms · +500 ms(dgdirty) 단계 (타이머는 UI, 판정은 core)."""
        probe = undo_probe.UndoProbe(self.manager, self.watcher, self.log)
        try:
            probe.begin()
            probe.stage("idle")
        except Exception as exc:                           # noqa: BLE001
            self.log("[UndoProbe] failed : {0}".format(exc))
            return
        self._probe = probe                                # 타이머가 도는 동안 살려 둔다

        def later(name, dirty_all=False):
            def run():
                try:
                    probe.stage(name, dirty_all=dirty_all)
                except Exception as exc:                   # noqa: BLE001
                    self.log("[UndoProbe {0}] failed : {1}".format(name, exc))
            return run
        QTimer.singleShot(100, later("+100ms"))
        QTimer.singleShot(500, later("+500ms"))
        QTimer.singleShot(700, later("+700ms after dgdirty", dirty_all=True))

    def _sync_range_enabled(self):
        """시작 · 끝 칸과 Get Current · Get Sel Range 버튼은 Custom 일 때만."""
        self.range_edit.set_inputs_enabled(self.manager.settings["range"] == pm.RANGE_CUSTOM)

    def _on_range_changed(self, *args):
        """범위 모드 · 시작 · 끝이 바뀌면 저장하고, **실제 범위가 바뀌었을 때만** 다시 굽는다.

        공용 위젯은 칸에서 포커스만 빠져도 changed 를 보낸다 - 같은 범위로 다시 굽지 않게 비교한다.
        칸이 비었거나 숫자가 아니면 이전 값을 그대로 둔다.
        """
        before = self.manager.frame_range()
        btn = self.range_buttons.checkedButton()
        self.manager.settings["range"] = btn.property("rangeMode") if btn else pm.RANGE_PLAYBACK
        start, end = self.range_edit.start(), self.range_edit.end()
        if start is not None:
            self.manager.settings["custom_start"] = start
        if end is not None:
            self.manager.settings["custom_end"] = end
        for key in ("range", "custom_start", "custom_end"):
            self._save(key)
        self._sync_range_enabled()
        if self.manager.caches and self.manager.frame_range() != before:
            self.on_refresh()
        if self.manager.frame_range() != before and self.manager.settings.get("ghost_clip", True):
            self.ghost_watcher.schedule()                  # v01.29 Clip to Range - 고스트 프레임이 바뀐다

    def _edit_buttons(self):
        out = [self.btn_edit]
        if getattr(self, "speed_panel", None) is not None:
            out.append(self.speed_panel.btn_edit)
        return out

    def _set_edit_buttons(self, on):
        """두 Edit Path 버튼을 신호 없이 같은 상태로 (v01.12)."""
        for btn in self._edit_buttons():
            if btn.isChecked() != on:
                btn.blockSignals(True)
                btn.setChecked(on)
                btn.blockSignals(False)

    def set_edit_mode(self, on):
        """Edit Path 토글 - 편집 컨텍스트를 켜고 끈다 (GUI 전용). 어느 탭의 버튼이든 둘 다 맞춘다(v01.12)."""
        self._set_edit_buttons(bool(on))
        try:
            if self.context is None:
                from tools.A00630_MotionPathEditor.app.ui.edit_context import EditContext
                self.context = EditContext(self.manager, self.watcher, log=self.log,
                                           on_setting=self._on_context_setting)
            if on:
                if not self.manager.caches:
                    self.log("[WARN] Add objects / joints to the Paths list first.")
                self.context.activate()
                self.log("[Info] Edit Path on - click / drag the keys on the paths.")
            else:
                self.context.deactivate()
        except Exception as exc:                           # noqa: BLE001
            self.log("[FAIL] Edit Path : {0}".format(exc))
            self._set_edit_buttons(False)

    def _on_tool_changed(self, *args):
        """마야 툴이 바뀌었다 - 버튼 맞추기는 **마야가 툴 전환을 끝낸 뒤(idle)** 에 한다.

        v01.02 - 알림을 받는 즉시 `currentCtx()` 를 물으면, Edit Path 를 켜는 그 순간에 아직 이전 툴 이름이 나와
        "편집 툴 아님" 으로 보고 방금 켠 버튼을 다시 껐다(편집은 되는데 버튼이 빨갛지 않던 증상, GUI 에서만).
        """
        if getattr(self, "_tool_sync_pending", False):
            return
        self._tool_sync_pending = True
        cmds.evalDeferred(self._sync_edit_button, lowestPriority=True)

    def _sync_edit_button(self):
        """Edit Path 버튼을 실제 상태(편집 컨텍스트가 지금 툴인가)에 맞춘다. 켜짐 = 연한 빨강."""
        self._tool_sync_pending = False
        try:
            active = self.context is not None and self.context.is_active()
        except Exception:                                  # noqa: BLE001
            active = False
        try:
            if any(b.isChecked() != active for b in self._edit_buttons()):
                if not active and self.context is not None:
                    self.context._finalize()                # 끄는 중인 드래그가 있으면 취소
                self._set_edit_buttons(active)
        except RuntimeError:
            pass                                            # 미뤄 둔 사이 창이 닫혔다 (버튼이 이미 없음)

    def _on_scene_change(self):
        """새 씬 · 열기 직전: 경로를 모두 정리한다."""
        if self.context is not None:
            self.context.deactivate()
        self._set_edit_buttons(False)
        self.manager.clear()
        self.manager.settings["edit_layer"] = ""
        self._syncing = True
        try:
            self.tsl_paths.set_items([])
        finally:
            self._syncing = False
        self.ghost.clear()                                 # v01.29 메시 고스트도 (새 씬엔 그 메시가 없다)
        self.tsl_ghost.set_items([])
        cmds.evalDeferred(self.reload_layers, lowestPriority=True)      # 새 씬이 열린 뒤 그 씬의 레이어로

    def closeEvent(self, event):
        # v01.07 - __init__ 가 중간에 실패한 창(예: 플러그인 로드 실패)도 닫힐 수 있다 - 없는 것은 건너뛴다
        try:
            if getattr(self, "curve_dialog", None) is not None:
                self.curve_dialog.close()
            if getattr(self, "speed_panel", None) is not None:
                self.speed_panel.shutdown()
            if getattr(self, "context", None) is not None:
                self.context.deactivate()
            if getattr(self, "_tool_cb", None) is not None:
                om.MMessage.removeCallback(self._tool_cb)
                self._tool_cb = None
            if getattr(self, "watcher", None) is not None:
                self.watcher.stop()
            if getattr(self, "ghost_watcher", None) is not None:
                self.ghost_watcher.stop()
            if getattr(self, "ghost", None) is not None:
                self.ghost.clear()
            if getattr(self, "manager", None) is not None:
                self.manager.clear()
        finally:
            super().closeEvent(event)

    def show_about(self):
        QMessageBox.information(
            self, "About",
            "Motion Path Editor v{0}\nLast update : {1}\n\n"
            "Draws the motion of objects / joints as a path in the viewport and\n"
            "lets you drag the keys on it to change the animation.\n\n"
            "Fast: only the parent space is baked once; the object's own keys are\n"
            "read straight from its curves, so a drag never re-evaluates the scene.\n\n"
            "An independent implementation of the ideas of the Blender add-on\n"
            "Editable Motion Paths (no code taken from it).\n\n"
            "Written by Ji Hun Park.".format(VERSION, LAST_UPDATE))
