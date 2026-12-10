# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-10
# A00480_FileTool - Reference 탭 로직 (maya.cmds, UI 비의존)
"""
reference_ops - 현재 씬의 레퍼런스(중첩 포함)를 모으고, 파일을 탐색기로 열고, 경로 문자열을 만든다.

mayapy 2024 실측 (2026-10-26):
- 레퍼런스 노드는 `ls(type="reference")` 에 **중첩까지 전부** 나온다(`MID_A:LEAFRN` 처럼 부모 네임스페이스가 붙는다).
  `sharedReferenceNode` · `_UNKNOWN_REF_NODE_` 는 파일이 없는 내부 노드라 뺀다.
- 부모는 `referenceQuery(rn, referenceNode=True, parent=True)` - 최상위면 None. 자식은 `child=True`.
- **부모가 언로드면 그 안의 중첩 레퍼런스 노드는 씬에 없다**(로드돼야 생긴다) → 그 행은 `nested_hidden=True` 로 표시만.
- 같은 파일을 두 번 레퍼런스하면 `filename` 에 `{1}` 같은 복사 번호가 붙는다 → `withoutCopyNumber=True` 로 실제 경로를 읽고
  복사 번호는 따로 둔다. `unresolvedName=True` 는 씬에 적힌 그대로(환경 변수 · 상대 경로).
- 파일이 디스크에 없어도 노드는 있고 `isLoaded` 는 False → `exists` 로 구분한다(Missing).
- 최상위 순서는 Reference Editor 와 같게 `file(q=True, reference=True)` 순, 자식은 이름 순.

전부 **로그 문자열 리스트**를 함께 돌려주고, 클립보드 · 메시지 박스는 UI 몫이다.
"""

import os
import re

from Framework.core.file_opener import open_path

# 파일이 없는 마야 내부 레퍼런스 노드
SKIP_NODES = ("sharedReferenceNode", "_UNKNOWN_REF_NODE_")

STATUS_LOADED = "Loaded"
STATUS_UNLOADED = "Unloaded"
STATUS_MISSING = "Missing"


def _cmds():
    try:
        import maya.cmds as cmds
        return cmds
    except Exception:
        return None


def norm_key(path):
    """대소문자 · 슬래시 차이를 무시한 경로 키(중복 제거용)."""
    return os.path.normcase(os.path.normpath(os.path.abspath(path))) if path else ""


# ==========================================================================
# Scene references
# ==========================================================================

def _query(cmds, node, **kwargs):
    try:
        return cmds.referenceQuery(node, **kwargs)
    except Exception:
        return None


def _row(cmds, node, parent, depth):
    path = _query(cmds, node, filename=True, withoutCopyNumber=True) or ""
    full = _query(cmds, node, filename=True) or path
    stored = _query(cmds, node, filename=True, unresolvedName=True, withoutCopyNumber=True) or path
    namespace = (_query(cmds, node, namespace=True) or "").lstrip(":")
    loaded = bool(_query(cmds, node, isLoaded=True))
    copy = full[len(path):] if full.startswith(path) and len(full) > len(path) else ""
    exists = bool(path) and os.path.isfile(path)
    if not exists:
        status = STATUS_MISSING
    elif loaded:
        status = STATUS_LOADED
    else:
        status = STATUS_UNLOADED
    return {
        "node": node,
        "parent": parent,
        "depth": depth,
        "namespace": namespace or node,
        "path": path.replace("\\", "/"),
        "stored": stored.replace("\\", "/"),
        "copy": copy,
        "loaded": loaded,
        "exists": exists,
        "status": status,
        # 언로드 상태라 그 안의 중첩 레퍼런스를 씬이 모른다
        "nested_hidden": (not loaded) and exists,
    }


