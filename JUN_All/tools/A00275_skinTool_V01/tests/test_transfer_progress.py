# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.53 - Weights > Transfer 진행률 팝업 시험 (mayapy 오프스크린)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_transfer_progress.py
# 1) core 가 메시 **안쪽 단계**도 알리는지 - 대상이 메시 하나여도 0 과 끝 사이 값이 온다(예전엔 0 -> 끝).
# 2) 보고가 뒤로 가지 않는지, 끝이 total 인지, 결과 웨이트가 보고와 무관하게 같은지.
# 3) Classic 의 Meshes to Meshes · Joints to Joints 도 공용 팝업을 띄우는지(예전엔 팝업 없음).
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from tools.A00275_skinTool_V01.app.core import weight_transfer_manager as wt   # noqa: E402
from tools.A00275_skinTool_V01.app.core.skin_migrate_manager import SkinMigrateManager   # noqa: E402
from tools.A00275_skinTool_V01.app.ui import main_window as mw   # noqa: E402
from Framework.qt.MOD_progress_qt_v01 import JUN_mod_progress_qt_v01   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def build(targets=1):
    """jA · jB 에 바인드된 src + 스킨 없는 tgt0.. (같은 모양)."""
    cmds.file(new=True, force=True)
    for name, x in (("jA", -2), ("jB", 2)):
        cmds.select(clear=True)
        cmds.joint(name=name, p=(x, 0, 0))
    cmds.polyPlane(name="src", w=4, h=4, sx=8, sy=8)
    cmds.select(clear=True)
    cmds.skinCluster(["jA", "jB"], "src", toSelectedBones=True)
    names = []
    for i in range(targets):
        names.append(cmds.polyPlane(name="tgt{0}".format(i), w=4, h=4, sx=8, sy=8)[0])
    return names


def weights(mesh):
    sc = cmds.ls(cmds.listHistory(mesh), type="skinCluster")[0]
    return [round(x, 9) for v in range(81) for x in cmds.skinPercent(sc, "{0}.vtx[{1}]".format(mesh, v), q=True, v=True)]


def recorder():
    calls = []
    return calls, (lambda done, total, message=None: calls.append((float(done), float(total), message)))


def monotonic(calls):
    fracs = [d / t for d, t, _m in calls]
    return all(b >= a - 1e-12 for a, b in zip(fracs, fracs[1:]))


def inner(calls):
    """0 과 끝 사이(메시 안쪽 단계)의 보고."""
    return [c for c in calls if 0.0 < c[0] / c[1] < 1.0]


# ---------------------------------------------------------------- core : Scene selection
build(1)
cmds.select("tgt0")
calls, cb = recorder()
ok, msg = wt.transfer_to_mesh(["src"], progress=cb)
check("selection / closest : transfer ok", ok == 1, msg)
check("selection / closest : one mesh still reports inner stages", len(inner(calls)) >= 2, calls)
check("selection / closest : never goes back, ends at total", monotonic(calls) and calls[-1][:2] == (1.0, 1.0), calls)
check("selection / closest : a 'copying weights' message", any(m and "copying weights" in m for _d, _t, m in calls),
      [m for _d, _t, m in calls])
with_progress = weights("tgt0")
build(1)
cmds.select("tgt0")
wt.transfer_to_mesh(["src"])
check("selection / closest : same weights with or without progress", weights("tgt0") == with_progress)

build(1)
cmds.skinCluster(["jA", "jB"], "tgt0", toSelectedBones=True)
cmds.skinPercent(cmds.ls(cmds.listHistory("tgt0"), type="skinCluster")[0], "tgt0.vtx[*]", transformValue=[("jA", 1.0)])
cmds.select("tgt0.vtx[0:20]")
calls, cb = recorder()
ok, msg = wt.transfer_to_mesh(["src"], progress=cb)
# v01.60 : 하드 선택 · Blend 1 은 선택 버텍스에 바로 복사한다 - 읽기 · 섞기 · 쓰기 단계가 없다.
check("selection / partial : copies straight to the selected vertices (no read / blend / write)",
      ok == 1 and monotonic(calls)
      and any(m and "copying weights to 21 selected vertices" in m for _d, _t, m in calls)
      and not any(m and key in m for _d, _t, m in calls for key in ("reading", "blending", "writing")),
      [m for _d, _t, m in calls])

