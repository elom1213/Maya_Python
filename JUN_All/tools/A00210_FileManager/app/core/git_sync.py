# Python Script by Ji Hun Park
# last Update date : 2026-12-13
# A00210_FileManager - git sync (UI/DCC 비의존)
#
# 중앙 데이터 리포(records/thumbs)를 시스템 git 으로 pull/push 한다.
# GitPython 의존 없이 subprocess 로 PATH 의 git 을 호출한다.
# 자격증명은 캐시된 git creds 에 의존한다(별도 입력받지 않음).
#
# 모든 메서드는 (ok: bool, output: str) 을 반환하고, 예외로 죽지 않는다.
#
# v01.45 : 브랜치는 main 하나, 프로파일 데이터는 <repo>/profiles/<data_folder>/ 폴더.
#   - push 는 **이 프로파일 폴더만** 스테이징한다(다른 프로파일 폴더의 미커밋 변경은 섞지 않는다).
#   - pull / push 전에 `pull --rebase --autostash` - 다른 PC 가 다른 폴더를 올렸어도 충돌 없이 이어 붙인다.
#   - 푸시가 거절되면(그 사이 누가 올림) 한 번 더 받고 다시 올린다.
#   - 클론의 현재 브랜치가 설정과 다르면 아무것도 하지 않는다(check_branch) - 옛 프로파일 브랜치 클론 보호.
#
# v01.60 : scope_rel - profiles/<folder> 대신 임의의 저장소 상대 경로만 스테이징(Path Structure 라이브러리 = path_structures).
#   pull --rebase 가 충돌로 멈추면 rebase --abort 로 되돌린다(예전엔 클론이 'rebase 중' 으로 남아 다음 Pull/Push 가 막혔다).
#
# v01.68 : extra_rels - Push 가 데이터 폴더와 함께 shared_profiles/(공유 프로파일)도 올린다.
# v01.67 : remote_status - fetch 후 behind(Pull 필요) / ahead · pending(Push 필요) 계산. 알림 문구 pull_text / push_text.

import os
import subprocess

# Windows 에서 콘솔 창이 깜빡이지 않게 한다.
_NO_WINDOW = 0
if os.name == "nt":
    _NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

GITIGNORE_CONTENT = "# Maya 원본 파일은 이 데이터 리포에 두지 않는다 (안전망)\n*.mb\n*.ma\n__pycache__/\n"


