# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00660_MayaUITheme - Qt UI (in-Maya)
#
# 테마를 고르고 Apply = 마야 전체 UI 에 qss, Restore = 원래 마야 UI. 계획서 docs/plans/A00660_MayaUITheme_plan.md
# v01.01 : 마야에 거는 글은 마야용 qss(Framework/styles/maya_ui/) - 토글 버튼 켜짐 / 꺼짐이 구분된다.
#          State Check (Snapshot -> 핫키 -> Compare) 로 '상태는 바뀌었는데 모양이 같은' 버튼을 마야 안에서 찾는다.
# 이 창 자신은 launch 가 `load_theme_to_widget` 으로 **자기 테마**를 입혀 두므로, 마야 UI 색을 바꿔도
# 이 창은 그대로다(위젯 시트가 앱 시트보다 우선). 창을 닫아도 테마는 유지된다 - 닫기 = 복구 아님.
# 모든 UI 문자열/로그는 영어.

import time

from Framework.qt.qt import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QLabel,
    QComboBox,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QPushButton,
    QMessageBox,
    QApplication,
    Qt,
)
from Framework.qt.maya_window import maya_main_window
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01

from tools.A00660_MayaUITheme.app.config.version import VERSION
from tools.A00660_MayaUITheme.app.core import qss_filter
from tools.A00660_MayaUITheme.app.core import ui_theme as UT
from tools.A00660_MayaUITheme.app.core import state_probe as SP


WINDOW_OBJECT_NAME = "JUN_A00660_MayaUITheme_window"

# 고른 테마 이름만 기억한다(콤보 선택). **마야를 켤 때 다시 걸지는 않는다** - 시작은 늘 기본 마야 UI.
OPTVAR_THEME = "A00660_lastTheme"
DEFAULT_THEME = "teal_dark"

SCOPE_TEXT = {UT.SCOPE_APP: "whole application", UT.SCOPE_MAIN: "main window"}


def _opt_get(key, default):
    try:
        import maya.cmds as cmds
        if cmds.optionVar(exists=key):
            return cmds.optionVar(query=key)
    except Exception:
        pass
    return default


def _opt_set(key, value):
    try:
        import maya.cmds as cmds
        cmds.optionVar(stringValue=(key, value))
    except Exception:
        pass


