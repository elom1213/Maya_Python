# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.59 - Weights > Migrate A -> B : 로그 표식 · 진행률 팝업 시험 (mayapy 오프스크린)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_migrate_progress.py
#
# v01.58 은 못 옮긴 쌍이 하나라도 있으면 `[Error]` 한 줄만 찍었고(나머지 쌍은 옮겨졌는데도),
# 그 예외로 `Remove unused influences` 단계도 건너뛰었다(사용자 보고 - Strict 를 끄고 116 쌍 중 89 쌍).
# 1) 옮긴 쌍 수는 `[OK]`, 건너뛴 쌍은 `[Warning]` 으로 **줄을 나눠** 알리는지, Remove unused 가 도는지.
# 2) core 가 단계 · 본마다 진행을 알리는지(뒤로 가지 않고 끝이 total).
# 3) Transfer 버튼이 공용 팝업을 띄우고 로그를 줄마다 넣는지.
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
from tools.A00275_skinTool_V01.app.core.skin_migrate_manager import SkinMigrateManager as M   # noqa: E402
from tools.A00275_skinTool_V01.app.ui import main_window as mw   # noqa: E402
from Framework.qt.MOD_progress_qt_v01 import JUN_mod_progress_qt_v01   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def build(bound=3, extra=2):
    """mesh_a 는 a0..a{bound-1} 에 바인드. a{bound}.. 는 바인드 안 된 본(Strict 를 끄면 건너뛸 쌍). b* 는 전부 새 본."""
    cmds.file(new=True, force=True)
    n = bound + extra
    ja, jb = [], []
    for i in range(n):
        cmds.select(clear=True)
        ja.append(cmds.joint(name="a{0}".format(i), p=(i - 1, 0, 0)))
        cmds.select(clear=True)
        jb.append(cmds.joint(name="b{0}".format(i), p=(i - 1, 0, 0)))
    cmds.polyPlane(name="mesh_a", w=4, h=4, sx=8, sy=8)
    cmds.polyPlane(name="mesh_b", w=4, h=4, sx=8, sy=8)
    cmds.select(clear=True)
    cmds.skinCluster(ja[:bound], "mesh_a", toSelectedBones=True)
    return ja, jb


def influences(mesh):
    sc = M._find_skincluster(mesh)
    return sorted(cmds.skinCluster(sc, q=True, influence=True)) if sc else None


def column(mesh, joint):
    sc = M._find_skincluster(mesh)
    return [round(cmds.skinPercent(sc, "{0}.vtx[{1}]".format(mesh, v), q=True, transform=joint), 9)
            for v in range(81)]


# ---------------------------------------------------------------- core : 일부만 옮겨지는 경우 (Strict 끔)
ja, jb = build(3, 2)
want = [column("mesh_a", j) for j in ja[:3]]
calls = []
count, msg = M.migrate("mesh_a", "mesh_b", ja, jb, engine="native", strict_joints=False,
                       progress=lambda d, t, m=None: calls.append((float(d), float(t), m)))
lines = msg.split("\n")
check("partial : returns the moved pair count", count == 3, (count, msg))
check("partial : first line is [OK] with 3 / 5", lines[0].startswith("[OK]") and "3 / 5 joint pair(s) moved" in lines[0], lines[0])
check("partial : no [Error] line", not any("[Error]" in ln for ln in lines), lines)
warn = [ln for ln in lines if ln.startswith("[Warning]")]
check("partial : one [Warning] line names the 2 skipped From joints",
      len(warn) == 1 and "2 joint pair(s) skipped" in warn[0] and "a3" in warn[0] and "a4" in warn[0], warn)
check("partial : Remove unused still ran -> only the 3 used B joints stay",
      influences("mesh_b") == ["b0", "b1", "b2"] and any("Removed unused" in ln for ln in lines), influences("mesh_b"))
check("partial : weights equal what A had", [column("mesh_b", j) for j in jb[:3]] == want)
fracs = [d / t for d, t, _m in calls]
check("progress : never goes back, ends at total",
      all(b >= a - 1e-12 for a, b in zip(fracs, fracs[1:])) and fracs and fracs[-1] == 1.0, fracs[-3:])
msgs = [m or "" for _d, _t, m in calls]
check("progress : stages reported", all(any(key in m for m in msgs) for key in (
    "binding", "copying weights", "adding joint", "moving a0 (1/5)", "writing weights",
    "removing unused influences")), sorted(set(msgs))[:12])
