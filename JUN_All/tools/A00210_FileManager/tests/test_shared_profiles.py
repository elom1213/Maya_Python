# -*- coding: utf-8 -*-
# A00210_FileManager v01.68 - 공유 프로파일 시험. 표준 python + 임시 폴더 + 로컬 bare 저장소(네트워크 없음).
#   python test_shared_profiles.py
# PC 두 대 = prefs 폴더 두 개(PC1, PC2) + 데이터 저장소 클론 두 개(A, B).
import os
import sys
import json
import tempfile
import subprocess

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from tools.A00210_FileManager.app.core import prefs as P   # noqa: E402
from tools.A00210_FileManager.app.core.git_sync import GitSync   # noqa: E402

R = []
TMP = tempfile.mkdtemp(prefix="a00210_sp_")
S, L = P.SCOPE_SHARED, P.SCOPE_LOCAL


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True)
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def use_pc(tag):
    """prefs 경로를 그 PC 의 임시 폴더로."""
    P.PREFS_DIR = os.path.join(TMP, "prefs_" + tag)
    P.PROFILES_DIR = os.path.join(P.PREFS_DIR, "profiles")
    P.ACTIVE_PATH = os.path.join(P.PREFS_DIR, "active.json")
    P.PREFS_PATH = os.path.join(P.PREFS_DIR, "prefs.json")
    os.makedirs(P.PROFILES_DIR, exist_ok=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- 저장소
BARE = os.path.join(TMP, "remote.git")
git(TMP, "init", "--bare", "-b", "main", BARE)
A = os.path.join(TMP, "A")
git(TMP, "clone", BARE, A)
for c in (A,):
    git(c, "config", "user.name", "t")
    git(c, "config", "user.email", "t@example.com")
git(A, "checkout", "-B", "main")
os.makedirs(os.path.join(A, "profiles", "JUN", "records"))
open(os.path.join(A, "profiles", "JUN", "records", "r.json"), "w").write("{}")
git(A, "add", "-A")
git(A, "commit", "-m", "init")
git(A, "push", "-u", "origin", "main")
B = os.path.join(TMP, "B")
git(TMP, "clone", BARE, B)
git(B, "config", "user.name", "t")
git(B, "config", "user.email", "t@example.com")
Au = A.replace("\\", "/")
Bu = B.replace("\\", "/")

BASE = {"source_mode": "git", "store_dir": Au, "branch": "main", "remote_url": BARE, "project_root": "C:/JUN",
        "scan_dir": "C:/JUN/A000010_PortFolio", "data_folder": "JUN", "author": "tester",
        "mayapy_path": "C:/Maya2025/bin/mayapy.exe", "sync_root_paths": {"r1": "D:/pc1"}}

# ---------------------------------------------------------------- 1. PC1 - 로컬 프로파일 -> 공유
use_pc("pc1")
P.save_profile("JUN", dict(BASE))
P.save_profile("Other", dict(BASE, data_folder="MUE"))
P.set_active("JUN")
check("1 shared repo unknown at first", P.shared_repo() == "" and P.list_profiles(S) == [])
check("1 old active.json (no scope) = local", P.get_active_ref() == (L, "JUN"))
P.set_shared_repo(A)
check("1 set_active keeps shared_repo", (P.set_active("JUN") or True) and P.configured_shared_repo() == Au,
      P.configured_shared_repo())
path = P.share_profile("JUN")
check("1 share moves the file", os.path.isfile(path) and not P.profile_exists("JUN", L)
      and path.replace("\\", "/").startswith(Au + "/shared_profiles/"), path)
shared_raw = read(path)
check("1 shared file has shared keys", shared_raw.get("project_root") == "C:/JUN" and shared_raw.get("data_folder") == "JUN")
check("1 shared file has no PC keys", not any(k in shared_raw for k in P.LOCAL_ONLY_KEYS), sorted(shared_raw))
overlay = read(P._overlay_path("JUN"))
check("1 PC keys in shared_local", overlay.get("mayapy_path") == "C:/Maya2025/bin/mayapy.exe"
      and overlay.get("store_dir") == Au, overlay)
check("1 active follows -> shared", P.get_active_ref() == (S, "JUN"))
check("1 list_all: shared first then local", P.list_all_profiles() == [(S, "JUN"), (L, "Other")], P.list_all_profiles())
prefs = P.load()
check("1 load() = merged", prefs["project_root"] == "C:/JUN" and prefs["mayapy_path"] == "C:/Maya2025/bin/mayapy.exe"
      and prefs["store_dir"] == Au)
mtime = os.path.getmtime(path)
P.save_profile("JUN", prefs, S)
check("1 same values -> file not rewritten", os.path.getmtime(path) == mtime)
try:
    P.share_profile("JUN")
    check("1 share missing local -> error", False)
except ValueError:
    check("1 share missing local -> error", True)

# 2. GitSync extra_rels - Push ● 와 Push 가 shared_profiles 도 본다
g = GitSync(A, "origin", "main", data_folder="JUN", extra_rels=[P.SHARED_PROFILES_REL])
check("2 pending includes shared profile", "shared_profiles/JUN.json" in g.pending_files(), g.pending_files())
check("2 without extra -> not counted",
      "shared_profiles/JUN.json" not in GitSync(A, "origin", "main", data_folder="JUN").pending_files())
ok, out = g.push("share JUN")
check("2 push ok", ok, out)
_ok, files = git(A, "show", "--name-only", "--format=", "HEAD")
check("2 pushed commit has shared profile", "shared_profiles/JUN.json" in files, files)
g2 = GitSync(B, "origin", "main", data_folder="JUN", extra_rels=["not_there_yet"])
ok, out = g2.push("nothing")
check("2 missing extra path does not break push", ok, out)

# ---------------------------------------------------------------- 3. PC2 - Pull 하면 같은 공유 프로파일, PC 값은 따로
use_pc("pc2")
P.save_profile("Mine", dict(BASE, store_dir=Bu, mayapy_path=""))
P.set_active("Mine")
git(B, "pull", "origin", "main")
check("3 PC2 discovers shared repo from its profiles", P.shared_repo() == Bu, P.shared_repo())
check("3 PC2 sees shared JUN", P.list_all_profiles() == [(S, "JUN"), (L, "Mine")], P.list_all_profiles())
p2 = P.load_profile("JUN", S)
check("3 same shared values", p2["project_root"] == "C:/JUN" and p2["scan_dir"] == "C:/JUN/A000010_PortFolio"
      and p2["data_folder"] == "JUN")
check("3 store_dir = this PC's clone, PC1 values not leaked",
      p2["store_dir"] == Bu and p2["mayapy_path"] == "" and p2["sync_root_paths"] == {}, (p2["store_dir"], p2["mayapy_path"]))
P.save_profile("JUN", dict(p2, mayapy_path="E:/Maya/mayapy.exe", author="pc2"), S)
check("3 PC2 own mayapy kept local", read(P._overlay_path("JUN"))["mayapy_path"] == "E:/Maya/mayapy.exe")
check("3 shared author changed in repo", read(os.path.join(B, "shared_profiles", "JUN.json"))["author"] == "pc2")

# 4. 이름 바꾸기 · Make Local(복사 / 옮기기) · 지우기
P.rename_profile("JUN", "JUN2", S)
check("4 rename shared + overlay", P.profile_exists("JUN2", S) and not P.profile_exists("JUN", S)
      and os.path.isfile(P._overlay_path("JUN2")))
P.make_local_profile("JUN2", keep_shared=True)
check("4 copy to local keeps shared", P.profile_exists("JUN2", L) and P.profile_exists("JUN2", S))
loc = P.load_profile("JUN2", L)
check("4 local copy has merged values", loc["mayapy_path"] == "E:/Maya/mayapy.exe" and loc["project_root"] == "C:/JUN")
try:
    P.make_local_profile("JUN2")
    check("4 make local with existing local -> error", False)
except ValueError:
    check("4 make local with existing local -> error", True)
P.set_active("JUN2", S)
P.make_local_profile("JUN2", overwrite=True)
check("4 move to local removes shared + overlay", not P.profile_exists("JUN2", S)
      and not os.path.isfile(P._overlay_path("JUN2")))
check("4 active follows -> local", P.get_active_ref() == (L, "JUN2"))
P.save_profile("Tmp", {"project_root": "x"}, S)
P.delete_profile("Tmp", S)
check("4 delete shared", not P.profile_exists("Tmp", S) and not os.path.isfile(P._overlay_path("Tmp")))

# 5. 공유만 남아도 Default 를 새로 만들지 않는다
use_pc("pc3")
P.set_shared_repo(B)
P.save_profile("OnlyShared", {"project_root": "C:/JUN"}, S)
check("5 only shared -> active it, no Default", P.get_active_ref() == (S, "OnlyShared")
      and P.list_profiles(L) == [], (P.get_active_ref(), P.list_profiles(L)))
check("5 missing configured repo reported",
      (P.set_shared_repo(os.path.join(TMP, "gone")) or True) and P.shared_repo_missing().endswith("/gone"))

# ---------------------------------------------------------------- 6. UI (오프스크린) - PC1
use_pc("pc1")
from Framework.qt.qt import QApplication, QMessageBox   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
git(A, "pull", "origin", "main")
from tools.A00210_FileManager.app.ui import main_window as mw   # noqa: E402

QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.Ok)
QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.Ok)
P.set_active("JUN", S)
win = mw.MainWindow()
labels = [win.cmb_profile.itemText(i) for i in range(win.cmb_profile.count())]
check("6 combo labels", "JUN  [Shared]" in labels and "Other" in labels, labels)
check("6 active shared on start", (win._scope, win._profile) == (S, "JUN") and win.cmb_profile.currentText() == "JUN  [Shared]")
check("6 title + button for shared", "Shared" in win.profile_group.title() and win.btn_profile_scope.text() == "Make Local")
check("6 git includes shared_profiles", win._make_git().extra_rels == ["shared_profiles"])

