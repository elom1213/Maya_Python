# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-14
# A00240_PathTool - "Copy Folders" 탭(v01.44 전 이름 "Copy Names") 로직 (v01.41, UI 비의존)
#
# 체크한 폴더들의 **이름만** 가져와 목적지에 **빈 폴더**로 만든다. 이름은 그대로 쓰지 않고
# A00330_NamingTool 의 Quick Rename 과 같은 규칙으로 바꿀 수 있다. 적용 순서는 늘 같다:
#
#   1) Replace : Search 글자를 Replace 로 전부 바꾼다(글자 그대로, 대소문자 옵션)  - A00330 replace_in_name
#   2) Trim    : 앞에서 n 글자, 뒤에서 n 글자를 지운다                           - A00330 -1 Front / -1 Rear
#   3) Insert  : Position 자리에 Text 를 넣는다                                    - A00330 insert_ops
#
#   Insert 를 마지막에 두는 이유 - 넣은 글자가 Trim 에 잘리거나 Replace 에 바뀌지 않게.
#
# ── Position 규칙 (A00330 insert_ops 와 같다) ────────────────────────────────
#
#       name = "arm_jnt",  text = "X"
#        0 -> "Xarm_jnt"      (맨 앞)          -1 -> "arm_jntX"      (맨 끝)
#        3 -> "armX_jnt"      (앞 3 글자 뒤)    -4 -> "arm_Xjnt"      (뒤 3 글자 앞)
#   이름보다 먼 자리는 끝(앞)에 붙인다 - 길이가 제각각인 여러 이름에 한 번에 쓰므로 막지 않는다.
#
# ── 구조 ────────────────────────────────────────────────────────────────────
#
#   flat (기본)      : 체크한 폴더마다  <목적지>\<새 이름>
#   keep_hierarchy  : 체크한 폴더들 사이의 위치 관계를 유지한다. 기준은 체크한 폴더들 **부모의 공통 조상** -
#                     맨 위 폴더들은 목적지 바로 아래, 그 안에 체크한 폴더는 (이름이 바뀐) 위 폴더 아래.
#                     사이에 낀 체크 안 한 폴더는 **원래 이름 그대로** 만든다(이름 규칙은 체크한 폴더에만).
#   source (v01.44) : **원본과 같은 구조** - 기준이 트리 루트(root). 체크한 폴더마다  <목적지>\<루트 아래 상대 경로>.
#                     무엇을 체크했는지에 따라 기준이 바뀌지 않는다(keep_hierarchy 는 체크한 것들의 공통 조상이 기준).
#                     루트 자체를 체크하면 그 행은 목적지 폴더 자신이다. 같은 이름(Animation x3)이 겹치지 않는다.
#
# 폴더만 만든다 - 파일은 복사하지 않는다. 이미 있는 폴더는 건드리지 않고 "exists" 로 건너뛴다.

import os
import re

READY = "ready"
EXISTS = "exists"
DUPLICATE = "duplicate"
INVALID = "invalid name"
EMPTY = "empty name"
NO_DEST = "no destination"

#: 구조 모드 (v01.44)
FLAT = "flat"
HIERARCHY = "hierarchy"
SOURCE = "source"
BAD_DEST = "bad destination"

#: Windows 폴더 이름에 쓸 수 없는 글자
_BAD_CHARS = set('<>:"/\\|?*')
#: Windows 예약 이름 (확장자가 붙어도 안 된다: "CON.txt")
_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {
    "LPT%d" % i for i in range(1, 10)}


# ================================================================
# 이름 규칙 (순수 문자열)
# ================================================================

def default_rules():
    """규칙 dict 의 기본값 - 아무것도 바꾸지 않는다."""
    return {
        "search": "", "replace": "", "case_sensitive": True,
        "trim_front": 0, "trim_rear": 0,
        "insert_text": "", "insert_pos": 0,
    }


def replace_text(name, search, replace, case_sensitive=True):
    """name 안의 search 를 replace 로 모두 바꾼다. replace 는 글자 그대로(정규식 기호 해석 없음)."""
    if not search:
        return name
    if case_sensitive:
        return name.replace(search, replace)
    return re.sub(re.escape(search), lambda _m: replace, name, flags=re.IGNORECASE)


