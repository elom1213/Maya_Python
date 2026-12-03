# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-03
# A00670_MoviePlane - Qt UI (in-Maya)
#
# 계획서 docs/plans/A00670_MoviePlane_plan.md 6장.
#   Create 탭 : mp4 드롭 / Browse -> 정보 -> 옵션 -> Create Movie Plane
#   Manage 탭 : 씬의 무비 플레인 목록 (태그 어트리뷰트로 매번 찾는다) -> 시작 프레임 · 투명도 · 삭제 · Relink · Rebuild
# 추출은 ffmpeg 하위 프로세스. 진행 팝업 콜백 안에서 processEvents + 취소 확인 -> 마야가 멈춰 보이지 않는다.
# 모든 UI 문자열/로그는 영어.

import os

from Framework.qt.qt import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QLabel,
    QComboBox,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QPushButton,
    QSpinBox,
    QSlider,
    QMessageBox,
    QFileDialog,
    QApplication,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QAbstractItemView,
    QFrame,
    QColor,
    Qt,
)
from Framework.qt.maya_window import maya_main_window
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.MOD_tabFit_qt_v01 import JUN_mod_tabFit_qt_v01
from Framework.qt.MOD_sliderStyle_qt_v01 import JUN_mod_sliderStyle_qt_v01
from Framework.qt.MOD_progress_qt_v01 import JUN_mod_progress_qt_v01, ProgressCancelled

from tools.A00670_MoviePlane.app.config.version import VERSION
from tools.A00670_MoviePlane.app.core import cache as CA
from tools.A00670_MoviePlane.app.core import ffmpeg_tools as FT
from tools.A00670_MoviePlane.app.core import pipeline as PL
from tools.A00670_MoviePlane.app.core import plane_builder as PB
from tools.A00670_MoviePlane.app.core import plane_registry as PR
from tools.A00670_MoviePlane.app.core import timing as TM


WINDOW_OBJECT_NAME = "JUN_A00670_MoviePlane_window"

OPT = "JUN_A00670_"          # optionVar 접두사
VIDEO_FILTER = "Video (*.mp4 *.mov *.m4v *.avi *.mkv *.webm);;All files (*.*)"

CAMERA_ITEMS = [
    (PB.CAMERA_CURRENT, "Current view camera"),
    (PB.CAMERA_SELECTED, "Selected camera"),
    (PB.CAMERA_NEW, "New camera"),
    (PB.CAMERA_FREE, "Free (in the scene)"),
]
SIZE_ITEMS = [("full", "Full"), ("half", "Half"), ("quarter", "Quarter")]
OUTSIDE_ITEMS = [(TM.OUTSIDE_HOLD, "Hold first / last frame"), (TM.OUTSIDE_HIDE, "Hide")]
TIMING_ITEMS = [TM.MODE_RETIME, TM.MODE_SET_SCENE, TM.MODE_ONE_TO_ONE]

COL_NAME, COL_CAMERA, COL_START, COL_FRAMES, COL_FPS, COL_CACHE = range(6)


# ----------------------------------------------------------------------
# optionVar
# ----------------------------------------------------------------------

def _opt_get(key, default):
    try:
        import maya.cmds as cmds
        if cmds.optionVar(exists=OPT + key):
            return cmds.optionVar(query=OPT + key)
    except Exception:
        pass
    return default


def _opt_set(key, value):
    try:
        import maya.cmds as cmds
        if isinstance(value, bool):
            cmds.optionVar(intValue=(OPT + key, int(value)))
        elif isinstance(value, int):
            cmds.optionVar(intValue=(OPT + key, value))
        else:
            cmds.optionVar(stringValue=(OPT + key, str(value)))
    except Exception:
        pass


def _opt_remove(key):
    try:
        import maya.cmds as cmds
        cmds.optionVar(remove=OPT + key)
    except Exception:
        pass


def _set_combo(combo, key):
    for i in range(combo.count()):
        if combo.itemData(i) == key:
            combo.setCurrentIndex(i)
            return


class _Blocked(object):
    """with _Blocked(w1, w2): - 값을 채우는 동안 시그널을 막는다."""

    def __init__(self, *widgets):
        self.widgets = widgets

    def __enter__(self):
        self.old = [w.blockSignals(True) for w in self.widgets]

    def __exit__(self, *exc):
        for w, old in zip(self.widgets, self.old):
            w.blockSignals(old)
        return False


