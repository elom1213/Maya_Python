# -*- coding: utf-8 -*-
# A00009_JUN_Tools_Loader - git 시험 (계획서 11-2 G1~G8). 임시 bare 원격 + 클론 2 개 = PC 2 대. 네트워크 없음.
#   python test_git_repo.py
import os
import shutil
import subprocess
import tempfile

from _common import check, finish, shelf_text
from tools.A00009_JUN_Tools_Loader.app.core import git_repo as GR
from tools.A00009_JUN_Tools_Loader.app.core import profile_store as PS

WORK = tempfile.mkdtemp(prefix="jtl_git_")
IDENT = {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
         "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com"}

bare = os.path.join(WORK, "remote.git")
subprocess.run(["git", "init", "--bare", "-q", bare], check=True)
url = bare.replace("\\", "/")


def pc(name, env=None):
    return GR.GitRepo(os.path.join(WORK, name, "repo"), env=dict(IDENT, **(env or {})))


def save(repo, profile, shelf, buttons):
    store = PS.ProfileStore(repo.repo_dir)
    if profile not in store.list_names():
        store.create(profile)
    return store.write_snapshot(profile, [{"name": shelf, "text": shelf_text("shelf_" + shelf, buttons),
                                           "buttons": buttons}], {}, set(), "2024")


# ---------------------------------------------------------------- G0 빈 원격 클론 (실제 원격도 지금 비어 있다)
A = pc("A")
ok, msg = A.clone(url)
check("G0 clone of an empty remote works, branch = main, skeleton written",
      ok and A.is_repo() and A.current_branch() in ("main", "HEAD") and
      os.path.isdir(os.path.join(A.repo_dir, "profiles")), msg)
ok, msg = A.pull()
check("G0 pull on an empty remote = nothing to pull", ok and "no 'main' branch" in msg, msg)

# ---------------------------------------------------------------- G1 A push -> B pull
save(A, "Anim", "Custom", 3)
ok, msg = A.push()
check("G1 first push", ok and "Push: done" in msg, msg)
B = pc("B")
ok, msg = B.clone(url)
check("G1 clone on PC B gets the profile", ok and PS.ProfileStore(B.repo_dir).shelf_names("Anim") == ["Custom"], msg)
ok, msg = A.push()
check("G1 push again with no change = nothing to push", ok and "nothing to push" in msg, msg)

# ---------------------------------------------------------------- G2 서로 다른 프로파일 동시 변경
save(A, "Rig", "RigShelf", 2)
save(B, "Model", "ModelShelf", 4)
ok_a, msg_a = A.push()
ok_b, msg_b = B.push()
ok_p, msg_p = A.pull()
check("G2 different profiles on two PCs: both pushes succeed (rebase)", ok_a and ok_b and ok_p and
      sorted(PS.ProfileStore(A.repo_dir).list_names()) == ["Anim", "Model", "Rig"], (msg_a, msg_b, msg_p))

# ---------------------------------------------------------------- G3 같은 셸프 파일 충돌
B.pull()
save(A, "Anim", "Custom", 7)
save(B, "Anim", "Custom", 9)
ok_a, _ = A.push()
ok_b, msg_b = B.push()
check("G3 same shelf changed on two PCs: second push stops with a conflict message, no rebase left",
      ok_a and not ok_b and "Conflict" in msg_b and not B._rebase_in_progress() and B.current_branch() == "main",
      msg_b)

# ---------------------------------------------------------------- G4 profiles 밖 파일은 커밋에 안 들어감
C = pc("C")
C.clone(url)
with open(os.path.join(C.repo_dir, "notes.txt"), "w") as f:
    f.write("local only")
save(C, "Extra", "S", 1)
ok, msg = C.push()
_, files = C.run("show", "--name-only", "--format=", "HEAD")
check("G4 push stages profiles/ only", ok and "notes.txt" not in files and "profiles/Extra" in files, files)

# ---------------------------------------------------------------- G5 한글 프로파일 이름
save(C, "애니_메인", "S", 2)
ok, msg = C.push()
_, subject = C.run("log", "-1", "--format=%s")
check("G5 Korean profile name: commit + push + readable output", ok and subject == "Update shelf profiles: 애니_메인",
      (msg, subject))

# ---------------------------------------------------------------- G6 잘못된 URL
D = pc("D")
ok, msg = D.clone(os.path.join(WORK, "nowhere.git").replace("\\", "/"))
check("G6 bad URL: clone fails, no local repo", not ok and not D.is_repo() and "Clone failed" in msg, msg[:80])

# ---------------------------------------------------------------- G7 git 신원 없음
noid = {"GIT_CONFIG_GLOBAL": os.path.join(WORK, "empty.gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.useConfigOnly", "GIT_CONFIG_VALUE_0": "true",
        "GIT_AUTHOR_NAME": "", "GIT_AUTHOR_EMAIL": "", "GIT_COMMITTER_NAME": "", "GIT_COMMITTER_EMAIL": ""}
open(noid["GIT_CONFIG_GLOBAL"], "w").close()
E = GR.GitRepo(os.path.join(WORK, "E", "repo"), env=noid)
E.clone(url)
save(E, "NoId", "S", 1)
for k in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
    E.extra_env.pop(k)
    os.environ.pop(k, None)
ok, msg = E.push()
check("G7 no git identity: clear hint, nothing committed", not ok and "git config --global user.name" in msg and
      E.changed_profiles() == ["NoId"], msg[:120])

# ---------------------------------------------------------------- G8 삭제도 전파
PS.ProfileStore(C.repo_dir).delete("Extra")
ok, msg = C.push()
A.pull()
check("G8 delete reaches the other PC", ok and "Extra" not in PS.ProfileStore(A.repo_dir).list_names(),
      PS.ProfileStore(A.repo_dir).list_names())

check("status_text", "(main)" in A.status_text(), A.status_text())


def _rm(func, path, _exc):
    os.chmod(path, 0o666)
    func(path)


shutil.rmtree(WORK, onerror=_rm)
finish()
