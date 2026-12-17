# -*- coding: utf-8 -*-
# A00210_FileManager v01.70 - Path Structure
#   1) Save 가 Preview 에서 체크 해제한 항목(과 그 하위)을 저장하지 않는다.
#   2) 'Skip junction contents' - 정션 폴더 자신만 기록하고 그 아래는 기록하지 않는다 (실제 정션, mklink /J).
#   python test_path_structure_save_checks.py   (표준 python, 오프스크린)
#
# 구조:
#   base/a/b/c   base/a/f.ma   base/keep/k.ma   base/keep/k2.ma   base/x
#   base/J        -> target      target/in1/deep, target/t.ma
#   base/sub/J2   -> target
import os
import sys
import shutil
import subprocess
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)

from Framework.qt.qt import QApplication, Qt   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)

from tools.A00210_FileManager.app.core import path_structure as ps   # noqa: E402
from tools.A00210_FileManager.app.core import library_settings as LS   # noqa: E402
from tools.A00210_FileManager.app.ui import path_structure_tab as pst   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra != "" else ""))


def write(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"x")


def junction(link, target):
    os.makedirs(os.path.dirname(link), exist_ok=True)
    subprocess.run(["cmd", "/c", "mklink", "/J", link, target], check=True, capture_output=True)


TMP = tempfile.mkdtemp(prefix="jun_a00210_savechk_")
BASE = os.path.join(TMP, "base")
TARGET = os.path.join(TMP, "target")
STORE = os.path.join(TMP, "store")
JBASE = os.path.join(TMP, "base_as_junction")
tab = None
try:
    os.makedirs(os.path.join(BASE, "a", "b", "c"))
    os.makedirs(os.path.join(BASE, "x"))
    write(os.path.join(BASE, "a", "f.ma"))
    write(os.path.join(BASE, "keep", "k.ma"))
    write(os.path.join(BASE, "keep", "k2.ma"))
    os.makedirs(os.path.join(TARGET, "in1", "deep"))
    write(os.path.join(TARGET, "t.ma"))
    junction(os.path.join(BASE, "J"), TARGET)
    junction(os.path.join(BASE, "sub", "J2"), TARGET)
    junction(JBASE, BASE)
    os.makedirs(STORE)

    # ------------------------------------------------------------ core : junction
    check("J1 is_junction: junction True", ps.is_junction(os.path.join(BASE, "J")))
    check("J2 is_junction: plain folder / missing path False",
          not ps.is_junction(os.path.join(BASE, "a")) and not ps.is_junction(os.path.join(BASE, "nope")))

    found = set()
    s_on = ps.capture(BASE, None, 0, include_files=True, skip_junctions=True, junctions_out=found)
    check("J3 skip on: the junction folders themselves are recorded",
          "J" in s_on.folders and "sub/J2" in s_on.folders, s_on.folders)
    check("J4 skip on: no folder under a junction",
          not [f for f in s_on.folders if f.startswith("J/") or f.startswith("sub/J2/")], s_on.folders)
    check("J5 skip on: no file under a junction",
          not [f for f in s_on.files if f.startswith("J/") or f.startswith("sub/J2/")], s_on.files)
    check("J6 skip on: normal folders / files untouched",
          {"a", "a/b", "a/b/c", "keep", "sub", "x"} <= set(s_on.folders)
          and {"a/f.ma", "keep/k.ma", "keep/k2.ma"} == set(s_on.files), (s_on.folders, s_on.files))
    check("J7 junctions_out lists the junctions not entered", found == {"J", "sub/J2"}, found)

    s_top = ps.capture(BASE, None, 0, include_top=["J"], include_files=True, skip_junctions=True)
    check("J8 a checked top-level junction: itself only", s_top.folders == ["J"] and s_top.files == [],
          (s_top.folders, s_top.files))

    s_d2 = ps.capture(BASE, None, 2, include_files=True, skip_junctions=True)
    check("J9 skip on + depth 2", "sub/J2" in s_d2.folders and "J/in1" not in s_d2.folders
          and "J/t.ma" not in s_d2.files and "a/f.ma" in s_d2.files, (s_d2.folders, s_d2.files))

    s_jb = ps.capture(JBASE, None, 0, include_files=True, skip_junctions=True)
    check("J10 the base folder itself may be a junction", "a/b/c" in s_jb.folders and "a/f.ma" in s_jb.files,
          s_jb.folders)

    s_off = ps.capture(BASE, None, 0, include_files=True)
    check("J11 skip off (default): same as before - nothing dropped vs skip on",
          set(s_on.folders) <= set(s_off.folders) and set(s_on.files) <= set(s_off.files))
    print("     (skip off on this Python records under junctions: {0})".format("J/in1" in s_off.folders))

    # ------------------------------------------------------------ UI
    ANSWER = [pst.QMessageBox.Yes]
    pst.QMessageBox.information = staticmethod(lambda *a, **k: None)
    pst.QMessageBox.warning = staticmethod(lambda *a, **k: None)
    pst.QMessageBox.question = staticmethod(lambda *a, **k: ANSWER[0])
    LOG = []
    LS.SETTINGS_PATH = os.path.join(TMP, "structure_library.json")
    tab = pst.PathStructureTab(lambda: None, lambda: "", lambda: {"store_dir": STORE}, LOG.append)
    tree = tab.tree_preview

    def item_of(rel):
        found_items = []

        def walk(parent):
            for i in range(parent.childCount()):
                child = parent.child(i)
                if child.data(0, Qt.UserRole) == rel:
                    found_items.append(child)
                walk(child)

        walk(tree.invisibleRootItem())
        return found_items[0]

    def capture_all():
        tab.ipf_base.setText(BASE)
        tab._scan_folders()
        tab.spn_capture_depth.setValue(0)
        tab.on_capture()

    check("S0 option default off", not tab.chk_skip_junctions.isChecked())
    tab.chk_skip_junctions.setChecked(True)
    check("S1 option remembered per PC", LS.load().get("skip_junctions") is True)

    # --- 체크 해제 → Save
    tab.chk_create_files.setChecked(True)          # 파일도 트리에 (파일 하나만 해제하는 경우)
    capture_all()
    check("S2 UI capture with the option: junction contents not listed",
          "J" in tab._pending.folders and "J/in1" not in tab._pending.folders, tab._pending.folders)
    check("S3 log names the skipped junctions", any("junction(s) recorded as folders only" in m for m in LOG))
    item_of("a").setCheckState(0, Qt.Unchecked)            # 폴더 해제 (a/b, a/b/c, a/f.ma 는 체크된 채)
    item_of("keep/k.ma").setCheckState(0, Qt.Unchecked)    # 파일 하나 해제
    tab.ipf_name.setText("S_checks")
    tab.on_save()
    saved = tab._lib.load("S_checks")
    check("S4 unchecked folder and everything under it not saved",
          saved is not None and not [f for f in saved.folders if f == "a" or f.startswith("a/")]
          and "a/f.ma" not in saved.files, saved and (saved.folders, saved.files))
    check("S5 unchecked file not saved, its sibling kept",
          "keep/k.ma" not in saved.files and "keep/k2.ma" in saved.files, saved.files)
    check("S6 checked items saved", {"keep", "x", "sub", "J", "sub/J2"} <= set(saved.folders), saved.folders)
    check("S7 log reports the unchecked count", any("unchecked item(s) were not saved" in m for m in LOG))
    check("S8 pending cleared after save", tab._pending is None)

    # --- 캡처 → 해제 → 저장된 구조를 눌러 봄 → Save : 해제가 유지된다
    capture_all()
    item_of("x").setCheckState(0, Qt.Unchecked)
    tab.on_refresh(select="S_checks")                      # Preview 가 저장된 구조로 넘어간다
    check("S9 preview moved to the saved structure", tab._cur_structure is not tab._pending)
    tab.ipf_name.setText("S_after_peek")
    tab.on_save()
    saved2 = tab._lib.load("S_after_peek")
    check("S10 unchecks survive looking at another structure",
          saved2 is not None and "x" not in saved2.folders and "a/b/c" in saved2.folders,
          saved2 and saved2.folders)

    # --- 덮어쓰기 취소 : 캡처가 줄지 않는다
    capture_all()
    n_before = len(tab._pending.folders)
    item_of("x").setCheckState(0, Qt.Unchecked)
    tab.ipf_name.setText("S_checks")
    ANSWER[0] = pst.QMessageBox.No
    tab.on_save()
    check("S11 cancelled overwrite keeps the capture and its checks",
          tab._pending is not None and len(tab._pending.folders) == n_before and "x" in tab._excluded)
    ANSWER[0] = pst.QMessageBox.Yes

    # --- 아무것도 해제 안 하면 전부 저장 (예전과 같다)
    capture_all()
    all_folders = list(tab._pending.folders)
    all_files = list(tab._pending.files)
    tab.ipf_name.setText("S_full")
    tab.on_save()
    saved3 = tab._lib.load("S_full")
    check("S12 nothing unchecked -> everything captured is saved",
          saved3.folders == all_folders and saved3.files == all_files)

    # --- Create files 를 꺼서 파일이 트리에 없어도, 캡처한 파일은 저장된다 (해제한 폴더 아래만 빠짐)
    tab.chk_create_files.setChecked(False)
    capture_all()
    item_of("a").setCheckState(0, Qt.Unchecked)
    tab.ipf_name.setText("S_nofiles_view")
    tab.on_save()
    saved4 = tab._lib.load("S_nofiles_view")
    check("S13 files hidden in the preview are still saved, except under an unchecked folder",
          "keep/k.ma" in saved4.files and "a/f.ma" not in saved4.files, saved4.files)

    # --- 옵션 끔 : 정션 폴더는 여전히 기록
    tab.chk_skip_junctions.setChecked(False)
    capture_all()
    check("S14 option off: junction folders still recorded", "J" in tab._pending.folders)
    check("S15 option off remembered", LS.load().get("skip_junctions") is False)
finally:
    if tab is not None:
        tab.close()
    # 정션은 rmdir 로 먼저 푼다 - rmtree 가 정션을 따라가 대상을 지우지 않게.
    for link in (os.path.join(BASE, "J"), os.path.join(BASE, "sub", "J2"), JBASE):
        if os.path.lexists(link):
            try:
                os.rmdir(link)
            except OSError:
                pass
    shutil.rmtree(TMP, ignore_errors=True)

ok = sum(R)
print("\nRESULT: {0}/{1} passed".format(ok, len(R)))
sys.exit(0 if ok == len(R) else 1)