def trim_text(name, front=0, rear=0):
    """앞에서 front 글자, 뒤에서 rear 글자를 지운다. 다 지워지면 빈 문자열."""
    front = max(0, int(front or 0))
    rear = max(0, int(rear or 0))
    end = len(name) - rear
    return name[front:end] if end > front else ""


def insert_index(length, position):
    """이름 길이와 Position 으로 실제 삽입 인덱스. -> (index, clamped) (A00330 insert_ops 와 같다)"""
    position = int(position)
    index = position if position >= 0 else length + 1 + position
    clamped = index < 0 or index > length
    return max(0, min(length, index)), clamped


def apply_rules(name, rules):
    """규칙을 Replace -> Trim -> Insert 순서로 적용한다.

    반환: (new_name, insert_span, clamped)
        insert_span : new_name 안에서 넣은 글자가 차지하는 [start, end) - 넣은 게 없으면 None
        clamped     : Position 이 이름 밖이라 앞/끝으로 당겨졌는지
    """
    rules = dict(default_rules(), **(rules or {}))
    out = replace_text(name or "", rules["search"], rules["replace"], rules["case_sensitive"])
    out = trim_text(out, rules["trim_front"], rules["trim_rear"])
    text = rules["insert_text"] or ""
    if not text:
        return out, None, False
    index, clamped = insert_index(len(out), rules["insert_pos"])
    return out[:index] + text + out[index:], (index, index + len(text)), clamped


def invalid_reason(name):
    """Windows 폴더 이름으로 쓸 수 없는 이유. 괜찮으면 None."""
    if not name:
        return "the new name would be empty"
    bad = sorted(set(ch for ch in name if ch in _BAD_CHARS or ord(ch) < 32))
    if bad:
        return "illegal character(s): {0}".format(" ".join(repr(c) for c in bad))
    if name in (".", ".."):
        return "'.' and '..' are not folder names"
    if name.endswith((" ", ".")):
        return "a folder name cannot end with a space or a dot"
    if name.split(".")[0].upper().rstrip() in _RESERVED:
        return "reserved Windows name"
    return None


# ================================================================
# 계획
# ================================================================

def _folder_name(path):
    """경로의 끝 이름. 드라이브 루트(G:\\)는 이름이 없다 -> ''."""
    return os.path.basename(os.path.normpath(path))


def _key(path):
    return os.path.normcase(os.path.normpath(path))


def _hierarchy_parts(path, base, checked_keys, rules):
    """keep_hierarchy 용 - base 아래 path 까지의 폴더 이름들을, 체크한 것만 규칙으로 바꿔 돌려준다."""
    rel = os.path.relpath(path, base)
    parts = [] if rel == "." else rel.split(os.sep)
    out = []
    current = base
    for part in parts:
        current = os.path.join(current, part)
        if _key(current) in checked_keys:
            out.append(apply_rules(part, rules)[0])
        else:
            out.append(part)
    return out


def _is_under(path, base):
    """path 가 base 자신이거나 그 아래인지."""
    try:
        rel = os.path.relpath(path, base)
    except ValueError:              # 드라이브가 다르다
        return False
    return rel == "." or not (rel == ".." or rel.startswith(".." + os.sep))


