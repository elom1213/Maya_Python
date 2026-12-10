# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-10
# B00000_License_Checker - Qt UI (마야 · 스탠드얼론 공용)
#
# 계획서 docs/plans/B00000_License_Checker_plan.md 5장.
# 검사 로직은 전부 Framework/license/jun_license 에 있고 여기는 화면만 맡는다
# (릴리즈 툴이 부를 jun_license.guard 와 같은 순서 = 오프라인 검사 -> 온라인 해지 · 오프라인 수명
#  이라 결과가 갈리지 않는다).
# maya 를 import 하지 않는다 - 부모 창은 launch 가 넘겨준다.
# 모든 UI 문자열/로그는 영어.

import os

from Framework.qt.qt import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QApplication,
    QTreeWidget,
    QTreeWidgetItem,
    QAbstractItemView,
    QColor,
    QBrush,
    Qt,
)
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01

from Framework.license import jun_license as JL
from Framework.license import machine_id as MID
from Framework.license import online as ONLINE

from tools.B00000_License_Checker.app.config.version import VERSION
from tools.B00000_License_Checker.app.core import register as REG


WINDOW_OBJECT_NAME = "JUN_B00000_License_Checker_window"

COL_FILE, COL_STATUS, COL_LICENSEE, COL_EXPIRES, COL_REGISTERED = range(5)

# 결과 띠 색 (배경, 글자) - 통과 / 유예 · 오프라인 / 실패 / 아직 없음
BANNER_OK = ("#2e6b47", "#eafff2")
BANNER_GRACE = ("#7a6320", "#fff7dc")
BANNER_FAIL = ("#7c2f2f", "#ffecec")
BANNER_NONE = ("#3c3f44", "#c8ccd2")

STATUS_COLORS = {JL.OK: "#6fd08c", JL.OK_GRACE: "#ffcc33", JL.OK_OFFLINE: "#ffcc33"}
STATUS_FAIL_COLOR = "#ff6b6b"

FILE_FILTER = "License (*{0});;All files (*.*)".format(JL.LICENSE_EXT)


