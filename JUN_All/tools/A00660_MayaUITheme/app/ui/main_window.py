# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00660_MayaUITheme - Qt UI (in-Maya)
#
# 테마를 고르고 Apply = 마야 전체 UI 에 qss, Restore = 원래 마야 UI. 계획서 docs/plans/A00660_MayaUITheme_plan.md
# v01.01 : 마야에 거는 글은 마야용 qss(Framework/styles/maya_ui/) - 토글 버튼 켜짐 / 꺼짐이 구분된다.
#          State Check (Snapshot -> 핫키 -> Compare) 로 '상태는 바뀌었는데 모양이 같은' 버튼을 마야 안에서 찾는다.
# v01.02 : 탭 두 개 - Tint(기본 탭) = 마야 원래 UI 의 명도 · 채도는 그대로 색상만 (앱 팔레트, core/palette_tint)
#          / Theme (qss) = 예전 방식. 둘은 한 번에 하나만 걸린다. Restore 는 둘 다 되돌린다.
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
    QTabWidget,
    QSlider,
    QSpinBox,
    Qt,
)
from Framework.qt.maya_window import maya_main_window
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.MOD_tabFit_qt_v01 import JUN_mod_tabFit_qt_v01
from Framework.qt.MOD_sliderStyle_qt_v01 import JUN_mod_sliderStyle_qt_v01

from tools.A00660_MayaUITheme.app.config.version import VERSION
from tools.A00660_MayaUITheme.app.core import qss_filter
from tools.A00660_MayaUITheme.app.core import ui_theme as UT
from tools.A00660_MayaUITheme.app.core import state_probe as SP
from tools.A00660_MayaUITheme.app.core import palette_tint as PT


WINDOW_OBJECT_NAME = "JUN_A00660_MayaUITheme_window"

# 고른 테마 이름만 기억한다(콤보 선택). **마야를 켤 때 다시 걸지는 않는다** - 시작은 늘 기본 마야 UI.
OPTVAR_THEME = "A00660_lastTheme"
DEFAULT_THEME = "teal_dark"

SCOPE_TEXT = {UT.SCOPE_APP: "whole application", UT.SCOPE_MAIN: "main window",
              UT.SCOPE_PALETTE: "Maya palette"}