def scene_references():
    """현재 씬의 레퍼런스 전부를 **트리 순서(깊이 우선)** 의 평평한 행 목록으로. 반환 (rows, logs).

    row = {node, parent(부모 레퍼런스 노드 또는 None), depth(0 = 최상위), namespace, path(실제 경로, `/`),
           stored(씬에 적힌 경로), copy(`{1}` 같은 복사 번호 또는 ""), loaded, exists, status, nested_hidden}
    """
    cmds = _cmds()
    if cmds is None:
        return [], ["[WARN] maya.cmds is not available - no scene to read."]

    nodes = [n for n in (cmds.ls(type="reference") or []) if n not in SKIP_NODES]
    # 파일이 없는 노드(깨진 내부 노드)는 뺀다
    nodes = [n for n in nodes if _query(cmds, n, filename=True)]

    parents = {n: _query(cmds, n, referenceNode=True, parent=True) for n in nodes}
    children = {}
    for node in nodes:
        children.setdefault(parents.get(node), []).append(node)

    # 최상위 순서 = Reference Editor 순(file -q -reference). 거기 없는 것은 이름 순으로 뒤에.
    top = []
    for ref_file in (cmds.file(q=True, reference=True) or []):
        node = _query(cmds, ref_file, referenceNode=True)
        if node in nodes and node not in top:
            top.append(node)
    for node in sorted(children.get(None, [])):
        if node not in top:
            top.append(node)

    rows = []

    def walk(node, parent, depth):
        rows.append(_row(cmds, node, parent, depth))
        for child in sorted(children.get(node, [])):
            walk(child, node, depth + 1)

    for node in top:
        walk(node, None, 0)

    return rows, [summary(rows)]


def summary(rows):
    """로그 한 줄: `References : 6 (nested 2, unloaded 1, missing 1)` / 없으면 안내."""
    if not rows:
        return "[Info] No references in the current scene."
    nested = sum(1 for r in rows if r["depth"] > 0)
    unloaded = sum(1 for r in rows if r["status"] == STATUS_UNLOADED)
    missing = sum(1 for r in rows if r["status"] == STATUS_MISSING)
    parts = ["nested {0}".format(nested)]
    if unloaded:
        parts.append("unloaded {0}".format(unloaded))
    if missing:
        parts.append("missing {0}".format(missing))
    return "References : {0} ({1})".format(len(rows), ", ".join(parts))


# ==========================================================================
# Open / copy
# ==========================================================================

# File 열 / Lineage 노드 보기 모드 (v01.16, v01.18 기본 = 파일 이름) - 전체 경로 / 파일 이름만.
# Default 와 Lineage 두 하위 탭이 **같은** 마야 optionVar 를 쓴다 - 한쪽에서 바꾸면 다른 쪽도 다음에 열 때 따라간다.
FILE_VIEW_PATH = "path"
FILE_VIEW_NAME = "name"
FILE_VIEWS = (FILE_VIEW_PATH, FILE_VIEW_NAME)
FILE_VIEW_DEFAULT = FILE_VIEW_NAME
FILE_VIEW_CHOICES = (("Full Path", FILE_VIEW_PATH), ("File Name", FILE_VIEW_NAME))   # `Show` 콤보 항목 (라벨, 모드)
FILE_VIEW_OPTION = "JUN_A00480_FileTool_reference_file_view"


def file_text(path, view=FILE_VIEW_PATH):
    """File 열에 보일 글자. `path` 모드는 윈도우 모양 전체 경로, `name` 모드는 파일 이름만."""
    if not path:
        return ""
    if view == FILE_VIEW_NAME:
        return os.path.basename(os.path.normpath(path))
    return os.path.normpath(path)


def load_file_view():
    """기억해 둔 보기 모드. 없거나 마야 밖이면 기본(파일 이름)."""
    cmds = _cmds()
    if cmds is None:
        return FILE_VIEW_DEFAULT
    try:
        if cmds.optionVar(exists=FILE_VIEW_OPTION):
            value = cmds.optionVar(q=FILE_VIEW_OPTION)
            if value in FILE_VIEWS:
                return value
    except Exception:                                      # noqa: BLE001
        pass
    return FILE_VIEW_DEFAULT


def save_file_view(view):
    """보기 모드를 마야 optionVar 에 기억한다(마야 밖이면 아무것도 안 한다)."""
    cmds = _cmds()
    if cmds is None or view not in FILE_VIEWS:
        return False
    try:
        cmds.optionVar(sv=(FILE_VIEW_OPTION, view))
        return True
    except Exception:                                      # noqa: BLE001
        return False


