# -*- coding: utf-8 -*-
# release_builder.py - 릴리즈 복사 로직 (Qt 비의존)
#
# 이 파일 경로:
#   JUN_All/dev/A00510_release_builder/app/core/release_builder.py
# parents[4] == JUN_All  (core -> app -> A00510_release_builder -> dev -> JUN_All)

import shutil
from pathlib import Path

from . import license_inject

# 기존 dev/build_release.py 의 IGNORE_DIRS 와 동일
IGNORE_PATTERNS = [
    "__pycache__",
    "*.pyc",
    "dev",
    ".git",
    ".vs",
]

# guard 를 넣을 진입 파일 후보 (앞에 있을수록 먼저). run()/main() 이 있는 첫 파일에 넣는다.
ENTRY_CANDIDATES = ["launcher.py", "launch.py"]

# guard 를 넣지 않는 툴. 라이선스 검사기는 라이선스가 없는 사람이 Machine ID 를 보고 발급을
# 요청하는 창이라, 막히면 라이선스를 받을 길이 없어진다.
NO_GUARD_TOOLS = ("B00000_License_Checker",)

# 툴 폴더 맨 위에서만 빼는 것 (이름 · 글롭). 개발 PC 의 개인 데이터가 릴리즈에 실리지 않게.
#   A00240_PathTool/data  = 사용자 프로파일(개발자 PC 의 경로 · 프로젝트 폴더 이름). 없으면 툴이
#                           첫 실행 때 빈 Default 프로파일을 만든다 (prefs._ensure_setup).
#   A00240_PathTool/*.lnk = 개발 PC 절대 경로를 담은 바로가기 (다른 PC 에서는 깨진다).
TOOL_TOP_EXCLUDES = {
    "A00240_PathTool": ("data", "*.lnk"),
}


def _tool_ignore(src, tool_name):
    """copytree 의 ignore. 공통 패턴은 모든 깊이에서, TOOL_TOP_EXCLUDES 는 툴 폴더 맨 위에서만."""
    common = shutil.ignore_patterns(*IGNORE_PATTERNS)
    top = shutil.ignore_patterns(*TOOL_TOP_EXCLUDES.get(tool_name, ()))
    src = Path(src).resolve()

    def ignore(folder, names):
        out = set(common(folder, names))
        if Path(folder).resolve() == src:
            out |= set(top(folder, names))
        return out

    return ignore


class ReleaseBuilder:

    def __init__(self):

        # __file__ 기준으로 JUN_All 루트를 자동 산출 (하드코딩 G: 경로 제거)
        self.dev_root = Path(__file__).resolve().parents[4]   # JUN_All
        self.tools_root = self.dev_root / "tools"
        self.framework_root = self.dev_root / "Framework"
        self.docs_root = self.dev_root / "docs"

    def list_tools(self):
        # tools/ 하위 디렉터리 이름 목록 (__pycache__ 등 제외)
        if not self.tools_root.is_dir():
            return []

        return sorted(
            p.name
            for p in self.tools_root.iterdir()
            if p.is_dir() and not p.name.startswith("__")
        )

    def _match_docs(self, tool_name):
        # 툴 번호 접두사(예: "A00110")로 시작하는 docs/*.md 전부 반환
        if not self.docs_root.is_dir():
            return []

        prefix = tool_name.split("_")[0]

        return sorted(self.docs_root.glob(f"{prefix}*.md"))

    def _inject_guard(self, dst, tool_name, log, fail_closed=False):
        """릴리즈로 복사된 진입 파일(run/main)에 guard 블록을 넣는다.
        fail_closed=True (집행 빌드) 면 검사를 못 돌릴 때도 막는 블록을 넣는다."""
        if tool_name in NO_GUARD_TOOLS:
            log(f"[guard] skipped for {tool_name} (must open without a license)")
            return False
        for cand in ENTRY_CANDIDATES:
            entry = dst / cand
            if not entry.is_file():
                continue
            text = entry.read_text(encoding="utf-8")
            out = license_inject.inject_guard(text, tool_name, fail_closed=fail_closed)
            if out is None:                       # 이 파일엔 run/main 이 없다 - 다음 후보
                continue
            if out != text:
                entry.write_text(out, encoding="utf-8")
                log(f"[guard] {cand} <- guard(\"{tool_name}\")")
            else:
                log(f"[guard] {cand} already has guard")
            return True
        log(f"[guard] WARNING no run()/main() entry found for {tool_name}")
        return False

    def release(self, tool_names, dest_parent, include_framework=True,
                include_docs=True, inject_guard=True, enforce_license=False,
                license_text=None, log=print):

        results = []

        dest_parent = Path(dest_parent)

        for name in tool_names:

            src = self.tools_root / name
            dst = dest_parent / name

            if not src.is_dir():
                log(f"[skip] not found: {src}")
                continue

            # 기존 릴리즈 선삭제
            if dst.exists():
                shutil.rmtree(dst)

            # 툴 폴더 복사
            shutil.copytree(
                src,
                dst,
                ignore=_tool_ignore(src, name),
            )

            # Framework 동봉
            if include_framework:
                shutil.copytree(
                    self.framework_root,
                    dst / "Framework",
                    ignore=shutil.ignore_patterns(*IGNORE_PATTERNS),
                )

                # enforce 모드면 복사된 Framework 의 ENFORCE 만 True 로 (dev 원본은 불변)
                if enforce_license:
                    jl = dst / "Framework" / "license" / "jun_license.py"
                    if jl.is_file():
                        jl.write_text(
                            license_inject.set_enforce(jl.read_text(encoding="utf-8"), True),
                            encoding="utf-8")
                        log(f"[enforce] {name}: ENFORCE = True")

            # 진입 파일에 라이선스 guard 주입 (관찰 모드면 로그만, 차단 안 함 / 집행이면 fail-closed)
            if inject_guard:
                self._inject_guard(dst, name, log, fail_closed=bool(enforce_license))

            # 안내 문서 동봉 (툴 폴더 안 docs/ 서브폴더)
            if include_docs:
                docs = self._match_docs(name)

                if docs:
                    docs_dst = dst / "docs"
                    docs_dst.mkdir(parents=True, exist_ok=True)

                    for md in docs:
                        shutil.copy2(md, docs_dst / md.name)
                        log(f"[doc] {md.name}")
                else:
                    log(f"[doc] none for {name}")

            log(f"[ok] {dst}")
            results.append(str(dst))

        # 릴리즈 루트의 LICENSE (요청 시). license_text=True 면 기본 문구 사용.
        if license_text:
            text = license_inject.LICENSE_TEXT if license_text is True else str(license_text)
            (dest_parent / "LICENSE").write_text(text, encoding="utf-8")
            log(f"[license] {dest_parent / 'LICENSE'}")

        return results
