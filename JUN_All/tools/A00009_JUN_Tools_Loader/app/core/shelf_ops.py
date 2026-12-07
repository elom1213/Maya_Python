# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - 셸프 저장 / 불러오기 순서 (순수 - backend 를 받아서 동작)
#
# 마야 호출은 전부 backend (maya_shelf.MayaShelfBackend, 시험은 tests/fake_backend.FakeShelfBackend).
# 계획서 6-4 · 6-5 · 9장.
#
# backend 가 갖춰야 할 메서드:
#   tab_names() · is_loaded(name) · ensure_loaded(name) · button_count(name) · save_shelf_text(name)
#   shelf_file_name(name) · user_shelf_dir() · factory_shelf_dir() · user_icon_dir() · icon_search_dirs()
#   refill_shelf(name, staged_path) · create_shelf(name, staged_path) · persist_shelf(name) · select_tab(name)
#   maya_version()

import hashlib
import os
import tempfile

from . import mel_shelf as MS
from . import profile_store as PS

DEFAULT_SKIP = ("Shelf1", "Shelf2")          # 공장 폴더의 빈 템플릿 (Custom 탭 초기 파일)
MAX_ICON_BYTES = 2 * 1024 * 1024
ACTION_OVERWRITE = "overwrite"
ACTION_CREATE = "create"


def _read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _norm(path):
    return os.path.normcase(os.path.normpath(path or ""))


def _inside(path, root):
    if not root:
        return False
    p, r = _norm(path), _norm(root)
    return p == r or p.startswith(r.rstrip("\\/") + os.sep)


# ----------------------------------------------------------------------
# 마야 셸프 목록 · 한 셸프 텍스트
# ----------------------------------------------------------------------

def _file_candidates(backend, name):
    base = backend.shelf_file_name(name) or ("shelf_" + name)
    out = []
    for d in (backend.user_shelf_dir(), backend.factory_shelf_dir()):
        if d:
            out.append(os.path.join(d, base + ".mel"))
            if base != "shelf_" + name:
                out.append(os.path.join(d, "shelf_" + name + ".mel"))
    return out


def list_maya_shelves(backend):
    """[{"name", "loaded", "buttons"(int 또는 None)}] 탭 순서."""
    rows = []
    for name in backend.tab_names():
        loaded = backend.is_loaded(name)
        count = backend.button_count(name) if loaded else None
        if count is None:
            for path in _file_candidates(backend, name):
                if os.path.isfile(path):
                    count = MS.summarize(_read(path))["buttons"]
                    break
        rows.append({"name": name, "loaded": loaded, "buttons": count})
    return rows


def capture_shelf_text(backend, name):
    """셸프 하나의 .mel 텍스트 -> (text, note) 또는 (None, error).
    안 열어 본 탭(게으른 로드)은 먼저 loadShelf 로 버튼을 만든다. 그래도 안 되면 셸프 파일을 읽는다(계획서 2-3)."""
    note = ""
    text = None
    if not backend.is_loaded(name):
        if backend.ensure_loaded(name):
            note = "was never opened - loaded it first"
    if backend.is_loaded(name):
        text = backend.save_shelf_text(name)
    # 안전장치 (v01.01): 마야에서 얻은 셸프가 비었는데 셸프 파일에는 버튼이 있으면 파일을 쓴다.
    # 빈 셸프를 저장하면 다른 PC 에서 Overwrite 때 그 셸프를 비워 버린다.
    if not text or MS.summarize(text)["buttons"] == 0:
        for path in _file_candidates(backend, name):
            if os.path.isfile(path):
                file_text = _read(path)
                if not text or MS.summarize(file_text)["buttons"] > 0:
                    text = file_text
                    note = "had no buttons loaded - read its shelf file ({0})".format(os.path.basename(path))
                break
    if not text:
        return None, "Shelf '{0}': no buttons loaded and no shelf file found - open the tab once and retry.".format(name)
    fixed = MS.set_proc_name(text, name)
    if fixed is None:
        return None, "Shelf '{0}': the shelf file has no 'global proc shelf_...'.".format(name)
    return fixed, note


# ----------------------------------------------------------------------
# 저장
# ----------------------------------------------------------------------

def _unique_icon_name(file_name, taken):
    stem, ext = os.path.splitext(file_name)
    cand = file_name
    i = 2
    while cand.lower() in taken:
        cand = "{0}_{1}{2}".format(stem, i, ext)
        i += 1
    return cand