def unique_paths(paths):
    """순서를 지키며 같은 파일(대소문자 · 슬래시 무시)을 하나로."""
    seen = set()
    out = []
    for path in paths or []:
        key = norm_key(path)
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(path)
    return out


def open_reference_files(paths, opener=None):
    """레퍼런스 파일들을 탐색기로 연다(파일마다 폴더를 열고 그 파일을 선택). 반환: 로그 리스트.

    같은 파일은 한 번만 연다. 디스크에 없는 파일은 그 **폴더**가 있으면 폴더를 열고, 없으면 경고만.
    """
    logs = []
    targets = unique_paths(paths)
    if not targets:
        return ["[WARN] No reference selected."]
    if opener is None:
        opener = open_path          # 호출 시점에 잡는다(시험에서 바꿔 끼울 수 있게)

    for path in targets:
        native = os.path.normpath(path)
        if os.path.isfile(native):
            target = native
        elif os.path.isdir(os.path.dirname(native)):
            target = os.path.dirname(native)
            logs.append("[WARN] File is missing - opening its folder instead : {0}".format(native))
        else:
            logs.append("[WARN] Path does not exist on disk : {0}".format(native))
            continue
        try:
            opener(target)
            logs.append("Opened in File Explorer : {0}".format(native))
        except Exception as exc:
            logs.append("[WARN] Could not open : {0} ({1})".format(native, exc))
    return logs


def clipboard_text(paths):
    """복사할 문자열 - 파일마다 한 줄, OS 네이티브 모양(윈도우는 `\\`). 반환 (text, logs). 비었으면 ("", 경고)."""
    targets = unique_paths(paths)
    if not targets:
        return "", ["[WARN] No reference selected."]
    lines = [os.path.normpath(p) for p in targets]
    return "\n".join(lines), ["Copied to clipboard : {0}".format(
        lines[0] if len(lines) == 1 else "{0} paths".format(len(lines)))]


# ==========================================================================
# Replace (v01.21)
# ==========================================================================
# mayapy 2024 실측 (2026-11-06):
# - `file(new, loadReference=rn)` = Reference Editor 의 Replace Reference. 네임스페이스 · 노드 이름 · 씬 쪽 연결
#   (컨스트레인트 · 애니 커브)은 그대로 남는다(같은 이름의 노드가 새 파일에 있으면 다시 붙는다).
# - 언로드 레퍼런스도 그냥 부르면 **로드돼 버린다** → `loadReferenceDepth="none"` 이면 파일만 바뀌고 언로드 그대로.
# - **중첩 레퍼런스**(다른 레퍼런스 안의 것)도 바뀌지만 마야 경고대로 **임시**다 - 씬을 저장해도 남지 않는다
#   (다시 열면 원래 파일). 영구히 바꾸려면 부모 파일을 열고 거기서 바꿔야 한다 → 막지 않고 로그로 알린다.
# - 같은 파일을 이미 다른 레퍼런스가 쓰면 마야가 `{1}` 복사 번호를 붙인다(정상).
# - **undo 안 된다**(undoInfo 에 남지 않는다) → UI 가 실행 전에 확인을 받는다.

#
# v01.24 - 마야 파일이 아닌 것으로도 교체 (mayapy 2024 실측, 2026-12-10):
# - FBX · OBJ · Alembic 도 `file(path, loadReference=rn)` 그대로 된다(타입은 확장자로 마야가 고른다, .ma 에 `-typ "FBX"` 로 저장).
#   네임스페이스 · 씬 쪽 연결 · 로드 상태 · 저장 후 다시 열기 전부 마야 파일과 같다. 거꾸로 FBX 레퍼런스 -> .ma / .mb 도 된다.
# - **그 형식의 플러그인이 안 올라와 있으면** 에러가 나면서 레퍼런스가 **깨진 채로 남는다**(경로는 새 파일, 언로드, 타입 "Unknown" -
#   그대로 저장하면 다시 열 때 레퍼런스가 사라진다) -> 교체 전에 플러그인을 올린다.
# - **언로드 레퍼런스(loadReferenceDepth none)는 읽을 수 없는 파일(.txt)이어도 에러가 안 난다** -> 부르기 전에
#   마야 번역기(translator)가 읽는 확장자인지 본다.
# - 실패해 깨진 레퍼런스는 원래 파일로 다시 부르면 고스란히 돌아온다(연결 포함) -> 에러면 되돌린다.
# - **내용이 깨진 .fbx / .obj / .abc 는 임포터가 에러를 안 낸다**(로드됨 · 노드 0개, 깨진 .ma 는 에러) -> 노드가 0개면 경고만.

