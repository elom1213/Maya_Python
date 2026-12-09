# -*- coding: utf-8 -*-
# A00210_FileManager - File Date 탭 시험 (v01.54 Maya 하위탭 -> v01.65 최상위 탭 + .uasset, 오프스크린 PySide6)
#   python test_file_date.py
# 체크한 .ma / .mb / .fbx / .uasset 의 수정한 날짜만 바뀌고 내용 · 크기는 그대로인지, 기본 오늘 · 시각 유지 / 지정 · 건너뛰기 · Undo Last.
import datetime
import hashlib
import os
import shutil
import stat
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from Framework.qt.qt import QApplication, QDate, QTime  # noqa: E402
app = QApplication.instance() or QApplication([])

from tools.A00210_FileManager.app.core import file_dates as fd  # noqa: E402
from tools.A00210_FileManager.app.ui.file_date_tab import FileDateTab  # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if str(extra) else ""))


OLD = datetime.datetime(2020, 1, 2, 3, 4, 5).timestamp()


def make_files(root):
    paths = {}
    for rel, body in (("a.ma", b"//Maya ASCII 2024 scene\nrequires maya \"2024\";\n" * 50),
                      ("b.mb", os.urandom(4096)),
                      ("c.fbx", os.urandom(2048)),
                      ("notes.txt", b"hello"),
                      # 언리얼 패키지 (v01.65) - 머리 4바이트는 패키지 태그 0x9E2A83C1 (리틀 엔디언)
                      ("SK_Char.uasset", b"\xC1\x83\x2A\x9E" + os.urandom(8192)),
                      (os.path.join("sub", "ABP_Char.UASSET"), b"\xC1\x83\x2A\x9E" + os.urandom(1024)),
                      (os.path.join("sub", "E.FBX"), os.urandom(512))):
        full = os.path.join(root, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as fh:
            fh.write(body)
        os.utime(full, (OLD, OLD))
        paths[rel] = full
    return paths


def digest(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


tmp = tempfile.mkdtemp(prefix="a210_filedate_")
try:
    P = make_files(tmp)

    # ---- 대상 거르기
    keep, skipped = fd.split_targets([P["a.ma"], P["notes.txt"], P["a.ma"], P[os.path.join("sub", "E.FBX")],
                                      os.path.join(tmp, "missing.mb")])
    check("split_targets: ma + upper-case .FBX kept, duplicate dropped", keep == [P["a.ma"], P[os.path.join("sub", "E.FBX")]],
          keep)
    check("split_targets: .txt and missing file are skipped with a reason",
          [os.path.basename(p) for p, _w in skipped] == ["notes.txt", "missing.mb"], skipped)

    # ---- 오늘 날짜, 각 파일의 시각 유지 - 내용 · 크기 그대로
    targets = [P["a.ma"], P["b.mb"], P["c.fbx"]]
    before = {p: (digest(p), os.path.getsize(p)) for p in targets}
    today = datetime.date.today()
    res = fd.set_dates(targets, today)
    check("set_dates reports every file ok", all(c.ok for c in res) and len(res) == 3, [c.error for c in res])
    stamps = [datetime.datetime.fromtimestamp(os.stat(p).st_mtime) for p in targets]
    check("modified date is today, time of day kept (03:04:05)",
          all(s.date() == today and (s.hour, s.minute, s.second) == (3, 4, 5) for s in stamps), stamps)
    check("contents and sizes are unchanged", all((digest(p), os.path.getsize(p)) == before[p] for p in targets))
    check("old modified time is recorded", all(abs(c.old - OLD) < 1.0 for c in res))

    # ---- 시각 지정
    res2 = fd.set_dates([P["c.fbx"]], datetime.date(2025, 6, 7), datetime.time(18, 30, 0))
    s = datetime.datetime.fromtimestamp(os.stat(P["c.fbx"]).st_mtime)
    check("Set time puts the given time of day", res2[0].ok and (s.year, s.month, s.day, s.hour, s.minute) ==
          (2025, 6, 7, 18, 30), s)

    # ---- 읽기 전용 파일도
    ro = P["b.mb"]
    os.chmod(ro, stat.S_IREAD)
    res3 = fd.set_dates([ro], datetime.date(2024, 2, 29))
    check("a read-only file gets the new date too", res3[0].ok and
          datetime.datetime.fromtimestamp(os.stat(ro).st_mtime).date() == datetime.date(2024, 2, 29),
          res3[0].error)
    os.chmod(ro, stat.S_IREAD | stat.S_IWRITE)

    # ---- .uasset (v01.65) - fbx 와 같은 방법으로, 내용 그대로
    UA, UB = P["SK_Char.uasset"], P[os.path.join("sub", "ABP_Char.UASSET")]
    keep_u, skipped_u = fd.split_targets([UA, UB, P["notes.txt"]])
    check("split_targets: .uasset (and upper-case .UASSET) are targets", keep_u == [UA, UB] and len(skipped_u) == 1, keep_u)
    check("skip reason names every target extension", skipped_u[0][1] == "not a .ma / .mb / .fbx / .uasset file", skipped_u)
    before_u = {p: (digest(p), os.path.getsize(p), os.stat(p).st_ctime) for p in (UA, UB)}
    res_u = fd.set_dates([UA, UB], today)
    stamps_u = [datetime.datetime.fromtimestamp(os.stat(p).st_mtime) for p in (UA, UB)]
    check("uasset: modified date is today, time of day kept",
          all(c.ok for c in res_u) and all(s.date() == today and (s.hour, s.minute, s.second) == (3, 4, 5) for s in stamps_u),
          stamps_u)
    check("uasset: contents, size and created date are unchanged",
          all((digest(p), os.path.getsize(p), os.stat(p).st_ctime) == before_u[p] for p in (UA, UB)))
    os.chmod(UA, stat.S_IREAD)                      # 체크아웃 안 한 파일 = 읽기 전용
    res_ro = fd.set_dates([UA], datetime.date(2024, 2, 29))
    check("uasset: a read-only (not checked out) file gets the new date too", res_ro[0].ok and
          datetime.datetime.fromtimestamp(os.stat(UA).st_mtime).date() == datetime.date(2024, 2, 29), res_ro[0].error)
    os.chmod(UA, stat.S_IREAD | stat.S_IWRITE)
    if os.name == "nt":                             # 다른 프로세스가 공유 없이 읽기로 잡고 있어도 (에디터보다 엄한 조건)
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = k32.CreateFileW(UB, 0x80000000, 0, None, 3, 0x80, None)      # GENERIC_READ, share 0, OPEN_EXISTING
        try:
            res_lock = fd.set_dates([UB], datetime.date(2023, 5, 6))
        finally:
            k32.CloseHandle(handle)
        check("uasset: a file held open without sharing gets the new date too", res_lock[0].ok and
              datetime.datetime.fromtimestamp(os.stat(UB).st_mtime).date() == datetime.date(2023, 5, 6), res_lock[0].error)
    check("uasset: bytes still the same after every change", all(digest(p) == before_u[p][0] for p in (UA, UB)))
    check("uasset: restore puts the previous modified time back",
          fd.restore(res_ro) == 1 and abs(os.stat(UA).st_mtime - res_ro[0].old) < 1.0)

    # ---- restore
    n = fd.restore(res3)
    check("restore puts the previous modified time back",
          n == 1 and abs(os.stat(ro).st_mtime - res3[0].old) < 1.0)

    # ---- UI
    for p in P.values():
        os.utime(p, (OLD, OLD))
    logs = []
    tab = FileDateTab(log=logs.append)
    tab.confirm = False
    tab.resize(800, 700)
    tab.show()
    app.processEvents()
    check("default date is today, time mode keeps each file's time",
          tab.date_edit.date() == QDate.currentDate() and tab.rb_keep_time.isChecked() and not tab.time_edit.isEnabled())
    check("nothing checked: Set Date is off", not tab.btn_set.isEnabled() and tab.table.rowCount() == 0)
    tab.file_tree.ipf_path.setText(tmp)
    tab.file_tree.on_build()
    app.processEvents()
    tab.file_tree.set_checked_paths([P["a.ma"], P["b.mb"], P["notes.txt"]])
    app.processEvents()
    check("checked .ma / .mb listed, the .txt left out and noted",
          tab.table.rowCount() == 2 and "not .ma / .mb / .fbx / .uasset" in tab.lbl_count.text() and
          tab.btn_set.text() == "Set Date (2 file(s))", (tab.table.rowCount(), tab.lbl_count.text(), tab.btn_set.text()))
    check("table shows the current and the new modified date",
          tab.table.item(0, 2).text() == "2020-01-02 03:04:05" and
          tab.table.item(0, 3).text() == today.isoformat() + " 03:04:05",
          (tab.table.item(0, 2).text(), tab.table.item(0, 3).text()))
    tab.rb_set_time.setChecked(True)
    tab.time_edit.setTime(QTime(9, 15, 0))
    check("Set time updates the preview", tab.table.item(0, 3).text() == today.isoformat() + " 09:15:00"
          and tab.time_edit.isEnabled())
    tab.rb_keep_time.setChecked(True)
    tab.date_edit.setDate(QDate(2023, 3, 4))
    tab.btn_today.click()
    check("Today button brings the date back to today", tab.date_edit.date() == QDate.currentDate())
    before_ui = {p: digest(p) for p in (P["a.ma"], P["b.mb"])}
    tab.btn_set.click()
    app.processEvents()
    dates = [datetime.datetime.fromtimestamp(os.stat(p).st_mtime).date() for p in (P["a.ma"], P["b.mb"])]
    check("Set Date changes the checked files to today", dates == [today, today], dates)
    check("the .txt that was checked is not touched", abs(os.stat(P["notes.txt"]).st_mtime - OLD) < 1.0)
    check("contents unchanged after Set Date in the UI", all(digest(p) == h for p, h in before_ui.items()))
    check("Set Date is logged (and the .txt skip)", any(m.startswith("[OK] Set the modified date of 2 of 2") for m in logs)
          and any(m.startswith("[SKIP] notes.txt") for m in logs), logs)
    check("table refreshes to the new date", tab.table.item(0, 2).text().startswith(today.isoformat()))
    check("Undo Last is on", tab.btn_undo.isEnabled())
    tab.btn_undo.click()
    check("Undo Last puts the old dates back", all(abs(os.stat(p).st_mtime - OLD) < 1.0 for p in (P["a.ma"], P["b.mb"]))
          and not tab.btn_undo.isEnabled())
    tab.btn_uncheck.click()
    app.processEvents()
    check("Uncheck All empties the list", tab.table.rowCount() == 0 and not tab.btn_set.isEnabled())

    # ---- UI : .uasset 은 트리에 기본으로 보이고(File Types 켜짐) 체크하면 표에 들어온다 (v01.65)
    check("tree shows .uasset by default (File Types)", "uasset" in tab.file_tree.default_types, tab.file_tree.default_types)
    check("description names .uasset", ".uasset" in tab.findChildren(type(tab.lbl_count))[0].text())
    os.utime(UA, (OLD, OLD))
    tab.file_tree.set_checked_paths([UA, P["c.fbx"]])
    app.processEvents()
    check("checked .uasset is listed next to the .fbx", tab.table.rowCount() == 2 and
          sorted(tab.table.item(r, 0).text() for r in range(2)) == ["SK_Char.uasset", "c.fbx"],
          [tab.table.item(r, 0).text() for r in range(tab.table.rowCount())])
    h_ua = digest(UA)
    tab.btn_set.click()
    app.processEvents()
    check("Set Date changes the .uasset to today, contents unchanged",
          datetime.datetime.fromtimestamp(os.stat(UA).st_mtime).date() == today and digest(UA) == h_ua)
    tab.btn_undo.click()
    check("Undo Last puts the .uasset date back", abs(os.stat(UA).st_mtime - OLD) < 1.0)

    # ---- 메인 창에 탭이 있다
    from tools.A00210_FileManager.app.ui.main_window import MainWindow  # noqa: E402
    from tools.A00210_FileManager.app.core import library_settings as LS  # noqa: E402
    import tempfile as _tf  # noqa: E402
    LS.SETTINGS_PATH = os.path.join(_tf.mkdtemp(prefix="a00210_lib_"), "structure_library.json")  # 실제 PC 설정 보호 (v01.60)
    win = MainWindow()
    # v01.65 : File Date 는 Maya 하위탭이 아니라 최상위 탭 (Maya 다음, Sync 앞)
    names = [win.maya_tab.tabs.tabText(i) for i in range(win.maya_tab.tabs.count())]
    check("Maya tab is back to Reference / Export", names == ["Reference", "Export"], names)
    top = [win.tabs.tabText(i) for i in range(win.tabs.count())]
    check("File Date is a top-level tab", top == ["File Manager", "Path Structure", "Lineage", "Maya", "File Date", "Sync"], top)
    check("the top-level tab holds the FileDateTab", isinstance(win.tabs.widget(top.index("File Date")), FileDateTab)
          and win.file_date_tab is win.tabs.widget(top.index("File Date")) and not hasattr(win.maya_tab, "file_date_tab"))
    check("top-level tab tooltip names .uasset", ".uasset" in win.tabs.tabToolTip(top.index("File Date")))
    win.tabs.setCurrentIndex(top.index("File Date"))
    app.processEvents()
    check("File Date tab can be shown in the main window", win.tabs.currentWidget() is win.file_date_tab)
    win.close()
finally:
    for root, _dirs, files in os.walk(tmp):
        for f in files:
            try:
                os.chmod(os.path.join(root, f), stat.S_IREAD | stat.S_IWRITE)
            except OSError:
                pass
    shutil.rmtree(tmp, ignore_errors=True)

print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
sys.exit(0 if all(R) else 1)
