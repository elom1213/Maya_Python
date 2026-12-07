# -*- coding: utf-8 -*-
# A00009 시험 대역: MayaShelfBackend 와 같은 메서드를 파일 시스템 + dict 로 흉내 낸다.
#   탭 = {"name", "loaded", "text"(로드된 탭의 현재 내용) }, 사용자 셸프 폴더 · 공장 폴더 · 아이콘 폴더 = 임시 폴더.
#   흉내 내는 마야 규칙 (계획서 2장): 안 열어 본 탭은 버튼 0 · loadNewShelf 는 같은 이름이면 error ·
#   제자리 채우기는 탭 순서 유지 · 새 탭은 맨 뒤.
import os
import re

import _common  # noqa: F401  (경로)
from tools.A00009_JUN_Tools_Loader.app.core import mel_shelf as MS


class FakeShelfBackend(object):

    def __init__(self, root):
        self.root = root
        self.user_dir = os.path.join(root, "prefs", "shelves")
        self.factory_dir = os.path.join(root, "maya_install", "scripts", "shelves")
        self.icon_dir = os.path.join(root, "prefs", "icons")
        for d in (self.user_dir, self.factory_dir, self.icon_dir):
            os.makedirs(d, exist_ok=True)
        self.tabs = []                 # [{"name", "loaded", "text", "file"}]
        self.calls = []
        self.fail_on = set()           # 이 이름의 셸프는 refill/create 에서 예외

    # ----------------------------------------------------------- 준비 (시험용)

    def add_tab(self, name, text, loaded=True, file_name=None, write_file=True, load_fails=False):
        """loaded=False = 이번 세션에 안 연 탭(버튼 0). load_fails = loadShelf 가 버튼을 못 만드는 탭(v01.00 버그 재현용)."""
        file_name = file_name or "shelf_" + name
        if write_file:
            with open(os.path.join(self.user_dir, file_name + ".mel"), "w", encoding="utf-8") as f:
                f.write(MS.set_proc_name(text, file_name[len("shelf_"):]) or text)
        self.tabs.append({"name": name, "loaded": loaded, "text": text if loaded else None, "file": file_name,
                          "load_fails": load_fails})

    def tab(self, name):
        for t in self.tabs:
            if t["name"] == name:
                return t
        return None

    # ----------------------------------------------------------- backend API

    def tab_names(self):
        return [t["name"] for t in self.tabs]

    def is_loaded(self, name):
        # 실제 backend 와 같이 "버튼이 있는지" 만 본다.
        # lies_loaded = v01.00 실제 backend 처럼 optionVar(shelfLoad=1, 지난 세션 값)를 믿고 '로드됨' 이라 답하는 탭
        t = self.tab(name)
        if t and t.get("lies_loaded"):
            return True
        return self.button_count(name) > 0

    def ensure_loaded(self, name):
        t = self.tab(name)
        self.calls.append(("ensure_loaded", name))
        path = os.path.join(self.user_dir, t["file"] + ".mel") if t else ""
        if t and t.get("load_fails"):
            t["loaded"] = True                    # 마야 optionVar 는 1 이 되지만 버튼은 없다
            return False
        if t and os.path.isfile(path):
            t["text"] = open(path, encoding="utf-8").read()
            t["loaded"] = True
        return self.is_loaded(name)

    def button_count(self, name):
        t = self.tab(name)
        if not t or not t["text"]:
            return 0
        return MS.summarize(t["text"])["buttons"]

    def save_shelf_text(self, name):
        t = self.tab(name)
        if not t:
            return None
        if not t["text"]:                         # 빈 shelfLayout 을 saveShelf = 버튼 없는 프로시저
            return "global proc shelf_{0} () {{\n    global string $gBuffStr;\n\n}}\n".format(name)
        # saveShelf 는 파일 이름으로 프로시저 이름을 쓴다고 가정
        return MS.set_proc_name(t["text"], name)

    def shelf_file_name(self, name):
        t = self.tab(name)
        return t["file"] if t else "shelf_" + name

    def user_shelf_dir(self):
        return self.user_dir

    def factory_shelf_dir(self):
        return self.factory_dir

    def user_icon_dir(self):
        return self.icon_dir

    def icon_search_dirs(self):
        return [self.icon_dir]

    def maya_version(self):
        return "2024"

    def user_app_dir(self):
        return os.path.join(self.root, "maya_app") + "/"

    def persist_shelf(self, name):
        t = self.tab(name)
        self.calls.append(("persist", name))
        with open(os.path.join(self.user_dir, t["file"] + ".mel"), "w", encoding="utf-8") as f:
            f.write(MS.set_proc_name(t["text"], t["file"][len("shelf_"):]))

    def refill_shelf(self, name, staged_path):
        self.calls.append(("refill", name))
        if name in self.fail_on:
            raise RuntimeError("fake failure")
        t = self.tab(name)
        text = open(staged_path, encoding="utf-8").read()
        assert MS.proc_name_matches(text, name), "staged proc name must match"
        t["text"] = text
        t["loaded"] = True

    def create_shelf(self, name, staged_path):
        self.calls.append(("create", name))
        if name in self.fail_on:
            raise RuntimeError("fake failure")
        base = os.path.basename(staged_path)
        m = re.match(r"shelf_(.+)\.mel$", base)
        assert m and m.group(1) == name, "loadNewShelf takes the name from the file"
        if self.tab(name):
            raise RuntimeError("Shelf already exists")
        text = open(staged_path, encoding="utf-8").read()
        self.tabs.append({"name": name, "loaded": True, "text": text, "file": "shelf_" + name})

    def select_tab(self, name):
        self.calls.append(("select", name))
