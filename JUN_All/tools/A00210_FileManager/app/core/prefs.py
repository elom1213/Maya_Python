# Python Script by Ji Hun Park
# last Update date : 2026-12-13
# A00210_FileManager - per-PC local preferences / profiles (UI/DCC 비의존)
#
# v01.68 : 공유 프로파일 (A00340_SelectionTool v01.17 의 local / shared 방식).
#   프로파일의 정체 = (scope, 이름). 같은 이름이 로컬과 공유에 함께 있어도 따로 다룬다.
#   - local  : ~/.jun_filemanager/profiles/<name>.json            (이 PC 만)
#   - shared : <공유 저장소>/shared_profiles/<name>.json           (데이터 저장소 - Pull / Push 로 모든 PC 가 같은 값)
#              + ~/.jun_filemanager/shared_local/<name>.json        (그 공유 프로파일의 PC 전용 값 = LOCAL_ONLY_KEYS)
#   공유 저장소 = active.json 의 shared_repo(PC 별). 없으면 로컬 프로파일들의 Store Repo 중 shared_profiles/ 가 있는 것.
#   공유 프로파일의 Store Repo 는 PC 전용 값이고, 이 PC 에 값이 없으면 공유 저장소 자신이다.
#   active.json = {"active": 이름, "active_scope": "local"|"shared", "shared_repo": 경로}.
#
# 절대 경로 / 사용자명 등 PC 마다 다른 설정을 로컬에 저장한다(데이터 리포 git 밖이라 push X).
# 집/회사처럼 환경별 세팅 묶음을 "프로파일"(JSON 1개 = 1프로파일)로 저장·전환한다.
#
#   %USERPROFILE%/.jun_filemanager/
#     ├── profiles/<name>.json   # 예: Default.json, Home.json, Work.json (= 세팅 dict)
#     ├── active.json            # {"active": "<현재 프로파일>"}
#     └── prefs.json             # (구버전 단일 파일) → 첫 실행 시 Default 로 1회 마이그레이션
#
# 프로파일 JSON 자료 구조 = 기존 prefs.json 과 동일한 세팅 dict
#   {"project_root": "", "store_dir": "", "scan_dir": "", "remote": "...", ...}

import os
import json

from ..config import data_repo
from .paths import ui_path

# v01.46 : 이 키들은 경로 - 읽을 때 표기를 하나(슬래시)로 맞춘다(같은 경로가 \ 와 / 로 섞여 보이던 문제).
PATH_KEYS = ("project_root", "store_dir", "local_dir", "scan_dir", "recreate_to",
             "mayapy_path", "export_rules_dir", "export_fbx_dir")

PREFS_DIR = os.path.join(
    os.path.expanduser("~"),
    ".jun_filemanager",
)

# 구버전 단일 설정 파일(있으면 Default 프로파일로 1회 마이그레이션).
PREFS_PATH = os.path.join(PREFS_DIR, "prefs.json")

PROFILES_DIR = os.path.join(PREFS_DIR, "profiles")
ACTIVE_PATH = os.path.join(PREFS_DIR, "active.json")

# v01.68 공유 프로파일
SCOPE_LOCAL = "local"
SCOPE_SHARED = "shared"
SCOPES = (SCOPE_LOCAL, SCOPE_SHARED)
ACTIVE_SCOPE_KEY = "active_scope"
SHARED_REPO_KEY = "shared_repo"
#: 데이터 저장소 안 공유 프로파일 폴더(저장소 상대). profiles/<Data Folder> 와 헷갈리지 않게 다른 이름.
SHARED_PROFILES_REL = "shared_profiles"
#: 공유 프로파일이라도 PC 마다 다른 값 - 공유 파일에 쓰지 않고 이 PC 의 shared_local/<name>.json 에 둔다.
#  Store Repo(클론 위치) · mayapy(마야 설치 위치) · Sync 탭의 PC 별 경로 · 화면 상태.
LOCAL_ONLY_KEYS = ("store_dir", "mayapy_path",
                   "sync_root_paths", "sync_local_excluded",
                   "sync_root", "sync_compare", "sync_show_filters", "sync_show_excluded", "sync_types_off")

