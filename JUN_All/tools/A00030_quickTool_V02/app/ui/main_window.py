# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00030_quickTool_V02 - Qt UI (in-Maya)
#
# 레거시 maya.cmds 툴 `A00030_quickTool`(V01.16) 을 PySide 로 재작성했다.
# **버튼과 동작은 그대로**고, 달라진 것은 그릇이다.
#   - 로직은 `app/core/quick_ops.py` 로 분리(UI 비의존). UI 는 버튼을 그리고 로그를 받는다.
#   - 결과를 `print` / `cmds.warning` 대신 **공용 로그창**(Expand / Clear / Copy)에 쌓는다.
#     스크립트 에디터를 안 열어도 결과가 보인다.
#   - Pin(항상 위)은 레거시가 창을 Qt 위젯으로 감싸서 하던 것을, 이제 창이 Qt 라 바로 한다.
#
# 버튼 구성(레거시 그대로) — 섹션 6 / 버튼 10 (+ 신규 4):
#   Update window : Selected · All Windows
#   Print         : Print Selected · Copy Hierarchy  (v02.04~ 로그 + 클립보드)
#   Select        : Select Shapes  (v02.05~ 신규 - 선택한 오브젝트의 셰이프를 대신 선택)
#   Attribute     : Attribute Lock  (v02.06~ 신규 - 채널박스에서 고른 어트리뷰트 lock 토글)
#   Import option : Import FBX normal
#   Create        : Create texture file · Cluster Each
#   File          : Copy Scene Folder · Open Scene Folder  (v02.03~ Open 신규,
#                   v02.07~ UI 에서 숨김 - HIDDEN_SECTIONS. 코어 · 핸들러는 그대로)
#   Shelf         : Update Shelves  (v02.01~ 신규 - 레거시에 없던 것)
#   Display       : Local Axis ON · Local Axis OFF
#
# 탭 (v02.11~) : 위 섹션들은 **Quick** 탭으로 들어가고, **Select Loop** 탭이 새로 생겼다 -
#   리스트(TSL)의 오브젝트를 위에서부터 차례로 선택 → 해제를 반복한다(Select / Deselect Time,
#   Repeat). 선택은 OpenMaya 로 해서 undo 큐에 쌓지 않는다(app/core/select_loop.py).
#
# 창은 마야 메인 윈도우에 parent 되어 뷰포트 위에 뜬다. 모든 UI 문자열/로그는 영어.

from Framework.qt.qt import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QCheckBox,
    QDoubleSpinBox,
    QTabWidget,
    QTimer,
    QLabel,
    QMenuBar,
    QMessageBox,
    QPushButton,
    QApplication,
    Qt,
)
from Framework.qt.maya_window import maya_main_window
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt import JUN_mod_tsl_qt
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.pin_style import apply_pin_style

from tools.A00030_quickTool_V02.app.config.version import VERSION, LAST_UPDATE
from tools.A00030_quickTool_V02.app import core


# 리로드/재실행 시 기존 창을 찾아 닫기 위한 고유 objectName
WINDOW_OBJECT_NAME = "JUN_A00030_quickTool_V02_window"


