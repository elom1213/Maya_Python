# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.54 - Weights > Transfer : Vertex Index 에서 버텍스 수가 다르면 경고창 (mayapy 오프스크린)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_transfer_vertex_count.py
# 1) core `vertex_count_mismatches` 가 실제 전이와 같은 규칙으로 짝을 보는지(선택 모드 = 첫 소스 · 소스 제외, 1:1 = 행 순서).
# 2) 경고창 : Continue = 전이, Cancel = 아무것도 안 바뀜 + 진행률 팝업도 안 뜸. 수가 같거나 Closest Point 면 안 묻는다.
# 3) Classic Meshes to Meshes 의 Transfer Mode = Vertex Index 도 같은 경고창.
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication, QMessageBox   # noqa: E402
from PySide2.QtCore import QTimer   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from tools.A00275_skinTool_V01.app.core import weight_transfer_manager as wt   # noqa: E402
from tools.A00275_skinTool_V01.app.ui import main_window as mw   # noqa: E402
from Framework.qt.MOD_progress_qt_v01 import JUN_mod_progress_qt_v01   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def sc_of(mesh):
    found = cmds.ls(cmds.listHistory(mesh) or [], type="skinCluster")
    return found[0] if found else None


def w(mesh, v, joint):
    sc = sc_of(mesh)
    if not sc or joint not in (cmds.skinCluster(sc, q=True, inf=True) or []):
        return 0.0
    return cmds.skinPercent(sc, "{0}.vtx[{1}]".format(mesh, v), q=True, transform=joint)


def build():
    """src (25 vtx, jA/jB 번호마다 다른 웨이트) · same (25, 전부 jC) · big (81, 전부 jC) · small (9, 전부 jC)."""
    cmds.file(new=True, force=True)
    for name, x in (("jA", 0), ("jB", 2), ("jC", 4)):
        cmds.select(clear=True)
        cmds.joint(name=name, p=(x, 0, 0))
    cmds.polyPlane(name="src", w=4, h=4, sx=4, sy=4)
    cmds.select(clear=True)
    sc = cmds.skinCluster(["jA", "jB"], "src", toSelectedBones=True)[0]
    for v in range(25):
        a = v / 24.0
        cmds.skinPercent(sc, "src.vtx[{0}]".format(v), transformValue=[("jA", a), ("jB", 1.0 - a)])
    for name, div in (("same", 4), ("big", 8), ("small", 2)):
        cmds.polyPlane(name=name, w=4, h=4, sx=div, sy=div)
        cmds.select(clear=True)
        sc_t = cmds.skinCluster(["jC", "jB", "jA"], name, toSelectedBones=True)[0]
        cmds.skinPercent(sc_t, name + ".vtx[*]", transformValue=[("jC", 1.0)])
    cmds.select(clear=True)


def untouched(mesh, count):
    return all(abs(w(mesh, v, "jC") - 1.0) < 1e-9 for v in range(count))


def short(found):
    return [(s.split("|")[-1], t.split("|")[-1], a, b) for s, t, a, b in found]


# ---------------------------------------------------------------- core
build()
cmds.select(["same", "big", "small.vtx[0:3]", "src"])
found = short(wt.vertex_count_mismatches(["src"]))
check("core / selection : different counts only, source left out, components count as their mesh",
      sorted(found) == [("src", "big", 25, 81), ("src", "small", 25, 9)], found)
cmds.select("same")
check("core / selection : same count -> nothing", wt.vertex_count_mismatches(["src"]) == [])
cmds.select("same")
found = short(wt.vertex_count_mismatches(["big", "src"]))
check("core / selection : the FIRST source is the one compared", found == [("big", "same", 81, 25)], found)
cmds.select(clear=True)
check("core / selection : no selection / no source -> nothing",
      wt.vertex_count_mismatches(["src"]) == [] and wt.vertex_count_mismatches([]) == [])
found = short(wt.vertex_count_mismatches(["src", "src", "src", "src"], ["same", "big", "src", "small"]))
check("core / pairs : row order, self pair skipped", found == [("src", "big", 25, 81), ("src", "small", 25, 9)], found)
found = short(wt.vertex_count_mismatches(["src", "nope", "src"], ["small", "big"]))
check("core / pairs : non-mesh rows dropped before pairing (same as the transfer)",
      found == [("src", "small", 25, 9), ("src", "big", 25, 81)], found)
check("core : the scene selection is not changed", (cmds.ls(sl=True) or []) == [])

# ---------------------------------------------------------------- UI
shown = []


class SpyDialog(JUN_mod_progress_qt_v01):
    def start(self):
        shown.append(1)
        return super().start()


mw.JUN_mod_progress_qt_v01 = SpyDialog
logs = []
win = mw.MainWindow()
win.log = logs.append
asked = []
answer = {"value": False}


def fake_ask(mismatches):
    asked.append(short(mismatches))
    return answer["value"]


real_ask = win.ask_vertex_count
win.ask_vertex_count = fake_ask
vi = win.cmb_transfer_assoc.findData(wt.ASSOC_VERTEX_INDEX)
cp = win.cmb_transfer_assoc.findData(wt.ASSOC_CLOSEST_POINT)


def reset():
    del asked[:], logs[:], shown[:]


# Cancel
build()
win.tsl_transfer_src.set_items(["src"])
win.cmb_transfer_assoc.setCurrentIndex(vi)
cmds.select("big")
reset()
answer["value"] = False
win.btn_transfer_run.click()
check("UI / Cancel : asked once with the pair", asked == [[("src", "big", 25, 81)]], asked)
check("UI / Cancel : nothing transferred, no progress popup", untouched("big", 81) and not shown)
check("UI / Cancel : log says cancelled", len(logs) == 1 and logs[0].startswith("[Warning] Transfer cancelled")
      and "src (25) -> big (81)" in logs[0], logs)
