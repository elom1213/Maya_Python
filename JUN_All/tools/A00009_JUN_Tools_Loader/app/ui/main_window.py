# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - Qt UI (in-Maya)
#
# 계획서 docs/plans/A00009_JUN_Tools_Loader_plan.md 7장.
#   Profile 줄   : 콤보(Default + 프로파일) · New · Rename · Delete
#   왼쪽         : Maya Shelves (this PC) 체크 리스트 -> Save to Profile
#   오른쪽       : Profile Shelves 체크 리스트 -> Load into Maya (셸프마다 Overwrite / Create 확인)
#   Repository  : 경로 · 상태 · Pull · Push · Open Folder · Settings
# 마야 호출은 backend (core/maya_shelf.MayaShelfBackend), 시험은 대역 backend + 대역 ask_* 를 넣는다.
# 모든 UI 문자열 / 로그는 영어.

import os

from Framework.qt.qt import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QLabel,
    QComboBox,
    QPushButton,
    QSplitter,
    QApplication,
    QCursor,
    Qt,
)
from Framework.qt.maya_window import maya_main_window
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01

from tools.A00009_JUN_Tools_Loader.app.config.version import VERSION
from tools.A00009_JUN_Tools_Loader.app.core import git_repo as GR
from tools.A00009_JUN_Tools_Loader.app.core import profile_store as PS
from tools.A00009_JUN_Tools_Loader.app.core import settings as ST
from tools.A00009_JUN_Tools_Loader.app.core import shelf_ops as OPS
from tools.A00009_JUN_Tools_Loader.app.ui import dialogs as DLG
from tools.A00009_JUN_Tools_Loader.app.ui.shelf_list import ShelfCheckList

WINDOW_OBJECT_NAME = "JUN_A00009_JUN_Tools_Loader_window"

# 이 파일: <ROOT>/tools/A00009_JUN_Tools_Loader/app/ui/main_window.py  -> ROOT = JUN_All(dev) 또는 저장소 루트(릴리즈)
TOOLS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))))


def _open_folder(path):
    from Framework.core.file_opener import open_path
    os.makedirs(path, exist_ok=True)
    open_path(path)


class _Busy(object):
    """with _Busy(window): 대기 커서 + 버튼 잠금."""

    def __init__(self, window):
        self.window = window

    def __enter__(self):
        QApplication.setOverrideCursor(QCursor(Qt.WaitCursor))
        self.window.setEnabled(False)
        QApplication.processEvents()

    def __exit__(self, *exc):
        self.window.setEnabled(True)
        QApplication.restoreOverrideCursor()
        return False