class MainWindow(QWidget):

    # ==================================================================
    # 버튼 표 — (섹션 제목, [(라벨, 핸들러 이름, 툴팁), ...])
    # ==================================================================
    # ★ 버튼을 더하거나 옮기는 일은 **이 표 한 줄**이다. 레거시는 인덱스 상수
    #   (idx_updateWin ... idx_display)와 중첩 리스트로 짝을 맞춰야 했다.
    SECTIONS = (
        ("Update window", (
            ("Selected", "on_view_selected",
             "Refresh only the active viewport while playing - faster on heavy scenes."),
            ("All Windows", "on_view_all",
             "Refresh every viewport while playing (Maya default)."),
        )),
        ("Print", (
            ("Print Selected", "on_print_selected",
             "Log the names of the current selection."),
            ("Copy Hierarchy", "on_copy_hierarchy",
             "Log the parent/child tree of the selection and copy it to the clipboard.\n"
             "Objects already inside another printed tree are skipped."),
        )),
        ("Select", (
            ("Select Shapes", "on_select_shapes",
             "Replace the selection with the shapes under it - nurbsCurve for curves,\n"
             "mesh for meshes, locator for locators. Every shape of a transform is taken,\n"
             "intermediate (Orig) shapes are skipped. Components select their shape."),
        )),
        ("Attribute", (
            ("Attribute Lock", "on_attribute_lock",
             "Toggle the lock of the attributes selected in the Channel Box,\n"
             "on every selected object. All locked -> unlock them, otherwise -> lock them.\n"
             "One undo step. A locked parent (translate) is unlocked too, siblings stay locked."),
        )),
        ("Import option", (
            ("Import FBX normal", "on_import_fbx_normal",
             "Make FBX import use the normals stored in the file.\n"
             "This is a global FBX setting - it applies to the next import."),
        )),
        ("Create", (
            ("Create texture file", "on_create_texture_file",
             "Create a file node wired to a place2dTexture, the way Hypershade does it."),
            ("Cluster Each", "on_create_cluster_each",
             "One cluster per selected object (cmds.cluster would make a single "
             "cluster for the whole selection)."),
        )),
        ("File", (
            ("Copy Scene Folder", "on_copy_scene_folder",
             "Copy the folder of the current scene to the clipboard."),
            ("Open Scene Folder", "on_open_scene_folder",
             "Open the folder of the current scene in the file explorer\n"
             "(the scene file is selected)."),
        )),
        ("Shelf", (
            ("Update Shelves", "on_update_shelves",
             "Write the current shelves to disk right now.\n"
             "Maya only saves shelves when it quits, so a Maya started while this "
             "one is open\nwould read the old files. Press this and the next Maya "
             "sees your shelves."),
        )),
        ("Display", (
            ("Local Axis ON", "on_local_axis_on",
             "Show the local rotation axes of every selected object."),
            ("Local Axis OFF", "on_local_axis_off",
             "Hide them. Objects already in that state are left alone."),
        )),
    )

    # 표에는 남겨 두되 **창에 그리지 않는** 섹션 제목. 코어 함수와 핸들러는 그대로라
    # 여기서 빼면 바로 다시 보인다. (v02.07~ `File` - A00480_FileTool 의 Path 탭과 겹친다)
    HIDDEN_SECTIONS = ("File",)

    def __init__(self):
        super().__init__(maya_main_window())

        self.setObjectName(WINDOW_OBJECT_NAME)

        self.setWindowTitle("Quick Tool v{0}".format(VERSION))
        self.setWindowFlags(Qt.Window)
        self.resize(360, 640)

        self.build_ui()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        main_layout = QVBoxLayout(self)

        # 상단 헤더 행 : 메뉴 바(좌) + Pin 토글(우)
        # 코너 위젯 대신 QHBoxLayout 으로 배치해 토글 시 위치/크기가 고정되도록 한다.
        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        help_menu = self.menu_bar.addMenu("Help")
        act_about = help_menu.addAction("About")
        act_about.triggered.connect(self.show_about)

        self.pin_button = QPushButton("Pin")
        self.pin_button.setCheckable(True)
        self.pin_button.setToolTip("Keep this window above other Maya windows")
        # 고정 크기 - "Pin"/"Pinned" 토글 시 버튼 크기가 변하지 않도록(넓은 라벨 기준).
        self.pin_button.setFixedSize(72, 28)
        self.pin_button.toggled.connect(self.toggle_always_on_top)
        # 켜진 동안(Pinned) 연한 빨강 - 공용 Framework/qt/pin_style (A00240 과 같은 색).
        apply_pin_style(self.pin_button)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 6, 0)
        header_row.addWidget(self.menu_bar, stretch=1)
        header_row.addWidget(self.pin_button)
        main_layout.addLayout(header_row)

        # 공용 로그창 (섹션 빌더가 self._log 를 참조하므로 먼저 만든다)
        self.log_view = JUN_mod_log_qt_v01(
            window_title="Quick Tool - Log",
            object_name="JUN_A00030_quickTool_V02_log_window")
        self.log_view.setMinimumHeight(90)
        self.log_view.setMaximumHeight(160)

        # 탭 (v02.11~) : Quick = 예전 버튼 섹션 그대로 · Select Loop = 리스트를 차례로 선택/해제
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_quick_tab(), "Quick")
        self.tabs.addTab(self._build_loop_tab(), "Select Loop")
        main_layout.addWidget(self.tabs, 1)
        main_layout.addWidget(self.log_view)

        # 저작권
        footer = QLabel("Copyright (c) Park Ji Hun. All rights reserved.")
        footer.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(footer)

    def _build_quick_tab(self):
        """Quick 탭 - v02.10 까지 창에 바로 있던 버튼 섹션들(SECTIONS 표) 그대로."""
        page = QWidget()
        layout = QVBoxLayout(page)
        self.buttons = {}
        for title, specs in self.SECTIONS:
            if title in self.HIDDEN_SECTIONS:
                continue
            layout.addWidget(self._build_section(title, specs))
        layout.addStretch(1)
        return page

    def _build_loop_tab(self):
        """Select Loop 탭 - 리스트의 오브젝트를 순서대로 선택 → 해제를 반복한다.

        시간은 QTimer(singleShot 을 매 단계 다시 건다) - 도는 중에 시간 값을 바꾸면
        다음 단계부터 바로 적용된다. 무엇을 할지는 `core.SelectLoop` 가 정하고,
        선택은 `core.select_quiet` 로 해서 undo 큐에 쌓지 않는다.
        """
        page = QWidget()
        layout = QVBoxLayout(page)

        self.loop_tsl = JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01(
            title="Loop Objects", select_label="Select Objects",
            show_reverse=True, list_min_height=150, log_callback=self._log)
        self.loop_tsl.setToolTip(
            "Objects visited by the loop, top to bottom.\n"
            "Start begins at the highlighted row (or the top row).")
        layout.addWidget(self.loop_tsl, 1)

        options = QGroupBox("Loop")
        grid = QGridLayout(options)

        self.spn_select_time = self._seconds_spin(
            0.5, "How long each object stays selected.")
        self.spn_clear_time = self._seconds_spin(
            0.25, "How long nothing is selected between two objects.\n"
                  "0 = jump straight to the next object.", minimum=0.0)
        grid.addWidget(QLabel("Select Time"), 0, 0)
        grid.addWidget(self.spn_select_time, 0, 1)
        grid.addWidget(QLabel("Deselect Time"), 1, 0)
        grid.addWidget(self.spn_clear_time, 1, 1)

        self.chk_repeat = QCheckBox("Repeat")
        self.chk_repeat.setChecked(True)
        self.chk_repeat.setToolTip(
            "On : after the last object, start again from the top - until Stop.\n"
            "Off : go through the list once and stop.")
        grid.addWidget(self.chk_repeat, 2, 0, 1, 2)
        layout.addWidget(options)

        self.btn_loop = QPushButton("Start")
        self.btn_loop.setCheckable(True)
        self.btn_loop.setMinimumHeight(32)
        self.btn_loop.setToolTip(
            "Start / stop the loop. While it runs, each object is selected in turn\n"
            "and then deselected. These selections are not added to the undo queue.\n"
            "Stop leaves the selection as it is at that moment.")
        apply_pin_style(self.btn_loop)          # 도는 동안(:checked) 연한 빨강 - 켜져 있다는 표시
        self.btn_loop.toggled.connect(self.on_loop_toggled)
        layout.addWidget(self.btn_loop)

        self.lbl_loop = QLabel("Stopped")
        self.lbl_loop.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_loop)

        self._loop = None
        self._loop_missing = set()
        self._loop_timer = QTimer(self)
        self._loop_timer.setSingleShot(True)
        self._loop_timer.timeout.connect(self._loop_tick)
        return page

    @staticmethod
    def _seconds_spin(value, tip, minimum=0.05):
        spin = QDoubleSpinBox()
        spin.setRange(minimum, 60.0)
        spin.setDecimals(2)
        spin.setSingleStep(0.05)
        spin.setSuffix(" s")
        spin.setValue(value)
        spin.setToolTip(tip)
        return spin

    def _build_section(self, title, specs):
        """섹션 하나 - 버튼을 **두 칸 그리드**로 담는다.

        레거시가 `paneLayout(configuration="vertical2")` 로 두 칸씩 놓던 모양 그대로다.
        버튼이 하나뿐인 섹션은 그 칸이 **가로를 다 쓴다**(레거시와 같다).
        """
        box = QGroupBox(title)
        grid = QGridLayout(box)

        for index, (label, handler, tip) in enumerate(specs):
            button = QPushButton(label)
            button.setToolTip(tip)
            button.clicked.connect(getattr(self, handler))
            self.buttons[label] = button

            row, column = divmod(index, 2)
            if len(specs) == 1:
                grid.addWidget(button, row, 0, 1, 2)
            else:
                grid.addWidget(button, row, column)

        return box

    # ==================================================================
    # Handlers - 코어를 부르고 돌려받은 로그를 창에 쌓는다
    # ==================================================================

    def on_view_selected(self):
        self._log_all(core.set_playback_view(True))

    def on_view_all(self):
        self._log_all(core.set_playback_view(False))

    def on_print_selected(self):
        _names, logs = core.selected_names()
        self._log_all(logs)

    def on_copy_hierarchy(self):
        """트리를 로그에 찍고(옛 Print Hierarchy 그대로), 같은 텍스트를 클립보드로."""
        text, logs = core.print_hierarchy()
        if text:
            # 트리는 여러 줄이라 로그에 그대로 붙인다(Expand 로 크게 볼 수 있다).
            self._log_all(text.splitlines())
        self._log_all(logs)
        if not text:
            return

        clipboard = QApplication.clipboard()
        if clipboard is None:
            self._log("[WARN] Could not access the system clipboard.")
            return

        clipboard.setText(text)
        self._log("Copied to clipboard : {0} line(s).".format(len(text.splitlines())))

    def on_select_shapes(self):
        _shapes, logs = core.select_shapes()
        self._log_all(logs)

    def on_attribute_lock(self):
        _locked, logs = core.toggle_attribute_lock()
        self._log_all(logs)

    def on_import_fbx_normal(self):
        self._log_all(core.import_fbx_normal())

    def on_create_texture_file(self):
        _file_node, _place, logs = core.create_texture_file()
        self._log_all(logs)

    def on_create_cluster_each(self):
        _handles, logs = core.create_cluster_each()
        self._log_all(logs)

    def on_copy_scene_folder(self):
        """씬 폴더를 클립보드로. 경로를 찾는 것은 코어, 복사는 여기(Qt)."""
        folder, logs = core.scene_folder()
        self._log_all(logs)
        if not folder:
            return

        clipboard = QApplication.clipboard()
        if clipboard is None:
            self._log("[WARN] Could not access the system clipboard.")
            return

        clipboard.setText(folder)
        self._log("Copied to clipboard : {0}".format(folder))

    def on_open_scene_folder(self):
        self._log_all(core.open_scene_folder())

    def on_update_shelves(self):
        self._log_all(core.save_all_shelves())

    def on_local_axis_on(self):
        self._log_all(core.set_local_axis(True))

    def on_local_axis_off(self):
        self._log_all(core.set_local_axis(False))

    # ==================================================================
    # Select Loop (v02.11~)
    # ==================================================================

    def on_loop_toggled(self, running):
        if running:
            self.start_loop()
        else:
            self.stop_loop()

    def start_loop(self):
        count = self.loop_tsl.count()
        if not count:
            self._log("[WARN] Select Loop : the list is empty - add objects first.")
            self._set_loop_button(False)
            return
        if self.loop_tsl.is_deferred():
            self.loop_tsl.show_all()

        rows = self.loop_tsl.selected_rows()
        start = rows[0] if rows else 0
        self._loop = core.SelectLoop(
            start=start, repeat=self.chk_repeat.isChecked(),
            with_clear=self.spn_clear_time.value() > 0)
        self._loop_missing = set()
        self._set_loop_button(True)
        self._log("Select Loop : start at row {0} / {1}{2}.".format(
            start + 1, count, " (repeat)" if self._loop.repeat else ""))
        self._loop_tick()

    def stop_loop(self, reason=None):
        self._loop_timer.stop()
        was_running = self._loop is not None
        self._loop = None
        self._set_loop_button(False)
        self.lbl_loop.setText("Stopped")
        if was_running:
            self._log("Select Loop : {0}.".format(reason or "stopped"))

    def _set_loop_button(self, running):
        self.btn_loop.blockSignals(True)
        self.btn_loop.setChecked(running)
        self.btn_loop.blockSignals(False)
        self.btn_loop.setText("Stop" if running else "Start")

    def _loop_tick(self):
        """한 단계를 하고 다음 단계를 예약한다. 씬에 없는 항목은 기다리지 않고 건너뛴다."""
        loop = self._loop
        if loop is None:
            return

        # Deselect Time 을 도는 중에 0 으로 / 0 에서 바꿔도 다음 단계부터 따른다.
        loop.with_clear = self.spn_clear_time.value() > 0
        loop.repeat = self.chk_repeat.isChecked()

        count = self.loop_tsl.count()
        for _skip in range(max(count, 1) * 2 + 1):
            step = loop.step(self.loop_tsl.count())
            if step is None:
                self.stop_loop("finished ({0} object(s))".format(count) if count
                               else "the list is empty")
                return
            phase, row = step
            if phase == core.CLEAR:
                core.clear_quiet()
                self.lbl_loop.setText("Deselected  ({0} / {1})".format(row + 1, count))
                self._loop_timer.start(int(self.spn_clear_time.value() * 1000))
                return

            text = self.loop_tsl.list_widget.item(row).text()
            node = self.loop_tsl.node_at(row)
            if node and core.select_quiet(node):
                self._mark_loop_row(row)
                self.lbl_loop.setText("{0}  ({1} / {2})".format(text, row + 1, count))
                self._loop_timer.start(int(self.spn_select_time.value() * 1000))
                return

            # 씬에 없다 - 한 번만 알리고 해제 단계 없이 다음 행으로
            if text not in self._loop_missing:
                self._loop_missing.add(text)
                self._log("[WARN] Select Loop : '{0}' is not in the scene - skipped.".format(text))
            loop.phase = core.CLEAR
            if len(self._loop_missing) >= count:
                break

        self.stop_loop("none of the listed objects is in the scene")

    def _mark_loop_row(self, row):
        """리스트에서 지금 행을 표시한다. 시그널을 막아 TSL 이 씬 선택을 다시 하지 않게."""
        lw = self.loop_tsl.list_widget
        lw.blockSignals(True)
        lw.setCurrentRow(row)
        lw.blockSignals(False)
        lw.scrollToItem(lw.item(row))

    def closeEvent(self, event):
        self.stop_loop()
        super().closeEvent(event)

    # ==================================================================
    # Helper / About
    # ==================================================================

    def _log(self, message):
        self.log_view.appendPlainText(message)

    def _log_all(self, messages):
        for message in (messages or []):
            self._log(message)

    def toggle_always_on_top(self, enabled):
        # WindowStaysOnTopHint 를 켜고/끄고, 플래그 변경 후 다시 show() (안 하면 창이 사라짐)
        self.setWindowFlag(Qt.WindowStaysOnTopHint, enabled)
        self.pin_button.setText("Pinned" if enabled else "Pin")
        self.show()
        self._log("Always on Top : {0}".format("ON" if enabled else "OFF"))

    def show_about(self, *args):
        message = (
            "Quick Tool v{version}\n"
            "Update date: {update}\n"
            "\n"
            "PySide rewrite of the legacy A00030_quickTool (V01.16).\n"
            "Same buttons, same behaviour - the results now go to the log\n"
            "instead of the script editor.\n"
            "\n"
            "[Update window] Selected / All Windows - which viewports refresh\n"
            "  while playing.\n"
            "[Print] Print Selected / Copy Hierarchy - names and the parent tree\n"
            "  (Copy Hierarchy also puts the tree on the clipboard).\n"
            "[Select] Select Shapes - select the shapes of the selected objects\n"
            "  (curve -> nurbsCurve, mesh -> mesh, every shape of a transform).\n"
            "[Attribute] Attribute Lock - toggle the lock of the Channel Box\n"
            "  attributes on the selected objects (all locked -> unlock, else lock).\n"
            "[Import option] Import FBX normal - use the normals in the file.\n"
            "[Create] Create texture file / Cluster Each.\n"
            "[Shelf] Update Shelves - write the shelves to disk now, so a Maya\n"
            "  started later sees them (Maya only saves them on exit).\n"
            "[Display] Local Axis ON / OFF - batch show or hide local axes.\n"
            "\n"
            "[Select Loop tab] Selects the listed objects one by one, top to bottom,\n"
            "  with a deselect in between (Select / Deselect Time). Repeat = loop\n"
            "  until Stop. These selections do not go into the undo queue.\n"
            "\n"
            "Written by Ji Hun Park."
        ).format(version=VERSION, update=LAST_UPDATE)
        QMessageBox.information(self, "About", message)
