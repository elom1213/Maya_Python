# -*- coding: utf-8 -*-
# A00110_animTool_V02 v02.65 / v02.67 - Force Refresh (Fix Viewport) 시험 (v02.67: V19~V26 undo chunk · undo off 누수) (mayapy + 오프스크린 PySide2)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_fix_viewport.py
# Framework.core.maya_refresh.diagnose_viewport / fix_viewport / format_viewport_report + 버튼 핸들러.
# 뷰포트 반영 자체는 headless 로 볼 수 없다 → 상태 불변 · undo 큐 불변 · 에러 없음 · 상류 수집 · 컨텍스트 복구만 본다.
# 계획서 docs/plans/A00110_animTool_V02_viewport_live_update_plan.md
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
from PySide2.QtCore import Qt   # noqa: E402
APP = QApplication.instance() or QApplication(sys.argv)

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import maya.api.OpenMaya as om   # noqa: E402

from Framework.core import maya_refresh as MR   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def em_mode():
    return cmds.evaluationManager(q=True, mode=True)[0]


# ---------------------------------------------------------------- 씬 : ctl tx 키 + 레이어 2개(멤버)
cmds.file(new=True, force=True)
cmds.undoInfo(state=True, infinity=True)        # standalone 은 켜야 undo 큐가 기록된다
ctl = cmds.polyCube(n="ctl")[0]
other = cmds.polyCube(n="other")[0]
cmds.setKeyframe(ctl, at="tx", t=1, v=0)
cmds.setKeyframe(ctl, at="tx", t=10, v=10)
cmds.select(ctl)
L1 = cmds.animLayer("L1", addSelectedObjects=True)
L2 = cmds.animLayer("L2", addSelectedObjects=True)
cmds.setKeyframe(ctl, at="tx", t=5, v=1, animLayer=L1)
cmds.setKeyframe(ctl, at="tx", t=5, v=2, animLayer=L2)
cmds.currentTime(5)
TX0 = cmds.getAttr(ctl + ".tx")

# ---------------------------------------------------------------- 상류 수집
curves, blends = MR.collect_upstream([ctl])
check("V1 upstream finds base + 2 layer curves on tx", len([c for c in curves if "tx" in c.lower() or "translateX" in c]) >= 3, curves)
check("V2 upstream finds a blend node per layer (>= 2)", len(blends) >= 2, blends)
c0, b0 = MR.collect_upstream([other])
check("V3 unkeyed node : nothing upstream", c0 == [] and b0 == [], (c0, b0))

# ---------------------------------------------------------------- 진단은 씬을 안 바꾼다
cmds.select(ctl)
d = MR.diagnose_viewport()
check("V4 diagnose uses selection", d["nodes"] and d["nodes"][0].endswith("ctl"), d["nodes"])
check("V5 diagnose : context normal, A00630 not loaded", d["context_normal"] is True and d["a00630_loaded"] is False, d)
lines = MR.format_viewport_report(d, diagnose_only=True)
check("V6 diagnose-only report : 5 English lines", len(lines) == 5 and all(l.isascii() for l in lines), lines)

# ---------------------------------------------------------------- 모든 EM 모드에서 상태 · undo 불변
for mode in ("off", "serial", "parallel"):
    cmds.evaluationManager(mode=mode)
    cmds.select(ctl)
    cmds.setAttr(other + ".ty", 3.0)            # 사용자 마지막 편집 (undo 대상) - 뒤에 select 금지(그것도 undo 항목)
    undo_top = cmds.undoInfo(q=True, undoName=True)
    t0 = cmds.currentTime(q=True)
    rep = MR.fix_viewport()
    check("V7[{0}] no step errors".format(mode), rep["errors"] == [], rep["errors"])
    check("V8[{0}] frame / selection / EM mode unchanged".format(mode),
          cmds.currentTime(q=True) == t0 and cmds.ls(sl=True) == [ctl] and em_mode() == mode,
          (cmds.currentTime(q=True), cmds.ls(sl=True), em_mode()))
    check("V9[{0}] undo queue top unchanged".format(mode), cmds.undoInfo(q=True, undoName=True) == undo_top,
          (undo_top, cmds.undoInfo(q=True, undoName=True)))
    rebuilt = "evaluation graph rebuilt" in rep["actions"]
    check("V10[{0}] graph rebuild only when EM is on".format(mode), rebuilt == (mode != "off"), rep["actions"])
    check("V11[{0}] dgdirty ran on selection + upstream".format(mode),
          any(a.startswith("dgdirty") for a in rep["actions"]), rep["actions"])
    cmds.undo()                                  # Ctrl+Z 는 여전히 사용자 편집을 되돌린다
    check("V12[{0}] Ctrl+Z still undoes the user's edit".format(mode), abs(cmds.getAttr(other + ".ty")) < 1e-9,
          cmds.getAttr(other + ".ty"))
    lines = MR.format_viewport_report(rep)
    check("V13[{0}] fix report English, has Done line".format(mode),
          all(l.isascii() for l in lines) and any(l.startswith("[Viewport] Done:") for l in lines), lines)

