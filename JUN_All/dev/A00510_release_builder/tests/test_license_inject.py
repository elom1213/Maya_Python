# -*- coding: utf-8 -*-
# 릴리즈 빌더의 라이선스 주입 시험 (python, 마야 불필요)
#
#   python dev/A00510_release_builder/tests/test_license_inject.py
#
# 실제 6개 툴의 진입 파일에 guard 를 넣어 compile 로 문법을 확인하고,
# 멱등성 · ENFORCE 치환 · release() 최소 동작을 본다.
# 계획서 docs/plans/JUN_License_C_Rollout_plan.md 10장(빌더).

import os
import sys
import tempfile

_TOOL_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
_JUN_ALL = os.path.abspath(os.path.join(_TOOL_ROOT, "..", ".."))
for p in (_TOOL_ROOT, _JUN_ALL):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.core import license_inject as LI
from app.core import release_builder as RB

PASSED, FAILED = [], []


def check(name, cond, detail=""):
    (PASSED if cond else FAILED).append(name)
    print("[{0}] {1}{2}".format("OK" if cond else "FAIL", name, "  " + str(detail) if detail and not cond else ""))


TOOLS = ["A00050_uvTool", "A00240_PathTool", "A00290_BSTool",
         "A00330_NamingTool", "A00470_MaterialTool", "B00000_License_Checker"]
TOOLS_DIR = os.path.join(_JUN_ALL, "tools")


def find_entry(tool):
    for cand in RB.ENTRY_CANDIDATES:
        path = os.path.join(TOOLS_DIR, tool, cand)
        if os.path.isfile(path):
            text = open(path, encoding="utf-8").read()
            if LI.inject_guard(text, tool) is not None:
                return path, cand, text
    return None, None, None


# ----------------------------------------------------------------------
# 실제 진입 파일마다: 주입 -> compile -> 마커/이름 -> 멱등
# ----------------------------------------------------------------------

for tool in TOOLS:
    path, cand, text = find_entry(tool)
    check("{0}: entry found".format(tool), path is not None, "no run()/main()")
    if path is None:
        continue
    out = LI.inject_guard(text, tool)
    try:
        compile(out, path, "exec")
        compiles = True
    except SyntaxError as e:
        compiles = False
        print("   syntax:", e)
    check("{0}: injected ({1}) compiles".format(tool, cand), compiles)
    check("{0}: has marker".format(tool), LI.GUARD_MARKER in out)
    check("{0}: calls guard with tool name".format(tool), 'guard("{0}")'.format(tool) in out)
    # 도크스트링 보존(있던 툴은 삼중따옴표가 그대로)
    check("{0}: idempotent".format(tool), LI.inject_guard(out, tool) == out)


# 진입 함수 없는 텍스트 -> None
check("no entry -> None", LI.inject_guard("x = 1\n", "A00000") is None)

# 멀티라인 시그니처 + 한 줄 도크스트링
multi = 'def run(\n    a=1,\n    b=2):\n    "doc"\n    return a\n'
mi = LI.inject_guard(multi, "T")
try:
    compile(mi, "<m>", "exec")
    mok = LI.GUARD_MARKER in mi and '"doc"' in mi
except Exception as e:
    mok = False
    print("   ", e)
check("multiline sig: compiles & keeps docstring", mok)


# ----------------------------------------------------------------------
# set_enforce
# ----------------------------------------------------------------------

jl_path = os.path.join(_JUN_ALL, "Framework", "license", "jun_license.py")
jl_text = open(jl_path, encoding="utf-8").read()
check("real jun_license has ENFORCE = False", "ENFORCE = False" in jl_text)
check("set_enforce(False) no-op", LI.set_enforce(jl_text, False) == jl_text)
enf = LI.set_enforce(jl_text, True)
check("set_enforce(True) flips once", "ENFORCE = True" in enf and "ENFORCE = False" not in enf)
try:
    compile(enf, jl_path, "exec")
    ec = True
except SyntaxError:
    ec = False
check("enforced jun_license still compiles", ec)


# ----------------------------------------------------------------------
# release() 최소 동작 (B00000 하나, enforce + LICENSE)
# ----------------------------------------------------------------------

tmp = tempfile.mkdtemp(prefix="rb_rel_")
logs = []
RB.ReleaseBuilder().release(
    ["B00000_License_Checker"], tmp, include_docs=False,
    inject_guard=True, enforce_license=True, license_text=True, log=logs.append)

entry = os.path.join(tmp, "B00000_License_Checker", "launch.py")
check("release: entry exists", os.path.isfile(entry))
if os.path.isfile(entry):
    etext = open(entry, encoding="utf-8").read()
    check("release: entry has guard", 'guard("B00000_License_Checker")' in etext)
    try:
        compile(etext, entry, "exec"); ok = True
    except SyntaxError:
        ok = False
    check("release: entry compiles", ok)

rel_jl = os.path.join(tmp, "B00000_License_Checker", "Framework", "license", "jun_license.py")
check("release: Framework/license bundled", os.path.isfile(rel_jl))
if os.path.isfile(rel_jl):
    check("release: ENFORCE flipped in bundle", "ENFORCE = True" in open(rel_jl, encoding="utf-8").read())

lic = os.path.join(tmp, "LICENSE")
check("release: LICENSE written", os.path.isfile(lic) and "Software License Agreement" in open(lic, encoding="utf-8").read())

# 원본(dev) 은 그대로여야 한다
check("dev jun_license untouched (still False)", "ENFORCE = False" in open(jl_path, encoding="utf-8").read())


# ----------------------------------------------------------------------
print("\n{0} passed, {1} failed".format(len(PASSED), len(FAILED)))
if FAILED:
    print("FAILED:", ", ".join(FAILED))
    sys.exit(1)
