# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - 이 PC 설정 (settings.json, 순수 - Qt/maya 없음)
#
# 위치 = <userAppDir>/JUN_Tools_Loader/settings.json (마야 버전 무관 - optionVar 는 버전마다 prefs 가 따로라 안 씀).
# 프로파일 저장소 위치는 고정: <userAppDir>/JUN_Tools_Loader/repo (사용자 결정 2026-12-07, 계획서 D1).

import copy
import json
import os

APP_DIR_NAME = "JUN_Tools_Loader"
REPO_DIR_NAME = "repo"
FILE_NAME = "settings.json"

DEFAULT_REMOTE_URL = "https://github.com/elom1213/JUN_Tools_Loader_repo.git"     # 사용자 지정 2026-12-07

DEFAULTS = {
    "remote_url": DEFAULT_REMOTE_URL,
    "branch": "main",
    "last_profile": "",
    "path_remap": [],             # [[from, to], ...] - 불러올 때만 치환
}


def default_app_dir(user_app_dir):
    """user_app_dir = cmds.internalVar(userAppDir=True) (예: C:/Users/USER/Documents/maya/)."""
    return os.path.normpath(os.path.join(user_app_dir, APP_DIR_NAME))


def repo_dir_of(app_dir):
    return os.path.join(app_dir, REPO_DIR_NAME)


class Settings(object):

    def __init__(self, app_dir):
        self.app_dir = app_dir
        self.path = os.path.join(app_dir, FILE_NAME)
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    @property
    def repo_dir(self):
        return repo_dir_of(self.app_dir)

    def load(self):
        """없으면 기본값. 깨진 파일은 settings.json.bad 로 비켜 두고 기본값."""
        self.data = copy.deepcopy(DEFAULTS)
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict):
                raise ValueError("not an object")
        except Exception:
            try:
                os.replace(self.path, self.path + ".bad")
            except OSError:
                pass
            return
        for key in DEFAULTS:
            if key in loaded:
                self.data[key] = loaded[key]
        self.data["path_remap"] = [list(p)[:2] for p in (self.data.get("path_remap") or [])
                                   if isinstance(p, (list, tuple)) and len(p) >= 2]

    def save(self):
        """임시 파일에 쓰고 교체 (원자적)."""
        os.makedirs(self.app_dir, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, self.path)

    def get(self, key):
        return self.data.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        self.data[key] = value