win._new_profile_dialog = lambda: ("Team", S)
win.on_new_profile()
check("6 New shared profile", P.profile_exists("Team", S) and (win._scope, win._profile) == (S, "Team"))
win._new_profile_dialog = lambda: ("Solo", L)
win.on_new_profile()
check("6 New local profile", P.profile_exists("Solo", L) and win.btn_profile_scope.text() == "Make Shared")

win.on_make_shared()
check("6 Make Shared", P.profile_exists("Solo", S) and not P.profile_exists("Solo", L) and win._scope == S)
win._ask_make_local_mode = lambda name: "copy"
win.on_make_local()
check("6 Make Local (copy)", P.profile_exists("Solo", L) and P.profile_exists("Solo", S) and win._scope == L)
win.on_profile_changed("Solo", S)
win._ask_make_local_mode = lambda name: "move"
win.on_make_local()                                 # 로컬에 같은 이름 - question 은 Yes 로 패치
check("6 Make Local (move, replace)", P.profile_exists("Solo", L) and not P.profile_exists("Solo", S))
win.on_profile_changed("Team", S)
win.on_delete_profile()
check("6 Delete shared", not P.profile_exists("Team", S) and (win._scope, win._profile) != (S, "Team"))

# 7. 다른 PC 가 공유 값을 바꾸고 Push -> 여기서 Pull 하면 화면이 새 값, 닫아도 옛 값으로 안 덮는다
win.on_profile_changed("JUN", S)
mw.GitSync(A, "origin", "main", data_folder="JUN", extra_rels=["shared_profiles"]).push("pc1 state")
use_pc("pc2")
git(B, "pull", "origin", "main")
P.save_profile("JUN", dict(P.load_profile("JUN", S), scan_dir="C:/JUN/NEW_SCAN"), S)
ok, out = GitSync(B, "origin", "main", data_folder="JUN", extra_rels=["shared_profiles"]).push("pc2 edit")
check("7 PC2 pushed edit", ok, out)
use_pc("pc1")
win._sync_git_pull()
check("7 Pull reloads shared profile", win.ipf_scan_dir.text() == "C:/JUN/NEW_SCAN", win.ipf_scan_dir.text())
win._save_current_to_active()
check("7 save after reload keeps new value", read(os.path.join(A, "shared_profiles", "JUN.json"))["scan_dir"] == "C:/JUN/NEW_SCAN")
_ok, st = git(A, "status", "--porcelain", "shared_profiles")
check("7 nothing to push after reload", st == "", st)
win.ipf_author.setText("edited")
win._save_current_to_active()
check("7 real edit is saved", read(os.path.join(A, "shared_profiles", "JUN.json"))["author"] == "edited")
win.close()

print("\nRESULT {0}/{1}".format(sum(R), len(R)))
sys.exit(0 if all(R) else 1)
