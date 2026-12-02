# -*- coding: utf-8 -*-
# A00660_MayaUITheme v01.00 - 필터 · 걸기/되돌리기 왕복 · 리로드 · 충돌 감지 · UI 시험 (mayapy 오프스크린)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_maya_ui_theme.py
#
# 마야 GUI 가 없으므로 "마야 전체" 대신 오프스크린 QApplication 과 그 위의 평범한 위젯으로 잰다 -
# 원리(앱 시트가 모든 위젯으로 번지고, 위젯 시트가 이긴다)는 같다.
import importlib
import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication, QWidget, QPushButton, QVBoxLayout   # noqa: E402
APP = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from Framework.themes.theme_manager import ThemeManager   # noqa: E402
from tools.A00660_MayaUITheme.app.core import qss_filter as QF   # noqa: E402
from tools.A00660_MayaUITheme.app.core import ui_theme as UT   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def pixel(widget, x=3, y=3):
    APP.processEvents()
    return widget.grab().toImage().pixelColor(x, y).name()


# ---------------------------------------------------------------- 1. 필터 (Qt 불필요)
sample = """
/* comment { with braces } */
QWidget { background-color: #2b2b2b; color: #e6e6e6; font-size: 12px; }
QPushButton { background-color: #5f8d8d; padding: 8px; border-radius: 4px; border: 1px solid #6f9e9e; }
QCheckBox::indicator { width: 14px; height: 14px; }
QSpinBox::up-button { image: url(C:/x/sb_up_light.png); min-width: 16px; }
"""
out, removed = QF.colors_only(sample)
check("1 size props removed", removed == 6, removed)   # font-size padding border-radius width height min-width
check("1 colors kept", "background-color: #2b2b2b" in out and "border: 1px solid #6f9e9e" in out)
check("1 empty block dropped", "QCheckBox::indicator" not in out)
check("1 url() kept intact", "image: url(C:/x/sb_up_light.png)" in out)
check("1 comment gone", "comment" not in out)
check("1 block_value", QF.block_value(sample, "QPushButton", "background-color") == "#5f8d8d")

themes = UT.list_themes()
check("1 all styles listed", len(themes) >= 20 and "teal_dark" in themes, len(themes))
bad = []
for name in themes:
    text, _n = UT.build_qss(name, colors_only=True)
    for sel, decls in QF.parse_blocks(text):
        bad += [(name, sel, p) for p, _v in decls if QF.is_size_prop(p)]
    if "@STYLES@" in text:
        bad.append((name, "@STYLES@ left"))
check("1 every style filters clean", not bad, bad[:3])
check("1 swatches found", len(QF.swatch_colors(UT.read_theme("teal_dark"))) == 4,
      QF.swatch_colors(UT.read_theme("teal_dark")))

# ---------------------------------------------------------------- 2. 걸기 / 되돌리기 왕복
MAYA_ORIGINAL = "QToolTip { color: #101010; }"      # 마야 원본이 빈 문자열이라는 보장은 없다(T6)
APP.setStyleSheet(MAYA_ORIGINAL)

probe = QWidget()                                    # "마야 위젯" 대역 - 자기 시트 없음
probe.resize(60, 40)
probe.show()
before_px = pixel(probe)

qss, _n = UT.build_qss("teal_dark", True)
first, notes = UT.apply_scope(UT.SCOPE_APP, qss, UT.make_label("teal_dark", True))
check("2 first apply", first and not notes)
check("2 probe painted by theme", pixel(probe) == "#2b2b2b", pixel(probe))
check("2 status label", UT.applied_scopes() == [(UT.SCOPE_APP, "teal_dark (colors only)")], UT.applied_scopes())

qss2, _n = UT.build_qss("coral_dark", True)
first2, _ = UT.apply_scope(UT.SCOPE_APP, qss2, UT.make_label("coral_dark", True))
check("2 switch keeps original", not first2 and APP.property(UT.PROP_ORIGINAL) == MAYA_ORIGINAL)

# 리로드 흉내 - 모듈 전역이 다 비어도 원본은 QApplication 프로퍼티에 남아 있어야 한다(T1)
UT = importlib.reload(UT)
first3, _ = UT.apply_scope(UT.SCOPE_APP, qss, UT.make_label("teal_dark", True))
check("2 after reload: not first, original kept", not first3 and APP.property(UT.PROP_ORIGINAL) == MAYA_ORIGINAL)