# 파일 창의 첫 필터에 넣는 흔한 형식. **허용 여부는 이 목록이 아니라** readable_extensions() (마야 번역기)가 정한다.
REPLACE_EXTENSIONS = (".ma", ".mb", ".fbx", ".obj", ".abc", ".usd", ".usda", ".usdc", ".usdz")
REPLACE_FILTER = ("Reference Files (*.ma *.mb *.fbx *.obj *.abc *.usd *.usda *.usdc *.usdz);;"
                  "Maya Files (*.ma *.mb);;FBX (*.fbx);;OBJ (*.obj);;Alembic (*.abc);;"
                  "USD (*.usd *.usda *.usdc *.usdz);;All Files (*)")

# 확장자 -> 그 형식을 읽는 플러그인. 없는 확장자는 플러그인 없이 본다(마야 내장 번역기).
REPLACE_PLUGINS = {
    ".fbx": "fbxmaya",
    ".dae": "fbxmaya",
    ".abc": "AbcImport",
    ".obj": "objExport",
    ".usd": "mayaUsdPlugin",
    ".usda": "mayaUsdPlugin",
    ".usdc": "mayaUsdPlugin",
    ".usdz": "mayaUsdPlugin",
}
# 씬 내용을 읽는 번역기가 아닌 것 - 레퍼런스로 걸 파일이 아니다
SKIP_TRANSLATORS = ("directory", "plug-in", "audio", "image", "mel", "move", "fluidCache")
MAYA_EXTENSIONS = (".ma", ".mb")


def ensure_reader_plugin(path):
    """그 확장자를 읽는 플러그인을 올린다. 반환 로그 리스트(새로 올렸을 때 · 못 올렸을 때만 한 줄)."""
    cmds = _cmds()
    plugin = REPLACE_PLUGINS.get(os.path.splitext(path or "")[1].lower())
    if cmds is None or not plugin:
        return []
    try:
        if cmds.pluginInfo(plugin, q=True, loaded=True):
            return []
        cmds.loadPlugin(plugin, quiet=True)
        return ["[Info] Loaded plug-in : {0}".format(plugin)]
    except Exception as exc:                                # noqa: BLE001
        return ["[WARN] Could not load plug-in {0} : {1}".format(plugin, str(exc).strip())]


def readable_extensions():
    """지금 마야가 **읽을 수 있는** 파일 확장자 집합(소문자, 점 포함) - 올라와 있는 번역기 기준."""
    out = set(MAYA_EXTENSIONS)
    cmds = _cmds()
    if cmds is None:
        return out
    try:
        names = cmds.translator(q=True, list=True) or []
    except Exception:                                       # noqa: BLE001
        return out
    for name in names:
        if name in SKIP_TRANSLATORS:
            continue
        try:
            if not cmds.translator(name, q=True, readSupport=True):
                continue
            tokens = [cmds.translator(name, q=True, extension=True) or ""]
            # filter 는 "*.usd;*.usda" 처럼 여러 확장자를 줄 수 있다
            tokens += re.split(r"[;,\s]+", cmds.translator(name, q=True, filter=True) or "")
        except Exception:                                   # noqa: BLE001
            continue
        for token in tokens:
            ext = token.rsplit(".", 1)[-1].strip().lower()
            if ext and ext.isalnum():
                out.add("." + ext)
    return out


def _is_nested(cmds, node):
    return bool(_query(cmds, node, referenceNode=True, parent=True))