build(1)
cmds.skinCluster(["jA", "jB"], "tgt0", toSelectedBones=True)
cmds.skinPercent(cmds.ls(cmds.listHistory("tgt0"), type="skinCluster")[0], "tgt0.vtx[*]", transformValue=[("jA", 1.0)])
cmds.select("tgt0.vtx[0:20]")
calls, cb = recorder()
ok, msg = wt.transfer_to_mesh(["src"], progress=cb, blend=0.5)
check("selection / partial + blend : stages (read, copy, blend, write)", ok == 1 and monotonic(calls)
      and all(any(m and key in m for _d, _t, m in calls) for key in ("reading", "copying", "blending", "writing")),
      [m for _d, _t, m in calls])

build(1)
cmds.skinCluster(["jB", "jA"], "tgt0", toSelectedBones=True)
cmds.skinPercent(cmds.ls(cmds.listHistory("tgt0"), type="skinCluster")[0], "tgt0.vtx[*]", transformValue=[("jB", 1.0)])
cmds.select("tgt0")
calls, cb = recorder()
ok, msg = wt.transfer_to_mesh(["src"], progress=cb, association=wt.ASSOC_VERTEX_INDEX)
writes = [c for c in calls if c[2] and "writing weights" in c[2]]
check("selection / vertex index : gauge follows the vertex writes", ok == 1 and monotonic(calls) and len(writes) >= 5
      and calls[-1][:2] == (1.0, 1.0), (len(writes), calls[-1]))
check("selection / vertex index : weights equal the source", weights("tgt0") != [] and all(
    abs(a - b) < 1e-6 for a, b in zip(
        [cmds.skinPercent("skinCluster1", "src.vtx[{0}]".format(v), q=True, transform="jA") for v in range(81)],
        [cmds.skinPercent(cmds.ls(cmds.listHistory("tgt0"), type="skinCluster")[0], "tgt0.vtx[{0}]".format(v),
                          q=True, transform="jA") for v in range(81)])))

# ---------------------------------------------------------------- core : Target list (1:1)
names = build(3)
calls, cb = recorder()
count, msg = wt.transfer_pairs(["src", "src", "src"], names, progress=cb)
done_marks = sorted(set(c[0] for c in calls if c[0] == int(c[0])))
check("pairs : 3 pairs, whole marks 0..3 + inner stages for each", count == 3 and monotonic(calls)
      and done_marks == [0.0, 1.0, 2.0, 3.0]
      and all(any(i < c[0] < i + 1 for c in calls) for i in range(3)), (count, done_marks))

# ---------------------------------------------------------------- core : Classic Meshes to Meshes (native)
names = build(2)
calls, cb = recorder()
count, msg = SkinMigrateManager.transfer_meshes(["src", "src"], names, transfer_mode=2, engine="native", progress=cb)
check("classic native : per pair + inner stages, ends at total", count == 1 and monotonic(calls)
      and calls[-1][:2] == (2.0, 2.0) and all(any(i < c[0] < i + 1 for c in calls) for i in range(2)), (msg, calls[-1]))
count, msg = SkinMigrateManager.transfer_meshes(["src", "src"], names, transfer_mode=2, engine="native")
check("classic native : progress stays optional", count == 1, msg)

# ---------------------------------------------------------------- 공용 위젯 : force
dlg = JUN_mod_progress_qt_v01(None, title="t", phases=[("p", 100)])
dlg.start()
dlg.begin_phase()
cb = dlg.callback(force=True)
cb(0.25, 1, "a : copying weights")
check("widget : fractional done -> 25 %, message shown", dlg.bar.value() == 25
      and dlg.lbl_detail.text() == "a : copying weights", (dlg.bar.value(), dlg.lbl_detail.text()))