DEFAULT_PROFILE = "Default"

# 파일명으로 못 쓰는 문자(Windows 기준). 프로파일 이름 = 파일명이라 막아둔다.
_INVALID_CHARS = set('\\/:*?"<>|')

# 동기화 기본값은 번들된 data_repo 설정에서 가져온다(배포받은 사용자도 바로 동기화되도록).
DEFAULTS = {
    "project_root": "",
    # 데이터 소스 방식: "git" = 중앙 git 데이터 리포(Pull/Push), "local" = 공유/NAS 폴더 직접 사용.
    "source_mode": "git",
    "store_dir": data_repo.DEFAULT_STORE_DIR,
    # local 모드에서 records/thumbs 를 직접 읽고 쓸 공유 폴더(NAS 등). git 미사용.
    "local_dir": "",
    "scan_dir": "",
    "remote": data_repo.DATA_REPO_REMOTE,
    "branch": data_repo.DATA_REPO_BRANCH,
    "remote_url": data_repo.DATA_REPO_URL,
    # v01.45 : 저장소 안 profiles/<data_folder>/ - 이 프로파일의 records · thumbs · lineage · path_structures 가 사는 폴더.
    # 여러 프로파일이 같은 폴더를 써도 된다. 비어 있으면 옛 branch 값에서 변환(_apply_defaults).
    "data_folder": "",
    "author": "",
    "recursive": False,
    "show_recorded_only": False,
    # Path Structure 탭 'Recreate To' 목적지. project_root 와 무관한 별도 값(v01.32).
    "recreate_to": "",
    # Maya 탭이 레퍼런스 스캔 · 임포트에 쓰는 mayapy.exe (v01.35). 비어 있으면 자동 탐색.
    "mayapy_path": "",
    # Maya > Export 하위탭 (v01.41). 규칙 폴더가 비면 ~/.jun_filemanager/export_rules, Export Folder 가 비면 원본 옆.
    "export_rules_dir": "",
    "export_rule": "Bake",
    "export_fbx_dir": "",
    "export_naming": {"find": "", "replace": "", "case": True, "mode": "token", "position": 0, "text": "bake"},
    "export_range_mode": "timeline",
    "export_custom_range": [0, 100],
    "export_bake_channels": ["translate", "rotate", "scale"],
    "export_joints_only": True,
    "export_euler_filter": False,
    "export_import_references": True,
    # Sync 탭 (v01.47) - PC 마다 다른 값만. 공유 값(루트 · 제외 경로 · 패턴)은 <데이터 폴더>/manifests/_sync_settings.json.
    "sync_root_paths": {},          # {root_id: 이 PC 의 실제 경로} - 없으면 공유 default_path
    "sync_local_excluded": {},      # {root_id: [이 PC 만 제외할 상대 경로]}
    "sync_root": "",
    "sync_compare": "this",
    "sync_show_filters": ["Missing", "Outdated", "Conflict", "Ahead", "OK"],   # v01.49 전부 켬(예전 키 sync_show 는 안 읽는다)
    "sync_show_excluded": True,
}

# 비어 있으면 번들 기본값으로 보정할 동기화 키들(예전 파일에 없던 키 대비).
_SYNC_BACKFILL = {
    "store_dir": data_repo.DEFAULT_STORE_DIR,
    "remote": data_repo.DATA_REPO_REMOTE,
    "branch": data_repo.DATA_REPO_BRANCH,
    "remote_url": data_repo.DATA_REPO_URL,
}


# v01.45 : 옛 "프로파일마다 브랜치" -> 데이터 폴더 변환.
# 저장 폴더(클론) 이름이 맞는 폴더를 가장 확실하게 알려 준다 - 프로파일의 branch 값이 클론과 어긋난 경우
# (예: soundAliance 프로파일 branch=Dnable 인데 클론 A0020_SA 는 SA 브랜치)를 바로잡는다.
_LEGACY_FOLDER_BY_STORE = {
    "a0020_sa": "SA",
    "a0030_src_rig": "src_rig",
    "a0010_meu": "MUE",
}
# 옛 branch 값 -> 데이터 폴더 (master 데이터는 Dnable 에 다 들어 있다).
_LEGACY_FOLDER_BY_BRANCH = {"": "Dnable", "master": "Dnable", "main": "Dnable", "private": "MUE"}
# 이 값들이면 옛 "프로파일 브랜치" 로 보고 main 으로 바꾼다.
_LEGACY_BRANCHES = {"", "master", "Dnable", "SA", "src_rig", "MUE", "private"}


