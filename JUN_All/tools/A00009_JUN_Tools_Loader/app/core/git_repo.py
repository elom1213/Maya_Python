# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - 프로파일 저장소 git (순수 - Qt/maya 없음, 시스템 git 을 subprocess 로)
#
# 계획서 8장.
#   - 스테이징 범위 = profiles/ 만 (저장소의 다른 파일은 커밋에 넣지 않는다).
#   - Push = add -A profiles -> commit -> pull --rebase --autostash -> push (거절되면 한 번 더).
#   - pull --rebase 가 충돌로 멈추면 rebase --abort - 클론을 'rebase 중' 으로 남기지 않는다(A00210 v01.60 교훈).
#   - ★ 출력은 encoding="utf-8" 로 읽는다. text=True(로케일 cp949)는 한글 커밋 제목에서 리더 스레드가 죽고
#     출력이 조용히 None 이 된다(메모 release-install-scripts). A00210 git_sync.py 를 복사하지 말 것.
#   - GIT_TERMINAL_PROMPT=0 - 자격 증명을 콘솔에서 기다리며 마야가 멈추지 않게(GCM 창은 뜰 수 있다).
# 모든 공개 메서드는 (ok, message) 를 돌려주고 예외로 죽지 않는다. 메시지는 영어.

import os
import subprocess

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0

SCOPE = "profiles"
GITIGNORE = ".tmp_snapshot/\n*.renaming/\n__pycache__/\n*.pyc\n"
IDENTITY_HINT = ('Git needs your name and email once. Run in a terminal:\n'
                 '  git config --global user.name "Your Name"\n'
                 '  git config --global user.email "you@example.com"')