def collect_icons(text, roots, icon_dirs, icons, warnings):
    """셸프 텍스트의 -image* 값을 보고 동봉할 아이콘을 icons {파일 이름: 원본 경로} 에 넣고,
    절대 경로 값은 파일 이름만으로 바꾼 텍스트를 돌려준다(계획서 9-2)."""
    mapping = {}
    taken = dict((k.lower(), _norm(v)) for k, v in icons.items())
    for _s, _e, raw in MS.image_values(text):
        value = MS.mel_unescape(raw)
        if not value or value.startswith(":/"):
            continue
        has_sep = ("/" in value) or ("\\" in value)
        if not has_sep:
            src = None
            for d in icon_dirs:
                cand = os.path.join(d, value)
                if d and os.path.isfile(cand):
                    src = cand
                    break
            if src is None:
                continue                                   # 마야 내장 · 플러그인 아이콘
            target = value
        else:
            if _inside(value, roots.get("JUN_ALL")):
                continue                                   # 토큰이 처리 (JUN 툴 아이콘). MAYA_APP 아래 아이콘은 동봉한다
                                                           # - 다른 PC 의 prefs/icons 에는 그 파일이 없다
            if not os.path.isabs(value):
                continue
            src = value if os.path.isfile(value) else None
            if src is None:
                # 다른 PC 의 절대 경로(C:/Users/admin/.../prefs/icons/x.png) - 같은 파일 이름이 이 PC 아이콘 폴더에 있으면 그것을 동봉 (v01.01)
                base = os.path.basename(value.replace("\\", "/"))
                for d in icon_dirs:
                    cand = os.path.join(d, base) if d and base else ""
                    if cand and os.path.isfile(cand):
                        src = cand
                        break
            if src is None:
                warnings.append("Icon not found, kept as is: {0}".format(value))
                continue
            target = os.path.basename(src)
        try:
            if os.path.getsize(src) > MAX_ICON_BYTES:
                warnings.append("Icon larger than 2 MB, not bundled: {0}".format(src))
                continue
        except OSError:
            continue
        if target.lower() in taken and taken[target.lower()] != _norm(src):
            target = _unique_icon_name(target, taken)
        taken[target.lower()] = _norm(src)
        icons[target] = src
        if has_sep or target != value:
            mapping[raw] = target
    return MS.rewrite_images(text, mapping)


def save_profile(backend, store, profile, shelf_names, roots, log=None):
    """체크한 셸프만 프로파일에 저장 (스냅샷 교체). 반환 (ok, message, warnings)."""
    log = log or (lambda m: None)
    shelves = []
    icons = {}
    tokens = set()
    warnings = []
    icon_dirs = backend.icon_search_dirs()
    for name in shelf_names:
        text, note = capture_shelf_text(backend, name)
        if text is None:
            warnings.append(note)
            continue
        if note:
            log("Shelf '{0}' {1}.".format(name, note))
        text = collect_icons(text, roots, icon_dirs, icons, warnings)
        text, used = MS.tokenize(text, roots)
        tokens |= used
        info = MS.summarize(text)
        shelves.append({"name": name, "text": text, "buttons": info["buttons"], "separators": info["separators"]})
    if not shelves:
        return False, "Nothing saved - no shelf could be read.", warnings
    ok, msg = store.write_snapshot(profile, shelves, icons, tokens, backend.maya_version())
    if ok:
        msg = "Saved {0} shelf(s) to '{1}' ({2} buttons, {3} icon(s) bundled).".format(
            len(shelves), profile, sum(s["buttons"] for s in shelves), len(icons))
    return ok, msg, warnings


# ----------------------------------------------------------------------
# 불러오기
# ----------------------------------------------------------------------

def default_shelves(backend):
    """Default 프로파일 = 실행 중인 마야의 공장 셸프 폴더 (계획서 4-4).
    [{"name", "path", "buttons"}] 이름 순. 빈 템플릿 Shelf1 / Shelf2 는 뺀다."""
    folder = backend.factory_shelf_dir()
    rows = []
    if not folder or not os.path.isdir(folder):
        return rows
    for f in sorted(os.listdir(folder), key=lambda s: s.lower()):
        if not (f.startswith("shelf_") and f.endswith(".mel")):
            continue
        name = f[len("shelf_"):-len(".mel")]
        if name in DEFAULT_SKIP or not name:
            continue
        path = os.path.join(folder, f)
        rows.append({"name": name, "path": path, "buttons": MS.summarize(_read(path))["buttons"]})
    return rows