class MainWindow(QWidget):

    def __init__(self):
        super(MainWindow, self).__init__(maya_main_window())
        self.setObjectName(WINDOW_OBJECT_NAME)
        self.setWindowTitle("Maya UI Theme v{0}".format(VERSION))
        self.setWindowFlags(Qt.Window)
        self.resize(380, 520)

        self.build_ui()
        self.reload_themes()
        self.refresh_status()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        main = QVBoxLayout(self)

        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        main.setMenuBar(self.menu_bar)

        # ---- 테마 ----------------------------------------------------
        theme_box = QGroupBox("Theme")
        theme_layout = QVBoxLayout(theme_box)

        row = QHBoxLayout()
        self.cmb_theme = QComboBox()
        self.cmb_theme.setToolTip(
            "A style from Framework/styles.\n"
            "Light themes are marked - Maya's icons are drawn for a dark\n"
            "background and may fade on them.")
        self.cmb_theme.currentIndexChanged.connect(self.on_theme_changed)
        row.addWidget(self.cmb_theme, stretch=1)

        self.btn_reload = QPushButton("Reload")
        self.btn_reload.setToolTip("Re-read the styles folder.")
        self.btn_reload.clicked.connect(self.reload_themes)
        row.addWidget(self.btn_reload)
        theme_layout.addLayout(row)

        # 견본 - 배경 · 글자 · 버튼 · 강조
        self.swatch_row = QHBoxLayout()
        self.swatches = []
        for _ in range(4):
            label = QLabel("")
            label.setAlignment(Qt.AlignCenter)
            label.setMinimumHeight(22)
            self.swatches.append(label)
            self.swatch_row.addWidget(label)
        theme_layout.addLayout(self.swatch_row)

        main.addWidget(theme_box)

        # ---- 범위 · 옵션 ----------------------------------------------
        option_box = QGroupBox("Options")
        option_layout = QVBoxLayout(option_box)

        self.rb_app = QRadioButton("Whole application")
        self.rb_app.setToolTip(
            "Every Maya window: the main window, floating editors, dialogs and menus.")
        self.rb_main = QRadioButton("Main window only")
        self.rb_main.setToolTip(
            "Only the Maya main window and what sits inside it.\n"
            "Windows that are not its children keep the Maya colors.")
        self.scope_group = QButtonGroup(self)
        self.scope_group.addButton(self.rb_app)
        self.scope_group.addButton(self.rb_main)
        self.rb_app.setChecked(True)
        scope_row = QHBoxLayout()
        scope_row.addWidget(self.rb_app)
        scope_row.addWidget(self.rb_main)
        scope_row.addStretch(1)
        option_layout.addLayout(scope_row)

        self.chk_colors_only = QCheckBox("Colors only (keep Maya's sizes)")
        self.chk_colors_only.setChecked(True)
        self.chk_colors_only.setToolTip(
            "On  : the Maya style (Framework/styles/maya_ui) - colors and on/off state\n"
            "      colors only, so Maya's layout stays as it is.\n"
            "Off : the tool style file as it is (sizes too) plus the Maya state colors -\n"
            "      buttons and text may change size.")
        option_layout.addWidget(self.chk_colors_only)

        main.addWidget(option_box)

        # ---- 실행 ----------------------------------------------------
        action_row = QHBoxLayout()
        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setToolTip(
            "Apply the chosen theme to the Maya UI.\n"
            "The original Maya UI is remembered the first time, so Restore always\n"
            "goes back to it - even after switching themes several times.\n"
            "Maya always starts with its own UI; the theme is not applied again on start.")
        self.btn_apply.clicked.connect(self.on_apply)
        action_row.addWidget(self.btn_apply)

        self.btn_restore = QPushButton("Restore")
        self.btn_restore.setToolTip(
            "Go back to the original Maya UI.\n"
            "From a script:  import tools.A00660_MayaUITheme as t; t.restore()")
        self.btn_restore.clicked.connect(self.on_restore)
        action_row.addWidget(self.btn_restore)
        main.addLayout(action_row)

        self.lbl_status = QLabel("")
        self.lbl_status.setWordWrap(True)
        main.addWidget(self.lbl_status)

        # ---- State Check (v01.01) -------------------------------------
        # 상태는 바뀌었는데 모양이 같은 버튼 찾기 - 버튼을 누르지는 않고 그림만 찍는다.
        check_box = QGroupBox("State Check")
        check_layout = QVBoxLayout(check_box)
        hint = QLabel("Snapshot, then press your hotkey or click toggles in Maya, then Compare.")
        hint.setWordWrap(True)
        check_layout.addWidget(hint)
        check_row = QHBoxLayout()
        self.btn_snapshot = QPushButton("Snapshot")
        self.btn_snapshot.setToolTip(
            "Remember the on/off state and the look of every visible toggle button in Maya.\n"
            "Nothing is clicked - only pictures are taken.")
        self.btn_snapshot.clicked.connect(self.on_snapshot)
        check_row.addWidget(self.btn_snapshot)
        self.btn_compare = QPushButton("Compare")
        self.btn_compare.setToolTip(
            "List the toggle buttons whose state changed since the Snapshot, and say\n"
            "whether they still LOOK the same (= you cannot tell the two states apart).")
        self.btn_compare.clicked.connect(self.on_compare)
        check_row.addWidget(self.btn_compare)
        check_layout.addLayout(check_row)
        main.addWidget(check_box)
        self._shots = None

        self.log_view = JUN_mod_log_qt_v01(window_title="Maya UI Theme - Log",
                                           object_name="JUN_A00660_MayaUITheme_log_window")
        self.log_view.setMinimumHeight(90)
        main.addWidget(self.log_view, stretch=1)

    def log(self, msg):
        self.log_view.log(msg)

    # ==================================================================
    # 테마 목록
    # ==================================================================

    def reload_themes(self):
        current = self.current_theme() or _opt_get(OPTVAR_THEME, DEFAULT_THEME)
        names = UT.list_themes()

        self.cmb_theme.blockSignals(True)
        self.cmb_theme.clear()
        for name in names:
            text = name + ("   (light - icons may fade)" if UT.is_light(name) else "")
            self.cmb_theme.addItem(text, name)
        if current in names:
            self.cmb_theme.setCurrentIndex(names.index(current))
        self.cmb_theme.blockSignals(False)

        if not names:
            self.log("[warning] No .qss found in {0}".format(UT.styles_dir()))
        self.on_theme_changed()

    def current_theme(self):
        return self.cmb_theme.currentData() if self.cmb_theme.count() else None

    def on_theme_changed(self, *_args):
        name = self.current_theme()
        colors = []
        if name:
            _opt_set(OPTVAR_THEME, name)
            try:
                colors = qss_filter.swatch_colors(UT.read_theme(name))
            except Exception as e:
                self.log("[warning] Cannot read {0}.qss : {1}".format(name, e))

        for i, label in enumerate(self.swatches):
            if i < len(colors):
                title, color = colors[i]
                label.setText(title)
                label.setToolTip("{0} : {1}".format(title, color))
                # 글자는 배경에 따라 흑/백 - 견본 글이 묻히지 않게.
                text_color = "#000000" if _is_bright(color) else "#ffffff"
                label.setStyleSheet(
                    "QLabel {{ background-color: {0}; color: {1}; border: 1px solid #555555; "
                    "border-radius: 3px; font-size: 10px; }}".format(color, text_color))
                label.show()
            else:
                label.hide()

    # ==================================================================
    # 상태
    # ==================================================================

    def selected_scope(self):
        return UT.SCOPE_MAIN if self.rb_main.isChecked() else UT.SCOPE_APP

    def refresh_status(self):
        applied = UT.applied_scopes()
        if not applied:
            self.lbl_status.setText("Status : original Maya UI")
            return
        parts = ["{0} on the {1}".format(label, SCOPE_TEXT.get(scope, scope))
                 for scope, label in applied]
        self.lbl_status.setText("Status : applied " + ", ".join(parts))

    # ==================================================================
    # Apply / Restore
    # ==================================================================

    def on_apply(self):
        name = self.current_theme()
        if not name:
            self.log("[failed] No theme chosen.")
            return

        colors_only = self.chk_colors_only.isChecked()
        scope = self.selected_scope()
        try:
            qss, source = UT.build_qss(name, colors_only)
        except Exception as e:
            self.log("[failed] Cannot read {0}.qss : {1}".format(name, e))
            return

        label = UT.make_label(name, colors_only)
        start = time.time()
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            first, notes = UT.apply_scope(scope, qss, label)
            QApplication.processEvents()
        except Exception as e:
            self.log("[failed] Could not apply : {0}".format(e))
            return
        finally:
            QApplication.restoreOverrideCursor()
        ms = int((time.time() - start) * 1000)

        for note in notes:
            self.log("Restored the other scope first - " + note)
        self.log("Applied {0} to the {1} ({2} ms) - {3}.".format(
            label, SCOPE_TEXT[scope], ms, source))
        if first:
            self.log("The original Maya UI is remembered - Restore goes back to it.")
        if UT.is_light(name):
            self.log("[warning] Light theme - Maya's icons are drawn for a dark background "
                     "and may be hard to see.")
        self.refresh_status()

    def on_restore(self):
        start = time.time()
        results = UT.restore_all()

        if not results:
            self.log("Nothing to restore - the Maya UI is already the original.")
            self.refresh_status()
            return

        changed = [scope for scope, result, _msg in results if result == "changed"]
        if changed:
            answer = QMessageBox.question(
                self, "Restore",
                "The Maya style sheet was changed by something else after the theme was "
                "applied.\n\nRestore the original anyway? That other change will be undone too.",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer == QMessageBox.Yes:
                results = [r for r in results if r[1] != "changed"] + UT.restore_all(force=True)
            else:
                self.log("[warning] Restore cancelled for the {0} - its style sheet was changed "
                         "by something else.".format(", ".join(SCOPE_TEXT[s] for s in changed)))

        QApplication.processEvents()
        ms = int((time.time() - start) * 1000)
        for scope, result, msg in results:
            if result == "restored":
                self.log("{0} ({1}, {2} ms)".format(msg, SCOPE_TEXT[scope], ms))
        self.refresh_status()


    # ==================================================================
    # State Check (v01.01)
    # ==================================================================

    def on_snapshot(self):
        start = time.time()
        buttons = SP.checkable_buttons()
        self._shots = SP.snapshot(buttons)
        ms = int((time.time() - start) * 1000)
        self.log("Snapshot : {0} visible toggle button(s) ({1} ms). Now press your hotkey or "
                 "click toggles in Maya, then Compare.".format(len(self._shots), ms))
        for cls, total, on in SP.summary(buttons)[:6]:
            self.log("  {0} x {1} ({2} on)".format(cls, total, on))
        return self._shots

    def on_compare(self):
        if not self._shots:
            self.log("[warning] Take a Snapshot first.")
            return []
        changed = SP.compare(self._shots)
        if not changed:
            self.log("No toggle button changed state since the Snapshot.")
            return []
        same = [c for c in changed if c[3]]
        for w, before, after, looks_same in changed:
            self.log("{0}{1} : {2} -> {3}".format(
                "[warning] LOOKS THE SAME - " if looks_same else "ok, looks different - ",
                SP.describe(w), "on" if before else "off", "on" if after else "off"))
        if same:
            self.log("[warning] {0} of {1} changed button(s) look the same in both states. "
                     "The Maya style needs a rule for : {2}".format(
                         len(same), len(changed),
                         ", ".join(sorted(set(SP.class_name(c[0]) for c in same)))))
        else:
            self.log("All {0} changed button(s) look different in their new state.".format(len(changed)))
        return changed


def _is_bright(color):
    """`#rrggbb` 가 밝은가 (견본 글자색 고르기). 모르는 형식이면 어둡다고 본다."""
    text = str(color).strip().lstrip("#")
    if len(text) == 3:
        text = "".join(c * 2 for c in text)
    try:
        r, g, b = int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)
    except (ValueError, IndexError):
        return False
    return (0.299 * r + 0.587 * g + 0.114 * b) > 150