check("UI / Cancel : selection kept", (cmds.ls(sl=True) or []) == ["big"])

# Continue
reset()
answer["value"] = True
win.btn_transfer_run.click()
check("UI / Continue : asked, then transferred the shared vertex numbers",
      len(asked) == 1 and len(shown) == 1 and abs(w("big", 24, "jA") - 1.0) < 1e-6
      and abs(w("big", 0, "jB") - 1.0) < 1e-6 and abs(w("big", 25, "jC") - 1.0) < 1e-9,
      (asked, w("big", 24, "jA"), w("big", 25, "jC")))
check("UI / Continue : log has the note and the result", any(str(m).startswith("[Info] Vertex counts differ") for m in logs)
      and any("[Transfer/native]" in str(m) for m in logs), logs)

# 수가 같으면 안 묻는다
cmds.select("same")
reset()
win.btn_transfer_run.click()
check("UI : same vertex count -> no question, transfers", not asked and len(shown) == 1
      and abs(w("same", 24, "jA") - 1.0) < 1e-6, (asked, shown))

# Closest Point 는 안 묻는다
build()
win.cmb_transfer_assoc.setCurrentIndex(cp)
cmds.select("small")
reset()
answer["value"] = False
win.btn_transfer_run.click()
check("UI : Closest Point never asks", not asked and len(shown) == 1 and not untouched("small", 9), asked)

# 섞여 있으면 다른 것만 적는다 + Kangaroo 엔진이어도 먼저 묻는다
build()
win.cmb_transfer_assoc.setCurrentIndex(vi)
win.rb_transfer_kangaroo.click()
cmds.select(["same", "small"])
reset()
answer["value"] = False
win.btn_transfer_run.click()
check("UI : mixed targets list only the different ones (Kangaroo engine asks too)",
      asked == [[("src", "small", 25, 9)]] and untouched("same", 25) and untouched("small", 9) and not shown, asked)
win.rb_transfer_native.click()

# Target list (1:1)
build()
win.rb_transfer_pairs.click()
win.tsl_transfer_src.set_items(["src", "src"])
win.tsl_transfer_tgt.set_items(["same", "small"])
cmds.select("big")                                   # 1:1 모드는 씬 선택을 보지 않는다
reset()
answer["value"] = False
win.btn_transfer_run.click()
check("UI / pairs : asks about the list pairs (not the scene selection), Cancel = nothing",
      asked == [[("src", "small", 25, 9)]] and untouched("same", 25) and untouched("small", 9) and not shown, asked)
reset()
answer["value"] = True
win.btn_transfer_run.click()
check("UI / pairs : Continue transfers both pairs", len(asked) == 1 and abs(w("same", 24, "jA") - 1.0) < 1e-6
      and abs(w("small", 8, "jA") - 8 / 24.0) < 1e-6, (w("same", 24, "jA"), w("small", 8, "jA")))

# Classic Meshes to Meshes
build()
win.rb_transfer_classic.click()
win.rb_classic_native.click()
win.tsl_classic_from.set_items(["src"])
win.tsl_classic_to.set_items(["big"])
win.cmb_classic_mode.setCurrentIndex(0)              # Vertex Index
cmds.select(clear=True)
reset()
answer["value"] = False
win.btn_meshes_to_meshes.click()
check("UI / Classic : Vertex Index asks, Cancel = nothing", asked == [[("src", "big", 25, 81)]]
      and untouched("big", 81) and not shown, asked)
win.cmb_classic_mode.setCurrentIndex(2)              # Closest Point
reset()
win.btn_meshes_to_meshes.click()
check("UI / Classic : Closest Point never asks", not asked and len(shown) == 1, asked)

# ---------------------------------------------------------------- 진짜 경고창 (버튼 · 글자)
# mayapy 오프스크린은 QMessageBox 를 띄우면 죽는다(빈 것도, 실측) -> 만들기만 하고 버튼을 눌러 본다.
win.ask_vertex_count = real_ask
many = [("|src", "|t{0}".format(i), 25, 30 + i) for i in range(13)]
box, btn_continue, btn_cancel = win.vertex_count_box(many)
check("dialog : buttons Continue / Cancel, default and Esc = Cancel",
      sorted(b.text() for b in box.buttons()) == ["Cancel", "Continue"] and box.defaultButton() is btn_cancel
      and box.escapeButton() is btn_cancel and box.windowTitle() == "Skin Tool - Vertex Index",
      [b.text() for b in box.buttons()])
text = box.text()
check("dialog : lists the pairs (10 lines, then '... and 3 more') and asks", "src (25) -> t0 (30)" in text
      and "t9 (39)" in text and "t10" not in text and "... and 3 more" in text and text.endswith("Continue the transfer?"),
      text)
btn_continue.click()
check("dialog : Continue click is what ask_vertex_count reads as True", box.clickedButton() is btn_continue)
box2, btn_continue2, btn_cancel2 = win.vertex_count_box(many[:1])
btn_cancel2.click()
check("dialog : Cancel click reads as False", box2.clickedButton() is not btn_continue2)
box3, btn_continue3, _c = win.vertex_count_box(many[:1])
box3.reject()                                        # Esc · 창 닫기
check("dialog : closing without a button reads as False", box3.clickedButton() is not btn_continue3)

print("\n{0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
