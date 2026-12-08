# -*- coding: utf-8 -*-
# A00009_JUN_Tools_Loader - 오프스크린 UI 시험 (계획서 11-3 U1~U7 + 저장소 버튼). mayapy.
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_ui_offscreen.py
# 대역 backend(셸프) + 대역 ask_* (다이얼로그를 띄우지 않음) + 임시 bare 원격. QApplication 은 standalone 보다 먼저.
import os
import shutil
import subprocess
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide2.QtWidgets import QApplication        # noqa: E402
from PySide2.QtCore import Qt                     # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone                            # noqa: E402
maya.standalone.initialize(name="python")

from _common import check, finish, shelf_text     # noqa: E402
from fake_backend import FakeShelfBackend         # noqa: E402
from Framework.themes.theme_manager import ThemeManager                 # noqa: E402
from tools.A00009_JUN_Tools_Loader.app.core import mel_shelf as MS     # noqa: E402
from tools.A00009_JUN_Tools_Loader.app.ui import main_window as MW     # noqa: E402

WORK = tempfile.mkdtemp(prefix="jtl_ui_")
for k, v in {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@example.com",
             "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@example.com"}.items():
    os.environ[k] = v
bare = os.path.join(WORK, "remote.git")
subprocess.run(["git", "init", "--bare", "-q", bare], check=True)

be = FakeShelfBackend(os.path.join(WORK, "maya"))
be.add_tab("Custom", shelf_text("shelf_Custom", 3))
be.add_tab("Anim", shelf_text("shelf_Anim", 2))
be.add_tab("Lazy", shelf_text("shelf_Lazy", 4), loaded=False)
for name, n in (("General", 22), ("Rigging", 5), ("Shelf1", 0)):
    with open(os.path.join(be.factory_dir, "shelf_{0}.mel".format(name)), "w") as f:
        f.write(shelf_text("shelf_" + name, n))

app_dir = os.path.join(WORK, "app")
os.makedirs(app_dir)
with open(os.path.join(app_dir, "settings.json"), "w") as f:
    f.write('{"remote_url": "%s"}' % bare.replace("\\", "/"))

w = MW.MainWindow(backend=be, app_dir=app_dir, parent=None)
ThemeManager.load_theme_to_widget(w, "coral_dark")
logs = []
w.log_view.log = lambda m: logs.append(m)
w.show()
app.processEvents()
answers = []                                     # ask_confirm 대답 큐
w.ask_confirm = lambda title, msg, yes: answers.pop(0) if answers else True
names_q = []
w.ask_text = lambda title, label, default="": (True, names_q.pop(0))

check("U1 window + Maya list in tab order, never-opened tab marked",
      w.isVisible() and w.list_maya.names() == ["Custom", "Anim", "Lazy"] and
      "not opened yet" in w.list_maya.item_by_name("Lazy").text(), "size {0} x {1}".format(w.width(), w.height()))
check("U2 Default selected: Save / Rename / Delete off, Default list = factory minus Shelf1",
      w.is_default() and not w.btn_save.isEnabled() and not w.btn_rename.isEnabled() and
      not w.btn_delete.isEnabled() and w.list_profile.names() == ["General", "Rigging"] and
      w.list_profile.checked_names() == [], w.list_profile.names())

# ---- New + Save
names_q.append("Main")
w.on_new()
check("New profile selected", w.current_profile() == "Main" and w.btn_save.isEnabled(), logs[-1:])
w.list_maya.set_checked_names(["Custom", "Lazy"])
w.on_save()
data = w.store.read("Main")
check("U3 save 2 checked shelves (never-opened one loaded first)",
      [s["name"] for s in data["shelves"]] == ["Custom", "Lazy"] and data["shelves"][1]["buttons"] == 4, logs[-3:])
check("U3 Profile list shows both as overwrite", all("overwrite" in w.list_profile.item_by_name(n).text()
                                                     for n in ("Custom", "Lazy")))

# ---- 다시 Save: Anim 추가, Lazy 빠짐 -> 확인창 거절 -> 그대로
w.list_maya.set_checked_names(["Custom", "Anim"])
asked = []
w.ask_confirm = lambda title, msg, yes: (asked.append(msg), False)[1]
w.on_save()
check("Save confirm lists New / Updated / Removed, Cancel keeps the profile",
      asked and "New:      Anim" in asked[0] and "Updated:  Custom" in asked[0] and "Removed:  Lazy" in asked[0] and
      w.store.shelf_names("Main") == ["Custom", "Lazy"], asked[:1])
w.ask_confirm = lambda title, msg, yes: True

# ---- Load: Custom 덮어쓰기 Overwrite, Lazy 덮어쓰기 Cancel + Gone 새로 만들기
os.makedirs(w.store.path("Main", "shelves"), exist_ok=True)
with open(w.store.path("Main", "shelves", "shelf_Custom.mel"), "w") as f:
    f.write(shelf_text("shelf_Custom", 6))