check("V14 layered tx value unchanged by the fixes", abs(cmds.getAttr(ctl + ".tx") - TX0) < 1e-9,
      (cmds.getAttr(ctl + ".tx"), TX0))

# ---------------------------------------------------------------- 선택 없음 → 씬 blend 노드 전부
cmds.select(clear=True)
rep = MR.fix_viewport()
dirty_act = [a for a in rep["actions"] if a.startswith("dgdirty")]
check("V15 no selection : dirties all scene blend nodes", dirty_act and int(dirty_act[0].split()[1]) >= 2, rep["actions"])

# ---------------------------------------------------------------- DG 컨텍스트 누수 → 복구
ctx = om.MDGContext(om.MTime(20.0, om.MTime.uiUnit()))
ctx.makeCurrent()                                # 일부러 복원하지 않는다 (누수 흉내)
leak = MR.diagnose_viewport([])
check("V16 leaked context detected", leak["context_normal"] is False, leak["context_normal"])
rep = MR.fix_viewport([])
check("V17 fix resets context to normal", rep["after"]["context_normal"] is True and
      "DG context reset to normal" in rep["actions"], rep["actions"])
lines = MR.format_viewport_report(rep)
check("V18 report says context was fixed", any("Fixed:" in l and "DG context" in l for l in lines), lines)
om.MDGContext.kNormal.makeCurrent()

# ---------------------------------------------------------------- v02.67 이름 있는 undo chunk 누수 → 닫기
cmds.undoInfo(openChunk=True, chunkName="LeakedDrag")      # 일부러 닫지 않는다 (툴 예외 흉내)
cmds.setAttr(other + ".ty", 3.0)
leak = MR.diagnose_viewport([])
check("V19 leaked named chunk detected", leak["open_chunk"] == "LeakedDrag", leak["open_chunk"])
rep = MR.fix_viewport([])
check("V20 fix closes the chunk", rep["after"]["open_chunk"] == "" and
      any("'LeakedDrag' closed" in a for a in rep["actions"]), rep["actions"])
lines = MR.format_viewport_report(rep)
check("V21 report says chunk was fixed", any("Fixed:" in l and "LeakedDrag" in l for l in lines), lines)
cmds.undo()
check("V22 edits made inside the leaked chunk undo as one step", abs(cmds.getAttr(other + ".ty")) < 1e-9,
      cmds.getAttr(other + ".ty"))

# ---------------------------------------------------------------- 이름 없는 chunk 누수 + 이후 chunk 정상
cmds.undoInfo(openChunk=True)
cmds.setAttr(other + ".tz", 4.0)
MR.fix_viewport([])
cmds.undo()
check("V23 unnamed leaked chunk also closed (undo reverts it)", abs(cmds.getAttr(other + ".tz")) < 1e-9,
      cmds.getAttr(other + ".tz"))
cmds.undoInfo(openChunk=True, chunkName="AfterFix")
cmds.setAttr(other + ".tx", 1.0)
cmds.setAttr(other + ".ty", 1.0)
cmds.undoInfo(closeChunk=True)
cmds.undo()
check("V24 chunks still work after the extra closes", abs(cmds.getAttr(other + ".tx")) < 1e-9 and
      abs(cmds.getAttr(other + ".ty")) < 1e-9, (cmds.getAttr(other + ".tx"), cmds.getAttr(other + ".ty")))

# ---------------------------------------------------------------- undo 기록 꺼진 채 누수 → 켜기
cmds.undoInfo(stateWithoutFlush=False)
leak = MR.diagnose_viewport([])
check("V25 undo-off leak detected", leak["undo_on"] is False, leak["undo_on"])
rep = MR.fix_viewport([])
check("V26 fix turns undo recording back on", cmds.undoInfo(q=True, state=True) and
      "undo recording turned back on" in rep["actions"], rep["actions"])

# ---------------------------------------------------------------- UI 버튼
from tools.A00110_animTool_V02.app.ui import main_window as MW   # noqa: E402
win = MW.MainWindow()
win.show()
APP.processEvents()
check("U1 button label", win.btn_force_refresh.text() == "Force Refresh (Fix Viewport)", win.btn_force_refresh.text())
cmds.select(ctl)
win.te_log.clear()
win.btn_force_refresh.click()
APP.processEvents()
log = win.te_log.toPlainText()
check("U2 click : fix report in log", "[Viewport] Done:" in log and "evaluation graph rebuilt" in log, log)


class _ShiftApp(object):
    @staticmethod
    def keyboardModifiers():
        return Qt.ShiftModifier


real_app = MW.QApplication
MW.QApplication = _ShiftApp
try:
    undo_top = cmds.undoInfo(q=True, undoName=True)
    win.te_log.clear()
    win.btn_force_refresh.click()
    APP.processEvents()
    log = win.te_log.toPlainText()
finally:
    MW.QApplication = real_app
check("U3 Shift+click : diagnose only (Abnormal line, no Done line)",
      "[Viewport] Abnormal:" in log and "[Viewport] Done:" not in log, log)

print("\n{0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