def replace_plan(nodes):
    """교체할 노드를 정리한다. 반환 (targets, skipped_logs).

    - 씬에 없는 노드 · 레퍼런스가 아닌 노드는 뺀다.
    - 부모와 그 안의 중첩 레퍼런스를 같이 고르면 **부모만** 바꾼다(부모를 바꾸면 중첩 노드는 새 파일 것으로 다시 생긴다).
    """
    cmds = _cmds()
    if cmds is None:
        return [], ["[WARN] maya.cmds is not available - no scene to change."]
    picked = []
    for node in nodes or []:
        if node and node not in picked:
            picked.append(node)
    logs = []
    valid = []
    for node in picked:
        if not cmds.objExists(node) or cmds.nodeType(node) != "reference":
            logs.append("[WARN] Not a reference node in the scene - skipped : {0}".format(node))
            continue
        valid.append(node)
    targets = []
    for node in valid:
        parent = _query(cmds, node, referenceNode=True, parent=True)
        covered = False
        while parent:
            if parent in valid:
                covered = True
                break
            parent = _query(cmds, parent, referenceNode=True, parent=True)
        if covered:
            logs.append("[Info] {0} is inside another selected reference - replacing the parent only.".format(node))
        else:
            targets.append(node)
    return targets, logs


def nested_targets(nodes):
    """그중 중첩 레퍼런스(바꿔도 저장되지 않는 것) 노드 목록 - 확인 창 문구용."""
    cmds = _cmds()
    if cmds is None:
        return []
    return [n for n in nodes or [] if cmds.objExists(n) and _is_nested(cmds, n)]


def _restore_reference(cmds, node, old, keep_unloaded):
    """교체가 에러로 끝났을 때 레퍼런스를 원래 파일로 되돌린다(마야는 실패해도 경로를 새 파일로 바꿔 둔다). 반환 로그."""
    now = _query(cmds, node, filename=True, withoutCopyNumber=True) or ""
    if not old or norm_key(now) == norm_key(old):
        return []
    try:
        if keep_unloaded:
            cmds.file(old, loadReference=node, loadReferenceDepth="none")
        else:
            cmds.file(old, loadReference=node)
    except Exception:                                       # noqa: BLE001
        pass                                                # 원래 파일이 Missing 이면 에러가 나도 경로는 돌아온다
    now = _query(cmds, node, filename=True, withoutCopyNumber=True) or ""
    if norm_key(now) == norm_key(old):
        return ["[Info] Restored {0} to its original file : {1}".format(node, os.path.basename(old))]
    return ["[WARN] Could not restore {0} to {1} - check it in the Reference Editor.".format(
        node, os.path.normpath(old))]