def plan(sources, destination, rules=None, keep_hierarchy=False, structure=None, root=None):
    """만들 폴더 목록을 계산한다. 디스크는 건드리지 않는다.

    sources     : 체크한 폴더 절대경로들
    destination : 새 폴더들을 만들 폴더
    structure   : FLAT / HIERARCHY / SOURCE. None 이면 keep_hierarchy 로 정한다(옛 호출 호환).
    root        : SOURCE 의 기준 폴더(트리 루트). 없거나 그 밖의 폴더는 그 행만 flat 처럼.
    반환: 행 dict 목록 - source · name(원래 이름) · new_name · insert_span · target · status · note
          (원본 경로 순서. keep_hierarchy 면 위 폴더가 먼저 나온다)
    """
    rules = dict(default_rules(), **(rules or {}))
    sources = sorted({os.path.normpath(p) for p in (sources or []) if p}, key=lambda p: _key(p))
    dest = (destination or "").strip().strip('"')
    dest = os.path.normpath(dest) if dest else ""

    dest_problem = None
    if not dest:
        dest_problem = (NO_DEST, "choose a destination folder")
    elif os.path.exists(dest) and not os.path.isdir(dest):
        dest_problem = (BAD_DEST, "the destination is a file")
    elif not os.path.isabs(dest):
        dest_problem = (BAD_DEST, "use a full path (e.g. D:\\work)")

    checked_keys = {_key(p) for p in sources}
    if structure is None:
        structure = HIERARCHY if keep_hierarchy else FLAT
    source_root = os.path.normpath(root) if (structure == SOURCE and root) else None
    base = None
    if structure == HIERARCHY and sources:
        parents = [os.path.dirname(p) for p in sources]
        try:
            base = os.path.commonpath(parents)
        except ValueError:          # 드라이브가 다르면 공통 조상이 없다 -> 그 행들은 flat 처럼
            base = None

    rows = []
    produced = set()
    for src in sources:
        name = _folder_name(src)
        new_name, span, clamped = apply_rules(name, rules)
        row = {"source": src, "name": name, "new_name": new_name, "insert_span": span,
               "target": "", "status": "", "note": ""}
        rows.append(row)

        row_base = base
        if source_root is not None and _is_under(src, source_root):
            row_base = source_root
        is_root = row_base is not None and _key(src) == _key(row_base)
        if is_root:
            # 트리 루트 자신 = 목적지 폴더 자신. 이름 규칙은 닿지 않는다.
            row["new_name"], row["insert_span"] = "", None
            if dest_problem:
                row["status"], row["note"] = dest_problem
                continue
            row["target"] = dest
            produced.add(_key(dest))
            if os.path.exists(dest):
                row["status"] = EXISTS
                row["note"] = "the tree root is the destination itself - already there"
            else:
                row["status"] = READY
                row["note"] = "the tree root is the destination itself - it will be created"
            continue

        if not name:
            row["status"] = EMPTY
            row["note"] = "a drive root has no folder name"
            continue
        problem = invalid_reason(new_name)
        if problem:
            row["status"] = EMPTY if not new_name else INVALID
            row["note"] = problem
            continue

        if row_base is not None:
            parts = _hierarchy_parts(src, row_base, checked_keys, rules)
            bad = [p for p in parts[:-1] if invalid_reason(p)]
            if bad:
                row["status"] = INVALID
                row["note"] = "a parent folder name is invalid: {0!r}".format(bad[0])
                continue
            rel_parts = parts
        else:
            rel_parts = [new_name]

        if dest_problem:
            row["status"], row["note"] = dest_problem
            continue

        target = os.path.join(dest, *rel_parts)
        row["target"] = target
        key = _key(target)
        if key in produced:
            row["status"] = DUPLICATE
            row["note"] = ("another checked folder has the same name - use 'Same as source'"
                           if structure == FLAT else "another checked folder gets the same path")
        elif os.path.exists(target):
            row["status"] = EXISTS
            row["note"] = "already there - left untouched"
        else:
            row["status"] = READY
            if clamped:
                row["note"] = "position is outside the name - put at the {0}".format(
                    "end" if int(rules["insert_pos"]) >= 0 else "start")
            elif not os.path.isdir(dest):
                row["note"] = "the destination folder will be created"
        produced.add(key)

    return rows


def summarize(rows):
    """상태별 개수."""
    counts = {}
    for row in rows or []:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return counts


# ================================================================
# 만들기
# ================================================================

def create_folders(rows):
    """READY 행의 target 을 빈 폴더로 만든다. -> [(target, ok, message)]

    얕은 경로부터 만든다(keep_hierarchy 에서 위 폴더 먼저). 사이 폴더 · 목적지가 없으면 함께 만든다.
    이미 있으면 덮지 않고 실패로 알린다(계획 뒤에 누가 만든 경우).
    """
    results = []
    ready = [r for r in rows or [] if r["status"] == READY and r["target"]]
    ready.sort(key=lambda r: r["target"].count(os.sep))
    for row in ready:
        target = row["target"]
        if os.path.exists(target):
            results.append((target, False, "already exists"))
            continue
        try:
            os.makedirs(target)
        except OSError as exc:
            results.append((target, False, exc.strerror or str(exc)))
            continue
        results.append((target, True, "created"))
    return results
