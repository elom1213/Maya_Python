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
# 집행 빌드 블록 (fail_closed) - 검사를 못 돌리면 막는다
# ----------------------------------------------------------------------

src = 'def run():\n    "doc"\n    return "opened"\n'
fc = LI.inject_guard(src, "T", fail_closed=True)
check("fail_closed: has marker & enforce=True", LI.GUARD_MARKER in fc and 'guard("T", enforce=True)' in fc)
check("fail_closed: no bare pass", "    pass" not in fc)
check("fail_closed: idempotent", LI.inject_guard(fc, "T", fail_closed=True) == fc)
check("observe block unchanged (still fail-open)",
      "except Exception:" in LI.inject_guard(src, "T") and "_jun_ok" not in LI.inject_guard(src, "T"))


def run_injected(code, guard_impl):
    """주입된 run() 을 가짜 Framework.license 로 돌려 본다. guard_impl=None 이면 모듈이 없는 상황."""
    import types
    saved = {k: sys.modules.get(k) for k in ("Framework", "Framework.license", "Framework.license.jun_license")}
    try:
        for k in saved:
            sys.modules.pop(k, None)
        if guard_impl is None:
            sys.modules["Framework"] = types.ModuleType("Framework")        # license 서브모듈 없음
        else:
            fw = types.ModuleType("Framework"); fw.__path__ = []
            lic = types.ModuleType("Framework.license"); lic.__path__ = []
            jl = types.ModuleType("Framework.license.jun_license")
            jl.guard = guard_impl
            lic.jun_license = jl; fw.license = lic
            sys.modules.update({"Framework": fw, "Framework.license": lic,
                                "Framework.license.jun_license": jl})
        ns = {}
        exec(compile(code, "<inj>", "exec"), ns)
        return ns["run"]()
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def boom(*a, **k):
    raise RuntimeError("x")


ob = LI.inject_guard(src, "T")
check("fail_closed: guard True -> opens", run_injected(fc, lambda *a, **k: True) == "opened")
check("fail_closed: guard False -> blocked", run_injected(fc, lambda *a, **k: False) is None)
check("fail_closed: guard raises -> blocked", run_injected(fc, boom) is None)
check("fail_closed: license module missing -> blocked", run_injected(fc, None) is None)
check("fail_closed: guard returns None -> blocked", run_injected(fc, lambda *a, **k: None) is None)
check("observe: license module missing -> opens", run_injected(ob, None) == "opened")
check("LICENSE has a contact (no placeholder)", "<CONTACT" not in LI.LICENSE_TEXT and "@" in LI.LICENSE_TEXT)


# ----------------------------------------------------------------------
# release() 최소 동작 (A00050 + 검사기, enforce + LICENSE)
# ----------------------------------------------------------------------

tmp = tempfile.mkdtemp(prefix="rb_rel_")
logs = []
RB.ReleaseBuilder().release(
    ["A00050_uvTool", "B00000_License_Checker"], tmp, include_docs=False,
    inject_guard=True, enforce_license=True, license_text=True, log=logs.append)

entry = os.path.join(tmp, "A00050_uvTool", "launcher.py")
check("release: entry exists", os.path.isfile(entry))
if os.path.isfile(entry):
    etext = open(entry, encoding="utf-8").read()
    check("release: entry has enforce guard", 'guard("A00050_uvTool", enforce=True)' in etext)
    check("release: enforce build is fail-closed", "_jun_ok is not True" in etext)
    try:
        compile(etext, entry, "exec"); ok = True
    except SyntaxError:
        ok = False
    check("release: entry compiles", ok)

# 검사기는 라이선스 없이 열려야 한다 (Machine ID 를 보는 창)
chk = os.path.join(tmp, "B00000_License_Checker", "launch.py")
check("release: checker has NO guard", os.path.isfile(chk) and LI.GUARD_MARKER not in open(chk, encoding="utf-8").read())

for t in ("A00050_uvTool", "B00000_License_Checker"):
    rel_jl = os.path.join(tmp, t, "Framework", "license", "jun_license.py")
    check("release: {0} Framework/license bundled".format(t), os.path.isfile(rel_jl))
    if os.path.isfile(rel_jl):
        check("release: {0} ENFORCE flipped in bundle".format(t),
              "ENFORCE = True" in open(rel_jl, encoding="utf-8").read())

lic = os.path.join(tmp, "LICENSE")
check("release: LICENSE written", os.path.isfile(lic) and "Software License Agreement" in open(lic, encoding="utf-8").read())

# 개인 데이터 제외 (TOOL_TOP_EXCLUDES) - PathTool 의 프로파일 폴더 · 바로가기는 릴리즈에 싣지 않는다
tmp2 = tempfile.mkdtemp(prefix="rb_rel_")
RB.ReleaseBuilder().release(["A00240_PathTool"], tmp2, include_docs=False, log=lambda m: None)
pt = os.path.join(tmp2, "A00240_PathTool")
check("release: PathTool copied", os.path.isfile(os.path.join(pt, "launch.py")))
check("release: PathTool data/ not shipped", not os.path.exists(os.path.join(pt, "data")))
check("release: PathTool *.lnk not shipped", not [f for f in os.listdir(pt) if f.lower().endswith(".lnk")])
check("release: exclude is top-level only (Framework kept whole)",
      os.path.isdir(os.path.join(pt, "Framework", "license")) and os.path.isdir(os.path.join(pt, "app", "core")))

# 원본(dev) 은 그대로여야 한다
check("dev jun_license untouched (still False)", "ENFORCE = False" in open(jl_path, encoding="utf-8").read())


# ----------------------------------------------------------------------
print("\n{0} passed, {1} failed".format(len(PASSED), len(FAILED)))
if FAILED:
    print("FAILED:", ", ".join(FAILED))
    sys.exit(1)