data["shelves"].append({"name": "Gone", "file": "shelves/shelf_Gone.mel", "order": 2, "buttons": 1})
with open(w.store.path("Main", "shelves", "shelf_Gone.mel"), "w") as f:
    f.write(shelf_text("shelf_Gone", 1))
import json                                       # noqa: E402
data["shelves"][0]["buttons"] = 6
with open(w.store.path("Main", "profile.json"), "w") as f:
    json.dump(data, f)
w.refresh_profiles(select="Main")
seen = []
script = {"Custom": (True, False), "Lazy": (False, False), "Gone": (True, False)}
w.ask_shelf_action = lambda step, many: (seen.append((step["name"], step["action"], many)), script[step["name"]])[1]
w.on_load()
check("U4 one popup per shelf: Overwrite for existing, Create for missing",
      seen == [("Custom", "overwrite", True), ("Lazy", "overwrite", False), ("Gone", "create", False)], seen)
check("U4 Custom overwritten in place, Lazy skipped, Gone created at the end",
      be.button_count("Custom") == 6 and be.tab_names() == ["Custom", "Anim", "Lazy", "Gone"] and
      be.tab("Lazy")["loaded"] and be.button_count("Lazy") == 4 and
      any("2 overwritten" not in m and "1 overwritten, 1 created, 1 skipped" in m for m in logs), logs[-4:])

# ---- U5 Apply to the remaining: overwrite 3 개 중 첫 답에 체크 -> 나머지 안 묻는다, create 는 따로
seen = []
w.list_profile.set_checked_names(["Custom", "Lazy", "Gone"])


def ask_once(step, many):
    seen.append(step["name"])
    return True, True


w.ask_shelf_action = ask_once
w.on_load()
check("U5 'Apply to the remaining shelves' answers the rest of the same kind", seen == ["Custom"], seen)

# ---- U6 Cancel 전부
w.ask_shelf_action = lambda step, many: (False, False)
n_before = len(be.calls)
w.on_load()
check("U6 Cancel on every popup = nothing loaded", "Nothing loaded." in logs[-1] and
      not [c for c in be.calls[n_before:] if c[0] in ("refill", "create")], logs[-1])

# ---- U7 All 체크박스 3 상태
lm = w.list_maya
lm.set_checked_names(["Custom"])
s1 = lm.cb_all.checkState()
lm._on_all_clicked()
s2 = lm.cb_all.checkState()
lm._on_all_clicked()
s3 = lm.cb_all.checkState()
check("U7 All: partial -> all -> none", s1 == Qt.PartiallyChecked and s2 == Qt.Checked and s3 == Qt.Unchecked and
      lm.checked_names() == [], (s1, s2, s3))

# ---- Default 불러오기: 마야에 없는 General = create
w.cmb_profile.setCurrentIndex(0)
w.list_profile.set_checked_names(["General"])
w.ask_shelf_action = lambda step, many: (True, False)
w.on_load()
check("Default profile load creates the factory shelf", "General" in be.tab_names() and be.button_count("General") == 22,
      logs[-1])

# ---- Rename / Delete
w.refresh_profiles(select="Main")
names_q.append("Main2")
w.on_rename()
check("Rename", w.current_profile() == "Main2" and w.store.list_names() == ["Main2"], logs[-1])

# ---- 저장소: Push 가 클론을 제안 -> 클론 -> 푸시
w.ask_confirm = lambda title, msg, yes: True
repo_dir = w.settings.repo_dir
moved = os.path.join(WORK, "profiles_backup")
shutil.move(repo_dir, moved)                     # 클론은 빈 폴더가 필요하다 - 프로파일을 비켜 두고
w.on_push()
check("Push with no repository offers Clone, then works on an empty remote",
      w.repo().is_repo() and any("Cloned" in m for m in logs) and any("nothing to push" in m.lower() or "Push" in m
                                                                       for m in logs[-2:]), logs[-3:])
shutil.copytree(os.path.join(moved, "profiles", "Main2"), os.path.join(repo_dir, "profiles", "Main2"))
w.refresh_profiles(select="Main2")
w.refresh_repo_state()
state_before = w.lbl_repo_state.text()
w.on_push()
_, out = w.repo().run("ls-remote", "--heads", "origin", "main")
check("Push sends the profile, repo line shows changes before and none after",
      "local change(s)" in state_before and "main" in out and "local change" not in w.lbl_repo_state.text(),
      (state_before, w.lbl_repo_state.text(), logs[-1]))
w.on_pull()
check("Pull: already up to date", "up to date" in logs[-1], logs[-1])

opened = []
MW._open_folder = lambda p: opened.append(p)
w.btn_open_repo.click()
check("Open Folder button opens the repository folder", opened == [repo_dir], opened)

w.close()
app.processEvents()


def _rm(func, path, _exc):
    os.chmod(path, 0o666)
    func(path)


shutil.rmtree(WORK, onerror=_rm)
finish()