result, _msg = UT.restore(APP)
check("2 restore exact", result == "restored" and APP.styleSheet() == MAYA_ORIGINAL, APP.styleSheet())
check("2 props cleared", APP.property(UT.PROP_ORIGINAL) is None and not UT.applied_scopes())
check("2 probe back to original color", pixel(probe) == before_px, (pixel(probe), before_px))
check("2 restore again = nothing", UT.restore(APP)[0] == "nothing")

# 빈 원본도 "있다" 로 기억해야 한다
APP.setStyleSheet("")
UT.apply_scope(UT.SCOPE_APP, qss, "x")
check("2 empty original remembered", UT.is_applied(APP))
UT.restore(APP)
check("2 empty original restored", APP.styleSheet() == "" and not UT.is_applied(APP))
APP.setStyleSheet(MAYA_ORIGINAL)

# ---------------------------------------------------------------- 3. 다른 코드가 그 사이 시트를 바꿨다 (T5)
UT.apply_scope(UT.SCOPE_APP, qss, "teal")
APP.setStyleSheet(APP.styleSheet() + "\nQLabel { color: red; }")      # 옛 launch 같은 누군가
result, _msg = UT.restore(APP)
check("3 changed -> not restored", result == "changed" and UT.is_applied(APP))
result, _msg = UT.restore(APP, force=True)
check("3 force restores", result == "restored" and APP.styleSheet() == MAYA_ORIGINAL)

# ---------------------------------------------------------------- 4. 범위 - 한 번에 하나
fake_main = QWidget()
fake_main.setStyleSheet("QWidget { color: #123456; }")
_orig_get = UT.get_target
UT.get_target = lambda scope: fake_main if scope == UT.SCOPE_MAIN else APP
UT.apply_scope(UT.SCOPE_APP, qss, "teal")
_first, notes = UT.apply_scope(UT.SCOPE_MAIN, qss, "teal")
check("4 main apply restores app first", notes and APP.styleSheet() == MAYA_ORIGINAL, notes)
check("4 main applied", UT.applied_scopes() == [(UT.SCOPE_MAIN, "teal")])
out = UT.restore_all()
check("4 restore_all", fake_main.styleSheet() == "QWidget { color: #123456; }" and not UT.applied_scopes(), out)
UT.get_target = _orig_get

# ---------------------------------------------------------------- 5. Colors only = 크기 유지
btn_host = QWidget()
lay = QVBoxLayout(btn_host)
btn = QPushButton("Button")
lay.addWidget(btn)
btn_host.show()
APP.processEvents()
h_orig = btn.sizeHint().height()
UT.apply_scope(UT.SCOPE_APP, UT.build_qss("teal_dark", False)[0], "full")
btn.ensurePolished(); APP.processEvents()
h_full = btn.sizeHint().height()
UT.apply_scope(UT.SCOPE_APP, UT.build_qss("teal_dark", True)[0], "colors")
APP.processEvents()
h_colors = btn.sizeHint().height()
UT.restore(APP)
# ★ Colors only 도 크기를 "그대로" 지키지는 못한다 - QPushButton 에 border 가 걸리면 Qt 가 기본 스타일
#   여백을 버려 오히려 줄어든다(실측 원래 25 / 전체 qss 30 / colors only 19 px). 그래서 단정은
#   "padding 8px 로 부풀지는 않는다" 까지만. 마야 GUI 에서 실제 모양은 P0 에서 본다.
check("5 colors only does not inflate buttons", h_full > h_orig and h_colors < h_full,
      (h_orig, h_full, h_colors))

# ---------------------------------------------------------------- 6. UI
from tools.A00660_MayaUITheme.app.ui import main_window as MW   # noqa: E402
importlib.reload(MW)
win = MW.MainWindow()
ThemeManager.load_theme_to_widget(win, "slate_light")         # 마야에 걸 teal_dark 와 배경이 다른 테마로 - 섞이면 보이게
win.show()
APP.processEvents()
win_px = pixel(win, 5, win.height() - 5)
idx = win.cmb_theme.findData("teal_dark")
win.cmb_theme.setCurrentIndex(idx)
check("6 swatches shown", all(not s.isHidden() for s in win.swatches) and win.swatches[0].text() == "Background")
check("6 light marked", "light" in win.cmb_theme.itemText(win.cmb_theme.findData("teal_light")))
win.on_apply()
check("6 applied from UI", UT.is_applied(APP) and "teal_dark" in win.lbl_status.text(), win.lbl_status.text())
check("6 probe themed", pixel(probe) == "#2b2b2b")
check("6 tool window keeps its own theme", pixel(win, 5, win.height() - 5) == win_px, (win_px,))
win.on_restore()
check("6 restored from UI", APP.styleSheet() == MAYA_ORIGINAL and "original" in win.lbl_status.text())
logs = win.log_view.toPlainText()
check("6 log lines", "Applied teal_dark (colors only) to the whole application" in logs
      and "Restored the original Maya UI." in logs, logs[-300:])