# ------------------------------------------------------------------ helpers

def sanitize_name(name):
    """프로파일 이름을 파일명으로 안전하게. 금지문자는 '_' 로 치환, 양끝 공백 제거."""
    cleaned = "".join("_" if c in _INVALID_CHARS else c for c in (name or ""))
    return cleaned.strip()


def _check_scope(scope):
    if scope not in SCOPES:
        raise ValueError("unknown scope: {0!r}".format(scope))
    return scope


def profiles_dir(scope=SCOPE_LOCAL):
    """그 scope 의 프로파일 폴더. 공유 저장소를 모르면 공유는 ""."""
    _check_scope(scope)
    if scope == SCOPE_LOCAL:
        return PROFILES_DIR
    repo = shared_repo()
    return os.path.join(repo, *SHARED_PROFILES_REL.split("/")) if repo else ""


def _shared_local_dir():
    return os.path.join(PREFS_DIR, "shared_local")


def _profile_path(name, scope=SCOPE_LOCAL):
    folder = profiles_dir(scope)
    if not folder:
        raise ValueError("No shared profiles repository is set on this PC.")
    return os.path.join(folder, name + ".json")


def profile_path(name, scope=SCOPE_LOCAL):
    """프로파일 JSON 의 절대 경로(공유 저장소가 없으면 "")."""
    try:
        return _profile_path(name, scope)
    except ValueError:
        return ""


def _overlay_path(name):
    return os.path.join(_shared_local_dir(), name + ".json")


def _write_json_if_changed(path, data, sort_keys=False):
    """내용이 같으면 쓰지 않는다 - 공유 파일이 git 에서 괜히 바뀌지 않게(mtime · 줄끝 포함). 반환: 썼는지."""
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=sort_keys) + "\n"
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                if f.read() == text:
                    return False
        except OSError:
            pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return True


def split_shared(data):
    """세팅 dict -> (공유 파일에 쓸 값, 이 PC 에만 둘 값)."""
    shared = {k: v for k, v in (data or {}).items() if k not in LOCAL_ONLY_KEYS}
    local = {k: v for k, v in (data or {}).items() if k in LOCAL_ONLY_KEYS}
    return shared, local


def _read_json(path, fallback):
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return fallback


def _apply_defaults(data):
    """세팅 dict 에 DEFAULTS + 동기화 키 백필을 적용해 완전한 dict 로 만든다."""
    prefs = dict(DEFAULTS)
    if isinstance(data, dict):
        prefs.update(data)

    # 구버전(remote_url 키 없던 시절) 마이그레이션: 당시 기본 브랜치 "main" 은 데이터
    # 리포(master)와 어긋나므로 번들 브랜치로 교정. store_dir·author 등은 건드리지 않는다.
    if "remote_url" not in (data or {}) and prefs.get("branch") in ("", "main"):
        prefs["branch"] = data_repo.DATA_REPO_BRANCH

    for key, default in _SYNC_BACKFILL.items():
        if not prefs.get(key):
            prefs[key] = default

    # v01.45 : 프로파일 브랜치 -> 데이터 폴더 (data_folder 가 이미 있으면 손대지 않는다).
    if not prefs.get("data_folder"):
        store_name = os.path.basename(os.path.normpath(prefs.get("store_dir") or "")).lower()
        old_branch = (data or {}).get("branch", "") if isinstance(data, dict) else ""
        prefs["data_folder"] = (_LEGACY_FOLDER_BY_STORE.get(store_name)
                                or _LEGACY_FOLDER_BY_BRANCH.get(old_branch, old_branch)
                                or data_repo.DEFAULT_DATA_FOLDER)
    if prefs.get("branch") in _LEGACY_BRANCHES:
        prefs["branch"] = data_repo.DATA_REPO_BRANCH
    # 더 쓰지 않는 저장소(비공개 저장소) -> 대체 저장소. store_dir 은 자동으로 바꾸지 않는다(PC 마다 다르다).
    retired = data_repo.RETIRED_REPO_URLS.get((prefs.get("remote_url") or "").strip())
    if retired:
        prefs["remote_url"] = retired
    for key in PATH_KEYS:
        if isinstance(prefs.get(key), str):
            prefs[key] = ui_path(prefs[key])
    return prefs


