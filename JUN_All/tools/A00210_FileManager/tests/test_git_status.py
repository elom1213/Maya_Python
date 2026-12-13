# -*- coding: utf-8 -*-
# A00210_FileManager v01.67 - Pull / Push 알림 시험. 표준 python + 임시 폴더 + 로컬 bare 저장소(네트워크 없음).
#   python test_git_status.py
import os
import sys
import tempfile
import subprocess

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)

from tools.A00210_FileManager.app.core import prefs as P   # noqa: E402
from tools.A00210_FileManager.app.core import git_sync as G   # noqa: E402
from tools.A00210_FileManager.app.core.git_sync import GitSync   # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

R = []
TMP = tempfile.mkdtemp(prefix="a00210_gs_")


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def git(cwd, *args):
    p = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True)
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def write(root, rel, text="{}"):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def setup_clone(path):
    git(path, "config", "user.name", "tester")
    git(path, "config", "user.email", "tester@example.com")


# ---------------------------------------------------------------- 저장소: bare + 두 클론(A = 이 PC, B = 다른 PC)
BARE = os.path.join(TMP, "remote.git")
git(TMP, "init", "--bare", "-b", "main", BARE)
A = os.path.join(TMP, "A")
git(TMP, "clone", BARE, A)
setup_clone(A)
git(A, "checkout", "-B", "main")
write(A, "profiles/JUN/records/a.json")
write(A, "profiles/MUE/records/m.json")
git(A, "add", "-A")
git(A, "commit", "-m", "init")
git(A, "push", "-u", "origin", "main")
B = os.path.join(TMP, "B")
git(TMP, "clone", BARE, B)
setup_clone(B)

ga = GitSync(A, "origin", "main", data_folder="JUN")
gb = GitSync(B, "origin", "main", data_folder="JUN")

# 1. 깨끗한 상태
st = ga.remote_status(fetch=True)
check("1 clean: nothing to pull or push", st["behind"] == 0 and st["ahead"] == 0 and st["pending"] == [] and st["error"] == "", st)
check("1 clean: fetched", st["fetched"] is True)
check("1 clean: hint ''", G.sync_hint(st) == "")

# 2. 미커밋 기록 - 내 폴더만 pending, 다른 폴더는 안 셈(Push 가 안 올리니까)
write(A, "profiles/JUN/records/new_rec.json")
write(A, "profiles/MUE/records/other.json")
write(A, "profiles/JUN/records/한글 파일.json")
st = ga.remote_status(fetch=False)
check("2 pending = my folder only",
      st["pending"] == ["profiles/JUN/records/new_rec.json", "profiles/JUN/records/한글 파일.json"], st["pending"])
check("2 hint push", G.sync_hint(st) == "push")
check("2 push text", G.push_text(st) == "Not on GitHub yet: 2 changed files - Push to back them up.", G.push_text(st))

# 3. 다른 PC(B) 가 올림 -> fetch 전엔 모르고, fetch 뒤 behind
write(B, "profiles/JUN/records/from_b.json")
write(B, "path_structures/s.json")
git(B, "add", "-A")
git(B, "commit", "-m", "from B")
git(B, "push", "origin", "main")
check("3 before fetch: behind 0", ga.remote_status(fetch=False)["behind"] == 0)
st = ga.remote_status(fetch=True)
check("3 after fetch: behind 1", st["behind"] == 1, st)
check("3 incoming files", sorted(st["incoming"]) == ["path_structures/s.json", "profiles/JUN/records/from_b.json"], st["incoming"])
check("3 hint pull (pull first even with pending)", G.sync_hint(st) == "pull")
check("3 pull text", G.pull_text(st) == "New on GitHub: 1 commit (path_structures 1, profiles/JUN 1) - Pull to get the latest.",
      G.pull_text(st))

# 4. Pull 뒤 behind 0 (fetch 없이도 - 원격 추적 ref 는 이미 최신)
ok, out = ga.pull()
check("4 pull ok", ok, out)
st = ga.remote_status(fetch=False)
check("4 after pull: behind 0, still pending", st["behind"] == 0 and len(st["pending"]) == 2, st)

# 5. 로컬 커밋만 하고 안 올림 -> ahead
git(A, "add", "profiles/JUN")
git(A, "commit", "-m", "local only")
st = ga.remote_status(fetch=False)
check("5 ahead 1, pending 0", st["ahead"] == 1 and st["pending"] == [], st)
check("5 hint push", G.sync_hint(st) == "push")
check("5 push text", "1 commit" in G.push_text(st), G.push_text(st))

# 6. Push 뒤 ahead 0
ok, out = ga.push("test push")
check("6 push ok", ok, out)
st = ga.remote_status(fetch=False)
check("6 after push: ahead 0", st["ahead"] == 0 and st["pending"] == [], st)

