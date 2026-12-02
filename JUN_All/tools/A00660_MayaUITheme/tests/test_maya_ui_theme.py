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

print("\n{0}/{1} passed".format(sum(R), len(R)))
sys.exit(0 if all(R) else 1)