OPTVAR_TINT_PRESET = "A00660_lastTintPreset"      # 고른 프리셋 이름만 기억 - 시작 때 걸지는 않는다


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
        self.slider_style = JUN_mod_sliderStyle_qt_v01(self)     # 공용 슬라이더 모양
        self.reload_themes()
        self.reload_tint_presets()
        self.refresh_status()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        main = QVBoxLayout(self)

        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        main.setMenuBar(self.menu_bar)

        # ---- 탭 : Tint (v01.02, 기본) / Theme (qss) -------------------
        self.tabs = QTabWidget()
        self.tabs.addTab(self.build_tint_page(), "Tint")
        qss_page = QWidget()
        qss_layout = QVBoxLayout(qss_page)
        qss_layout.setContentsMargins(4, 4, 4, 4)
        self.tabs.addTab(qss_page, "Theme (qss)")
        main.addWidget(self.tabs)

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

        qss_layout.addWidget(theme_box)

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

        qss_layout.addWidget(option_box)

        # ---- 실행 ----------------------------------------------------
        self.btn_apply = QPushButton("Apply Theme")
        self.btn_apply.setToolTip(
            "Apply the chosen theme to the Maya UI.\n"
            "The original Maya UI is remembered the first time, so Restore always\n"
            "goes back to it - even after switching themes several times.\n"
            "Maya always starts with its own UI; the theme is not applied again on start.")
        self.btn_apply.clicked.connect(self.on_apply)
        qss_layout.addWidget(self.btn_apply)
        qss_layout.addStretch(1)

        # ---- 공통 : Restore (Tint 와 qss 둘 다) ---------------------------
        self.btn_restore = QPushButton("Restore Original Maya UI")
        self.btn_restore.setToolTip(
            "Go back to the original Maya UI - removes the tint and the qss theme.\n"
            "From a script:  import tools.A00660_MayaUITheme as t; t.restore()")
        self.btn_restore.clicked.connect(self.on_restore)
        main.addWidget(self.btn_restore)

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

        self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs)    # 탭마다 창 높이 맞춤 (공용)

    # ==================================================================
    # Tint 페이지 (v01.02)
    # ==================================================================

    def build_tint_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 4, 4, 4)

        note = QLabel("Keeps Maya's own look - same lightness and saturation, only the hue changes. "
                      "Maya's grays have no color, so Tint gives them a little.")
        note.setWordWrap(True)
        layout.addWidget(note)

        row = QHBoxLayout()
        row.addWidget(QLabel("Preset"))
        self.cmb_tint_preset = QComboBox()
        self.cmb_tint_preset.setToolTip(
            "Presets from the tool's data/tint_presets.json - add or edit entries there.")
        self.cmb_tint_preset.currentIndexChanged.connect(self.on_tint_preset_changed)
        row.addWidget(self.cmb_tint_preset, stretch=1)
        self.btn_reload_tint = QPushButton("Reload")
        self.btn_reload_tint.setToolTip("Re-read data/tint_presets.json.")
        self.btn_reload_tint.clicked.connect(self.reload_tint_presets)
        row.addWidget(self.btn_reload_tint)
        layout.addLayout(row)

        # Hue 0 ~ 359
        hue_row = QHBoxLayout()
        hue_row.addWidget(QLabel("Hue"))
        self.sld_hue = QSlider(Qt.Horizontal)
        self.sld_hue.setRange(0, 359)
        self.sld_hue.setToolTip("The new color (hue, 0 - 359). Lightness and saturation stay Maya's.")
        self.spn_hue = QSpinBox()
        self.spn_hue.setRange(0, 359)
        self.spn_hue.setWrapping(True)
        self.sld_hue.valueChanged.connect(self.spn_hue.setValue)
        self.spn_hue.valueChanged.connect(self.sld_hue.setValue)
        self.spn_hue.valueChanged.connect(self.update_tint_preview)
        hue_row.addWidget(self.sld_hue, stretch=1)
        hue_row.addWidget(self.spn_hue)
        layout.addLayout(hue_row)

        # Tint 0 ~ 30 %
        tint_row = QHBoxLayout()
        tint_row.addWidget(QLabel("Tint"))
        self.sld_tint = QSlider(Qt.Horizontal)
        self.sld_tint.setRange(0, int(PT.MAX_TINT * 100))
        self.sld_tint.setToolTip(
            "Saturation given to Maya's grays (0 = they stay gray, only the colored parts change).\n"
            "Their lightness does not change.")
        self.spn_tint = QSpinBox()
        self.spn_tint.setRange(0, int(PT.MAX_TINT * 100))
        self.spn_tint.setSuffix(" %")
        self.sld_tint.valueChanged.connect(self.spn_tint.setValue)
        self.spn_tint.valueChanged.connect(self.sld_tint.setValue)
        self.spn_tint.valueChanged.connect(self.update_tint_preview)
        tint_row.addWidget(self.sld_tint, stretch=1)
        tint_row.addWidget(self.spn_tint)
        layout.addLayout(tint_row)

        self.chk_accent = QCheckBox("Accent - recolor Maya's colored parts (selection blue)")
        self.chk_accent.setChecked(True)
        self.chk_accent.setToolTip(
            "On  : colors that already have color (selection highlight, links) take the new hue,\n"
            "      keeping their lightness and saturation.\n"
            "Off : they stay Maya's blue.")
        self.chk_accent.toggled.connect(self.update_tint_preview)
        layout.addWidget(self.chk_accent)

        # 견본 - 원래 마야 색 / 바뀐 색
        grid = QHBoxLayout()
        self.tint_swatches = []
        for _ in range(4):
            col = QVBoxLayout()
            before, after = QLabel(""), QLabel("")
            for lab in (before, after):
                lab.setAlignment(Qt.AlignCenter)
                lab.setMinimumHeight(20)
                col.addWidget(lab)
            self.tint_swatches.append((before, after))
            grid.addLayout(col)
        layout.addLayout(grid)
        legend = QLabel("top: Maya now / original    bottom: with this tint")
        legend.setAlignment(Qt.AlignCenter)
        layout.addWidget(legend)

        self.btn_apply_tint = QPushButton("Apply Tint")
        self.btn_apply_tint.setToolTip(
            "Recolor the Maya UI with this hue. Maya draws its own buttons with these colors,\n"
            "so on/off states keep looking the way Maya shows them.\n"
            "A qss theme that is applied is removed first. Restore goes back to the original.")
        self.btn_apply_tint.clicked.connect(self.on_apply_tint)
        layout.addWidget(self.btn_apply_tint)
        layout.addStretch(1)
        return page

    def reload_tint_presets(self):
        current = self.cmb_tint_preset.currentText() or _opt_get(OPTVAR_TINT_PRESET, "")
        self._tint_presets = PT.load_presets()
        self.cmb_tint_preset.blockSignals(True)
        self.cmb_tint_preset.clear()
        for preset in self._tint_presets:
            self.cmb_tint_preset.addItem(preset["name"])
        names = [p["name"] for p in self._tint_presets]
        if current in names:
            self.cmb_tint_preset.setCurrentIndex(names.index(current))
        self.cmb_tint_preset.blockSignals(False)
        if not self._tint_presets:
            self.log("[warning] No tint preset in {0}".format(PT.presets_path()))
        self.on_tint_preset_changed()

    def on_tint_preset_changed(self, *_args):
        idx = self.cmb_tint_preset.currentIndex()
        if not (0 <= idx < len(self._tint_presets)):
            self.update_tint_preview()
            return
        preset = self._tint_presets[idx]
        _opt_set(OPTVAR_TINT_PRESET, preset["name"])
        for widget in (self.spn_hue, self.spn_tint, self.chk_accent):
            widget.blockSignals(True)
        self.spn_hue.setValue(preset["hue"])
        self.sld_hue.setValue(preset["hue"])
        self.spn_tint.setValue(int(round(preset["tint"] * 100)))
        self.sld_tint.setValue(int(round(preset["tint"] * 100)))
        self.chk_accent.setChecked(preset["accent"])
        for widget in (self.spn_hue, self.spn_tint, self.chk_accent):
            widget.blockSignals(False)
        self.update_tint_preview()

    def tint_values(self):
        return self.spn_hue.value(), self.spn_tint.value() / 100.0, self.chk_accent.isChecked()

    def update_tint_preview(self, *_args):
        hue, tint, accent = self.tint_values()
        source = PT.original_palette(QApplication.instance())
        for (before, after), (title, c0, c1) in zip(self.tint_swatches,
                                                    PT.preview_colors(source, hue, tint, accent)):
            for lab, color in ((before, c0), (after, c1)):
                lab.setText(title)
                lab.setToolTip("{0} : {1}".format(title, color))
                lab.setStyleSheet(
                    "QLabel {{ background-color: {0}; color: {1}; border: 1px solid #555555; "
                    "font-size: 10px; }}".format(color, "#000000" if _is_bright(color) else "#ffffff"))

    def current_preset_name(self):
        """값이 고른 프리셋과 그대로면 그 이름, 손으로 바꿨으면 None."""
        idx = self.cmb_tint_preset.currentIndex()
        if not (0 <= idx < len(self._tint_presets)):
            return None
        p = self._tint_presets[idx]
        hue, tint, accent = self.tint_values()
        if (p["hue"], int(round(p["tint"] * 100)), p["accent"]) == (hue, int(round(tint * 100)), accent):
            return p["name"]
        return None

    def on_apply_tint(self):
        hue, tint, accent = self.tint_values()
        label = PT.make_label(hue, tint, accent, self.current_preset_name())
        start = time.time()
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            first, notes = UT.apply_tint(hue, tint, accent, label)
            QApplication.processEvents()
        except Exception as e:
            self.log("[failed] Could not apply the tint : {0}".format(e))
            return
        finally:
            QApplication.restoreOverrideCursor()
        ms = int((time.time() - start) * 1000)
        for note in notes:
            self.log("Removed the qss theme first - " + note)
        self.log("Applied {0} to the Maya palette ({1} ms).".format(label, ms))
        if first:
            self.log("The original Maya colors are remembered - Restore goes back to them.")
        self.refresh_status()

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