def data_dir_of(prefs):
    """프로파일 세팅 -> 실제 데이터 폴더(records · thumbs · lineage · path_structures 의 부모).

    git 모드 = <store_dir>/profiles/<data_folder>, local 모드 = Shared Folder 그대로(폴더 규칙 없음).
    A00211_RefLineage 도 이 함수로 경로를 만든다(단일 소스)."""
    if (prefs or {}).get("source_mode") == "local":
        return ui_path(prefs.get("local_dir", "") or "")
    store = (prefs or {}).get("store_dir", "") or ""
    if not store:
        return ""
    folder = (prefs.get("data_folder") or data_repo.DEFAULT_DATA_FOLDER).strip()
    return ui_path(os.path.join(store, data_repo.DATA_PROFILES_DIR, folder))


# ----------------------------------------------------------------- profiles

def list_profiles(scope=SCOPE_LOCAL):
    """그 scope 폴더의 프로파일 이름 목록(대소문자 무시 정렬)."""
    folder = profiles_dir(scope)
    if not folder or not os.path.isdir(folder):
        return []
    names = [
        fn[:-5] for fn in os.listdir(folder)
        if fn.lower().endswith(".json")
    ]
    return sorted(names, key=str.lower)


def list_all_profiles():
    """[(scope, name)] - 공유 먼저, 그다음 로컬 (각각 이름순).
    v01.69 : 공유가 위(사용자 요청) - Profile 콤보 맨 위에 '[Shared]' 가 온다. 활성이 사라졌을 때 고르는 첫 항목도 공유."""
    return ([(SCOPE_SHARED, n) for n in list_profiles(SCOPE_SHARED)]
            + [(SCOPE_LOCAL, n) for n in list_profiles(SCOPE_LOCAL)])


def profile_exists(name, scope=SCOPE_LOCAL):
    path = profile_path(name, scope)
    return bool(path) and os.path.isfile(path)


def load_profile(name, scope=SCOPE_LOCAL):
    """프로파일을 읽어 DEFAULTS 적용한 완전한 세팅 dict 반환.
    공유면 공유 파일 + 이 PC 의 값(shared_local). 이 PC 에 Store Repo 가 없으면 공유 저장소."""
    if scope == SCOPE_LOCAL:
        return _apply_defaults(_read_json(_profile_path(name), {}))
    _check_scope(scope)
    path = profile_path(name, scope)
    raw = _read_json(path, {}) if path else {}
    raw = dict(raw) if isinstance(raw, dict) else {}
    for key in LOCAL_ONLY_KEYS:                     # 공유 파일에 들어 있어도(손으로 넣은 경우) PC 값이 우선
        raw.pop(key, None)
    overlay = _read_json(_overlay_path(name), {})
    if isinstance(overlay, dict):
        raw.update({k: v for k, v in overlay.items() if k in LOCAL_ONLY_KEYS})
    if not raw.get("store_dir"):
        raw["store_dir"] = shared_repo()
    return _apply_defaults(raw)