def profile_shelves(store, profile):
    """[{"name", "path", "buttons"}] - 프로파일 order 순."""
    data = store.read(profile)
    if not data:
        return []
    return [{"name": s.get("name"), "path": store.shelf_file(profile, s), "buttons": s.get("buttons", 0)}
            for s in data.get("shelves", [])]


def plan_load(backend, shelves):
    """shelves = default_shelves / profile_shelves 중 고른 것 -> [{"name","action","path","buttons","current"}]."""
    existing = dict((n.lower(), n) for n in backend.tab_names())
    steps = []
    for s in shelves:
        cur = existing.get(s["name"].lower())
        steps.append({"name": cur or s["name"], "path": s["path"], "buttons": s.get("buttons", 0),
                      "action": ACTION_OVERWRITE if cur else ACTION_CREATE,
                      "current": backend.button_count(cur) if cur and backend.is_loaded(cur) else None})
    return steps


def _same_file(a, b):
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        ha, hb = hashlib.md5(), hashlib.md5()
        with open(a, "rb") as fa, open(b, "rb") as fb:
            ha.update(fa.read())
            hb.update(fb.read())
        return ha.digest() == hb.digest()
    except OSError:
        return False


def install_icons(profile_dir, user_icon_dir):
    """프로파일 icons/ -> 사용자 아이콘 폴더. 같은 내용이면 건너뛰고, 이름만 같고 내용이 다르면
    덮어쓰지 않고 <stem>_JTL<n><ext> 로 복사한다. 반환 (icon_map {프로파일 이름: 설치 이름}, copied 수)."""
    import shutil
    src_dir = os.path.join(profile_dir, PS.ICONS_DIR)
    icon_map = {}
    copied = 0
    if not os.path.isdir(src_dir) or not user_icon_dir:
        return icon_map, copied
    os.makedirs(user_icon_dir, exist_ok=True)
    for f in sorted(os.listdir(src_dir)):
        src = os.path.join(src_dir, f)
        if not os.path.isfile(src):
            continue
        dst_name = f
        dst = os.path.join(user_icon_dir, dst_name)
        n = 1
        while os.path.exists(dst) and not _same_file(src, dst):
            stem, ext = os.path.splitext(f)
            dst_name = "{0}_JTL{1}{2}".format(stem, n, ext)
            dst = os.path.join(user_icon_dir, dst_name)
            n += 1
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
            copied += 1
        if dst_name != f:
            icon_map[f] = dst_name
    return icon_map, copied


def stage_shelf(src_path, staging_dir, name, values, remap, icon_map):
    """프로파일 .mel -> 토큰 복원 · remap · 아이콘 이름 -> staging_dir/shelf_<name>.mel.
    반환 (path, missing_tokens)."""
    text = _read(src_path)
    text, missing = MS.detokenize(text, values)
    text = MS.apply_remap(text, remap)
    if icon_map:
        mapping = {}
        for _s, _e, raw in MS.image_values(text):
            v = MS.mel_unescape(raw)
            if v in icon_map:
                mapping[raw] = icon_map[v]
        text = MS.rewrite_images(text, mapping)
    text = MS.set_proc_name(text, name) or text
    os.makedirs(staging_dir, exist_ok=True)
    path = os.path.join(staging_dir, "shelf_{0}.mel".format(name))
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path, missing


def new_staging_dir():
    return tempfile.mkdtemp(prefix="JUN_Tools_Loader_")


def apply_step(backend, step, staged_path):
    """overwrite = 제자리 다시 채우기, create = loadNewShelf. 끝나면 사용자 셸프 폴더에 저장. (ok, message)."""
    name = step["name"]
    try:
        if step["action"] == ACTION_OVERWRITE:
            backend.refill_shelf(name, staged_path)
            verb = "Overwrote"
        else:
            backend.create_shelf(name, staged_path)
            verb = "Created"
        backend.persist_shelf(name)
    except Exception as e:
        return False, "Shelf '{0}' failed: {1}".format(name, e)
    count = backend.button_count(name)
    return True, "{0} shelf '{1}' ({2} buttons).".format(verb, name, count if count is not None else "?")