import Framework.qt.MOD_progress_qt_v01 as pm   # noqa: E402
drawn = []
_real = pm.QApplication.processEvents
pm.QApplication.processEvents = staticmethod(lambda *a: drawn.append(1))
try:
    for i in range(5):
        cb(0.3 + i * 0.1, 1)                     # 간격(0.03s) 안의 연속 보고
    forced = len(drawn)
    del drawn[:]
    plain = dlg.callback()
    for i in range(5):
        plain(0.3 + i * 0.1, 1)
    throttled = len(drawn)
finally:
    pm.QApplication.processEvents = _real
check("widget : force draws every report, default stays throttled", forced == 5 and throttled < 5, (forced, throttled))
dlg.finish()

# ---------------------------------------------------------------- UI : 팝업이 뜨는가
shown = []


class SpyDialog(JUN_mod_progress_qt_v01):
    def start(self):
        shown.append({"title": self.windowTitle(), "values": [], "messages": [], "closed": False})
        return super().start()

    def step(self, done, total, message=None, force=False):
        super().step(done, total, message, force=force)
        shown[-1]["values"].append(self.bar.value())
        shown[-1]["messages"].append(message)

    def finish(self):
        shown[-1]["closed"] = True
        super().finish()


mw.JUN_mod_progress_qt_v01 = SpyDialog
logs = []
win = mw.MainWindow()
win.log = logs.append

names = build(1)
win.tsl_transfer_src.set_items(["src"])
cmds.select("tgt0")
win.btn_transfer_run.click()
last = shown[-1] if shown else {}
check("UI TRANSFER : popup shown and closed", len(shown) == 1 and last.get("closed"), shown)
check("UI TRANSFER : gauge passes values between 0 and 100 for one mesh",
      any(0 < v < 100 for v in last.get("values", [])) and last.get("values", [0])[-1] == 100, last.get("values"))
check("UI TRANSFER : log has result + time", any("[Transfer/native]" in str(m) for m in logs)
      and any("Transfer took" in str(m) for m in logs), logs)

names = build(2)
win.rb_transfer_classic.click()
win.rb_classic_native.click()
win.tsl_classic_from.set_items(["src", "src"])
win.tsl_classic_to.set_items(names)
del shown[:], logs[:]
win.btn_meshes_to_meshes.click()
last = shown[-1] if shown else {}
check("UI Classic Meshes to Meshes : popup shown and closed", len(shown) == 1 and last.get("closed"), shown)
check("UI Classic Meshes to Meshes : gauge moves inside and between pairs",
      len(set(v for v in last.get("values", []) if 0 < v < 100)) >= 3 and last.get("values", [0])[-1] == 100,
      last.get("values"))
check("UI Classic Meshes to Meshes : log has result + time", any("[classic/native] Transferred 2" in str(m) for m in logs)
      and any("Transfer took" in str(m) for m in logs), logs)

cmds.select(clear=True)
cmds.joint(name="jC", p=(0, 1, 0))
win.tsl_classic_from.set_items(["jA"])
win.tsl_classic_to.set_items(["jC"])
cmds.select("tgt0")
del shown[:], logs[:]
win.btn_joints_to_joints.click()
check("UI Classic Joints to Joints : popup shown and closed", len(shown) == 1 and shown[-1]["closed"], shown)
check("UI Classic Joints to Joints : moved", any("[classic/native] Moved 1" in str(m) for m in logs), logs)

# 실패해도 팝업이 남지 않는다
win.tsl_classic_from.set_items(["src"])
win.tsl_classic_to.set_items([])
del shown[:], logs[:]
win.btn_meshes_to_meshes.click()
check("UI Classic : warning path still closes the popup", len(shown) == 1 and shown[-1]["closed"]
      and any("[Warning]" in str(m) for m in logs) and not any("took" in str(m) for m in logs), logs)

print("\n{0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