def replace_references(nodes, new_path):
    """고른 레퍼런스 노드들을 `new_path` 파일로 바꾼다(Reference Editor 의 Replace Reference). 반환 (count, logs).

    마야 파일(.ma / .mb)뿐 아니라 마야가 읽는 다른 형식(FBX · OBJ · Alembic · USD ...)도 된다(v01.24) -
    필요한 플러그인은 여기서 올린다. 교체가 에러로 끝나면 원래 파일로 되돌린다.

    로드 상태는 지킨다 - 로드돼 있던 것은 로드, 언로드였던 것은 언로드 그대로(Missing 이던 것은 로드해 본다).
    중첩 레퍼런스는 바뀌지만 저장되지 않는다는 경고를 남긴다. undo 는 안 된다(호출 전에 확인 받을 것).
    """
    cmds = _cmds()
    if cmds is None:
        return 0, ["[WARN] maya.cmds is not available - no scene to change."]
    path = (new_path or "").replace("\\", "/")
    if not path:
        return 0, ["[WARN] No replacement file chosen."]
    if not os.path.isfile(path):
        return 0, ["[WARN] File does not exist : {0}".format(os.path.normpath(path))]

    targets, logs = replace_plan(nodes)
    if not targets:
        return 0, logs or ["[WARN] No reference selected."]

    # v01.24 - 마야 파일이 아니어도 된다. 그 형식의 플러그인을 올리고, 마야가 읽는 형식인지 먼저 본다
    # (못 읽는 파일로 부르면 레퍼런스가 깨진 채 남고, 언로드 레퍼런스는 에러조차 안 난다).
    ext = os.path.splitext(path)[1].lower()
    plugin_logs = ensure_reader_plugin(path)
    if ext not in readable_extensions():
        return 0, logs + plugin_logs + ["[WARN] Maya cannot read this file type ({0}) : {1}".format(
            ext or "no extension", os.path.normpath(path))]
    logs.extend(plugin_logs)

    count = 0
    nested = 0
    for node in targets:
        old = _query(cmds, node, filename=True, withoutCopyNumber=True) or ""
        if old and norm_key(old) == norm_key(path):
            logs.append("[Info] Already uses that file - skipped : {0}".format(node))
            continue
        was_nested = _is_nested(cmds, node)
        loaded = bool(_query(cmds, node, isLoaded=True))
        keep_unloaded = (not loaded) and bool(old) and os.path.isfile(old)
        try:
            if keep_unloaded:
                cmds.file(path, loadReference=node, loadReferenceDepth="none")
            else:
                cmds.file(path, loadReference=node)
        except Exception as exc:                            # noqa: BLE001
            logs.append("[ERROR] Could not replace {0} : {1}".format(node, str(exc).strip()))
            logs.extend(_restore_reference(cmds, node, old, keep_unloaded))
            continue
        count += 1
        line = "Replaced {0} : {1} -> {2}".format(
            node, os.path.basename(old) or "(none)", os.path.basename(path))
        if keep_unloaded:
            line += " (kept unloaded)"
        logs.append(line)
        # FBX · OBJ · Alembic 임포터는 깨진 / 빈 파일에도 에러를 안 낸다(로드됨, 노드 0개) - 되돌리지는 않고 알린다
        # (빈 씬으로 바꾼 것일 수도 있다).
        if (not keep_unloaded) and _query(cmds, node, isLoaded=True) and not _query(cmds, node, nodes=True):
            logs.append("[WARN] {0} loaded no nodes from {1} - the file may be empty or broken.".format(
                node, os.path.basename(path)))
        if was_nested:
            nested += 1
    if nested:
        logs.append("[WARN] {0} nested reference(s) replaced - this is temporary and is NOT saved with the scene. "
                    "Open the parent file and replace it there to make it permanent.".format(nested))
    logs.append("Replace done : {0} reference(s) -> {1}".format(count, os.path.normpath(path)))
    return count, logs


# ==========================================================================
# Import (v01.22)
# ==========================================================================
# mayapy 2024 실측 (2026-11-25):
# - `file(referenceNode=rn, importReference=True)` = Reference Editor 의 Import Objects from Reference. 노드로 지정하므로
#   같은 파일의 복사 번호(`{1}`)와 무관하다. 레퍼런스 노드는 사라지고 노드는 씬 것이 된다(네임스페이스는 그대로),
#   씬 쪽 연결(컨스트레인트 · 키)도 그대로.
# - **중첩 레퍼런스는 혼자 임포트할 수 없다** ("its parent file is not the top-level scene file").
#   부모를 임포트하면 그 중첩이 **최상위 레퍼런스로 올라오고**(노드 이름 그대로) 그때부터 임포트된다.
# - **언로드 레퍼런스는 임포트 에러** ("it is unloaded") -> 먼저 `file(loadReference=rn)`.
# - **undo 안 된다** -> UI 가 실행 전에 확인을 받는다.


def _ref_nodes(cmds):
    return [n for n in (cmds.ls(type="reference") or []) if n not in SKIP_NODES and _query(cmds, n, filename=True)]


def _descendants(cmds, node):
    """지금 씬에 있는 node 아래 중첩 레퍼런스 노드 전부(깊이 우선, 부모 먼저)."""
    out = []
    kids = {}
    for n in _ref_nodes(cmds):
        kids.setdefault(_query(cmds, n, referenceNode=True, parent=True), []).append(n)

    def walk(parent):
        for child in sorted(kids.get(parent, [])):
            out.append(child)
            walk(child)

    walk(node)
    return out


