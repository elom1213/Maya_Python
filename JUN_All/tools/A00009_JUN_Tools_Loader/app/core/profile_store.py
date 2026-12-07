# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - 프로파일 폴더 CRUD (순수 - Qt/maya 없음)
#
# <repo>/profiles/<Name>/
#     profile.json
#     shelves/shelf_<shelf>.mel     (토큰화된 셸프 파일)
#     icons/<file>                  (동봉 아이콘)
#
# Save = 스냅샷 교체 (계획서 D2): 체크한 셸프가 그 프로파일의 전부가 된다.
# Default 는 폴더가 없는 가상 프로파일(마야 공장 셸프) - 여기서 만들 수 없다.

import datetime
import json
import os
import shutil

DEFAULT_NAME = "Default"
FORMAT = 1
PROFILES_DIR = "profiles"
PROFILE_FILE = "profile.json"
SHELVES_DIR = "shelves"
ICONS_DIR = "icons"
TMP_DIR = ".tmp_snapshot"
MAX_NAME = 64

_BAD = '<>:"/\\|?*'
_RESERVED = set(["CON", "PRN", "AUX", "NUL"] + ["COM%d" % i for i in range(1, 10)] +
                ["LPT%d" % i for i in range(1, 10)])


def now_text():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


class ProfileStore(object):

    def __init__(self, repo_dir):
        self.repo_dir = repo_dir
        self.root = os.path.join(repo_dir, PROFILES_DIR)

    # ------------------------------------------------------------------ 이름

    def path(self, name, *parts):
        return os.path.join(self.root, name, *parts)

    def list_names(self):
        if not os.path.isdir(self.root):
            return []
        names = [n for n in os.listdir(self.root)
                 if os.path.isfile(os.path.join(self.root, n, PROFILE_FILE))]
        return sorted(names, key=lambda n: n.lower())

    def _find(self, name):
        """대소문자 무시로 같은 이름의 실제 폴더 이름."""
        for n in self.list_names():
            if n.lower() == name.lower():
                return n
        return None

    def validate_name(self, name, exclude=None):
        """(ok, message). exclude = Rename 할 때 자기 이름(대소문자만 바꾸기 허용)."""
        name = (name or "").strip()
        if not name:
            return False, "Profile name is empty."
        if len(name) > MAX_NAME:
            return False, "Profile name is longer than {0} characters.".format(MAX_NAME)
        bad = [ch for ch in name if ch in _BAD or ord(ch) < 32]
        if bad:
            return False, "Profile name cannot contain {0}".format(" ".join(sorted(set(
                repr(ch) if ord(ch) < 32 else ch for ch in bad))))
        if name.endswith("."):
            return False, "Profile name cannot end with '.'."
        if name.split(".")[0].upper() in _RESERVED:
            return False, "'{0}' is a reserved name in Windows.".format(name)
        if name.lower() == DEFAULT_NAME.lower():
            return False, "'{0}' is the built-in profile (Maya's own shelves).".format(DEFAULT_NAME)
        found = self._find(name)
        if found and not (exclude and found.lower() == exclude.lower()):
            return False, "Profile '{0}' already exists.".format(found)
        return True, ""

    # ------------------------------------------------------------------ CRUD

    def create(self, name):
        name = (name or "").strip()
        ok, msg = self.validate_name(name)
        if not ok:
            return False, msg
        try:
            os.makedirs(self.path(name, SHELVES_DIR), exist_ok=True)
            os.makedirs(self.path(name, ICONS_DIR), exist_ok=True)
            stamp = now_text()
            self._write_json(name, {"format": FORMAT, "name": name, "created": stamp, "updated": stamp,
                                    "maya_version": "", "shelves": [], "icons": [], "tokens": []})
        except OSError as e:
            return False, "Could not create profile '{0}': {1}".format(name, e)
        return True, "Created profile '{0}'.".format(name)

    def rename(self, old, new):
        new = (new or "").strip()
        real = self._find(old)
        if not real:
            return False, "Profile '{0}' not found.".format(old)
        if real == new:
            return True, "Name unchanged."
        ok, msg = self.validate_name(new, exclude=real)
        if not ok:
            return False, msg
        try:
            src = self.path(real)
            if real.lower() == new.lower():                   # 대소문자만 - Windows 는 임시 이름을 거친다
                tmp = self.path(real + ".renaming")
                os.rename(src, tmp)
                os.rename(tmp, self.path(new))
            else:
                os.rename(src, self.path(new))
            data = self.read(new) or {}
            data["name"] = new
            data["updated"] = now_text()
            self._write_json(new, data)
        except OSError as e:
            return False, "Could not rename '{0}': {1}".format(real, e)
        return True, "Renamed profile '{0}' to '{1}'.".format(real, new)

    def delete(self, name):
        real = self._find(name)
        if not real:
            return False, "Profile '{0}' not found.".format(name)
        try:
            shutil.rmtree(self.path(real))
        except OSError as e:
            return False, "Could not delete '{0}': {1}".format(real, e)
        return True, "Deleted profile '{0}'.".format(real)

    # ------------------------------------------------------------------ 읽기

    def read(self, name):
        """profile.json dict 또는 None. format 이 이 툴보다 새로우면 data["_too_new"] = True."""
        real = self._find(name) or name
        p = self.path(real, PROFILE_FILE)
        if not os.path.isfile(p):
            return None
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        if int(data.get("format", 0) or 0) > FORMAT:
            data["_too_new"] = True
        data.setdefault("shelves", [])
        data["shelves"] = sorted(data["shelves"], key=lambda s: s.get("order", 0))
        return data

    def shelf_names(self, name):
        data = self.read(name)
        return [s.get("name") for s in (data or {}).get("shelves", [])]

    def shelf_file(self, name, shelf_entry):
        return self.path(self._find(name) or name, *shelf_entry.get("file", "").split("/"))

    def _write_json(self, name, data, folder=None):
        folder = folder or self.path(name)
        tmp = os.path.join(folder, PROFILE_FILE + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, os.path.join(folder, PROFILE_FILE))

    # ------------------------------------------------------------------ 저장

    def diff_snapshot(self, name, shelf_names):
        """(added, updated, removed) - Save 확인창용."""
        old = self.shelf_names(name)
        old_l = set(n.lower() for n in old)
        new_l = set(n.lower() for n in shelf_names)
        added = [n for n in shelf_names if n.lower() not in old_l]
        updated = [n for n in shelf_names if n.lower() in old_l]
        removed = [n for n in old if n.lower() not in new_l]
        return added, updated, removed

    def write_snapshot(self, name, shelves, icons, tokens, maya_version):
        """shelves = [{"name", "text", "buttons", "separators"}] (탭 순서),
        icons = {"file.png": "<원본 절대 경로>"}. 성공하면 (True, msg), 실패하면 기존 내용 그대로 (False, msg)."""
        real = self._find(name)
        if not real:
            return False, "Profile '{0}' not found.".format(name)
        base = self.path(real)
        tmp = os.path.join(base, TMP_DIR)
        old = self.read(real) or {}
        try:
            if os.path.isdir(tmp):
                shutil.rmtree(tmp)
            os.makedirs(os.path.join(tmp, SHELVES_DIR))
            os.makedirs(os.path.join(tmp, ICONS_DIR))
            entries = []
            for order, s in enumerate(shelves):
                rel = "{0}/shelf_{1}.mel".format(SHELVES_DIR, s["name"])
                with open(os.path.join(tmp, *rel.split("/")), "w", encoding="utf-8", newline="\n") as f:
                    f.write(s["text"])
                entries.append({"name": s["name"], "file": rel, "order": order,
                                "buttons": int(s.get("buttons", 0)), "separators": int(s.get("separators", 0))})
            icon_list = []
            for file_name, src in sorted(icons.items()):
                shutil.copy2(src, os.path.join(tmp, ICONS_DIR, file_name))
                icon_list.append("{0}/{1}".format(ICONS_DIR, file_name))
            data = {"format": FORMAT, "name": real, "created": old.get("created") or now_text(),
                    "updated": now_text(), "maya_version": maya_version or "",
                    "shelves": entries, "icons": icon_list, "tokens": sorted(tokens or [])}
            self._write_json(real, data, folder=tmp)
        except Exception as e:
            shutil.rmtree(tmp, ignore_errors=True)
            return False, "Could not save profile '{0}': {1}".format(real, e)

        # 교체 - 여기부터는 파일 이동뿐
        try:
            for sub in (SHELVES_DIR, ICONS_DIR):
                dst = os.path.join(base, sub)
                if os.path.isdir(dst):
                    shutil.rmtree(dst)
                os.replace(os.path.join(tmp, sub), dst)
            os.replace(os.path.join(tmp, PROFILE_FILE), os.path.join(base, PROFILE_FILE))
        except Exception as e:
            return False, "Profile '{0}' may be incomplete: {1}".format(real, e)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        return True, "Saved {0} shelf(s) to '{1}'.".format(len(shelves), real)