# 비상 복구 한 줄
import tools.A00660_MayaUITheme as T   # noqa: E402
UT.apply_scope(UT.SCOPE_APP, qss, "teal")
T.restore()
check("6 t.restore()", APP.styleSheet() == MAYA_ORIGINAL and not UT.is_applied(APP))

# ---------------------------------------------------------------- 7. v01.01 켜짐 / 꺼짐이 모양으로 구분된다
# 사용자 보고: purple_dark 에서 F1(메시 선택 막기 토글)을 눌러도 아이콘 모양이 같다.
from PySide2.QtWidgets import QToolButton, QAbstractButton, QStylePainter, QStyleOptionButton, QStyle   # noqa: E402
from PySide2.QtGui import QIcon, QPixmap, QColor   # noqa: E402
from PySide2.QtCore import QSize   # noqa: E402
from tools.A00660_MayaUITheme.app.core import maya_qss as MQ   # noqa: E402
from tools.A00660_MayaUITheme.app.core import state_probe as SP   # noqa: E402


class CustomMayaButton(QAbstractButton):    # 마야 전용 버튼 클래스 대역 (QToolButton 도 QPushButton 도 아님)
    def paintEvent(self, _e):
        p = QStylePainter(self)
        opt = QStyleOptionButton()
        opt.initFrom(self)
        if self.isChecked():
            opt.state |= QStyle.State_On | QStyle.State_Sunken
        p.drawControl(QStyle.CE_PushButton, opt)

    def sizeHint(self):
        return QSize(30, 30)


pm = QPixmap(16, 16)
pm.fill(QColor("#ffcc00"))
pair_host = QWidget()
pair_lay = QVBoxLayout(pair_host)
pairs = {}
for kind, cls in (("QToolButton", QToolButton), ("QPushButton", QPushButton), ("Custom", CustomMayaButton)):
    pair = []
    for on in (False, True):
        b = cls()
        b.setCheckable(True)
        b.setChecked(on)
        b.setIcon(QIcon(pm))
        if cls is QToolButton:
            b.setAutoRaise(True)
        pair_lay.addWidget(b)
        pair.append(b)
    pairs[kind] = pair
pair_host.show()


def same_look(pair):
    APP.processEvents()
    return pair[0].grab().toImage() == pair[1].grab().toImage()


APP.setStyleSheet(UT.read_theme("purple_dark"))
check("7 repro: tool qss -> checkable QPushButton looks the same", same_look(pairs["QPushButton"]))
APP.setStyleSheet(QF.colors_only(UT.read_theme("purple_dark"))[0])           # v01.00 의 Colors only
check("7 repro: old colors-only -> same", same_look(pairs["QPushButton"]))

failed = []
for name in themes:
    for colors_only in (True, False):
        APP.setStyleSheet(UT.build_qss(name, colors_only)[0])
        for kind, pair in pairs.items():
            if same_look(pair):
                failed.append((name, colors_only, kind))
APP.setStyleSheet(MAYA_ORIGINAL)
check("7 every theme: on / off look different (3 button kinds, both modes)", not failed, failed[:5])

# 생성 파일 = 저장소의 maya_ui 와 같다(생성기를 돌리고 커밋했는가) · 화살표 그림 경로가 실제 파일
stale = []
for name in themes:
    path = UT.maya_theme_path(name)
    with io.open(path, encoding="utf-8") as f:
        text = f.read()
    if MQ.is_hand_edited(text):
        continue
    with io.open(os.path.join(UT.styles_dir(), name + ".qss"), encoding="utf-8") as f:
        if MQ.generate(name, f.read()) != text:
            stale.append(name)
