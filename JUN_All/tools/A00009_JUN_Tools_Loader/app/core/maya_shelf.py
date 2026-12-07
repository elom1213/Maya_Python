# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - MayaShelfBackend: 셸프 관련 maya.cmds / mel 호출을 모두 여기에 (GUI 마야 전용)
#
# 마야 2024 MEL 소스로 확인한 동작 (계획서 2장, 0장 표):
#   - 탭 i 의 optionVar: shelfName<i> · shelfFile<i>(예: shelf_Custom, Custom 은 shelf_Shelf1 일 수 있음) · shelfLoad<i>
#   - shelfLoad<i> 는 prefs 에 남는 값이라 "이번 세션에 버튼이 있다" 를 뜻하지 않는다 -> is_loaded 는 자식 수만 본다(v01.01).
#   - 게으른 로드: 안 열어 본 탭은 자식 0. `loadShelf <i>` (startup/shelf.mel) 가 자식이 0 일 때 setParent 후
#     eval(shelfFile<i>) 로 버튼을 만들고 shelfLoad<i> = 1.
#   - saveShelf <shelfLayout> <경로(확장자 없이)> -> 마야가 .mel 을 붙인다 (addNewShelfTab.mel 이 그렇게 부름).
#   - loadNewShelf "<.../shelf_X.mel>" -> source + addNewShelfTab X. 같은 이름이 있으면 error.
#   - deleteShelfTab 은 확인창을 띄우므로 쓰지 않는다 - 덮어쓰기는 탭을 비우고 그 자리에서 source (탭 위치 유지).
# 이 모듈은 mayapy 에서 시험할 수 없다(셸프 = GUI). 순서 시험은 tests/fake_backend 로 한다.

import os
import tempfile

import maya.cmds as cmds
import maya.mel as mel


def _mel_path(path):
    return path.replace("\\", "/").replace('"', '\\"')


class MayaShelfBackend(object):

    def __init__(self):
        self._tmp = None

    # ------------------------------------------------------------------ 기본

    def top_level(self):
        return mel.eval("$jtl_tmp = $gShelfTopLevel")

    def _layout(self, name):
        return "{0}|{1}".format(self.top_level(), name)

    def tab_names(self):
        top = self.top_level()
        if not top or not cmds.shelfTabLayout(top, exists=True):
            return []
        return cmds.shelfTabLayout(top, q=True, childArray=True) or []

    def tab_index(self, name):
        """optionVar 번호 (1부터). 못 찾으면 탭 순서로."""
        n = cmds.shelfTabLayout(self.top_level(), q=True, numberOfChildren=True) or 0
        for i in range(1, n + 1):
            key = "shelfName%d" % i
            if cmds.optionVar(exists=key) and cmds.optionVar(q=key) == name:
                return i
        names = self.tab_names()
        return names.index(name) + 1 if name in names else None

    def _children(self, name):
        try:
            return cmds.shelfLayout(self._layout(name), q=True, childArray=True) or []
        except RuntimeError:
            return []

    def is_loaded(self, name):
        """버튼(자식)이 실제로 있는지만 본다.
        ★ optionVar shelfLoad<i> 는 보지 않는다 - prefs 에 지난 세션 값(1)이 남아, 이번 세션에 안 연 탭(자식 0)을
        '로드됨' 으로 잘못 보고 빈 셸프를 저장했다 (v01.00 버그, JUN_01_Def_01 버튼 50 개 -> 0 개, 2026-12-07)."""
        return bool(self._children(name))

    def ensure_loaded(self, name):
        """안 열어 본 탭의 버튼을 마야 자신의 loadShelf 로 만든다."""
        i = self.tab_index(name)
        if not i:
            return False
        try:
            mel.eval("loadShelf %d" % i)
        except RuntimeError:
            return False
        return self.is_loaded(name)

    def button_count(self, name):
        count = 0
        for c in self._children(name):
            try:
                if cmds.objectTypeUI(c) == "shelfButton":
                    count += 1
            except RuntimeError:                 # 구분선 등 (메모 shelf-childarray-has-separators)
                continue
        return count

    def shelf_file_name(self, name):
        i = self.tab_index(name)
        key = "shelfFile%d" % i if i else None
        if key and cmds.optionVar(exists=key):
            value = cmds.optionVar(q=key)
            if value:
                return os.path.basename(str(value)).replace(".mel", "")
        return "shelf_" + name

    def user_shelf_dir(self):
        dirs = [d for d in (cmds.internalVar(userShelfDir=True) or "").split(";") if d]
        for d in dirs:
            if d.replace("\\", "/").rstrip("/").endswith("prefs/shelves"):
                return d
        return dirs[0] if dirs else ""

    def factory_shelf_dir(self):
        loc = os.environ.get("MAYA_LOCATION", "")
        return os.path.join(loc, "scripts", "shelves") if loc else ""

    def user_icon_dir(self):
        return cmds.internalVar(userBitmapsDir=True) or ""

    def icon_search_dirs(self):
        return [d for d in (self.user_icon_dir(),) if d]

    def maya_version(self):
        return str(cmds.about(version=True))

    def user_app_dir(self):
        return cmds.internalVar(userAppDir=True)

    # ------------------------------------------------------------------ 저장

    def _tmp_dir(self):
        if not self._tmp or not os.path.isdir(self._tmp):
            self._tmp = tempfile.mkdtemp(prefix="JUN_Tools_Loader_save_")
        return self._tmp

    def _save_to(self, name, base_no_ext):
        mel.eval('saveShelf "{0}" "{1}"'.format(self._layout(name), _mel_path(base_no_ext)))
        for cand in (base_no_ext + ".mel", base_no_ext, base_no_ext + ".mel.mel"):
            if os.path.isfile(cand):
                return cand
        return None

    def save_shelf_text(self, name):
        base = os.path.join(self._tmp_dir(), "shelf_" + name)
        for cand in (base + ".mel", base):
            if os.path.isfile(cand):
                os.remove(cand)
        path = self._save_to(name, base)
        if not path:
            return None
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    def persist_shelf(self, name):
        d = self.user_shelf_dir()
        if d:
            self._save_to(name, os.path.join(d, self.shelf_file_name(name)))

    # ------------------------------------------------------------------ 불러오기

    def refill_shelf(self, name, staged_path):
        """탭을 비우고 그 자리에서 staged 파일의 shelf_<name>() 을 부른다 (탭 위치 · optionVar 유지)."""
        layout = self._layout(name)
        for c in self._children(name):
            try:
                cmds.deleteUI(c)
            except RuntimeError:
                pass
        cmds.setParent(layout)
        mel.eval('source "{0}"; shelf_{1}();'.format(_mel_path(staged_path), name))
        i = self.tab_index(name)
        if i:
            cmds.optionVar(intValue=("shelfLoad%d" % i, 1))
        # 파일 이름이 shelf_<name> 이 아니어도(Custom = shelf_Shelf1) 다음 시작 때 같은 버튼이 나오도록
        # persist_shelf 가 shelfFile<i> 이름으로 저장한다.

    def create_shelf(self, name, staged_path):
        mel.eval('loadNewShelf "{0}"'.format(_mel_path(staged_path)))
        i = self.tab_index(name)
        if i and not self._children(name):
            mel.eval("loadShelf %d" % i)

    def select_tab(self, name):
        try:
            cmds.shelfTabLayout(self.top_level(), e=True, selectTab=name)
        except RuntimeError:
            pass
