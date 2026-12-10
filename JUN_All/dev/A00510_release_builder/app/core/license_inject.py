# -*- coding: utf-8 -*-
# license_inject.py - 릴리즈 산출물에 라이선스 장치를 넣는 순수 텍스트 변환 (Qt · maya 비의존)
#
# 계획서 docs/plans/JUN_License_C_Rollout_plan.md 4장 · 7-2.
#   inject_guard(text, tool_name) : 진입 함수(run/main) 본문 첫 줄에 guard 블록을 넣는다
#   set_enforce(text, enforce)    : 복사된 jun_license.py 의 ENFORCE 를 True 로
#   LICENSE_TEXT                  : V02 LICENSE 문구 (계획서 9장 승인본)
#
# 주입은 원본(dev)이 아니라 릴리즈로 복사된 파일에만 한다. 관찰 모드에서는 guard 가 항상 True 라
# 차단되지 않지만, 넣는 코드는 반드시 문법적으로 유효해야 한다(시험에서 compile 로 확인).

import re

GUARD_MARKER = "# --- JUN license guard"
_ENTRY_RE = re.compile(r"def\s+(run|main)\s*\(")


def _newline(text):
    return "\r\n" if "\r\n" in text else "\n"


def _entry_index(lines):
    """첫 run()/main() 의 (줄 index, 이름). run 을 우선한다. 없으면 (None, None)."""
    run_idx = main_idx = None
    for i, ln in enumerate(lines):
        m = _ENTRY_RE.match(ln.lstrip())
        if not m:
            continue
        if m.group(1) == "run" and run_idx is None:
            run_idx = i
        elif m.group(1) == "main" and main_idx is None:
            main_idx = i
    if run_idx is not None:
        return run_idx, "run"
    if main_idx is not None:
        return main_idx, "main"
    return None, None


def _signature_end(lines, def_idx):
    """def 가 여러 줄이어도 시그니처가 끝나는(':' 로 끝나는) 줄 index."""
    for i in range(def_idx, len(lines)):
        if lines[i].rstrip().endswith(":"):
            return i
    return def_idx


def _after_docstring(lines, start):
    """start = 본문 첫 줄 후보. 도크스트링이면 그 끝 다음 index(보존), 아니면 start."""
    i = start
    while i < len(lines) and lines[i].strip() == "":
        i += 1
    if i >= len(lines):
        return start
    m = re.match(r'[rRbBuU]*("""|\'\'\')', lines[i].strip())
    if not m:
        return start
    q = m.group(1)
    rest = lines[i].strip()[m.end():]
    if q in rest:                       # 한 줄짜리 도크스트링
        return i + 1
    for j in range(i + 1, len(lines)):
        if q in lines[j]:
            return j + 1
    return start                        # 닫힘을 못 찾으면 건드리지 않는다


def _guard_block(tool_name, indent, fail_closed):
    """주입할 줄 목록.

    fail_closed=False (관찰 빌드) : 검사 모듈을 못 불러도 툴은 열린다 - 관찰 모드는 절대 막지 않는다.
    fail_closed=True  (집행 빌드) : 검사를 못 돌리면 막는다. 안 그러면 Framework/license 폴더를
                                    지우는 것만으로 import 가 실패해 검사를 건너뛴다.
    """
    if not fail_closed:
        return [
            indent + "# --- JUN license guard (release, auto-injected) ---",
            indent + "try:",
            indent + "    from Framework.license import jun_license as _jun_lic",
            indent + '    if not _jun_lic.guard("' + tool_name + '"):',
            indent + "        return",
            indent + "except Exception:",
            indent + "    pass",
            indent + "# --- end JUN license guard ---",
        ]
    return [
        indent + "# --- JUN license guard (release, auto-injected, enforce) ---",
        indent + "try:",
        indent + "    from Framework.license import jun_license as _jun_lic",
        indent + '    _jun_ok = _jun_lic.guard("' + tool_name + '", enforce=True)',
        indent + "except Exception as _jun_exc:",
        indent + "    _jun_ok = False",
        indent + '    print("[JUN License] License check could not run: {0}. "',
        indent + '          "This tool is not licensed on this computer.".format(_jun_exc))',
        indent + "if _jun_ok is not True:",
        indent + "    return",
        indent + "# --- end JUN license guard ---",
    ]


def inject_guard(text, tool_name, indent="    ", fail_closed=False):
    """진입 함수 본문 첫 줄에 guard 블록을 넣는다.
    이미 마커가 있으면 그대로. 진입 함수를 못 찾으면 None(호출 쪽이 경고).
    fail_closed 는 _guard_block 참고 (집행 빌드에서 True)."""
    if GUARD_MARKER in text:
        return text
    nl = _newline(text)
    lines = text.split(nl)
    def_idx, _name = _entry_index(lines)
    if def_idx is None:
        return None
    insert_at = _after_docstring(lines, _signature_end(lines, def_idx) + 1)
    lines[insert_at:insert_at] = _guard_block(tool_name, indent, fail_closed)
    return nl.join(lines)


def set_enforce(text, enforce):
    """복사된 Framework/license/jun_license.py 의 ENFORCE 를 바꾼다. enforce=False 면 그대로."""
    if not enforce:
        return text
    return re.sub(r"(?m)^ENFORCE\s*=\s*False\b", "ENFORCE = True", text, count=1)


LICENSE_TEXT = """JUN Maya Tools - Software License Agreement
Copyright (c) 2026 Ji Hun Park (elom1213). All rights reserved.

1. Grant. The developer grants you a personal, non-exclusive, non-transferable,
   revocable license to use these tools on the authorized computer(s) for the
   licensed period only. This is a license to use, NOT a sale.

2. License file. Use requires a valid signed license file (*.jlic) issued by the
   developer. Each license is bound to a machine and an expiry date and may be
   limited to specific tools.

3. Restrictions. You may not copy, redistribute, sublicense, rent, sell, publish,
   or share the software or your license file; remove or disable the license
   check; or reverse engineer the software, except where such a restriction is
   prohibited by law.

4. Remote suspension. The software verifies its license periodically, including
   online. The developer may revoke a license or stop issuing renewals at any
   time, after which the software will stop working. Continued internet access
   may be required for verification.

5. Term and expiry. The license ends on its expiry date (default 90 days),
   subject to a short grace period, or earlier upon revocation.

6. No warranty. The software is provided "AS IS", without warranty of any kind.
   The developer is not liable for any damages arising from its use.

7. Contact. For a license, renewal, or questions: junny.park1213@gmail.com.
"""