check("7 maya_ui files up to date", not stale, stale)
import re   # noqa: E402
urls = re.findall(r"url\(([^)]+)\)", UT.build_qss("teal_dark", True)[0])
check("7 arrow image paths resolve", urls and all(os.path.isfile(u) for u in urls), urls[:1])
check("7 source label", UT.build_qss("teal_dark", True)[1] == "maya_ui/teal_dark.qss")
check("7 hand edit detected", MQ.is_hand_edited(MQ.generate("x", "QWidget { color: #fff; }") + "/* mine */")
      and not MQ.is_hand_edited(MQ.generate("x", "QWidget { color: #fff; }")))

# 비활성 글자도 구분된다 (테마는 글자색 하나를 모든 상태에 건다).
# ★ 오프스크린에는 글꼴이 없어 글자가 그려지지 않는다 - 그림 대신 위젯이 받은 글자색(palette)을 본다.
from PySide2.QtGui import QPalette   # noqa: E402
dis = [QToolButton(), QToolButton()]
for b in dis:
    b.setText("Mesh")
    pair_lay.addWidget(b)
dis[1].setEnabled(False)


def text_colors():
    APP.processEvents()
    for b in dis:
        b.ensurePolished()
    return (dis[0].palette().color(QPalette.Active, QPalette.ButtonText).name(),
            dis[1].palette().color(QPalette.Disabled, QPalette.ButtonText).name())


APP.setStyleSheet(QF.colors_only(UT.read_theme("purple_dark"))[0])
old_on, old_off = text_colors()
APP.setStyleSheet(UT.build_qss("purple_dark", True)[0])
new_on, new_off = text_colors()
check("7 disabled text: same color before, different now",
      old_on == old_off and new_on != new_off, (old_on, old_off, new_on, new_off))

# ---------------------------------------------------------------- 8. State Check (Snapshot -> 토글 -> Compare)
APP.setStyleSheet(UT.read_theme("purple_dark"))          # 고치기 전 = 툴 창 qss
APP.processEvents()
shots = SP.snapshot()
check("8 snapshot finds toggles", len(shots) >= 6, len(shots))
for b in (pairs["QPushButton"][0], pairs["QToolButton"][0]):
    b.setChecked(True)                                    # F1 핫키 흉내
res = {SP.class_name(w): s for w, _b, _a, s in SP.compare(shots)}
check("8 compare flags the QPushButton as LOOKS THE SAME", res.get("QPushButton") is True, res)

APP.setStyleSheet(UT.build_qss("purple_dark", True)[0])  # 고친 뒤 = 마야용 qss
APP.processEvents()
shots = SP.snapshot()
for b in (pairs["QPushButton"][0], pairs["QToolButton"][0]):
    b.setChecked(False)
res = {SP.class_name(w): s for w, _b, _a, s in SP.compare(shots)}
check("8 with maya qss nothing looks the same", res and not any(res.values()), res)
check("8 describe", SP.describe(pairs["QPushButton"][0]).startswith("QPushButton"))

w8 = MW.MainWindow()
w8.on_snapshot()
pairs["Custom"][0].setChecked(True)
changed = w8.on_compare()
check("8 UI compare logs", changed and "ok, looks different" in w8.log_view.toPlainText(),
      w8.log_view.toPlainText()[-200:])
APP.setStyleSheet(MAYA_ORIGINAL)

# ---------------------------------------------------------------- 9. v01.02 Tint - 명도 · 채도 그대로, 색상만
from tools.A00660_MayaUITheme.app.core import palette_tint as PT   # noqa: E402

maya_like = QPalette(APP.palette())
for role, hexc in ((QPalette.Window, "#444444"), (QPalette.Base, "#2b2b2b"), (QPalette.Button, "#5d5d5d"),
                   (QPalette.WindowText, "#c8c8c8"), (QPalette.Highlight, "#5285a6")):
    for g in PT.GROUPS:
        maya_like.setColor(g, role, QColor(hexc))
APP.setPalette(maya_like)
ORIG_COLORS = [(g, r, APP.palette().color(g, r).rgba()) for g in PT.GROUPS for r in PT.ROLES]

acc = PT.tint_color(QColor("#5285a6"), 265, 0.1)
src = QColor("#5285a6")
check("9 accent keeps lightness + saturation, hue changes",
      abs(acc.lightnessF() - src.lightnessF()) < 0.01 and abs(acc.hslSaturationF() - src.hslSaturationF()) < 0.01
      and abs(acc.hslHue() - 265) <= 1, (acc.name(), acc.hslHue()))