# 7. 원격 없음 / 저장소 아님 / 다른 브랜치
NOREMOTE = os.path.join(TMP, "noremote")
os.makedirs(NOREMOTE)
git(NOREMOTE, "init", "-b", "main")
setup_clone(NOREMOTE)
git(NOREMOTE, "commit", "--allow-empty", "-m", "init")
st = GitSync(NOREMOTE, "origin", "main", data_folder="JUN").remote_status(fetch=True)
check("7 no remote: error, no crash", st["error"].startswith("Could not check GitHub") and st["behind"] == 0, st)
st = GitSync(os.path.join(TMP, "nothing"), "origin", "main").remote_status()
check("7 not a repo: error", st["error"] == "Not a git repository.", st)
git(B, "checkout", "-b", "SA")
st = gb.remote_status(fetch=False)
check("7 wrong branch: error", "branch 'SA'" in st["error"] and G.sync_hint(st) == "", st)
git(B, "checkout", "main")

# 8. summarize_paths
check("8 summarize", G.summarize_paths(["profiles/JUN/a", "profiles/JUN/b", "x/y", "top"]) == "profiles/JUN 2, (root) 1, x 1",
      G.summarize_paths(["profiles/JUN/a", "profiles/JUN/b", "x/y", "top"]))
check("8 summarize limit", G.summarize_paths(["a/1", "b/1", "c/1"], limit=2) == "a 1, b 1, +1 more")

# ---------------------------------------------------------------- 9. UI (오프스크린) - 실제 프로파일은 건드리지 않게
from Framework.qt.qt import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
P.PREFS_DIR = os.path.join(TMP, "prefs")
P.PROFILES_DIR = os.path.join(P.PREFS_DIR, "profiles")
P.ACTIVE_PATH = os.path.join(P.PREFS_DIR, "active.json")
P.PREFS_PATH = os.path.join(P.PREFS_DIR, "prefs.json")
os.makedirs(P.PROFILES_DIR)
proj = os.path.join(TMP, "project")
os.makedirs(proj)
P.save_profile("JUN", {"source_mode": "git", "store_dir": A, "branch": "main", "remote_url": BARE,
                       "project_root": proj, "scan_dir": proj, "data_folder": "JUN", "author": "tester"})
P.set_active("JUN")

from tools.A00210_FileManager.app.ui import main_window as mw   # noqa: E402
win = mw.MainWindow()


def wait_check(fetch):
    win.check_git_status(fetch=fetch)
    th = win._git_checker
    if th is not None:
        th.wait(40000)
    for _ in range(50):
        app.processEvents()
        if win._git_checker is None:
            break


wait_check(True)
check("9 UI clean: plain buttons, no notice",
      win.btn_pull.text() == "Pull" and win.btn_push.text() == "Push" and not win.git_notice.isVisibleTo(win),
      (win.btn_pull.text(), win.btn_push.text()))
check("9 UI clean: status Up to date", win.lbl_git_status.text() == "Up to date", win.lbl_git_status.text())

write(A, "profiles/JUN/records/ui.json")
wait_check(False)
check("9 UI pending: Push ●", win.btn_push.text() == "Push ●" and win.btn_pull.text() == "Pull")
check("9 UI pending: push notice", win.git_notice.isVisibleTo(win) and win.btn_git_notice.text() == "Push now"
      and "1 changed file" in win.lbl_git_notice.text(), win.lbl_git_notice.text())
check("9 UI pending: tooltip lists file", "profiles/JUN/records/ui.json" in win.btn_push.toolTip())

win._git_notice_dismiss()
check("9 UI Later hides push notice", not win.git_notice.isVisibleTo(win) and win.btn_push.text() == "Push ●")
write(A, "profiles/JUN/records/ui2.json")
wait_check(False)
check("9 UI new change shows it again", win.git_notice.isVisibleTo(win))

git(B, "pull", "--rebase", "origin", "main")
write(B, "profiles/MUE/records/b2.json")
git(B, "add", "-A")
git(B, "commit", "-m", "b2")
git(B, "push", "origin", "main")
wait_check(True)
check("9 UI remote change: Pull ● + pull notice",
      win.btn_pull.text() == "Pull ●" and win.btn_git_notice.text() == "Pull now"
      and "profiles/MUE 1" in win.lbl_git_notice.text(), win.lbl_git_notice.text())
check("9 UI status both", win.lbl_git_status.text() == "Pull needed · Push needed", win.lbl_git_status.text())

win._git_notice_dismiss()
check("9 UI Later on pull -> push notice next", win.git_notice.isVisibleTo(win) and win.btn_git_notice.text() == "Push now")

ok, out = ga.pull()
wait_check(False)
check("9 UI after pull: Pull plain", win.btn_pull.text() == "Pull", win.btn_pull.text())

win.cmb_source_mode.setCurrentIndex(win.cmb_source_mode.findData("local"))
win._apply_source_mode("local")
check("9 UI local mode: indicators cleared", win.btn_push.text() == "Push" and not win.git_notice.isVisibleTo(win))

win.close()
check("9 UI close stops timer", not win._git_timer.isActive())

print("\n{0}/{1} passed".format(sum(R), len(R)))
sys.exit(0 if all(R) else 1)
