# -*- coding: utf-8 -*-
# A00210_FileManager v01.61 - Path Structure : 'Recreate To' Paste 버튼 · Create files 기본 끔
#   python test_recreate_paste.py   (표준 python, 오프스크린)
# 실제 PC 설정(~/.jun_filemanager)은 건드리지 않는다 - 설정 파일을 임시 경로로 (메모 smoke-test-real-prefs-rewrites-profiles).
import io
import json
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)

from Framework.qt.qt import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)

from tools.A00210_FileManager.app.core import paths   # noqa: E402
from tools.A00210_FileManager.app.core import library_settings as LS   # noqa: E402
from tools.A00210_FileManager.app.ui import path_structure_tab as pst   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


# ---------------------------------------------------------------- core : path_from_text
BS = "\\"
cases = [
    ("C:" + BS + "Work" + BS + "Shot 01", "C:/Work/Shot 01", "backslashes -> slashes, spaces kept"),
    ('"C:' + BS + "Work" + BS + 'Shot 01"', "C:/Work/Shot 01", "Explorer 'Copy as path' quotes removed"),
    ("  'D:/a/b/'  ", "D:/a/b", "single quotes, spaces, trailing slash"),
    ("\n\n  E:/first\nF:/second\n", "E:/first", "first non-empty line only"),
    (BS + BS + "172.30.1.93" + BS + "Team" + BS + "proj", "//172.30.1.93/Team/proj", "UNC"),
    ("file:///C:/Work/My%20Folder", "C:/Work/My Folder", "file:/// URL"),
    ("file://server/share/x", "//server/share/x", "file://server URL -> UNC"),
    ("", "", "empty"),
    ("   \n  ", "", "blank lines"),
]
for text, want, label in cases:
    got = paths.path_from_text(text)
    check("C " + label, got == want, (repr(text), got))

# ---------------------------------------------------------------- UI
TMP = tempfile.mkdtemp(prefix="jun_a00210_paste_").replace(BS, "/")
STORE = TMP + "/store"
os.makedirs(STORE)
LS.SETTINGS_PATH = TMP + "/structure_library.json"
LOG = []
tab = pst.PathStructureTab(lambda: None, lambda: "", lambda: {"store_dir": STORE}, LOG.append)
clip = QApplication.clipboard()

check("U Create files is unchecked by default", not tab.chk_create_files.isChecked())
check("U Paste button sits next to Browse", tab.btn_recreate_paste.text() == "Paste" and
      tab.btn_recreate_paste.parent() is tab.ipf_recreate_to.parent())


def saved():
    with io.open(LS.SETTINGS_PATH, encoding="utf-8") as fh:
        return json.load(fh).get("recreate_to")


OUT = TMP + "/out dir"
os.makedirs(OUT)
clip.setText('"' + OUT.replace("/", BS) + '"')
del LOG[:]
tab.btn_recreate_paste.click()
check("U paste a quoted Windows path -> field (slashes)", tab.ipf_recreate_to.text() == OUT, tab.ipf_recreate_to.text())
check("U ... saved per PC (temp settings)", saved() == OUT, saved())
check("U ... logged", any(m == "Recreate To: " + OUT for m in LOG), LOG)

fpath = OUT + "/scene.ma"
open(fpath, "w").close()
clip.setText(fpath)
del LOG[:]
tab.btn_recreate_paste.click()
check("U a file path pastes its folder", tab.ipf_recreate_to.text() == OUT and any("file" in m for m in LOG), LOG)

missing = TMP + "/not_yet"
clip.setText(missing)
del LOG[:]
tab.btn_recreate_paste.click()
check("U a folder that does not exist is still pasted, with a warning",
      tab.ipf_recreate_to.text() == missing and any(m.startswith("[Warning]") and "does not exist" in m for m in LOG), LOG)

before = tab.ipf_recreate_to.text()
clip.setText("   ")
del LOG[:]
tab.btn_recreate_paste.click()
check("U empty clipboard -> field unchanged, warning", tab.ipf_recreate_to.text() == before and
      any("no path" in m for m in LOG), LOG)

print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
sys.exit(0 if all(R) else 1)