check("progress : many distinct values (per joint)", len(set(round(f, 4) for f in fracs)) >= 10, len(set(fracs)))

# 다 옮겨지면 [Warning] 없음
ja, jb = build(3, 0)
count, msg = M.migrate("mesh_a", "mesh_b", ja, jb, engine="native")
check("all moved : [OK] 3 / 3 and no warning", count == 3 and msg.startswith("[OK]") and "3 / 3" in msg
      and "[Warning]" not in msg, msg)

# 하나도 못 옮기면 [Error] + 0
ja, jb = build(2, 2)
count, msg = M.migrate("mesh_a", "mesh_b", ja[2:], jb[2:], engine="native", strict_joints=False)
check("none moved : count 0 and [Error]", count == 0 and msg.startswith("[Error]") and "no joint pair" in msg, msg)

# 건너뛴 본이 많으면 이름은 10 개까지
ja, jb = build(1, 14)
count, msg = M.migrate("mesh_a", "mesh_b", ja, jb, engine="native", strict_joints=False)
warn = [ln for ln in msg.split("\n") if ln.startswith("[Warning]")]
check("many skipped : names capped with (+4 more)", count == 1 and warn and "14 joint pair(s) skipped" in warn[0]
      and "(+4 more)" in warn[0], warn)

# Strict 를 켜면 예전처럼 시작 전에 막는다(씬 불변)
ja, jb = build(3, 2)
count, msg = M.migrate("mesh_a", "mesh_b", ja, jb, engine="native", strict_joints=True)
check("strict : refused before anything changes", count == 0 and msg.startswith("[Warning]")
      and M._find_skincluster("mesh_b") is None, msg)

# ---------------------------------------------------------------- UI : 팝업 + 줄마다 로그
shown = []


class SpyDialog(JUN_mod_progress_qt_v01):
    def start(self):
        shown.append({"values": [], "messages": [], "closed": False})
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

ja, jb = build(3, 2)
win.rb_eng_native.click()
win.le_mesh_a.setText("mesh_a")
win.le_mesh_b.setText("mesh_b")
win.tsl_joints_a.set_items(ja)
win.tsl_joints_b.set_items(jb)
win.cb_strict.setChecked(False)
win.cb_remove_unused.setChecked(True)
win.on_transfer()
last = shown[-1] if shown else {}
check("UI : popup shown and closed", len(shown) == 1 and last.get("closed"), shown)
check("UI : gauge passes several values and ends at 100",
      len(set(v for v in last.get("values", []) if 0 < v < 100)) >= 5 and last.get("values", [0])[-1] == 100,
      last.get("values"))
check("UI : each line logged separately - [OK] first, then [Warning], then time",
      len(logs) >= 3 and logs[0].startswith("[OK]") and "3 / 5" in logs[0]
      and any(m.startswith("[Warning]") for m in logs) and logs[-1].startswith("Migrate took")
      and not any("\n" in m for m in logs), logs)
check("UI : mesh_b bound to the B joints", influences("mesh_b") == ["b0", "b1", "b2"], influences("mesh_b"))

# 검사에서 막히면 팝업은 닫히고 시간 줄은 없다
win.le_mesh_b.setText("")
del shown[:], logs[:]
win.on_transfer()
check("UI : refused run closes the popup, one [Warning], no time line",
      len(shown) == 1 and shown[-1]["closed"] and len(logs) == 1 and logs[0].startswith("[Warning]"), logs)

# 공용 로그창이 그 줄들을 표식 색으로 칠한다 - [OK] 초록 / [Warning] 노랑 (줄마다 따로 넣어야 한다)
panel = win.te_log
ok_html = panel._level_html("[OK] [native] mesh_a -> mesh_b : weights of 3 / 5 joint pair(s) moved to Joints B.")
warn_html = panel._level_html("[Warning] 2 joint pair(s) skipped")
check("log widget : [OK] line is green, [Warning] line is yellow",
      any(c in (ok_html or "").lower() for c in ("#5fd75f", "#1d7a2e"))
      and any(c in (warn_html or "").lower() for c in ("#ffcc33", "#8a6100")), (ok_html, warn_html))

print("\n{0} / {1} passed".format(sum(R), len(R)))
sys.stdout.flush()
os._exit(0 if all(R) else 1)