class GitRepo(object):

    def __init__(self, repo_dir, remote="origin", branch="main", env=None, timeout=120):
        self.repo_dir = os.path.abspath(repo_dir)
        self.remote = remote or "origin"
        self.branch = (branch or "main").strip() or "main"
        self.extra_env = dict(env or {})
        self.timeout = timeout

    # ------------------------------------------------------------------ 실행

    def run(self, *args, cwd=None):
        """git 실행 -> (ok, output)."""
        env = dict(os.environ)
        env["GIT_TERMINAL_PROMPT"] = "0"
        env.update(self.extra_env)
        cmd = ["git", "-c", "core.quotepath=false"] + list(args)
        try:
            proc = subprocess.run(cmd, cwd=cwd or self.repo_dir, capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=self.timeout,
                                  env=env, creationflags=_NO_WINDOW)
        except FileNotFoundError:
            return False, "git not found. Install Git for Windows and make sure it is on PATH."
        except subprocess.TimeoutExpired:
            return False, "git {0} timed out after {1} s.".format(args[0] if args else "", self.timeout)
        except OSError as e:
            return False, "git failed to start: {0}".format(e)
        out = ((proc.stdout or "") + (proc.stderr or "")).strip()
        return proc.returncode == 0, out

    # ------------------------------------------------------------------ 상태

    def is_repo(self):
        return os.path.isdir(os.path.join(self.repo_dir, ".git"))

    def current_branch(self):
        # symbolic-ref = 커밋이 하나도 없는 클론(빈 원격)에서도 브랜치 이름을 준다 (rev-parse 는 실패)
        ok, out = self.run("symbolic-ref", "--short", "-q", "HEAD")
        return out.strip() if ok else ""

    def remote_url(self):
        ok, out = self.run("remote", "get-url", self.remote)
        return out.strip() if ok else ""

    def changed_paths(self):
        """profiles/ 아래 바뀐 경로(미커밋) 목록."""
        ok, out = self.run("status", "--porcelain", "--untracked-files=all", "--", SCOPE)
        if not ok:
            return []
        paths = []
        for line in out.splitlines():
            if len(line) < 4:
                continue
            body = line[3:]
            for part in body.split(" -> "):
                paths.append(part.strip().strip('"'))
        return paths

    def changed_profiles(self):
        names = []
        for p in self.changed_paths():
            parts = p.replace("\\", "/").split("/")
            if len(parts) >= 3 and parts[0] == SCOPE and parts[1] and parts[1] not in names:   # profiles/.gitkeep 제외
                names.append(parts[1])
        return names

    def ahead_count(self):
        """원격 추적 브랜치보다 앞선 커밋 수. 추적이 없으면 None."""
        ok, out = self.run("rev-list", "--count", "{0}/{1}..HEAD".format(self.remote, self.branch))
        if not ok:
            return None
        try:
            return int(out.strip())
        except ValueError:
            return None

    def status_text(self):
        if not self.is_repo():
            return "Not a git repository - use Settings to clone or init."
        bits = ["({0})".format(self.current_branch() or "?")]
        n = len(self.changed_paths())
        if n:
            bits.append("{0} local change(s)".format(n))
        ahead = self.ahead_count()
        if ahead:
            bits.append("{0} commit(s) not pushed".format(ahead))
        if not self.remote_url():
            bits.append("no remote")
        return "  ".join(bits)

    def check_ready(self, need_remote=True):
        if not self.is_repo():
            return False, "Not a git repository: {0}  - use Settings to clone or init.".format(self.repo_dir)
        if self._rebase_in_progress():
            self.run("rebase", "--abort")
        cur = self.current_branch()
        if cur not in (self.branch, "HEAD") and cur:
            return False, "This clone is on '{0}', settings say '{1}'. Nothing was done.".format(cur, self.branch)
        if need_remote and not self.remote_url():
            return False, "No remote '{0}' - set the Remote URL in Settings.".format(self.remote)
        return True, ""

    def _rebase_in_progress(self):
        g = os.path.join(self.repo_dir, ".git")
        return os.path.isdir(os.path.join(g, "rebase-merge")) or os.path.isdir(os.path.join(g, "rebase-apply"))

    # ------------------------------------------------------------------ 준비

    def _write_skeleton(self):
        os.makedirs(os.path.join(self.repo_dir, SCOPE), exist_ok=True)
        keep = os.path.join(self.repo_dir, SCOPE, ".gitkeep")
        if not os.path.isfile(keep):
            open(keep, "w").close()
        gi = os.path.join(self.repo_dir, ".gitignore")
        if not os.path.isfile(gi):
            with open(gi, "w", encoding="utf-8", newline="\n") as f:
                f.write(GITIGNORE)

    def clone(self, url):
        """repo_dir 가 없거나 비어 있어야 한다. 실패하면 로컬 저장소를 만들지 않는다(조용한 Init 폴백 금지)."""
        if not url:
            return False, "Remote URL is empty."
        if os.path.isdir(self.repo_dir) and os.listdir(self.repo_dir):
            return False, "Folder is not empty: {0}".format(self.repo_dir)
        parent = os.path.dirname(self.repo_dir)
        os.makedirs(parent, exist_ok=True)
        target = os.path.basename(self.repo_dir)
        ok, out = self.run("clone", "-b", self.branch, url, target, cwd=parent)
        if not ok and ("not found in upstream" in out or "Remote branch" in out):
            # 빈 원격(브랜치 없음) - 그냥 클론 후 브랜치를 만든다
            self._remove_empty_dir()
            ok, out = self.run("clone", url, target, cwd=parent)
            if ok:
                self.run("checkout", "-B", self.branch)
        if not ok:
            self._remove_empty_dir()
            return False, "Clone failed. Check the URL, your network and git credentials. No local repository was created.\n" + out
        self._write_skeleton()
        return True, "Cloned {0} into {1}.".format(url, self.repo_dir)

    def _remove_empty_dir(self):
        try:
            if os.path.isdir(self.repo_dir) and not os.listdir(self.repo_dir):
                os.rmdir(self.repo_dir)
        except OSError:
            pass

    def init(self, url=""):
        if self.is_repo():
            if url:
                return self.set_remote(url)
            return True, "Repository already exists."
        os.makedirs(self.repo_dir, exist_ok=True)
        ok, out = self.run("init")
        if not ok:
            return False, out
        self.run("checkout", "-B", self.branch)
        self._write_skeleton()
        if url:
            self.set_remote(url)
        return True, "Initialized an empty repository in {0}.".format(self.repo_dir)

    def set_remote(self, url):
        if not url:
            return False, "Remote URL is empty."
        if self.remote_url():
            ok, out = self.run("remote", "set-url", self.remote, url)
        else:
            ok, out = self.run("remote", "add", self.remote, url)
        return ok, ("Remote '{0}' = {1}".format(self.remote, url) if ok else out)

    # ------------------------------------------------------------------ pull / push

    def _remote_branch_exists(self):
        ok, out = self.run("ls-remote", "--heads", self.remote, self.branch)
        return ok and bool(out.strip()), ok, out

    def _pull_rebase(self):
        """(ok, message). 충돌이면 rebase --abort 하고 충돌 파일을 알린다."""
        ok, out = self.run("pull", "--rebase", "--autostash", self.remote, self.branch)
        if ok:
            return True, out
        conflicted = []
        if self._rebase_in_progress():
            ok2, files = self.run("diff", "--name-only", "--diff-filter=U")
            conflicted = [f for f in files.splitlines() if f.strip()] if ok2 else []
            self.run("rebase", "--abort")
        if conflicted:
            return False, ("Conflict with the remote in: {0}. Nothing was changed - "
                           "the same shelf file was changed on two PCs.".format(", ".join(conflicted)))
        return False, out

    def pull(self):
        ok, msg = self.check_ready()
        if not ok:
            return False, msg
        exists, reached, out = self._remote_branch_exists()
        if not reached:
            return False, "Cannot reach the remote:\n" + out
        if not exists:
            return True, "Pull: the remote has no '{0}' branch yet - nothing to pull.".format(self.branch)
        ok, out = self._pull_rebase()
        if not ok:
            return False, "Pull failed: " + out
        if "up to date" in out.lower() or "up-to-date" in out.lower():
            return True, "Pull: already up to date."
        return True, "Pull: done."

    def commit_scope(self):
        """profiles/ 를 스테이징 · 커밋. (ok, message, committed: bool)."""
        names = self.changed_profiles()
        ok, out = self.run("add", "-A", "--", SCOPE)
        if not ok:
            return False, out, False
        ok, _ = self.run("diff", "--cached", "--quiet", "--", SCOPE)
        if ok:
            return True, "", False
        title = "Update shelf profiles: " + ", ".join(names) if names else "Update shelf profiles"
        if len(title) > 72:
            title = "Update shelf profiles ({0})".format(len(names))
        ok, out = self.run("commit", "-m", title, "--", SCOPE)
        if not ok:
            low = out.lower()
            if "tell me who you are" in low or "auto-detect email" in low or "user.useconfigonly" in low:
                self.run("reset", "-q", "--", SCOPE)
                return False, IDENTITY_HINT, False
            return False, out, False
        return True, title, True

    def push(self):
        ok, msg = self.check_ready()
        if not ok:
            return False, msg
        ok, title, committed = self.commit_scope()
        if not ok:
            return False, title
        exists, reached, out = self._remote_branch_exists()
        if not reached:
            return False, "Cannot reach the remote:\n" + out + ("\n(Your changes are committed locally.)" if committed else "")
        if exists:
            ahead = self.ahead_count()
            if not committed and ahead == 0:
                return True, "Push: nothing to push."
        for attempt in range(2):
            if exists:
                ok, out = self._pull_rebase()
                if not ok:
                    return False, "Pull before push failed - nothing was pushed. " + out
            ok, out = self.run("push", "-u", self.remote, "HEAD:" + self.branch)
            if ok:
                return True, "Push: done ({0}).".format(title if committed else "earlier local commits")
            if "rejected" not in out and "fetch first" not in out and "non-fast-forward" not in out:
                return False, "Push failed: " + out
            exists = True
        return False, "Push was rejected twice (someone keeps pushing). Try again."