class GitSync:

    PROFILES_DIR = "profiles"

    def __init__(self, store_dir, remote="origin", branch="main", data_folder="", scope_rel="", extra_rels=()):
        self.store_dir = os.path.abspath(store_dir) if store_dir else ""
        self.remote = remote or "origin"
        self.branch = branch or "main"
        self.data_folder = (data_folder or "").strip()
        self.scope_rel = (scope_rel or "").strip().strip("/")
        # 저장소 루트 기준 스테이징 범위(git 경로라 슬래시). scope_rel 이 있으면 그것(v01.60), 아니면 프로파일 데이터 폴더.
        if self.scope_rel:
            self.data_rel = self.scope_rel
        else:
            self.data_rel = "{0}/{1}".format(self.PROFILES_DIR, self.data_folder) if self.data_folder else ""
        # v01.68 : 같이 올릴 저장소 상대 경로(공유 프로파일 shared_profiles). data_rel 이 없으면(전체) 의미 없다.
        self.extra_rels = [r.strip().strip("/") for r in (extra_rels or ()) if r and r.strip().strip("/")]

    def _push_rels(self):
        """Push 가 스테이징하는 범위. [] = 저장소 전체(옛 설정)."""
        if not self.data_rel:
            return []
        return [self.data_rel] + [r for r in self.extra_rels if r != self.data_rel]

    # ---------------------------------------------------------------- run

    def _run(self, *args, timeout=None, no_prompt=False):
        """git 명령 실행 → (ok, output).
        timeout(초) · no_prompt(자격증명 창 · 터미널 질문 없이 실패) 는 백그라운드 원격 확인용 (v01.67)."""
        if not self.store_dir:
            return False, "Store directory is not set."

        env = None
        if no_prompt:
            env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
        try:
            proc = subprocess.run(
                ["git"] + list(args),
                cwd=self.store_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=_NO_WINDOW,
                timeout=timeout,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return False, "git {0} timed out.".format(args[0] if args else "")
        except FileNotFoundError:
            return False, "git not found. Install git and ensure it is on PATH."
        except OSError as exc:
            return False, f"git failed to start: {exc}"

        out = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode == 0, out.strip()

    # -------------------------------------------------------------- state

    def is_repo(self):
        return os.path.isdir(os.path.join(self.store_dir, ".git"))

    def _write_skeleton(self):
        """profiles/<data_folder>/records · thumbs + 루트 .gitignore 기본 구조 생성."""
        if self.scope_rel:
            # 라이브러리 같은 범위 전용 인스턴스는 records/thumbs 를 만들지 않는다(path_structures/records 방지).
            os.makedirs(os.path.join(self.store_dir, *self.scope_rel.split("/")), exist_ok=True)
            return
        base = os.path.join(self.store_dir, *self.data_rel.split("/")) if self.data_rel else self.store_dir
        os.makedirs(os.path.join(base, "records"), exist_ok=True)
        os.makedirs(os.path.join(base, "thumbs"), exist_ok=True)

        gitignore = os.path.join(self.store_dir, ".gitignore")
        if not os.path.isfile(gitignore):
            with open(gitignore, "w", encoding="utf-8") as f:
                f.write(GITIGNORE_CONTENT)

    # ------------------------------------------------------------- public

    def ensure_repo(self, remote_url=""):
        """store_dir 을 git repo 로 준비한다.

        - 이미 repo 면 그대로 둔다.
        - remote_url 이 있고 store_dir 이 비어있으면 clone 시도.
        - 아니면 git init + (remote_url 있으면 remote add) + 스켈레톤 생성.
        """
        if not self.store_dir:
            return False, "Store directory is not set."

        os.makedirs(self.store_dir, exist_ok=True)

        if self.is_repo():
            return True, "Repository already initialized."

        logs = []

        is_empty = not os.listdir(self.store_dir)

        if remote_url and is_empty:
            ok, out = self._run_in_parent_clone(remote_url)
            logs.append(out)
            if ok:
                return True, "\n".join(logs)
            # remote_url 이 있는데 clone 실패 → 로컬 init 으로 '조용히' 폴백하지 않는다.
            # (인증/네트워크/권한 문제를 사용자가 인지하도록. 중앙 리포와 끊긴 빈 repo 생성 방지.)
            logs.append(
                "Clone failed. Check the Remote URL, your network, and git "
                "credentials / repo access. No local repository was created."
            )
            return False, "\n".join([l for l in logs if l])

        ok, out = self._run("init")
        logs.append(out)

        ok, out = self._run("checkout", "-B", self.branch)
        logs.append(out)

        if remote_url:
            self._run("remote", "remove", self.remote)
            ok, out = self._run("remote", "add", self.remote, remote_url)
            logs.append(out)

        self._write_skeleton()

        return True, "\n".join([l for l in logs if l])

    def _run_in_parent_clone(self, remote_url):
        """store_dir 위치로 clone. (빈 폴더 가정)"""
        parent = os.path.dirname(self.store_dir)
        target = os.path.basename(self.store_dir)

        try:
            proc = subprocess.run(
                ["git", "clone", "-b", self.branch, remote_url, target],
                cwd=parent,
                capture_output=True,
                text=True,
                creationflags=_NO_WINDOW,
            )
        except FileNotFoundError:
            return False, "git not found. Install git and ensure it is on PATH."
        except OSError as exc:
            return False, f"git clone failed to start: {exc}"

        out = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode == 0, out.strip()

    # ------------------------------------------------------------ branch

    def current_branch(self):
        ok, out = self._run("rev-parse", "--abbrev-ref", "HEAD")
        return out.strip() if ok else ""

    def check_branch(self):
        """클론의 현재 브랜치가 설정(self.branch)과 같은지. 다르면 (False, 안내문) - pull/push 는 아무것도 안 한다."""
        if not self.is_repo():
            return False, "Not a git repository. Run Init/Clone first."
        cur = self.current_branch()
        if cur != self.branch:
            return False, ("This clone is on branch '{0}', but the profile expects '{1}'. "
                           "Push any old work first, then use 'Switch to {1}'.".format(cur or "?", self.branch))
        return True, ""

    def has_local_changes(self):
        ok, out = self._run("status", "--porcelain")
        return ok and bool(out.strip())

    def switch_branch(self):
        """설정 브랜치로 옮긴다. 미커밋 변경이 있으면 거부(옛 데이터 보호)."""
        if not self.is_repo():
            return False, "Not a git repository."
        if self.has_local_changes():
            return False, ("Uncommitted changes in this clone - push them on the old branch first "
                           "(or move them aside). Nothing was switched.")
        logs = []
        ok, out = self._run("fetch", self.remote)
        logs.append(out)
        ok, out = self._run("checkout", self.branch)
        if not ok:
            ok, out = self._run("checkout", "-b", self.branch, "--track",
                                "{0}/{1}".format(self.remote, self.branch))
        logs.append(out)
        return ok, "\n".join([l for l in logs if l])

    def list_data_folders(self):
        """<repo>/profiles/ 아래 폴더 이름(정렬). Data Folder 콤보용."""
        root = os.path.join(self.store_dir, self.PROFILES_DIR)
        if not self.store_dir or not os.path.isdir(root):
            return []
        return sorted((n for n in os.listdir(root) if os.path.isdir(os.path.join(root, n))), key=str.lower)

    # -------------------------------------------------------- pull / push

    REBASE_ABORTED = ("Pull hit a conflict - the rebase was aborted, nothing was changed. "
                      "Resolve it in git, then try again.")

    def _rebase_in_progress(self):
        git_dir = os.path.join(self.store_dir, ".git")
        return (os.path.isdir(os.path.join(git_dir, "rebase-merge"))
                or os.path.isdir(os.path.join(git_dir, "rebase-apply")))

    def _pull_rebase(self):
        """pull --rebase --autostash. 충돌로 멈추면 rebase --abort 로 되돌리고 (False, 안내) (v01.60)."""
        ok, out = self._run("pull", "--rebase", "--autostash", self.remote, self.branch)
        if not ok and self._rebase_in_progress():
            _ok, out_abort = self._run("rebase", "--abort")
            out = "\n".join([l for l in (out, out_abort, self.REBASE_ABORTED) if l])
        return ok, out

    def pull(self):
        if not self.is_repo():
            return False, "Not a git repository. Run Init/Clone first."
        ok, msg = self.check_branch()
        if not ok:
            return False, msg
        return self._pull_rebase()

    def push(self, message):
        """이 프로파일 폴더만 커밋 -> 받아서 이어 붙이기 -> 푸시(거절되면 한 번 더)."""
        if not self.is_repo():
            return False, "Not a git repository. Run Init/Clone first."
        ok, msg = self.check_branch()
        if not ok:
            return False, msg

        logs = []
        # data_folder 가 없으면(옛 설정) 예전처럼 전체. 있으면 내 폴더만.
        rels = self._push_rels()
        # 아직 없는 경로를 pathspec 으로 주면 git add 가 실패한다(공유 프로파일을 한 번도 안 만든 저장소).
        rels = [r for r in rels if r == self.data_rel or os.path.exists(os.path.join(self.store_dir, *r.split("/")))]
        add_args = ["add", "-A", "--"] + rels if rels else ["add", "-A"]
        ok, out = self._run(*add_args)
        logs.append(out)

        nothing_staged, _ = self._run("diff", "--cached", "--quiet")     # 바뀐 게 없으면 종료 코드 0
        if nothing_staged:
            logs.append("No changes to commit in {0}. Pushing anyway.".format(", ".join(rels) or "the repository"))
        else:
            ok_commit, out_commit = self._run("commit", "-m", message)
            logs.append(out_commit)
            if not ok_commit:
                return False, "\n".join([l for l in logs if l])

        ok_push = False
        for _attempt in range(2):
            ok_pull, out_pull = self._pull_rebase()
            logs.append(out_pull)
            # 원격에 아직 브랜치가 없으면(첫 푸시) 받기 실패는 무시하고 올린다.
            if not ok_pull and "couldn't find remote ref" not in out_pull.lower():
                return False, "\n".join([l for l in logs if l])
            ok_push, out_push = self._run("push", self.remote, self.branch)
            logs.append(out_push)
            if ok_push:
                break
            low = out_push.lower()
            if not ("rejected" in low or "non-fast-forward" in low or "fetch first" in low):
                break
            logs.append("Push was rejected (someone pushed meanwhile) - pulling again and retrying.")

        return ok_push, "\n".join([l for l in logs if l])

    def status(self):
        if not self.is_repo():
            return False, "Not a git repository."
        return self._run("status", "-s", "-b")

    # ------------------------------------------------ Pull / Push 알림 (v01.67)

    FETCH_TIMEOUT = 30

    def pending_files(self):
        """Push 하면 올라갈 미커밋 파일 - push 가 스테이징하는 범위(data_rel)만. 저장소 상대 경로(슬래시)."""
        args = ["-c", "core.quotepath=false", "status", "--porcelain", "-uall"]
        rels = self._push_rels()
        if rels:
            args += ["--"] + rels
        ok, out = self._run(*args)
        if not ok:
            return []
        files = []
        for line in out.splitlines():
            if len(line) < 4:
                continue
            path = line[3:]
            if " -> " in path:                       # 이름 바꾸기 = "옛 -> 새"
                path = path.split(" -> ", 1)[1]
            files.append(path.strip().strip('"'))
        return sorted(files)

    def _upstream_ref(self):
        """원격 추적 ref(origin/main). fetch 한 적이 없어 없으면 ''."""
        ref = "{0}/{1}".format(self.remote, self.branch)
        ok, _out = self._run("rev-parse", "--verify", "-q", "refs/remotes/" + ref)
        return ref if ok else ""

    def _count(self, rng):
        ok, out = self._run("rev-list", "--count", rng)
        out = out.strip()
        return int(out) if ok and out.isdigit() else 0

    def remote_status(self, fetch=True):
        """원격과 비교한 상태 - Pull / Push 알림용. 작업 트리 · 브랜치는 건드리지 않는다(fetch 는 원격 추적 ref 만 바꾼다).

        {"behind": 원격에만 있는 커밋 수(Pull 필요), "incoming": 그 커밋들이 바꾼 파일,
         "ahead": 아직 안 올라간 내 커밋 수, "pending": 커밋 안 된 내 폴더 파일(Push 필요),
         "fetched": 이번에 원격을 확인했는지, "error": 실패 이유(영어, '' = 정상)}
        Pull 은 브랜치 전체를 받으므로 behind 는 저장소 전체, Push 는 내 폴더만 올리므로 pending 은 data_rel 만."""
        st = {"behind": 0, "incoming": [], "ahead": 0, "pending": [], "fetched": False, "error": ""}
        if not self.store_dir or not self.is_repo():
            st["error"] = "Not a git repository."
            return st
        cur = self.current_branch()
        if cur != self.branch:
            st["error"] = "This clone is on branch '{0}', not '{1}'.".format(cur or "?", self.branch)
            return st
        st["pending"] = self.pending_files()
        if fetch:
            ok, out = self._run("fetch", "-q", self.remote, self.branch,
                                timeout=self.FETCH_TIMEOUT, no_prompt=True)
            if ok:
                st["fetched"] = True
            else:
                lines = [l for l in out.splitlines() if l.strip()]
                st["error"] = "Could not check GitHub: {0}".format(lines[-1] if lines else "fetch failed")
        up = self._upstream_ref()
        if not up:
            return st
        st["behind"] = self._count("HEAD.." + up)
        st["ahead"] = self._count(up + "..HEAD")
        if st["behind"]:
            # 세 점 = 갈라진 뒤 원격 쪽에서만 바뀐 것
            _ok, out = self._run("-c", "core.quotepath=false", "diff", "--name-only", "HEAD..." + up)
            st["incoming"] = [f.strip() for f in out.splitlines() if f.strip()]
        return st


    def list_branches(self):
        """로컬 + 원격추적 브랜치의 짧은 이름 목록을 반환. (ok, names).

        네트워크 fetch 없이 로컬 ref 만 읽는다(이미 clone/fetch 된 origin/* 포함).
        예: 로컬 'master' + 원격 'origin/master' → ['master'] 로 합쳐 중복 제거.
        """
        if not self.is_repo():
            return False, []

        names = []

        ok, out = self._run("branch", "--format=%(refname:short)")
        if ok:
            names += [ln.strip() for ln in out.splitlines() if ln.strip()]

        ok_r, out_r = self._run("branch", "-r", "--format=%(refname:short)")
        if ok_r:
            for ln in out_r.splitlines():
                ln = ln.strip()
                # remote/branch 형태(슬래시 포함)만. 'origin'(= origin/HEAD 심볼릭의
                # short)·'origin/HEAD -> ...' 류는 제외.
                if not ln or "->" in ln or "/" not in ln:
                    continue
                short = ln.split("/", 1)[1]     # 'origin/master' → 'master'
                if short and short != "HEAD":
                    names.append(short)

        # 순서 보존 중복 제거 후 정렬.
        seen = set()
        uniq = []
        for n in names:
            if n not in seen:
                seen.add(n)
                uniq.append(n)
        return True, sorted(uniq)


def summarize_paths(files, limit=4):
    """파일 목록 → 'profiles/JUN 2, path_structures 1' (폴더별 개수). profiles/<x> 는 두 단계, 나머지는 첫 단계."""
    counts = {}
    order = []
    for f in files:
        parts = f.split("/")
        if parts[0] == GitSync.PROFILES_DIR and len(parts) > 2:
            key = "/".join(parts[:2])
        elif len(parts) > 1:
            key = parts[0]
        else:
            key = "(root)"
        if key not in counts:
            order.append(key)
            counts[key] = 0
        counts[key] += 1
    order.sort(key=lambda k: (-counts[k], k.lower()))
    text = ", ".join("{0} {1}".format(k, counts[k]) for k in order[:limit])
    if len(order) > limit:
        text += ", +{0} more".format(len(order) - limit)
    return text


def _plural(n, word):
    return "{0} {1}{2}".format(n, word, "" if n == 1 else "s")


def sync_hint(st):
    """'pull' / 'push' / '' - 알림 줄이 고르는 종류. 둘 다면 Pull 먼저(받고 나서 올린다)."""
    if not st:
        return ""
    if st.get("behind"):
        return "pull"
    if st.get("pending") or st.get("ahead"):
        return "push"
    return ""


def pull_text(st):
    """Pull 알림 문구 (영어)."""
    n = st.get("behind", 0)
    what = summarize_paths(st.get("incoming", []))
    return "New on GitHub: {0}{1} - Pull to get the latest.".format(
        _plural(n, "commit"), " ({0})".format(what) if what else "")


def push_text(st):
    """Push 알림 문구 (영어)."""
    bits = []
    if st.get("pending"):
        bits.append(_plural(len(st["pending"]), "changed file"))
    if st.get("ahead"):
        bits.append(_plural(st["ahead"], "commit"))
    return "Not on GitHub yet: {0} - Push to back them up.".format(" + ".join(bits))