gray = PT.tint_color(QColor("#444444"), 265, 0.1)
check("9 gray keeps lightness, gets the tint", abs(gray.lightnessF() - QColor("#444444").lightnessF()) < 0.01
      and gray.name() != "#444444", gray.name())
check("9 tint 0 = gray unchanged", PT.tint_color(QColor("#444444"), 265, 0.0).name() == "#444444")
check("9 accent off = blue unchanged", PT.tint_color(src, 265, 0.1, accent=False).name() == "#5285a6")

pal = PT.tinted_palette(APP.palette(), 265, 0.1)
bad_l = [(g, r) for g in PT.GROUPS for r in PT.ROLES
         if abs(pal.color(g, r).lightnessF() - APP.palette().color(g, r).lightnessF()) > 0.01]
check("9 every role keeps its lightness", not bad_l, bad_l[:3])

APP.setStyleSheet("")
probe_px0 = pixel(probe)
first, notes = UT.apply_tint(265, 0.1, True, "Purple")
check("9 apply tint", first and PT.is_applied(APP) and pixel(probe) != probe_px0, (probe_px0, pixel(probe)))
check("9 status lists palette", (UT.SCOPE_PALETTE, "Purple") in UT.applied_scopes(), UT.applied_scopes())
PT_r = importlib.reload(PT)                                    # 리로드에도 원본 유지
first2, _ = UT.apply_tint(130, 0.2, True, "Green")
check("9 re-apply: no accumulation (computed from original)",
      not first2 and APP.palette().color(QPalette.Active, QPalette.Highlight).name()
      == PT_r.tint_color(src, 130, 0.2).name())
# 토글 버튼은 마야(스타일) 방식대로 구분된다 - qss 가 없으니까
for p in pairs.values():                                      # 8 번이 바꿔 둔 상태를 꺼짐 / 켜짐으로 되돌린다
    p[0].setChecked(False)
    p[1].setChecked(True)
check("9 toggles still differ under tint", all(not same_look(p) for p in pairs.values()),
      {k: same_look(p) for k, p in pairs.items()})

# qss 테마와는 한 번에 하나
UT.apply_scope(UT.SCOPE_APP, UT.build_qss("teal_dark", True)[0], "teal")
check("9 qss apply removes tint", not PT_r.is_applied(APP)
      and [(g, r, APP.palette().color(g, r).rgba()) for g, r, _c in ORIG_COLORS] == ORIG_COLORS)
_f, notes = UT.apply_tint(265, 0.1, True, "Purple")
check("9 tint apply removes qss", notes and not UT.is_applied(APP) and APP.styleSheet() == "", notes)

res = UT.restore_all()
check("9 restore_all restores palette exactly", res and not PT_r.is_applied(APP)
      and [(g, r, APP.palette().color(g, r).rgba()) for g, r, _c in ORIG_COLORS] == ORIG_COLORS
      and pixel(probe) == probe_px0)

presets = PT_r.load_presets()
check("9 presets", len(presets) >= 9 and presets[0]["name"] == "Purple" and presets[0]["hue"] == 265, len(presets))

importlib.reload(MW)
w9 = MW.MainWindow()
ThemeManager.load_theme_to_widget(w9, "slate_dark")
w9.show()
APP.processEvents()
w9.cmb_tint_preset.setCurrentIndex(0)
w9.on_tint_preset_changed()
check("9 UI preset fills values", w9.tint_values() == (265, 0.1, True), w9.tint_values())
check("9 UI preview swatches", w9.tint_swatches[0][0].text() == "Window"
      and "#444444" in w9.tint_swatches[0][0].toolTip())
w9.on_apply_tint()
check("9 UI apply tint", PT_r.is_applied(APP) and "Purple" in w9.lbl_status.text(), w9.lbl_status.text())
w9.spn_hue.setValue(100)
check("9 UI edited values = no preset name", w9.current_preset_name() is None)
w9.on_restore()
check("9 UI restore", not PT_r.is_applied(APP) and "original" in w9.lbl_status.text(), w9.lbl_status.text())
check("9 UI is two tabs, Tint first", w9.tabs.count() == 2 and w9.tabs.tabText(0) == "Tint")
T.restore()

print("\n{0}/{1} passed".format(sum(R), len(R)))
sys.exit(0 if all(R) else 1)