class MainWindow(QWidget):

    def __init__(self, backend=None, app_dir=None, parent=None):
        super(MainWindow, self).__init__(parent if parent is not None else maya_main_window())
        self.setObjectName(WINDOW_OBJECT_NAME)
        self.setWindowTitle("JUN Tools Loader v{0}".format(VERSION))
        self.setWindowFlags(Qt.Window)
        self.resize(760, 640)

        if backend is None:
            from tools.A00009_JUN_Tools_Loader.app.core.maya_shelf import MayaShelfBackend
            backend = MayaShelfBackend()
        self.backend = backend
        if app_dir is None:
            app_dir = ST.default_app_dir(backend.user_app_dir())
        self.settings = ST.Settings(app_dir)
        self.store = PS.ProfileStore(self.settings.repo_dir)
        self.maya_rows = []

        # 시험에서 바꿔 끼우는 질문 함수들 (실제 다이얼로그를 띄우지 않게)
        self.ask_shelf_action = lambda step, many: DLG.ask_shelf_action(self, step, many)
        self.ask_confirm = lambda title, msg, yes: DLG.ask_confirm(self, title, msg, yes)
        self.ask_text = lambda title, label, default="": DLG.ask_text(self, title, label, default)

        self.build_ui()
        self.refresh_profiles(select=self.settings.get("last_profile"))
        self.refresh_maya()
        self.refresh_repo_state()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        main = QVBoxLayout(self)

        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        file_menu = self.menu_bar.addMenu("File")
        file_menu.addAction("Settings...").triggered.connect(self.on_settings)
        file_menu.addSeparator()
        file_menu.addAction("Open Profile Folder").triggered.connect(self.on_open_repo)
        file_menu.addAction("Open Maya Shelf Folder").triggered.connect(self.on_open_shelf_dir)
        help_menu = self.menu_bar.addMenu("Help")
        help_menu.addAction("About").triggered.connect(self.on_about)
        main.setMenuBar(self.menu_bar)

        # ---- Profile
        grp_p = QGroupBox("Profile")
        row = QHBoxLayout(grp_p)
        row.addWidget(QLabel("Profile"))
        self.cmb_profile = QComboBox()
        self.cmb_profile.setMinimumWidth(220)
        self.cmb_profile.currentIndexChanged.connect(self.on_profile_changed)
        row.addWidget(self.cmb_profile, stretch=1)
        self.btn_new = QPushButton("New")
        self.btn_new.clicked.connect(self.on_new)
        self.btn_rename = QPushButton("Rename")
        self.btn_rename.clicked.connect(self.on_rename)
        self.btn_delete = QPushButton("Delete")
        self.btn_delete.clicked.connect(self.on_delete)
        for b in (self.btn_new, self.btn_rename, self.btn_delete):
            row.addWidget(b)
        main.addWidget(grp_p)

        # ---- 두 리스트
        split = QSplitter(Qt.Horizontal)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 4, 0)
        self.list_maya = ShelfCheckList("Maya Shelves (this PC)")
        lv.addWidget(self.list_maya, stretch=1)
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setToolTip("Read Maya's shelf tabs again.")
        self.btn_refresh.clicked.connect(self.on_refresh)
        lv.addWidget(self.btn_refresh)
        self.btn_save = QPushButton("Save to Profile")
        self.btn_save.setToolTip("Save the checked shelves into the selected profile (replaces its shelves).")
        self.btn_save.clicked.connect(self.on_save)
        lv.addWidget(self.btn_save)
        split.addWidget(left)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(4, 0, 0, 0)
        self.list_profile = ShelfCheckList("Profile Shelves")
        rv.addWidget(self.list_profile, stretch=1)
        self.btn_load = QPushButton("Load into Maya")
        self.btn_load.setToolTip("Put the checked shelves into Maya. Asks before overwriting or creating each shelf.")
        self.btn_load.clicked.connect(self.on_load)
        rv.addWidget(self.btn_load)
        split.addWidget(right)
        split.setSizes([380, 380])
        main.addWidget(split, stretch=3)

        # ---- Repository
        grp_r = QGroupBox("Repository")
        rl = QVBoxLayout(grp_r)
        self.lbl_repo = QLabel(self.settings.repo_dir)
        self.lbl_repo.setTextInteractionFlags(Qt.TextSelectableByMouse)
        rl.addWidget(self.lbl_repo)
        self.lbl_repo_state = QLabel("")
        rl.addWidget(self.lbl_repo_state)
        br = QHBoxLayout()
        self.btn_pull = QPushButton("Pull")
        self.btn_pull.setToolTip("Get the profiles other PCs pushed. Maya's shelves are not changed.")
        self.btn_pull.clicked.connect(self.on_pull)
        self.btn_push = QPushButton("Push")
        self.btn_push.setToolTip("Commit the profiles folder and push it to the remote.")
        self.btn_push.clicked.connect(self.on_push)
        self.btn_open_repo = QPushButton("Open Folder")
        self.btn_open_repo.setToolTip("Open the profile repository folder in Explorer.")
        self.btn_open_repo.clicked.connect(self.on_open_repo)
        self.btn_settings = QPushButton("Settings...")
        self.btn_settings.clicked.connect(self.on_settings)
        br.addWidget(self.btn_pull)
        br.addWidget(self.btn_push)
        br.addStretch(1)
        br.addWidget(self.btn_open_repo)
        br.addWidget(self.btn_settings)
        rl.addLayout(br)
        main.addWidget(grp_r)

        self.log_view = JUN_mod_log_qt_v01(window_title="JUN Tools Loader - Log",
                                           object_name="JUN_A00009_JUN_Tools_Loader_log_window")
        self.log_view.setMinimumHeight(90)
        main.addWidget(self.log_view, stretch=1)

    # ==================================================================
    # 공통
    # ==================================================================

    def log(self, msg):
        self.log_view.log(msg)

    def repo(self):
        return GR.GitRepo(self.settings.repo_dir, branch=self.settings.get("branch"))

    def roots(self):
        roots = {"JUN_ALL": TOOLS_ROOT.replace("\\", "/")}
        try:
            app = self.backend.user_app_dir()
            if app:
                roots["MAYA_APP"] = app.replace("\\", "/").rstrip("/")
        except Exception:
            pass
        return roots

    def current_profile(self):
        """None = Default."""
        return self.cmb_profile.currentData()

    def is_default(self):
        return self.current_profile() is None

    # ==================================================================
    # 목록 채우기
    # ==================================================================

    def refresh_profiles(self, select=None):
        keep = select if select is not None else self.current_profile()
        self.cmb_profile.blockSignals(True)
        self.cmb_profile.clear()
        self.cmb_profile.addItem("Default (Maya {0})".format(self.backend.maya_version()), None)
        for name in self.store.list_names():
            self.cmb_profile.addItem(name, name)
        idx = 0
        if keep:
            for i in range(self.cmb_profile.count()):
                if (self.cmb_profile.itemData(i) or "").lower() == keep.lower():
                    idx = i
        self.cmb_profile.setCurrentIndex(idx)
        self.cmb_profile.blockSignals(False)
        self.on_profile_changed()

    def refresh_maya(self):
        try:
            self.maya_rows = OPS.list_maya_shelves(self.backend)
        except Exception as e:
            self.maya_rows = []
            self.log("[failed] Could not read Maya's shelves: {0}".format(e))
        checked = set(n.lower() for n in self._profile_shelf_names())
        rows = []
        for r in self.maya_rows:
            n = r["buttons"]
            info = "{0} button(s)".format(n) if n is not None else "?"
            if not r["loaded"]:
                info += ", not opened yet"
            rows.append({"name": r["name"], "info": info, "checked": r["name"].lower() in checked,
                         "tooltip": "Shelf tab '{0}'".format(r["name"])})
        self.list_maya.set_rows(rows)
        unopened = sum(1 for r in self.maya_rows if not r["loaded"])
        self.refresh_profile_list()
        return len(self.maya_rows), unopened

    def _profile_shelf_names(self):
        if self.is_default():
            return []
        return self.store.shelf_names(self.current_profile())

    def _profile_entries(self):
        if self.is_default():
            return OPS.default_shelves(self.backend)
        return OPS.profile_shelves(self.store, self.current_profile())

    def refresh_profile_list(self):
        maya = set(n.lower() for n in self.backend.tab_names())
        rows = []
        for s in self._profile_entries():
            exists = s["name"].lower() in maya
            # Default 는 지금 마야에 있는 셸프만 처음에 체크 (되돌리기 용도). 프로파일은 전부 체크.
            checked = exists if self.is_default() else True
            rows.append({"name": s["name"], "info": "{0} button(s), {1}".format(
                s.get("buttons", 0), "overwrite" if exists else "new"), "checked": checked,
                "tooltip": s["path"]})
        self.list_profile.set_rows(rows)
        if self.is_default():
            self.list_profile.lbl_title.setText("Profile Shelves - Maya's own (read only)")
        else:
            self.list_profile.lbl_title.setText("Profile Shelves - {0}".format(self.current_profile()))

    def refresh_repo_state(self):
        repo = self.repo()
        text = repo.status_text()
        self.lbl_repo_state.setText(text)
        self.lbl_repo_state.setStyleSheet("" if repo.is_repo() else "color: #e06c6c;")

    def on_profile_changed(self, *_):
        default = self.is_default()
        for b in (self.btn_save, self.btn_rename, self.btn_delete):
            b.setEnabled(not default)
            b.setToolTip("Default is Maya's own shelves - create a profile with New first." if default else "")
        if not default:
            self.btn_save.setToolTip("Save the checked shelves into the selected profile (replaces its shelves).")
            self.settings.set("last_profile", self.current_profile())
            self._save_settings()
        if hasattr(self, "list_maya"):
            self.list_maya.set_checked_names(self._profile_shelf_names())
            self.refresh_profile_list()

    def _save_settings(self):
        try:
            self.settings.save()
        except OSError as e:
            self.log("[warning] Could not save settings: {0}".format(e))

    # ==================================================================
    # 프로파일 줄
    # ==================================================================

    def on_new(self, *_):
        ok, name = self.ask_text("New Profile", "Profile name:")
        if not ok:
            return
        good, msg = self.store.create(name)
        self.log(msg if good else "[failed] " + msg)
        if good:
            self.refresh_profiles(select=name)

    def on_rename(self, *_):
        if self.is_default():
            return
        old = self.current_profile()
        ok, name = self.ask_text("Rename Profile", "Profile name:", old)
        if not ok or name == old:
            return
        good, msg = self.store.rename(old, name)
        self.log(msg if good else "[failed] " + msg)
        if good:
            self.refresh_profiles(select=name)

    def on_delete(self, *_):
        if self.is_default():
            return
        name = self.current_profile()
        n = len(self.store.shelf_names(name))
        if not self.ask_confirm("Delete Profile", "Delete profile '{0}' and its {1} shelf file(s)?\n"
                                "The deletion reaches other PCs on the next Push.".format(name, n), "Delete"):
            return
        good, msg = self.store.delete(name)
        self.log(msg if good else "[failed] " + msg)
        self.refresh_profiles(select="")
        self.refresh_repo_state()

    # ==================================================================
    # 저장 / 불러오기
    # ==================================================================

    def on_refresh(self, *_):
        total, unopened = self.refresh_maya()
        self.log("Shelves: {0} in Maya ({1} not opened yet).".format(total, unopened))

    def on_save(self, *_):
        if self.is_default():
            return
        profile = self.current_profile()
        names = self.list_maya.checked_names()
        if not names:
            self.log("[warning] Check the shelves to save first.")
            return
        added, updated, removed = self.store.diff_snapshot(profile, names)
        if self.store.shelf_names(profile):
            lines = ["Save {0} shelf(s) to profile '{1}'?".format(len(names), profile), ""]
            if added:
                lines.append("New:      " + ", ".join(added))
            if updated:
                lines.append("Updated:  " + ", ".join(updated))
            if removed:
                lines.append("Removed:  " + ", ".join(removed) + "   (not checked now - it leaves this profile)")
            if not self.ask_confirm("Save to Profile", "\n".join(lines), "Save"):
                return
        with _Busy(self):
            ok, msg, warnings = OPS.save_profile(self.backend, self.store, profile, names, self.roots(), log=self.log)
        for w in warnings:
            self.log("[warning] " + w)
        self.log(msg if ok else "[failed] " + msg)
        self.refresh_maya()
        self.refresh_repo_state()

    def on_load(self, *_):
        chosen = set(n.lower() for n in self.list_profile.checked_names())
        entries = [e for e in self._profile_entries() if e["name"].lower() in chosen]
        if not entries:
            self.log("[warning] Check the profile shelves to load first.")
            return
        if not self.is_default():
            data = self.store.read(self.current_profile()) or {}
            if data.get("_too_new"):
                self.log("[failed] Profile '{0}' uses format {1}, this tool reads up to {2}.".format(
                    self.current_profile(), data.get("format"), PS.FORMAT))
                return
        steps = OPS.plan_load(self.backend, entries)

        # 셸프마다 묻기 (덮어쓰기 · 생성 따로 'Apply to the remaining shelves')
        remembered = {}
        accepted = []
        skipped = []
        for i, step in enumerate(steps):
            kind = step["action"]
            if kind in remembered:
                yes = remembered[kind]
            else:
                rest_same = sum(1 for s in steps[i + 1:] if s["action"] == kind)
                yes, apply_all = self.ask_shelf_action(step, rest_same > 0)
                if apply_all:
                    remembered[kind] = yes
            (accepted if yes else skipped).append(step)
        for s in skipped:
            self.log("Skipped shelf '{0}' (cancelled).".format(s["name"]))
        if not accepted:
            self.log("Nothing loaded.")
            return

        overwritten = created = failed = 0
        values = self.roots()
        with _Busy(self):
            icon_map = {}
            if not self.is_default():
                icon_map, copied = OPS.install_icons(self.store.path(self.current_profile()),
                                                     self.backend.user_icon_dir())
                if copied:
                    self.log("Copied {0} icon(s) to {1}".format(copied, self.backend.user_icon_dir()))
            stage = OPS.new_staging_dir()
            for step in accepted:
                try:
                    path, missing = OPS.stage_shelf(step["path"], stage, step["name"], values,
                                                    self.settings.get("path_remap"), icon_map)
                except Exception as e:
                    self.log("[failed] Shelf '{0}': {1}".format(step["name"], e))
                    failed += 1
                    continue
                for t in sorted(missing):
                    self.log("[warning] Token {{{{{0}}}}} has no value on this PC: commands in '{1}' keep the "
                             "placeholder.".format(t, step["name"]))
                ok, msg = OPS.apply_step(self.backend, step, path)
                self.log(msg if ok else "[failed] " + msg)
                if not ok:
                    failed += 1
                elif step["action"] == OPS.ACTION_OVERWRITE:
                    overwritten += 1
                else:
                    created += 1
            try:
                self.backend.select_tab(accepted[-1]["name"])
            except Exception:
                pass
        source = "Maya's own shelves" if self.is_default() else "'{0}'".format(self.current_profile())
        self.log("Loaded {0} shelf(s) from {1}: {2} overwritten, {3} created, {4} skipped{5}.".format(
            overwritten + created, source, overwritten, created, len(skipped),
            ", {0} failed".format(failed) if failed else ""))
        self.refresh_maya()

    # ==================================================================
    # 저장소
    # ==================================================================

    def _ensure_repo(self):
        """저장소가 없으면 Remote URL 로 클론할지 묻는다. 준비되면 True."""
        repo = self.repo()
        if repo.is_repo():
            return True
        url = self.settings.get("remote_url")
        if not url:
            self.log("[warning] No profile repository yet - set the Remote URL in Settings.")
            return False
        if not self.ask_confirm("Clone Repository", "No profile repository on this PC yet.\n\nClone\n  {0}\ninto\n  {1}?"
                                .format(url, repo.repo_dir), "Clone"):
            return False
        return self._clone(url)

    def _clone(self, url):
        repo = self.repo()
        existing = os.path.isdir(repo.repo_dir) and os.listdir(repo.repo_dir)
        if existing:
            self.log("[failed] {0} is not empty - move its files away, then Clone.".format(repo.repo_dir))
            return False
        with _Busy(self):
            ok, msg = repo.clone(url)
        self.log(msg if ok else "[failed] " + msg)
        self.refresh_profiles()
        self.refresh_repo_state()
        return ok

    def on_pull(self, *_):
        if not self._ensure_repo():
            return
        with _Busy(self):
            ok, msg = self.repo().pull()
        self.log(msg if ok else "[failed] " + msg)
        self.refresh_profiles()
        self.refresh_repo_state()

    def on_push(self, *_):
        if not self._ensure_repo():
            return
        repo = self.repo()
        if repo.is_repo() and not repo.remote_url() and self.settings.get("remote_url"):
            repo.set_remote(self.settings.get("remote_url"))
        with _Busy(self):
            ok, msg = repo.push()
        self.log(msg if ok else "[failed] " + msg)
        self.refresh_repo_state()

    def on_open_repo(self, *_):
        try:
            _open_folder(self.settings.repo_dir)
        except Exception as e:
            self.log("[failed] Could not open {0}: {1}".format(self.settings.repo_dir, e))

    def on_open_shelf_dir(self, *_):
        try:
            _open_folder(self.backend.user_shelf_dir())
        except Exception as e:
            self.log("[failed] Could not open the shelf folder: {0}".format(e))

    def on_settings(self, *_):
        def apply(values):
            for k, v in values.items():
                self.settings.set(k, v)
            self._save_settings()

        def do_clone(values):
            apply(values)
            self._clone(values["remote_url"])

        def do_init(values):
            apply(values)
            ok, msg = self.repo().init(values["remote_url"])
            self.log(msg if ok else "[failed] " + msg)
            self.refresh_repo_state()

        dlg = DLG.SettingsDialog(self.settings, self.repo(), on_clone=do_clone, on_init=do_init, parent=self)
        if not dlg.run():
            return
        values = dlg.values()
        old_url = self.settings.get("remote_url")
        apply(values)
        repo = self.repo()
        if repo.is_repo() and values["remote_url"] and values["remote_url"] != (repo.remote_url() or old_url):
            ok, msg = repo.set_remote(values["remote_url"])
            self.log(msg if ok else "[failed] " + msg)
        self.log("Settings saved.")
        self.refresh_repo_state()

    def on_about(self, *_):
        self.log("JUN Tools Loader v{0} - save Maya shelves into profiles, load them on another PC, "
                 "sync with git. Profiles: {1}".format(VERSION, self.settings.repo_dir))