class MainWindow(QWidget):

    def __init__(self):
        super(MainWindow, self).__init__(maya_main_window())
        self.setObjectName(WINDOW_OBJECT_NAME)
        self.setWindowTitle("Movie Plane v{0}".format(VERSION))
        self.setWindowFlags(Qt.Window)
        self.setAcceptDrops(True)
        self.resize(460, 640)

        self.info = None          # MovieInfo
        self.ffmpeg = None
        self.ffprobe = None

        self.build_ui()
        self.slider_style = JUN_mod_sliderStyle_qt_v01(self)
        self.load_options()
        self.find_tools()
        self.update_info()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        main = QVBoxLayout(self)

        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        file_menu = self.menu_bar.addMenu("File")
        file_menu.addAction("Open Video...").triggered.connect(self.on_browse)
        file_menu.addSeparator()
        file_menu.addAction("Set ffmpeg Path...").triggered.connect(self.on_set_ffmpeg)
        file_menu.addAction("Use ffmpeg from PATH").triggered.connect(self.on_clear_ffmpeg)
        help_menu = self.menu_bar.addMenu("Help")
        help_menu.addAction("About").triggered.connect(self.on_about)
        main.setMenuBar(self.menu_bar)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.build_create_page(), "Create")
        self.tabs.addTab(self.build_manage_page(), "Manage")
        self.tabs.currentChanged.connect(self.on_tab_changed)
        main.addWidget(self.tabs)

        self.log_view = JUN_mod_log_qt_v01(window_title="Movie Plane - Log",
                                           object_name="JUN_A00670_MoviePlane_log_window")
        self.log_view.setMinimumHeight(90)
        main.addWidget(self.log_view, stretch=1)

        self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs)

    # ---------------- Create ----------------

    def build_create_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 4, 4, 4)

        drop = QFrame()
        drop.setFrameShape(QFrame.StyledPanel)
        drop.setToolTip("Drag a video file from Explorer onto this window.")
        drop_row = QHBoxLayout(drop)
        self.lbl_drop = QLabel("Drop an mp4 here  or")
        drop_row.addWidget(self.lbl_drop, stretch=1, alignment=Qt.AlignCenter)
        self.btn_browse = QPushButton("Browse...")
        self.btn_browse.clicked.connect(self.on_browse)
        drop_row.addWidget(self.btn_browse)
        layout.addWidget(drop)

        self.lbl_tool_warning = QLabel("")
        self.lbl_tool_warning.setWordWrap(True)
        self.lbl_tool_warning.setStyleSheet("color: #e06c6c;")
        layout.addWidget(self.lbl_tool_warning)

        # 정보
        info_box = QGroupBox("Video")
        grid = QGridLayout(info_box)
        self.lbl_file = QLabel("-")
        self.lbl_file.setWordWrap(True)
        self.lbl_file.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_video = QLabel("-")
        self.lbl_audio = QLabel("-")
        self.lbl_scene = QLabel("-")
        self.lbl_scene.setWordWrap(True)
        for row, (name, widget) in enumerate((("File", self.lbl_file), ("Video", self.lbl_video),
                                              ("Audio", self.lbl_audio), ("Scene", self.lbl_scene))):
            grid.addWidget(QLabel(name), row, 0, Qt.AlignTop)
            grid.addWidget(widget, row, 1)
        grid.setColumnStretch(1, 1)
        layout.addWidget(info_box)

        # 옵션
        opt_box = QGroupBox("Options")
        og = QGridLayout(opt_box)
        r = 0
        og.addWidget(QLabel("Timing"), r, 0, Qt.AlignTop)
        timing_col = QVBoxLayout()
        self.timing_group = QButtonGroup(self)
        self.rb_timing = {}
        labels = {
            TM.MODE_RETIME: ("Retime to scene fps",
                             "One picture per Maya frame, taken at that frame's time in the video.\n"
                             "Picture and sound stay in sync whatever the video fps is."),
            TM.MODE_SET_SCENE: ("Set scene fps to video",
                                "Change the scene time unit to the video fps, then use every video frame.\n"
                                "Existing keys keep their time in seconds (they move to new frame numbers)."),
            TM.MODE_ONE_TO_ONE: ("Every video frame (1:1)",
                                 "One video frame per Maya frame, even when the fps differ.\n"
                                 "The video then plays faster or slower than real time - no sound."),
        }
        for i, mode in enumerate(TIMING_ITEMS):
            rb = QRadioButton(labels[mode][0])
            rb.setToolTip(labels[mode][1])
            self.timing_group.addButton(rb, i)
            self.rb_timing[mode] = rb
            timing_col.addWidget(rb)
        self.rb_timing[TM.MODE_RETIME].setChecked(True)
        self.timing_group.buttonClicked.connect(lambda *_: self.update_info())
        og.addLayout(timing_col, r, 1)

        r += 1
        og.addWidget(QLabel("Start frame"), r, 0)
        row = QHBoxLayout()
        self.spn_start = QSpinBox()
        self.spn_start.setRange(-1000000, 1000000)
        self.spn_start.setValue(1)
        self.spn_start.setKeyboardTracking(False)
        self.spn_start.setToolTip("The Maya frame that shows the first picture of the video.")
        row.addWidget(self.spn_start)
        btn = QPushButton("Use current")
        btn.setToolTip("Use the current Maya frame.")
        btn.clicked.connect(self.on_use_current)
        row.addWidget(btn)
        row.addStretch(1)
        og.addLayout(row, r, 1)

        r += 1
        og.addWidget(QLabel("Camera"), r, 0)
        self.cmb_camera = QComboBox()
        for key, text in CAMERA_ITEMS:
            self.cmb_camera.addItem(text, key)
        self.cmb_camera.setToolTip(
            "Current view camera: the camera of the viewport you last clicked.\n"
            "Free: a plane standing in the scene, not attached to any camera.")
        og.addWidget(self.cmb_camera, r, 1)

        r += 1
        og.addWidget(QLabel("Size"), r, 0)
        row = QHBoxLayout()
        self.cmb_size = QComboBox()
        for key, text in SIZE_ITEMS:
            self.cmb_size.addItem(text, key)
        self.cmb_size.setToolTip("Picture size of the cached images. Smaller plays back faster.")
        self.cmb_size.currentIndexChanged.connect(lambda *_: self.update_info())
        row.addWidget(self.cmb_size)
        self.lbl_estimate = QLabel("")
        row.addWidget(self.lbl_estimate, stretch=1)
        og.addLayout(row, r, 1)

        r += 1
        og.addWidget(QLabel("Outside range"), r, 0)
        self.cmb_outside = QComboBox()
        for key, text in OUTSIDE_ITEMS:
            self.cmb_outside.addItem(text, key)
        self.cmb_outside.setToolTip("What the plane shows before the first and after the last picture.")
        og.addWidget(self.cmb_outside, r, 1)

        r += 1
        self.chk_audio = QCheckBox("Import audio")
        self.chk_audio.setToolTip("Extract the sound to a wav and put it on the time slider.")
        og.addWidget(self.chk_audio, r, 1)
        r += 1
        self.chk_range = QCheckBox("Set playback range")
        self.chk_range.setToolTip("Set the time slider range to the length of the video.")
        og.addWidget(self.chk_range, r, 1)
        r += 1
        self.chk_only_current = QCheckBox("Only in its camera view")
        self.chk_only_current.setToolTip("Show the plane only when looking through its camera\n"
                                         "(not in the other viewports). Ignored for Free planes.")
        og.addWidget(self.chk_only_current, r, 1)
        og.setColumnStretch(1, 1)
        layout.addWidget(opt_box)

        self.btn_create = QPushButton("Create Movie Plane")
        self.btn_create.setMinimumHeight(34)
        self.btn_create.clicked.connect(self.on_create)
        layout.addWidget(self.btn_create)
        layout.addStretch(1)
        return page

    # ---------------- Manage ----------------

    def build_manage_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 4, 4, 4)

        row = QHBoxLayout()
        row.addWidget(QLabel("Movie planes in the scene"), stretch=1)
        btn = QPushButton("Refresh")
        btn.clicked.connect(self.refresh_planes)
        row.addWidget(btn)
        layout.addLayout(row)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Name", "Camera", "Start", "Frames", "fps", "Cache"])
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tree.setMinimumHeight(120)
        self.tree.itemSelectionChanged.connect(self.on_plane_selected)
        self.tree.itemDoubleClicked.connect(lambda *_: self.on_select_node())
        layout.addWidget(self.tree)

        edit = QGroupBox("Selected plane")
        g = QGridLayout(edit)
        g.addWidget(QLabel("Start frame"), 0, 0)
        self.spn_m_start = QSpinBox()
        self.spn_m_start.setRange(-1000000, 1000000)
        self.spn_m_start.setKeyboardTracking(False)
        self.spn_m_start.valueChanged.connect(self.on_m_start)
        g.addWidget(self.spn_m_start, 0, 1)

        g.addWidget(QLabel("Opacity"), 1, 0)
        row = QHBoxLayout()
        self.sld_opacity = QSlider(Qt.Horizontal)
        self.sld_opacity.setRange(0, 100)
        self.sld_opacity.valueChanged.connect(self.on_m_opacity)
        self.sld_opacity.sliderReleased.connect(lambda: self.apply_opacity(self.sld_opacity.value()))
        row.addWidget(self.sld_opacity, stretch=1)
        self.lbl_opacity = QLabel("1.00")
        self.lbl_opacity.setMinimumWidth(32)
        row.addWidget(self.lbl_opacity)
        g.addLayout(row, 1, 1)

        g.addWidget(QLabel("Outside range"), 2, 0)
        self.cmb_m_outside = QComboBox()
        for key, text in OUTSIDE_ITEMS:
            self.cmb_m_outside.addItem(text, key)
        self.cmb_m_outside.activated.connect(self.on_m_outside)
        g.addWidget(self.cmb_m_outside, 2, 1)

        self.chk_m_only_current = QCheckBox("Only in its camera view")
        self.chk_m_only_current.setToolTip("Show the plane only when looking through its camera.")
        self.chk_m_only_current.clicked.connect(self.on_m_only_current)
        g.addWidget(self.chk_m_only_current, 3, 1)
        g.setColumnStretch(1, 1)

        btns = QGridLayout()
        self.btn_m_select = QPushButton("Select")
        self.btn_m_select.clicked.connect(self.on_select_node)
        self.btn_m_visible = QPushButton("Show / Hide")
        self.btn_m_visible.clicked.connect(self.on_toggle_visible)
        self.btn_m_open = QPushButton("Open Folder")
        self.btn_m_open.setToolTip("Open the cached images folder in Explorer.")
        self.btn_m_open.clicked.connect(self.on_open_cache)
        self.btn_m_relink = QPushButton("Relink...")
        self.btn_m_relink.setToolTip("Point the plane at the same images in another folder\n"
                                     "(after moving the scene and its video to another PC).")
        self.btn_m_relink.clicked.connect(self.on_relink)
        self.btn_m_rebuild = QPushButton("Rebuild")
        self.btn_m_rebuild.setToolTip("Extract the images again from the source video with the same options.")
        self.btn_m_rebuild.clicked.connect(self.on_rebuild)
        self.btn_m_delete = QPushButton("Delete")
        self.btn_m_delete.clicked.connect(self.on_delete)
        for i, b in enumerate((self.btn_m_select, self.btn_m_visible, self.btn_m_open,
                               self.btn_m_relink, self.btn_m_rebuild, self.btn_m_delete)):
            btns.addWidget(b, i // 3, i % 3)
        g.addLayout(btns, 4, 0, 1, 2)
        self.chk_m_delete_cache = QCheckBox("Also delete cached images")
        self.chk_m_delete_cache.setToolTip("Delete removes the jpg folder too - unless another plane uses it.")
        g.addWidget(self.chk_m_delete_cache, 5, 0, 1, 2)
        self.manage_edit = edit
        layout.addWidget(edit)
        layout.addStretch(1)
        self.manage_edit.setEnabled(False)
        return page

    # ==================================================================
    # 공통
    # ==================================================================

    def log(self, msg):
        self.log_view.log(msg)

    def load_options(self):
        _set_combo(self.cmb_camera, _opt_get("camera", PB.CAMERA_CURRENT))
        _set_combo(self.cmb_size, _opt_get("size", "half"))
        _set_combo(self.cmb_outside, _opt_get("outside", TM.OUTSIDE_HOLD))
        mode = _opt_get("timing", TM.MODE_RETIME)
        if mode in self.rb_timing:
            self.rb_timing[mode].setChecked(True)
        self.chk_audio.setChecked(bool(_opt_get("audio", 1)))
        self.chk_range.setChecked(bool(_opt_get("range", 1)))
        self.chk_only_current.setChecked(bool(_opt_get("onlyCurrent", 1)))

    def save_options(self):
        _opt_set("camera", self.cmb_camera.currentData())
        _opt_set("size", self.cmb_size.currentData())
        _opt_set("outside", self.cmb_outside.currentData())
        _opt_set("timing", self.timing_mode())
        _opt_set("audio", self.chk_audio.isChecked())
        _opt_set("range", self.chk_range.isChecked())
        _opt_set("onlyCurrent", self.chk_only_current.isChecked())

    def timing_mode(self):
        for mode, rb in self.rb_timing.items():
            if rb.isChecked():
                return mode
        return TM.MODE_RETIME

    def find_tools(self):
        self.ffmpeg, self.ffprobe = FT.find_ffmpeg(_opt_get("ffmpegPath", ""))
        if self.ffmpeg and self.ffprobe:
            self.lbl_tool_warning.setText("")
            self.lbl_tool_warning.setVisible(False)
        else:
            missing = " and ".join(n for n, p in (("ffmpeg", self.ffmpeg), ("ffprobe", self.ffprobe)) if not p)
            self.lbl_tool_warning.setText("{0} not found. Set it in File > Set ffmpeg Path...".format(missing))
            self.lbl_tool_warning.setVisible(True)

    def on_set_ffmpeg(self):
        start = _opt_get("ffmpegPath", "") or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(self, "Find ffmpeg.exe", start, "ffmpeg (ffmpeg.exe ffmpeg);;All files (*.*)")
        if not path:
            return
        _opt_set("ffmpegPath", path)
        self.find_tools()
        self.log("ffmpeg : {0}".format(self.ffmpeg or "not found"))
        self.log("ffprobe : {0}".format(self.ffprobe or "not found - put ffprobe.exe next to ffmpeg.exe"))
        if self.info is None and self.lbl_file.toolTip():
            self.load_video(self.lbl_file.toolTip())
        self.update_info()

    def on_clear_ffmpeg(self):
        _opt_remove("ffmpegPath")
        self.find_tools()
        self.log("Using ffmpeg from PATH : {0}".format(self.ffmpeg or "not found"))
        self.update_info()

    def on_about(self):
        QMessageBox.information(
            self, "About",
            "Movie Plane v{0}\n\nShows a video on an image plane, one picture per Maya frame.\n"
            "Pictures are cached as jpg in a movie_cache folder next to the video.\n"
            "Needs ffmpeg and ffprobe.".format(VERSION))

    def on_tab_changed(self, index):
        if self.tabs.widget(index) is not None and self.tabs.tabText(index) == "Manage":
            self.refresh_planes()

    # ==================================================================
    # 파일
    # ==================================================================

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = [u for u in event.mimeData().urls() if u.isLocalFile()]
        if not urls:
            return
        if len(urls) > 1:
            self.log("[warning] Only the first file is used.")
        self.tabs.setCurrentIndex(0)
        self.load_video(urls[0].toLocalFile())
        event.acceptProposedAction()

    def on_browse(self):
        start = _opt_get("lastDir", "") or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(self, "Open Video", start, VIDEO_FILTER)
        if path:
            self.load_video(path)

    def load_video(self, path):
        path = os.path.normpath(path)
        _opt_set("lastDir", os.path.dirname(path))
        self.info = None
        self.lbl_file.setText(os.path.basename(path))
        self.lbl_file.setToolTip(path)
        if not self.ffprobe:
            self.log("[failed] ffprobe not found - cannot read the video.")
            self.update_info()
            return
        try:
            self.info = FT.probe(path, self.ffprobe)
        except ValueError as e:
            self.log("[failed] {0}".format(e))
        else:
            self.log("Loaded {0} : {1} x {2}, {3:.3f} fps, {4:.2f} s.".format(
                os.path.basename(path), self.info.width, self.info.height, self.info.fps, self.info.duration))
        self.update_info()

    # ==================================================================
    # 정보 · 예상
    # ==================================================================

    def update_info(self):
        info = self.info
        sf = PB.scene_fps()
        unit_ok = bool(info and TM.fps_to_maya_unit(info.fps))
        self.rb_timing[TM.MODE_SET_SCENE].setEnabled(info is None or unit_ok)
        if info and not unit_ok and self.rb_timing[TM.MODE_SET_SCENE].isChecked():
            self.rb_timing[TM.MODE_RETIME].setChecked(True)

        if info is None:
            if not self.lbl_file.toolTip():
                self.lbl_file.setText("-")
            self.lbl_video.setText("-")
            self.lbl_audio.setText("-")
            self.lbl_scene.setText("{0:g} fps".format(round(sf, 3)))
            self.lbl_scene.setStyleSheet("")
            self.lbl_estimate.setText("")
            self.rb_timing[TM.MODE_SET_SCENE].setText("Set scene fps to video")
            self.rb_timing[TM.MODE_RETIME].setText("Retime to scene fps")
            self.rb_timing[TM.MODE_ONE_TO_ONE].setText("Every video frame (1:1)")
            self.btn_create.setEnabled(False)
            return

        self.lbl_video.setText("{0} x {1} · {2:g} fps · {3:.2f} s · {4} frames".format(
            info.width, info.height, round(info.fps, 3), info.duration, info.frames))
        self.lbl_audio.setText("Yes ({0})".format(info.audio_codec) if info.has_audio else "No")
        if TM.same_fps(info.fps, sf):
            self.lbl_scene.setText("{0:g} fps - matches the video".format(round(sf, 3)))
            self.lbl_scene.setStyleSheet("color: #7fbf7f;")
        else:
            self.lbl_scene.setText("{0:g} fps - the video is {1:g} fps".format(round(sf, 3), round(info.fps, 3)))
            self.lbl_scene.setStyleSheet("color: #e0b860;")

        counts = {}
        for mode in TIMING_ITEMS:
            try:
                counts[mode] = TM.plan_extract(info, sf, mode, "half").expected_count
            except ValueError:
                counts[mode] = None
        self.rb_timing[TM.MODE_RETIME].setText("Retime to scene fps  (~{0} fr)".format(counts[TM.MODE_RETIME]))
        if counts[TM.MODE_SET_SCENE] is None:
            self.rb_timing[TM.MODE_SET_SCENE].setText("Set scene fps to video  (no Maya unit)")
            self.rb_timing[TM.MODE_SET_SCENE].setToolTip(
                "Maya has no time unit for {0:g} fps.".format(round(info.fps, 3)))
        else:
            self.rb_timing[TM.MODE_SET_SCENE].setText("Set scene fps to video  ({0:g} fps, ~{1} fr)".format(
                round(info.fps, 3), counts[TM.MODE_SET_SCENE]))
        self.rb_timing[TM.MODE_ONE_TO_ONE].setText("Every video frame (1:1)  ({0} fr)".format(
            counts[TM.MODE_ONE_TO_ONE]))

        plan = self.current_plan()
        if plan:
            w, h = TM.scaled_size(info.width, info.height, plan.scale)
            self.lbl_estimate.setText("{0} x {1} · ~{2}".format(
                w, h, CA.human_size(CA.estimate_bytes(w, h, plan.expected_count))))
        self.chk_audio.setEnabled(info.has_audio and self.timing_mode() != TM.MODE_ONE_TO_ONE)
        self.btn_create.setEnabled(bool(self.ffmpeg and plan))

    def current_plan(self):
        if not self.info:
            return None
        try:
            return TM.plan_extract(self.info, PB.scene_fps(), self.timing_mode(), self.cmb_size.currentData())
        except ValueError as e:
            self.log("[warning] {0}".format(e))
            return None

    def on_use_current(self):
        import maya.cmds as cmds
        self.spn_start.setValue(int(round(cmds.currentTime(q=True))))

    # ==================================================================
    # Create
    # ==================================================================

    def _run_extract(self, title, info, plan, resolved, with_audio, existing=None):
        """진행 팝업을 띄우고 뽑는다. 반환 Extracted, 취소면 None. 실패는 예외 그대로."""
        phases = [("Extracting frames", 85), ("Extracting audio", 15)]
        if existing is not None:
            phases = [("Extracting audio", 100)]
        elif not with_audio:
            phases = [("Extracting frames", 100)]
        dlg = JUN_mod_progress_qt_v01(self, title=title, message=os.path.basename(info.path),
                                      phases=phases, cancellable=True)
        dlg.start()
        state = {"phase": None}

        def on_progress(phase, done, total):
            QApplication.processEvents()
            if phase and phase != state["phase"]:
                state["phase"] = phase
                dlg.begin_phase()
            if phase == "frames":
                dlg.step(done, total, "Frame {0} / ~{1}".format(done, total))
            elif phase == "audio":
                dlg.step(done, total, "{0:.1f} / {1:.1f} s".format(done, total))
            else:
                dlg.check_cancel()

        try:
            if existing is not None:
                return PL.ensure_audio(self.ffmpeg, info, existing, on_progress)
            return PL.extract(self.ffmpeg, info, plan, resolved, with_audio, on_progress)
        except ProgressCancelled:
            return None
        finally:
            dlg.finish()

    def on_create(self):
        info = self.info
        plan = self.current_plan()
        if not info or not plan:
            return
        if not self.ffmpeg:
            self.log("[failed] ffmpeg not found.")
            return
        self.save_options()
        mode = plan.mode
        sf = PB.scene_fps()

        if mode == TM.MODE_SET_SCENE and not TM.same_fps(sf, info.fps):
            answer = QMessageBox.question(
                self, "Set Scene fps",
                "Change the scene time unit from {0:g} fps to {1:g} fps?\n\n"
                "Existing keys keep their time in seconds, so they move to new frame numbers\n"
                "(frame 48 at 24 fps becomes frame 60 at 30 fps).".format(round(sf, 3), round(info.fps, 3)))
            if answer != QMessageBox.Yes:
                return

        root = CA.cache_root(info.path)
        if not CA.is_path_safe(root):
            self.log("[failed] Maya cannot load images from this folder (unsupported characters in the path): "
                     "{0}  - move the video to another folder.".format(root))
            return

        with_audio = bool(self.chk_audio.isChecked() and self.chk_audio.isEnabled() and info.has_audio)
        resolved = CA.resolve(info, plan)
        try:
            if resolved["reusable"]:
                extracted = PL.from_cache(resolved, with_audio)
                self.log("Reusing cached frames: {0}".format(resolved["path"]))
                if with_audio and not extracted.wav:
                    if self._run_extract("Extract Audio", info, plan, resolved, True, existing=extracted) is None:
                        self.log("[warning] Cancelled.")
                        return
            else:
                self.log("Extracting {0} -> {1}".format(os.path.basename(info.path), resolved["path"]))
                extracted = self._run_extract("Extract Video", info, plan, resolved, with_audio)
                if extracted is None:
                    self.log("[warning] Cancelled - nothing was created.")
                    return
                self.log("Extracted {0} frames{1}.".format(extracted.count, " and audio" if extracted.wav else ""))
        except (FT.FfmpegError, ValueError, OSError) as e:
            self.log("[failed] {0}".format(e))
            return

        if mode == TM.MODE_SET_SCENE and not TM.same_fps(sf, info.fps):
            unit = PB.set_scene_fps(info.fps)
            self.log("Scene time unit set to {0}.".format(unit))

        w, h = TM.scaled_size(info.width, info.height, plan.scale)
        spec = PB.BuildSpec(
            info.path, extracted.first_image, extracted.cache_dir, extracted.slug, extracted.count,
            plan.out_fps or info.fps, w, h,
            camera_mode=self.cmb_camera.currentData(),
            start_frame=self.spn_start.value(),
            outside=self.cmb_outside.currentData(),
            only_if_current=self.chk_only_current.isChecked(),
            sound_wav=extracted.wav if with_audio else None,
            set_range=self.chk_range.isChecked())
        try:
            PB.build(spec, log=self.log)
        except (ValueError, RuntimeError) as e:
            self.log("[failed] {0}".format(e))
            return
        if mode == TM.MODE_ONE_TO_ONE and not TM.same_fps(PB.scene_fps(), info.fps):
            self.log("[warning] 1:1 - the video plays at {0:g} fps instead of {1:g} fps.".format(
                round(PB.scene_fps(), 3), round(info.fps, 3)))
        self.refresh_planes()

    # ==================================================================
    # Manage
    # ==================================================================

    def refresh_planes(self):
        keep = self.selected_shape()
        with _Blocked(self.tree):
            self.tree.clear()
            for e in PR.list_planes():
                item = QTreeWidgetItem([e.name, e.camera or "(free)", "{0:g}".format(e.start), str(e.count),
                                        "{0:g}".format(round(e.fps, 3)), "OK" if e.cache_ok else "MISSING"])
                item.setData(COL_NAME, Qt.UserRole, e.shape)
                item.setToolTip(COL_NAME, "{0}\nSource: {1}\nCache: {2}".format(e.shape, e.source, e.cache))
                if not e.cache_ok:
                    item.setForeground(COL_CACHE, QColor("#e06c6c"))
                    item.setToolTip(COL_CACHE, "Images not found - use Relink or Rebuild.")
                if not e.visible:
                    item.setForeground(COL_NAME, QColor("#888888"))
                self.tree.addTopLevelItem(item)
                if e.shape == keep:
                    item.setSelected(True)
        for c in range(6):
            self.tree.resizeColumnToContents(c)
        self.on_plane_selected()

    def selected_shape(self):
        items = self.tree.selectedItems()
        return items[0].data(COL_NAME, Qt.UserRole) if items else None

    def selected_entry(self):
        import maya.cmds as cmds
        shape = self.selected_shape()
        if not shape or not cmds.objExists(shape):
            if shape:
                self.log("[warning] The plane is gone - Refresh.")
            return None
        return PR.PlaneEntry(shape)

    def on_plane_selected(self):
        e = self.selected_entry() if self.selected_shape() else None
        self.manage_edit.setEnabled(e is not None)
        if e is None:
            return
        with _Blocked(self.spn_m_start, self.sld_opacity, self.cmb_m_outside, self.chk_m_only_current):
            self.spn_m_start.setValue(int(round(e.start)))
            self.sld_opacity.setValue(int(round(e.opacity * 100)))
            self.lbl_opacity.setText("{0:.2f}".format(e.opacity))
            _set_combo(self.cmb_m_outside, e.outside)
            self.chk_m_only_current.setChecked(e.only_if_current)
            self.chk_m_only_current.setEnabled(bool(e.camera))

    def _update_row(self):
        e = self.selected_entry()
        items = self.tree.selectedItems()
        if e and items:
            items[0].setText(COL_START, "{0:g}".format(e.start))

    def on_m_start(self, value):
        shape = self.selected_shape()
        if shape:
            PR.set_start(shape, value)
            self._update_row()

    def on_m_opacity(self, value):
        """드래그 중에는 숫자만 - 놓을 때 한 번 setAttr (undo 큐를 채우지 않게). 클릭 · 키보드는 바로."""
        self.lbl_opacity.setText("{0:.2f}".format(value / 100.0))
        if not self.sld_opacity.isSliderDown():
            self.apply_opacity(value)

    def apply_opacity(self, value):
        shape = self.selected_shape()
        if shape:
            PR.set_opacity(shape, value / 100.0)

    def on_m_outside(self, *_):
        shape = self.selected_shape()
        if shape:
            PR.set_outside(shape, self.cmb_m_outside.currentData())

    def on_m_only_current(self, checked=False):
        shape = self.selected_shape()
        if shape:
            PR.set_only_if_current(shape, self.chk_m_only_current.isChecked())

    def on_select_node(self):
        shape = self.selected_shape()
        if shape:
            PR.select(shape)

    def on_toggle_visible(self):
        e = self.selected_entry()
        if e:
            PR.set_visible(e.shape, not e.visible)
            self.refresh_planes()

    def on_open_cache(self):
        e = self.selected_entry()
        if not e:
            return
        if e.cache and os.path.isdir(e.cache):
            os.startfile(os.path.normpath(e.cache))
        else:
            self.log("[warning] Cache folder not found: {0}".format(e.cache))

    def on_relink(self):
        e = self.selected_entry()
        if not e:
            return
        start = e.cache if e.cache and os.path.isdir(os.path.dirname(e.cache)) else (_opt_get("lastDir", "") or "")
        folder = QFileDialog.getExistingDirectory(self, "Folder with the cached images", start)
        if not folder:
            return
        try:
            n = PR.relink(e.shape, folder)
        except ValueError as err:
            self.log("[failed] {0}".format(err))
            return
        self.log("Relinked {0} to {1} ({2} frames).".format(e.name, folder, n))
        self.refresh_planes()

    def on_rebuild(self):
        e = self.selected_entry()
        if not e:
            return
        if not self.ffmpeg or not self.ffprobe:
            self.log("[failed] ffmpeg / ffprobe not found.")
            return
        try:
            info = FT.probe(e.source, self.ffprobe)
        except ValueError as err:
            self.log("[failed] {0}".format(err))
            return
        plan = PR.rebuild_plan(e)
        resolved = CA.resolve(info, plan)
        with_audio = bool(e.sound and info.has_audio)
        try:
            extracted = self._run_extract("Rebuild", info, plan, resolved, with_audio)
        except (FT.FfmpegError, ValueError, OSError) as err:
            self.log("[failed] {0}".format(err))
            return
        if extracted is None:
            self.log("[warning] Cancelled - the plane is unchanged.")
            return
        PR.update_after_rebuild(e.shape, extracted)
        self.log("Rebuilt {0}: {1} frames in {2}".format(e.name, extracted.count, extracted.cache_dir))
        self.refresh_planes()

    def on_delete(self):
        e = self.selected_entry()
        if not e:
            return
        also = self.chk_m_delete_cache.isChecked()
        text = "Delete {0}{1}?".format(e.name, " and its cached images" if also else "")
        if QMessageBox.question(self, "Delete", text) != QMessageBox.Yes:
            return
        _removed, msg = PR.delete(e.shape, delete_cache=also)
        self.log(msg)
        self.refresh_planes()

    def closeEvent(self, event):
        self.save_options()
        super(MainWindow, self).closeEvent(event)