def save_profile(name, data, scope=SCOPE_LOCAL):
    """세팅 dict 를 프로파일 JSON 으로 저장하고 경로 반환.
    공유면 공유 값은 공유 파일(키 정렬 - git diff 가 작게), PC 값은 shared_local 로 나눠 쓴다. 바뀐 게 없으면 안 쓴다."""
    if scope == SCOPE_LOCAL:
        os.makedirs(PROFILES_DIR, exist_ok=True)
        path = _profile_path(name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return path
    _check_scope(scope)
    path = _profile_path(name, scope)                 # 공유 저장소가 없으면 ValueError
    shared, local = split_shared(data)
    _write_json_if_changed(path, shared, sort_keys=True)
    _write_json_if_changed(_overlay_path(name), local)
    return path


def delete_profile(name, scope=SCOPE_LOCAL):
    """프로파일 JSON 삭제(없으면 무시). 공유면 이 PC 의 값(shared_local)도 지운다."""
    paths = [profile_path(name, scope)]
    if scope == SCOPE_SHARED:
        paths.append(_overlay_path(name))
    for path in paths:
        if not path:
            continue
        try:
            os.remove(path)
        except OSError:
            pass


def rename_profile(old, new, scope=SCOPE_LOCAL):
    """프로파일 파일명을 바꾼다(같은 scope 안). 활성 프로파일이면 active 도 갱신."""
    # rename 후엔 get_active() 가 (옛 파일이 사라져) active 를 자가복구하므로,
    # 활성 여부는 rename 전에 raw 로 읽어둔다.
    was_active = (_read_active_raw() == (scope, old))
    os.replace(_profile_path(old, scope), _profile_path(new, scope))
    if scope == SCOPE_SHARED and os.path.isfile(_overlay_path(old)):
        os.replace(_overlay_path(old), _overlay_path(new))
    if was_active:
        set_active(new, scope)


def share_profile(name, overwrite=False):
    """로컬 프로파일 -> 공유 프로파일 (**옮긴다** - 로컬 파일은 지운다). 반환: 공유 파일 경로.
    공유에 같은 이름이 있으면 overwrite=False 는 ValueError, True 면 이 PC 의 값으로 교체."""
    if not profile_exists(name, SCOPE_LOCAL):
        raise ValueError("Local profile '{0}' not found.".format(name))
    if not shared_repo():
        raise ValueError("No shared profiles repository is set on this PC.")
    if profile_exists(name, SCOPE_SHARED) and not overwrite:
        raise ValueError("A shared profile named '{0}' already exists.".format(name))
    was_active = (_read_active_raw() == (SCOPE_LOCAL, name))
    # 기본값을 채운 완전한 값으로 - 그래야 다음 저장(화면 값)이 같은 내용이라 공유 파일이 괜히 바뀌지 않는다.
    data = load_profile(name, SCOPE_LOCAL)
    path = save_profile(name, data, SCOPE_SHARED)
    os.remove(_profile_path(name, SCOPE_LOCAL))
    if was_active:
        set_active(name, SCOPE_SHARED)
    return path


def make_local_profile(name, keep_shared=False, overwrite=False):
    """공유 프로파일 -> 로컬 프로파일 (공유 값 + 이 PC 의 값을 합쳐 로컬 JSON 하나로). 반환: 로컬 파일 경로.
    keep_shared=False 면 공유 파일 · 이 PC 의 값을 지운다(옮기기 - 다른 PC 는 Pull 뒤 사라진다), True 면 복사.
    로컬에 같은 이름이 있으면 overwrite=False 는 ValueError."""
    if not profile_exists(name, SCOPE_SHARED):
        raise ValueError("Shared profile '{0}' not found.".format(name))
    if profile_exists(name, SCOPE_LOCAL) and not overwrite:
        raise ValueError("A local profile named '{0}' already exists.".format(name))
    was_active = (_read_active_raw() == (SCOPE_SHARED, name))
    data = load_profile(name, SCOPE_SHARED)
    path = save_profile(name, data, SCOPE_LOCAL)
    if not keep_shared:
        delete_profile(name, SCOPE_SHARED)
        if was_active:
            set_active(name, SCOPE_LOCAL)
    return path


# ------------------------------------------------------------- shared repo (v01.68)

def configured_shared_repo():
    """active.json 에 적힌 공유 저장소(없으면 "")."""
    value = _read_active_dict().get(SHARED_REPO_KEY, "")
    return ui_path(value) if isinstance(value, str) and value else ""


def discover_shared_repo():
    """설정이 없을 때 - 로컬 프로파일들의 Store Repo 중 shared_profiles/ 가 있는 첫 저장소(새 PC 에서 Pull 만 하면 보이게)."""
    seen = set()
    for name in list_profiles(SCOPE_LOCAL):
        data = _read_json(_profile_path(name), {})
        store = (data.get("store_dir") or "") if isinstance(data, dict) else ""
        if not store:
            continue
        key = os.path.normcase(os.path.normpath(store))
        if key in seen:
            continue
        seen.add(key)
        if os.path.isdir(os.path.join(store, *SHARED_PROFILES_REL.split("/"))):
            return ui_path(store)
    return ""


def shared_repo():
    """지금 쓰는 공유 저장소. 설정된 경로가 있는 폴더면 그것, 아니면 discover_shared_repo(), 그것도 없으면 ""."""
    configured = configured_shared_repo()
    if configured and os.path.isdir(configured):
        return configured
    return discover_shared_repo()


def shared_repo_missing():
    """설정은 돼 있는데 그 폴더가 이 PC 에 없으면 그 경로. 아니면 ""."""
    configured = configured_shared_repo()
    return configured if configured and not os.path.isdir(configured) else ""


def set_shared_repo(path):
    """이 PC 의 공유 저장소를 정한다("" = 자동 찾기)."""
    data = _read_active_dict()
    data[SHARED_REPO_KEY] = ui_path(path) if path else ""
    _write_active_dict(data)


def _ensure_setup():
    """profiles 폴더 보장 + 구 prefs.json 마이그레이션 + 최소 1개 프로파일 보장."""
    os.makedirs(PROFILES_DIR, exist_ok=True)

    if list_profiles() or list_profiles(SCOPE_SHARED):     # v01.68 : 공유만 있어도 된다
        return

    # 구버전 단일 prefs.json 이 있으면 Default 로 옮긴다(원본은 .bak 으로 보존).
    if os.path.isfile(PREFS_PATH):
        legacy = _read_json(PREFS_PATH, {})
        save_profile(DEFAULT_PROFILE, legacy if isinstance(legacy, dict) else {})
        set_active(DEFAULT_PROFILE)
        try:
            os.replace(PREFS_PATH, PREFS_PATH + ".bak")
        except OSError:
            pass
    else:
        save_profile(DEFAULT_PROFILE, dict(DEFAULTS))
        set_active(DEFAULT_PROFILE)


# ------------------------------------------------------------ active profile

def _read_active_dict():
    data = _read_json(ACTIVE_PATH, None)
    return dict(data) if isinstance(data, dict) else {}


def _write_active_dict(data):
    os.makedirs(PREFS_DIR, exist_ok=True)
    with open(ACTIVE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _read_active_raw():
    """active.json 의 (scope, name) 을 보정 없이 읽는다. scope 가 없으면 local(v01.67 이하). 없으면 None."""
    data = _read_active_dict()
    if data.get("active"):
        scope = data.get(ACTIVE_SCOPE_KEY) or SCOPE_LOCAL
        return (scope if scope in SCOPES else SCOPE_LOCAL, data.get("active"))
    return None


def get_active_ref():
    """현재 활성 프로파일 (scope, name) - 항상 존재하는 것으로 보정한다."""
    _ensure_setup()

    active = _read_active_raw()
    profiles = list_all_profiles()
    if active not in profiles:
        active = profiles[0] if profiles else (SCOPE_LOCAL, DEFAULT_PROFILE)
        set_active(active[1], active[0])
    return active


def get_active():
    """현재 활성 프로파일 이름(호환용 - scope 가 필요하면 get_active_ref)."""
    return get_active_ref()[1]


def set_active(name, scope=SCOPE_LOCAL):
    """활성 프로파일을 저장. active.json 의 다른 값(shared_repo)은 보존한다."""
    data = _read_active_dict()
    data["active"] = name
    data[ACTIVE_SCOPE_KEY] = _check_scope(scope)
    _write_active_dict(data)


# --------------------------------------------------- back-compat single API

def load():
    """활성 프로파일의 세팅 dict 를 반환(구 단일 prefs.load() 호환).

    다른 호출부(예: A00211_RefLineage)가 그대로 동작하도록 시그니처/반환형을 유지한다.
    """
    scope, name = get_active_ref()
    return load_profile(name, scope)


def save(prefs):
    """세팅 dict 를 활성 프로파일에 저장(구 단일 prefs.save() 호환). 경로 반환."""
    scope, name = get_active_ref()
    return save_profile(name, prefs, scope)
