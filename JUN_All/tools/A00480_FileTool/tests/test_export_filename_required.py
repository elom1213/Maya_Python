# -*- coding: utf-8 -*-
# A00480_FileTool v01.23 - Export : File name 이 비면 경고 팝업 + 파일 안 씀 (mayapy 오프스크린)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_export_filename_required.py
import os
import shutil
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from tools.A00480_FileTool.app.ui import export_tab as et   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


# 팝업은 띄우지 않고 기록만
POPUPS = []
et.QMessageBox.warning = staticmethod(lambda parent, title, text, *a, **k: POPUPS.append((title, text)))

# 내보내기 호출 감시 (실제 FBX 는 쓰지 않는다)
EXPORTS = []
et.core.export_sets = lambda *a, **k: (EXPORTS.append(a), [])[1]

TMP = tempfile.mkdtemp(prefix="jun_a00480_fn_").replace("\\", "/")
LOGS = []

cmds.file(new=True, force=True)
a = cmds.polyCube(name="boxA")[0]
b = cmds.polyCube(name="boxB")[0]
cmds.sets(a, name="SET_A")
cmds.sets(b, name="SET_B")

tab = et.ExportTab(log=LOGS.append)
tab.set_tsl.set_items(["SET_A", "SET_B"])
tab.le_path.setText(TMP)


def run(file_names):
    del POPUPS[:]
    del EXPORTS[:]
    del LOGS[:]
    tab.name_tsl.set_items(file_names)
    tab.on_export()


# F1 : 비었음 (Set Name 안 누름)
run([])
check("F1 empty -> popup", len(POPUPS) == 1, POPUPS)
check("F1 empty -> no export", not EXPORTS)
check("F1 popup lists both sets", POPUPS and "SET_A" in POPUPS[0][1] and "SET_B" in POPUPS[0][1])
check("F1 popup has no export path", POPUPS and TMP not in POPUPS[0][1] and "Export path" not in POPUPS[0][1])
check("F1 warn log", any("[WARN]" in l and "File name is not set" in l for l in LOGS), LOGS)

# F2 : 세트보다 모자람
run(["fileA"])
check("F2 short -> popup + no export", len(POPUPS) == 1 and not EXPORTS)
check("F2 only SET_B missing", POPUPS and "1 of 2" in POPUPS[0][1] and "SET_B" in POPUPS[0][1]
      and "  - SET_A" not in POPUPS[0][1])

# F3 : 빈 칸 / 공백
check("F3 blank entry missing", et.ExportTab.missing_file_names(["S1", "S2"], ["a", "  "]) == ["S2"])

# F4 : 전부 있음 -> 그대로 내보냄
run(["fileA", "fileB"])
check("F4 full -> no popup", not POPUPS, POPUPS)
check("F4 full -> export called", len(EXPORTS) == 1 and EXPORTS[0][1] == ["fileA", "fileB"])

# F5 : Set Name 버튼으로 채우면 통과
del POPUPS[:]
del EXPORTS[:]
tab.on_set_name()
tab.on_export()
check("F5 Set Name then Export -> exported", not POPUPS and len(EXPORTS) == 1, tab.name_tsl.get_all_items())

shutil.rmtree(TMP, ignore_errors=True)
print("\n{0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