class MainWindow(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName(WINDOW_OBJECT_NAME)
        self.setWindowTitle("License Checker v{0}".format(VERSION))
        self.setWindowFlags(Qt.Window)
        self.resize(590, 560)

        self.results = []            # 목록 행과 같은 순서의 LicenseResult
        self.extra_files = []        # Browse 로 더한 파일
        self.eval_kwargs = {}        # 시험용 주입 (today · machine · public_key)
        self.online_deps = {}        # 시험용 주입 (fetcher · state_io) - 기본 = 실제 해지 목록 · 상태 파일

        self._build_ui()
        self._enable_file_drop()
        self.refresh()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self):
        main = QVBoxLayout(self)

        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        file_menu = self.menu_bar.addMenu("File")
        file_menu.addAction("Search Again").triggered.connect(self.on_search)
        file_menu.addAction("Browse...").triggered.connect(self.on_browse)
        file_menu.addAction("Register Selected").triggered.connect(self.on_register)
        file_menu.addAction("Open License Folder").triggered.connect(self.on_open_folder)
        self.menu_bar.addMenu("Help")
        main.setMenuBar(self.menu_bar)

        # ---- This PC
        box_pc = QGroupBox("This PC")
        lay_pc = QHBoxLayout(box_pc)
        lay_pc.addWidget(QLabel("Machine ID"))
        self.le_machine = QLineEdit(MID.machine_id())
        self.le_machine.setReadOnly(True)
        self.le_machine.setToolTip("Send this ID to the developer to request a license for this PC.")
        lay_pc.addWidget(self.le_machine, 1)
        self.btn_copy = QPushButton("Copy")
        self.btn_copy.clicked.connect(self.on_copy_machine)
        lay_pc.addWidget(self.btn_copy)
        main.addWidget(box_pc)

        # ---- License
        box_lic = QGroupBox("License")
        lay_lic = QVBoxLayout(box_lic)

        row_tool = QHBoxLayout()
        row_tool.addWidget(QLabel("Tool"))
        self.le_tool = QLineEdit()
        self.le_tool.setPlaceholderText("Optional - tool folder name, e.g. A00410_SecondaryMotion")
        self.le_tool.setToolTip("Leave empty to check the license itself.\n"
                                "Type a tool folder name to also check that the license includes that tool.")
        self.le_tool.editingFinished.connect(self.refresh)
        row_tool.addWidget(self.le_tool, 1)
        lay_lic.addLayout(row_tool)

        row_btn = QHBoxLayout()
        self.btn_search = QPushButton("Search")
        self.btn_search.setToolTip("Look for license files in the license folders again.")
        self.btn_search.clicked.connect(self.on_search)
        self.btn_browse = QPushButton("Browse...")
        self.btn_browse.setToolTip("Check a license file from any location.\n"
                                   "This only checks the file. Press Register to install it.")
        self.btn_browse.clicked.connect(self.on_browse)
        self.btn_register = QPushButton("Register")
        self.btn_register.setToolTip("Copy the selected license into the license folder,\n"
                                     "so the tools can find it. Needed once per license.")
        self.btn_register.clicked.connect(self.on_register)
        self.btn_folder = QPushButton("Open License Folder")
        self.btn_folder.setToolTip(JL.default_dir())
        self.btn_folder.clicked.connect(self.on_open_folder)
        for btn in (self.btn_search, self.btn_browse, self.btn_register, self.btn_folder):
            row_btn.addWidget(btn)
        lay_lic.addLayout(row_btn)

        self.lbl_drop = QLabel("Drop a license file (*{0}) on this window to register it on this PC."
                               .format(JL.LICENSE_EXT))
        self.lbl_drop.setAlignment(Qt.AlignCenter)
        self.lbl_drop.setWordWrap(True)
        self.lbl_drop.setStyleSheet(
            "QLabel { border: 1px dashed #6b7078; border-radius: 4px; padding: 6px; color: #c8ccd2; }")
        lay_lic.addWidget(self.lbl_drop)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["File", "Status", "Licensee", "Expires", "Registered"])
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tree.setMinimumHeight(90)
        self.tree.setMaximumHeight(150)
        self.tree.setColumnWidth(COL_FILE, 140)
        self.tree.setColumnWidth(COL_STATUS, 110)
        self.tree.setColumnWidth(COL_LICENSEE, 90)
        self.tree.setColumnWidth(COL_EXPIRES, 80)
        self.tree.currentItemChanged.connect(self.on_row_changed)
        lay_lic.addWidget(self.tree)

        main.addWidget(box_lic)

        # ---- 결과
        self.lbl_banner = QLabel()
        self.lbl_banner.setAlignment(Qt.AlignCenter)
        self.lbl_banner.setWordWrap(True)
        self.lbl_banner.setMinimumHeight(54)
        main.addWidget(self.lbl_banner)

        box_detail = QGroupBox("Details")
        form = QFormLayout(box_detail)
        self.detail_labels = {}
        for key, title in (("license_id", "License ID"), ("licensee", "Licensee"), ("issued", "Issued"),
                           ("expires", "Expires"), ("tools", "Tools"), ("machine", "PC"), ("path", "File")):
            if key == "path":
                # 경로는 띄어쓰기가 없어 QLabel 이 접지 못한다 -> 창 최소 폭을 경로 길이만큼 밀어낸다.
                # 읽기 전용 입력 칸이면 칸 안에서 스크롤된다.
                lbl = QLineEdit("-")
                lbl.setReadOnly(True)
            else:
                lbl = QLabel("-")
                lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
                lbl.setWordWrap(True)
            form.addRow(title, lbl)
            self.detail_labels[key] = lbl
        main.addWidget(box_detail)

        self.log_view = JUN_mod_log_qt_v01(window_title="License Checker - Log",
                                           object_name="JUN_B00000_License_Checker_log_window")
        self.log_view.setMinimumHeight(80)
        main.addWidget(self.log_view, 1)

    def log(self, text):
        self.log_view.append(text)

    # ------------------------------------------------------------------
    # 검사
    # ------------------------------------------------------------------

    def tool_name(self):
        return self.le_tool.text().strip() or None

    def refresh(self):
        """라이선스 폴더 + Browse 로 더한 파일을 전부 다시 검사해 목록을 채운다."""
        tool = self.tool_name()

        self.log("Searching license files (*{0}){1} ...".format(
            JL.LICENSE_EXT, " for tool '{0}'".format(tool) if tool else ""))
        for folder in JL.search_dirs():
            self.log("  {0}  {1}".format("[found]  " if os.path.exists(folder) else "[missing]", folder))

        paths = JL.find_license_files()
        for path in self.extra_files:
            if os.path.normcase(path) not in [os.path.normcase(p) for p in paths]:
                paths.append(path)

        offline = [JL.evaluate_file(path, tool, **self.eval_kwargs) for path in paths]
        self.results = self._apply_online(offline)

        self.tree.blockSignals(True)
        self.tree.clear()
        for result in self.results:
            payload = result.payload
            item = QTreeWidgetItem([
                os.path.basename(result.path),
                result.status,
                str(payload.get("licensee", "")),
                str(payload.get("expires", "")),
                "Yes" if REG.is_registered(result.path) else "No",
            ])
            item.setToolTip(COL_REGISTERED, "Yes = the file is in a license folder, so the tools can find it.\n"
                                            "No = checked only. Press Register or drop it on this window.")
            item.setToolTip(COL_FILE, result.path)
            item.setToolTip(COL_STATUS, result.message)
            item.setForeground(
                COL_STATUS, QBrush(QColor(STATUS_COLORS.get(result.status, STATUS_FAIL_COLOR))))
            self.tree.addTopLevelItem(item)

            level = "[OK]" if result.status == JL.OK else "[WARN]" if result.ok else "[ERROR]"
            self.log("{0} {1} : {2} - {3}".format(
                level, os.path.basename(result.path), result.status, result.message))
        self.tree.blockSignals(False)

        if not self.results:
            self.log("[WARN] No license file was found.")
            self.show_result(None)
            return

        # 대표 하나를 골라 보여 준다 (통과가 있으면 그것, 없으면 가장 아까운 실패).
        top = JL.best(self.results)
        self.tree.setCurrentItem(self.tree.topLevelItem(self.results.index(top)))
        self.show_result(top)

    def _apply_online(self, results):
        """오프라인 검사를 통과한 결과에 온라인 해지 · 오프라인 수명 검사를 더한다 (guard 와 같은 순서).

        해지 목록은 한 번만 받아 모든 파일에 쓴다. 통과한 파일이 없으면 네트워크를 쓰지 않는다.
        """
        if not any(result.ok for result in results):
            return results

        deps = dict(self.online_deps)
        fetch = deps.pop("fetcher", None)
        if fetch is None:
            public_key = self.eval_kwargs.get("public_key")

            def fetch():
                return ONLINE.fetch_revocation(public_key=public_key)

        self.log("Checking the online revocation list ...")
        QApplication.processEvents()
        try:
            rev = fetch()
        except Exception:
            rev = None

        if rev is None:
            self.log("[WARN] The revocation list could not be reached or verified. "
                     "Using the last online check on record.")
        else:
            revoked = rev.get("revoked")
            self.log("Revocation list received (server date {0}, {1} revoked).".format(
                rev.get("server_date", "?"), len(revoked) if isinstance(revoked, list) else 0))

        deps.setdefault("today", self.eval_kwargs.get("today"))
        return [JL.evaluate_online(result, fetcher=lambda: rev, **deps) for result in results]

    def show_result(self, result):
        """결과 띠 + Details 를 result 로 채운다. None = 파일이 하나도 없음."""
        if result is None:
            result = JL.not_found_result()

        if result.status == JL.OK:
            colors, title = BANNER_OK, "VALID"
        elif result.status == JL.OK_GRACE:
            colors, title = BANNER_GRACE, "VALID (GRACE PERIOD)"
        elif result.status == JL.OK_OFFLINE:
            colors, title = BANNER_GRACE, "VALID (OFFLINE)"
        elif result.status == JL.NOT_FOUND:
            colors, title = BANNER_NONE, "NO LICENSE FILE"
        else:
            colors, title = BANNER_FAIL, "NOT VALID  [{0}]".format(result.status)

        message = result.message
        if result.ok and result.path and not REG.is_registered(result.path):
            # 검사는 통과했지만 툴이 찾는 폴더에 없다 - 이대로면 툴은 열리지 않는다.
            colors, title = BANNER_GRACE, title + " - NOT REGISTERED"
            message += "\nThe tools cannot find this file yet. Press Register, or drop it on this window."

        self.lbl_banner.setText("{0}\n{1}".format(title, message))
        # 테마 qss 위에 이 라벨만 덮는다.
        self.lbl_banner.setStyleSheet(
            "QLabel {{ background-color: {0}; color: {1}; border-radius: 4px; padding: 6px;"
            " font-weight: bold; }}".format(colors[0], colors[1]))

        payload = result.payload
        machine = payload.get("machine_id")
        if not machine:
            machine_text = "-"
        elif machine == JL.ANY:
            machine_text = "Any PC"
        elif MID.normalize(machine) == MID.normalize(self.eval_kwargs.get("machine") or self.le_machine.text()):
            machine_text = "This PC"
        else:
            machine_text = "A different PC ({0})".format(machine)

        tools = payload.get("tools")
        if isinstance(tools, list) and tools:
            tools_text = "All tools" if JL.ANY in tools else ", ".join(str(t) for t in tools)
        else:
            tools_text = "-"

        values = {
            "license_id": payload.get("license_id") or "-",
            "licensee": payload.get("licensee") or "-",
            "issued": payload.get("issued") or "-",
            "expires": payload.get("expires") or "-",
            "tools": tools_text,
            "machine": machine_text,
            "path": result.path or "-",
        }
        for key, lbl in self.detail_labels.items():
            lbl.setText(str(values[key]))
        self.detail_labels["path"].setCursorPosition(0)
        self.detail_labels["path"].setToolTip(result.path)

    # ------------------------------------------------------------------
    # 핸들러
    # ------------------------------------------------------------------

    def on_search(self, *_args):
        self.refresh()

    def on_row_changed(self, current, _previous=None):
        index = self.tree.indexOfTopLevelItem(current) if current else -1
        if 0 <= index < len(self.results):
            self.show_result(self.results[index])

    def add_file(self, path):
        """Browse 로 고른 파일을 목록에 더하고 그 행을 고른다 (검사만 - 등록은 register_files)."""
        path = os.path.normpath(path)
        if os.path.normcase(path) not in [os.path.normcase(p) for p in self.extra_files]:
            self.extra_files.append(path)
        self.refresh()

        for i, result in enumerate(self.results):
            if os.path.normcase(result.path) == os.path.normcase(path):
                self.tree.setCurrentItem(self.tree.topLevelItem(i))
                self.show_result(result)
                break

    def on_browse(self, *_args):
        start = JL.default_dir() if os.path.isdir(JL.default_dir()) else os.path.expanduser("~")
        path, _filter = QFileDialog.getOpenFileName(self, "Select License File", start, FILE_FILTER)
        if path:
            self.add_file(path)

    # ------------------------------------------------------------------
    # 등록 (라이선스 폴더로 복사) - 버튼 · 드래그 & 드롭
    # ------------------------------------------------------------------

    def _enable_file_drop(self):
        """창 어디에 떨어뜨려도 이 창이 받는다.

        입력 칸 · 로그창은 스스로 드롭을 받아 파일 경로를 글자로 넣어 버리므로 꺼 둔다
        (꺼진 위젯의 드래그 이벤트는 부모로 올라온다).
        """
        for child in self.findChildren(QWidget):
            child.setAcceptDrops(False)
        self.setAcceptDrops(True)

    @staticmethod
    def _dropped_files(event):
        mime = event.mimeData()
        if not mime.hasUrls():
            return []
        paths = [url.toLocalFile() for url in mime.urls() if url.isLocalFile()]
        return [os.path.normpath(p) for p in paths if p and os.path.isfile(p)]

    def dragEnterEvent(self, event):
        if self._dropped_files(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        paths = self._dropped_files(event)
        if not paths:
            event.ignore()
            return
        event.acceptProposedAction()
        self.register_files(paths)

    def register_files(self, paths):
        """파일마다 검사하고, 통과한 것만 라이선스 폴더로 복사한다. -> 등록된 경로 목록.

        통과하지 못한 파일은 복사하지 않고 목록에만 올려 이유를 보여 준다 (다른 PC 용 · 만료 · 위조).
        툴 범위는 여기서 따지지 않는다 - 라이선스 자체가 이 PC 에서 유효한가만 본다.
        """
        registered = []
        show = None
        for path in paths:
            path = os.path.normpath(path)
            name = os.path.basename(path)
            result = JL.evaluate_file(path, None, **self.eval_kwargs)
            if not result.ok:
                self.log("[ERROR] Not registered - {0} : {1} - {2}".format(name, result.status, result.message))
                if os.path.normcase(path) not in [os.path.normcase(p) for p in self.extra_files]:
                    self.extra_files.append(path)
                show = show or path
                continue
            try:
                state, dest = REG.register(path)
            except Exception as exc:
                self.log("[ERROR] Cannot copy {0} into the license folder: {1}".format(name, exc))
                continue

            # 등록된 사본이 목록에 오르므로 Browse 로 더한 원본 행은 뺀다.
            self.extra_files = [p for p in self.extra_files if os.path.normcase(p) != os.path.normcase(path)]
            registered.append(dest)
            if state == REG.ALREADY:
                self.log("[OK] Already registered : {0}".format(dest))
            else:
                self.log("[OK] License {0} : {1}".format(
                    "replaced" if state == REG.REPLACED else "registered", dest))
                self.log("     The tools will open while this license is valid. You do not need to register it again.")

        self.refresh()
        target = registered[-1] if registered else show
        for i, result in enumerate(self.results):
            if target and os.path.normcase(result.path) == os.path.normcase(target):
                self.tree.setCurrentItem(self.tree.topLevelItem(i))
                self.show_result(result)
                break
        return registered

    def on_register(self, *_args):
        index = self.tree.indexOfTopLevelItem(self.tree.currentItem()) if self.tree.currentItem() else -1
        if not 0 <= index < len(self.results):
            self.log("[WARN] Select a license in the list first (or Browse... to a license file).")
            return
        self.register_files([self.results[index].path])

    def on_open_folder(self, *_args):
        folder = JL.default_dir()
        try:
            os.makedirs(folder, exist_ok=True)
            os.startfile(folder)
            self.log("Opened {0}".format(folder))
        except Exception as exc:
            self.log("[ERROR] Cannot open the license folder: {0}".format(exc))

    def on_copy_machine(self, *_args):
        QApplication.clipboard().setText(self.le_machine.text())
        self.log("[OK] Machine ID copied to the clipboard.")