def import_plan(nodes):
    """임포트할 노드를 **트리 순서(부모 먼저)** 로 정리한다. 반환 (targets, skipped_logs).

    - 씬에 없는 노드 · 레퍼런스가 아닌 노드 · 파일이 없는(Missing) 레퍼런스는 뺀다.
    - 중첩 레퍼런스는 **조상 레퍼런스가 전부 함께 골라졌을 때만** 된다(부모가 먼저 임포트돼 최상위로 올라오므로).
      부모를 안 고른 중첩은 마야가 막으므로 빼고 알린다.
    """
    cmds = _cmds()
    if cmds is None:
        return [], ["[WARN] maya.cmds is not available - no scene to change."]
    picked = []
    for node in nodes or []:
        if node and node not in picked:
            picked.append(node)
    logs = []
    valid = []
    for node in picked:
        if not cmds.objExists(node) or cmds.nodeType(node) != "reference" or node in SKIP_NODES:
            logs.append("[WARN] Not a reference node in the scene - skipped : {0}".format(node))
            continue
        path = _query(cmds, node, filename=True, withoutCopyNumber=True) or ""
        if not path or not os.path.isfile(path):
            logs.append("[WARN] File is missing - cannot import : {0} ({1})".format(
                node, os.path.normpath(path) if path else "no file"))
            continue
        valid.append(node)
    chosen = set(valid)
    depth_of = {}
    targets = []
    for node in valid:
        chain = []
        parent = _query(cmds, node, referenceNode=True, parent=True)
        while parent:
            chain.append(parent)
            parent = _query(cmds, parent, referenceNode=True, parent=True)
        missing = [p for p in chain if p not in chosen]
        if missing:
            logs.append("[WARN] {0} is inside {1} - a nested reference can only be imported after its parent. "
                        "Select the parent too (or use Include nested on the parent) - skipped.".format(
                            node, missing[0]))
            continue
        depth_of[node] = len(chain)
        targets.append(node)
    # 부모 먼저 (같은 깊이는 고른 순서)
    targets.sort(key=lambda n: depth_of[n])
    return targets, logs


def import_references(nodes, include_nested=False):
    """고른 레퍼런스를 씬으로 임포트한다(Reference Editor 의 Import Objects from Reference). 반환 (count, logs).

    - 부모부터 임포트한다 - 그 안의 중첩은 최상위 레퍼런스로 남는다(마야 동작).
      `include_nested=True` 면 그 중첩까지 아래로 전부 임포트한다(언로드였던 중첩도 로드해서).
    - 언로드 레퍼런스는 로드한 뒤 임포트한다. 네임스페이스는 그대로 둔다(Reference Editor 와 같다).
    - undo 는 안 된다(호출 전에 확인 받을 것).
    """
    cmds = _cmds()
    if cmds is None:
        return 0, ["[WARN] maya.cmds is not available - no scene to change."]
    targets, logs = import_plan(nodes)
    if not targets:
        return 0, logs or ["[WARN] No reference selected."]

    queue = list(targets)
    done = set()
    count = 0
    left_nested = 0
    while queue:
        node = queue.pop(0)
        if node in done or not cmds.objExists(node):
            continue
        done.add(node)
        path = _query(cmds, node, filename=True, withoutCopyNumber=True) or ""
        if not path or not os.path.isfile(path):
            logs.append("[WARN] File is missing - cannot import : {0}".format(node))
            continue
        loaded_now = False
        try:
            if not _query(cmds, node, isLoaded=True):
                cmds.file(loadReference=node)
                loaded_now = True
            nested = _descendants(cmds, node)
            children = [n for n in nested if _query(cmds, n, referenceNode=True, parent=True) == node]
            cmds.file(referenceNode=node, importReference=True)
        except Exception as exc:                            # noqa: BLE001
            logs.append("[ERROR] Could not import {0} : {1}".format(node, exc))
            continue
        count += 1
        line = "Imported {0} : {1}".format(node, os.path.basename(path))
        if loaded_now:
            line += " (loaded first)"
        logs.append(line)
        # 임포트 뒤 자식 중첩은 최상위 레퍼런스가 된다 -> 다음 차례로(부모 먼저 유지: 바로 앞에 끼운다)
        pending = [c for c in children if c not in done and cmds.objExists(c)]
        if include_nested:
            queue[0:0] = pending
        else:
            left_nested += len([c for c in pending if c not in queue])
    if left_nested:
        logs.append("[Info] {0} nested reference(s) are now top-level references in the scene "
                    "(turn on Include nested to import them too).".format(left_nested))
    logs.append("Import done : {0} reference(s) imported.".format(count))
    return count, logs
