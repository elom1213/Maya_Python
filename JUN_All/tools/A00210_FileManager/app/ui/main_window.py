# Python Script by Ji Hun Park
# last Update date : 2026-12-13
# v01.68 : 공유 프로파일 (A00340 방식) - 프로파일 = (scope, 이름). Profile 콤보에 '[Shared]', New 에서 Local / Shared,
#          Make Shared / Make Local, File > Shared Profiles Repo... · Show Shared Profiles Folder. 공유 파일은 데이터 저장소
#          shared_profiles/ 라 Push 에 함께 올라간다(GitSync extra_rels). 저장은 사용자가 바꾼 값이 있을 때만(_prefs_snapshot) -
#          Pull 로 받은 새 공유 값을 창의 옛 값이 덮지 않게. Pull 뒤 활성 공유 프로파일을 다시 읽는다.
# v01.67 : Pull / Push 알림(DeathCalendar 방식) - 백그라운드 git fetch 로 원격과 비교해 Pull ● / Push ● 와 Git 그룹 알림 줄
#          ('New on GitHub ... Pull now' / 'Not on GitHub yet ... Push now' + Later). 시작 · 20 초마다 로컬, 5 분마다 · 창 활성화(1 분+)
#          때 fetch. 확인은 app/ui/git_check.py(QThread), 판정 · 문구는 core/git_sync.remote_status · pull_text · push_text.
# v01.64 : Shrink 했을 때의 크기를 기억 - 줄어든 창 크기를 바꾸면 다음 Shrink 도 그 크기(~/.jun_filemanager/ui_state.json 의 shrunk_size).
# v01.62 : View > Shrink Animation - Log Replay(기본, app/ui/log_replay_anim.py) / Folder(기존). anim_area 는 QStackedWidget,
#          고른 위젯 하나만 돈다. 선택은 PC 단위 ~/.jun_filemanager/ui_state.json (core/ui_state.py).
# v01.60 : Path Structure 탭은 프로파일과 무관(라이브러리 · PC 단위 설정) - 프로파일 전환 때 새로고침 안 함,
#          recreate_to 를 프로파일에 저장하지 않음, File Manager Pull 뒤 그 목록도 다시 읽음.
# A00210_FileManager - main window (Qt, standalone)
#
# Maya 씬 파일(.mb/.ma)의 작업 기록을 관리한다.
#  - 경로 지정 → 파일 목록
#  - 파일별 작업자 / 작업 기록(log) 보기·편집
#  - 화면 영역 캡쳐로 썸네일 저장
#  - 기록(records/thumbs)을 git 으로 pull/push (원본 mb/ma 는 push 대상 아님)
#  - 헤더 행 Shrink · Pin (v01.37): A00220 · A00240 · A00370 과 같은 모양. Shrink 는 메뉴 바 · 탭 ·
#    로그를 감추고 창을 272 x 155 로 줄이며 Pin 이 Shrunk 아래로 내려간다. 줄어든 동안 버튼 왼쪽
#    자리(`anim_area`)에서 툴 아이콘의 폴더 · 기록 카드 · 동기화 뱃지가 움직이기를 무한 반복한다
#    (v01.38, app/ui/folder_anim.py).
#  - File > Add to Start Menu (v01.39): 공용 Framework/core/shell_integration, Windows 10 · 11.

import os
import time

from Framework.core.file_opener import open_path
from Framework.qt.qt import (
    QWidget,
    QTabWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QSplitter,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QCheckBox,
    QPlainTextEdit,
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QDialog,
    QDialogButtonBox,
    QScrollArea,
    QToolButton,
    QPixmap,
    QIcon,
    QFrame,
    QStyle,
    QGuiApplication,
    QApplication,
    QAction,
    QSizePolicy,
    QTimer,
    QEvent,
    QActionGroup,
    QStackedWidget,
    Qt,
)
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.MOD_tabFit_qt_v01 import JUN_mod_tabFit_qt_v01
from Framework.qt.pin_style import apply_pin_style
from Framework.core import shell_integration

from ..config.version import VERSION, LAST_UPDATE
from ..config.app_meta import (
    icon_path, APP_NAME, APP_USER_MODEL_ID, APP_DESCRIPTION, start_menu_launch_spec)
from ..config import data_repo
from ..core import scanner, prefs as prefs_mod
from ..core.paths import ui_path, ui_text
from .checkable_menu import CheckableMenu
from ..core.store import MetaStore, OutsideProjectRootError
from ..core.git_sync import GitSync, sync_hint, pull_text, push_text
from .git_check import GitCheckThread
from .profile_dialogs import NewProfileDialog
from ..core.models import FileRecord, LogEntry
from .file_table import FileTable
from .region_capture import RegionCapture
from .path_structure_tab import PathStructureTab
from .lineage_tab import LineageTab
from .sync_tab import SyncTab
from .folder_anim import FolderAnimWidget
from .log_replay_anim import LogReplayAnimWidget
from ..core import ui_state
from ..maya.ui.maya_tab import MayaTab
from .file_date_tab import FileDateTab


THUMB_W = 320
THUMB_H = 180

#: 줄어든 창 크기 - A00220_BackupTool · A00240_PathTool · A00370_ToolLauncher 가 줄었을 때와 같다(v01.37).
SHRINK_WIDTH = 272
SHRINK_HEIGHT = 155

#: 줄어든 동안의 애니메이션 (v01.62) - (ui_state 값, 메뉴 라벨, 툴팁). 첫 항목이 기본.
SHRINK_ANIMS = (
    ("log", "Log Replay",
     "Log lines are read one by one and rebuild each file card - understand a file before opening it."),
    ("folder", "Folder",
     "The classic folder and record card animation."),
)
SHRINK_ANIM_KEY = "shrink_anim"
#: 줄였을 때의 크기 (v01.64) - ui_state.json
SHRUNK_SIZE_KEY = "shrunk_size"

# Pull / Push 알림 (v01.67) - 로컬 상태는 자주(가볍다), 원격(fetch)은 드물게
GIT_CHECK_TICK_MS = 20 * 1000
GIT_FETCH_EVERY_SEC = 5 * 60
GIT_FETCH_ON_ACTIVATE_SEC = 60


def _valid_size(value):
    """저장된 [가로, 세로] 가 쓸 만한지 (양의 정수 두 개)."""
    return (isinstance(value, (list, tuple)) and len(value) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in value))


class _BranchComboBox(QComboBox):
    """Branch 입력 콤보. 드롭다운을 열 때마다 현재 git 브랜치 목록으로 갱신한다.

    editable 이라 목록에 없는 브랜치를 직접 타이핑할 수도 있다(기존 동작 유지).
    fetch_branches 는 브랜치 이름 list 를 돌려주는 콜러블(보통 store repo 의 GitSync).
    """

    def __init__(self, fetch_branches, parent=None):
        super().__init__(parent)
        self._fetch = fetch_branches
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        self.setMinimumWidth(120)

    def showPopup(self):
        current = self.currentText()
        names = []
        try:
            names = self._fetch() or []
        except Exception:  # noqa: BLE001 - 목록 조회 실패해도 드롭다운은 떠야 한다
            names = []

        self.blockSignals(True)
        self.clear()
        self.addItems(names)
        # 현재 입력값이 목록에 없으면 맨 위에 추가해 보존.
        if current and current not in names:
            self.insertItem(0, current)
        self.setCurrentText(current)
        self.blockSignals(False)

        super().showPopup()


# v01.52 : Sync > Status 의 File Types 와 같이 쓰려고 app/ui/checkable_menu.py 로 옮겼다.
_CheckableMenu = CheckableMenu


class LogEditDialog(QDialog):
    """Log history 의 각 항목(작업자/메모)을 편집하거나 삭제하는 다이얼로그.

    timestamp 는 보존(읽기 전용 라벨), author/note 만 편집한다. 항목별 Delete 로 제거.
    OK 시 남은 항목을 화면 순서대로 LogEntry 리스트(result_logs)로 돌려준다.
    자유 텍스트 재파싱 대신 구조적으로 편집해 timestamp/구분이 깨지지 않게 한다.
    """

    def __init__(self, logs, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Log History")
        self.resize(640, 520)

        self._rows = []   # [{"timestamp", "author"(QLineEdit), "note"(QPlainTextEdit), "widget"}]

        outer = QVBoxLayout(self)
        outer.addWidget(QLabel(
            "Edit or delete past log entries. Timestamps are kept.\n"
            "Press OK, then Save Record to persist the changes."
        ))

        # 항목이 많아도 보이도록 스크롤 영역에 항목 박스를 쌓는다.
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        host = QWidget()
        self._vbox = QVBoxLayout(host)
        self._vbox.addStretch(1)         # 항목은 이 stretch 앞에 끼워 넣는다
        self._scroll.setWidget(host)
        outer.addWidget(self._scroll, stretch=1)

        for entry in logs:
            self._add_row(entry)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)

    def _add_row(self, entry):
        box = QGroupBox()
        v = QVBoxLayout(box)

        head = QHBoxLayout()
        head.addWidget(QLabel(f"[{entry.timestamp}]"))
        author_edit = QLineEdit(entry.author)
        author_edit.setPlaceholderText("author")
        author_edit.setFixedWidth(160)
        head.addWidget(author_edit)
        head.addStretch(1)
        btn_del = QPushButton("Delete")
        head.addWidget(btn_del)
        v.addLayout(head)

        note_edit = QPlainTextEdit(entry.note)
        note_edit.setMaximumHeight(80)
        v.addWidget(note_edit)

        row = {
            "timestamp": entry.timestamp,
            "author": author_edit,
            "note": note_edit,
            "widget": box,
        }
        # 끝의 stretch 앞에 삽입(추가 순서 = 표시 순서 유지).
        self._vbox.insertWidget(self._vbox.count() - 1, box)
        self._rows.append(row)
        btn_del.clicked.connect(lambda: self._remove_row(row))

    def _remove_row(self, row):
        row["widget"].setParent(None)
        row["widget"].deleteLater()
        self._rows.remove(row)

    def result_logs(self):
        """현재 남아있는 항목들을 화면 순서대로 LogEntry 리스트로 반환."""
        return [
            LogEntry(
                timestamp=r["timestamp"],
                author=r["author"].text().strip(),
                note=r["note"].toPlainText().strip(),
            )
            for r in self._rows
        ]


class _ShortPlainTextEdit(QPlainTextEdit):
    """sizeHint 높이만 짧게 바꾼 QPlainTextEdit (v01.43). 늘어나는 것은 그대로."""

    def __init__(self, hint_height, parent=None):
        super().__init__(parent)
        self._hint_height = hint_height

    def sizeHint(self):
        hint = super().sizeHint()
        hint.setHeight(self._hint_height)
        return hint


class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(f"JUN File Manager  v{VERSION}")
        self.resize(1080, 680)

        # 창/작업표시줄 아이콘. launch.py 가 app 전역으로도 설정하지만, 다른 진입점으로
        # 이 창을 직접 띄우는 경우까지 대비해 창 자체에도 지정한다(없으면 조용히 무시).
        _sIcon = icon_path()
        if _sIcon:
            self.setWindowIcon(QIcon(_sIcon))

        # 활성 프로파일을 읽어 시작(집/회사 등 환경별 세팅 묶음 = JSON 1개).
        self._scope, self._profile = prefs_mod.get_active_ref()
        self._prefs = prefs_mod.load_profile(self._profile, self._scope)
        self._prefs_snapshot = None     # 불러온 직후의 화면 값 - 사용자가 바꾼 게 없으면 저장하지 않는다 (v01.68)

        self._current_entry = None      # 선택된 파일 entry dict
        self._current_record = None     # 편집 중인 FileRecord
        self._capture = None            # RegionCapture 참조 유지용
        self._scanned_entries = []      # 마지막 scan 결과 원본(필터 전). "Show Recorded
                                        # Only"·확장자 필터 토글 시 재스캔 없이 거르기 위함.
        self._type_states = {}          # 확장자(ext, 점 없음) -> 체크 여부. 재스캔 간 유지.
        self._type_actions = {}         # 확장자 -> File Types 메뉴의 QAction
        self._name_filter = ""          # 적용 중인 이름(제목) 키워드. 빈 값=전체.

        # Source Mode 별 데이터 폴더 경로를 각각 기억(입력 칸은 하나로 공유).
        # 모드 전환 시 현재 칸을 떠나는 모드 슬롯에 저장하고, 오는 모드 슬롯을 칸에 로드한다.
        self._path_values = {"git": "", "local": ""}
        self._active_mode = "git"       # 현재 입력 칸이 담고 있는 모드

        # Shrink 전 창 크기 (되돌릴 때 쓴다)
        self._full_size = None
        # Shrink 했을 때의 크기 (v01.64) - 사용자가 줄어든 창 크기를 바꾸면 기억해 다음 Shrink 에 쓴다
        saved = ui_state.get(SHRUNK_SIZE_KEY)
        self._shrunk_size = tuple(saved) if _valid_size(saved) else None
        self._shrink_switching = False

        # Pull / Push 알림 (v01.67) - 원격 확인 결과 · 확인 스레드 · 'Later' 로 접어 둔 상태
        self._git_state = {}
        self._git_checker = None
        self._git_check_queued = None          # 확인 중에 또 요청되면 끝난 뒤 한 번 더 (fetch 여부)
        self._git_last_fetch = 0.0             # time.monotonic() - 0 = 아직 원격을 안 봤다
        self._dismiss_pull = 0                 # 이 수 이하로 behind 면 알림 줄을 안 띄운다(Later 누른 때의 수)
        self._dismiss_push = None              # Later 누른 때의 (pending, ahead) - 바뀌면 다시 띄운다

        self._build_ui()
        self._load_prefs_to_ui()
        self._refresh_profiles()

        self._git_timer = QTimer(self)
        self._git_timer.setInterval(GIT_CHECK_TICK_MS)
        self._git_timer.timeout.connect(self._git_tick)
        self._git_timer.start()
        QTimer.singleShot(1500, lambda: self.check_git_status(fetch=True))

    # ============================================================== build

    def _build_ui(self):
        root = QVBoxLayout(self)

        # 메뉴 바 (v01.32) - 공용 위젯이라 모든 툴과 같은 Help 공통 항목(Copy Tool Name 등)이
        # 저절로 붙는다. setMenuBar 는 레이아웃 항목이 아니라서 아래 위젯 배치가 그대로다.
        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        self.menu_bar.addMenu("Help")
        root.setMenuBar(self.menu_bar)

        # File 메뉴 (v01.39) - 시작 메뉴 바로가기. 공용 메뉴 바라 Help 의 **왼쪽**에 끼워진다 (A00240 · A00220 과 같음).
        file_menu = self.menu_bar.addMenu("File")
        self.act_start_menu = QAction("Add to Start Menu", self)
        self.act_start_menu.setToolTip(
            "Create a Start menu shortcut for this tool (and try to pin it to Start).\n"
            "Windows 10 / 11. Click again after moving the tool folder.")
        self.act_start_menu.setEnabled(shell_integration.is_supported())
        self.act_start_menu.triggered.connect(self.add_to_start_menu)
        file_menu.addAction(self.act_start_menu)
        # 공유 프로파일 (v01.68) - 이 PC 에서 공유 프로파일을 둘 데이터 저장소
        file_menu.addSeparator()
        act_shared_repo = QAction("Shared Profiles Repo...", self)
        act_shared_repo.setToolTip(
            "Pick the data repo clone that holds the shared profiles (<repo>/shared_profiles) on this PC.\n"
            "Empty = found automatically from your profiles' Store Repo.")
        act_shared_repo.triggered.connect(self.on_set_shared_repo)
        file_menu.addAction(act_shared_repo)
        act_show_shared = QAction("Show Shared Profiles Folder", self)
        act_show_shared.triggered.connect(self.on_show_shared_profiles)
        file_menu.addAction(act_show_shared)
        file_menu.setToolTipsVisible(True)

        # View 메뉴 (v01.62) - 줄어든 동안의 애니메이션 고르기 (A00240 v01.35 와 같은 모양).
        view_menu = self.menu_bar.addMenu("View")
        anim_menu = view_menu.addMenu("Shrink Animation")
        anim_menu.setToolTipsVisible(True)
        self.anim_group = QActionGroup(self)
        self.anim_group.setExclusive(True)
        self.anim_actions = {}
        for key, label, tip in SHRINK_ANIMS:
            act = QAction(label, self)
            act.setCheckable(True)
            act.setToolTip(tip)
            act.setData(key)
            self.anim_group.addAction(act)
            anim_menu.addAction(act)
            self.anim_actions[key] = act
        self.anim_group.triggered.connect(lambda act: self.set_shrink_anim(act.data()))

        # 상단 헤더 행 : Shrink · Pin(항상 위) 토글 (v01.37) - 다른 Qt 툴들과 같은 자리 · 크기.
        # 탭의 코너 위젯 대신 별도 행에 둔다 - 토글로 라벨이 바뀌어도 위치·크기가 흔들리지 않는다.
        self.pin_button = QPushButton("Pin")
        self.pin_button.setCheckable(True)
        self.pin_button.setToolTip("Keep this window above other windows")
        # 고정 크기 - "Pin"/"Pinned" 토글 시 버튼 크기가 변하지 않도록(넓은 라벨 기준).
        self.pin_button.setFixedSize(72, 28)
        self.pin_button.toggled.connect(self.toggle_always_on_top)
        # 켜진 동안(Pinned) 연한 빨강 - 공용 Framework/qt/pin_style (v01.39, A00240 · A00220 · A00370 과 같은 색).
        apply_pin_style(self.pin_button)

        self.shrink_button = QPushButton("Shrink")
        self.shrink_button.setCheckable(True)
        self.shrink_button.setToolTip(
            "Hide the tabs and the log and make the window small.\n"
            "Press again to bring them back.")
        self.shrink_button.setFixedSize(72, 28)
        self.shrink_button.toggled.connect(self.toggle_shrink)

        # 줄어든 동안만 보이는 자리 - 폴더 · 기록 카드 애니메이션(v01.38). 남는 가로 · 세로를
        # 전부 차지해야 그릴 자리가 나온다(안 그러면 버튼 높이 28px 로 묶인다).
        # v01.62 : 자리는 QStackedWidget - View > Shrink Animation 으로 고른 위젯 하나만 보이고 돈다.
        self.anim_widgets = {
            "log": LogReplayAnimWidget(),
            "folder": FolderAnimWidget(),
        }
        self.anim_area = QStackedWidget()
        self.anim_area.setObjectName("A00210_shrink_anim_area")
        for key, _label, _tip in SHRINK_ANIMS:
            self.anim_area.addWidget(self.anim_widgets[key])
        self.anim_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.anim_area.hide()
        self._anim_kind = None
        saved = ui_state.get(SHRINK_ANIM_KEY, SHRINK_ANIMS[0][0])
        self.set_shrink_anim(saved if saved in self.anim_widgets else SHRINK_ANIMS[0][0], save=False)

        # 버튼 둘은 작은 그리드에 둔다 - 평소엔 한 줄 [Shrink][Pin], 줄었을 때는 Pin 을
        # Shrink 아래 칸으로 옮겨 세로로 쌓는다. 그래서 줄었을 때 가로가 한 칸 좁다(272).
        self.button_grid = QGridLayout()
        self.button_grid.setContentsMargins(0, 0, 0, 0)
        self.button_grid.addWidget(self.shrink_button, 0, 0)
        self.button_grid.addWidget(self.pin_button, 0, 1)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.addWidget(self.anim_area, 1)
        # 가중치 0 : 평소(anim_area 숨김)에는 버튼을 오른쪽으로 밀고, 줄었을 때는
        # 남는 폭을 anim_area(가중치 1)가 전부 가져간다.
        header_row.addStretch(0)
        header_row.addLayout(self.button_grid)
        header_row.setAlignment(self.button_grid, Qt.AlignTop)
        root.addLayout(header_row)

        # 로그 위젯은 탭 밖(하단)에 두어 모든 탭에서 보이게 한다.
        # 새 탭이 self.log 를 캡처하므로 탭보다 먼저 생성한다.
        self.log_widget = JUN_mod_log_qt_v01(
            window_title="File Manager - Log",
            object_name="JUN_A00210_FileManager_log_window")
        self.log_widget.setMaximumHeight(120)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_file_manager_tab(), "File Manager")

        # Source Mode 콤보는 settings·git 그룹이 모두 만들어진 지금 연결한다
        # (빌드 중 addItem 으로 신호가 먼저 튀어 아직 없는 git 위젯을 건드리지 않도록).
        self.cmb_source_mode.currentIndexChanged.connect(self._on_source_mode_changed)

        self.path_structure_tab = PathStructureTab(
            get_store=self._make_store,
            get_project_root=self.get_project_root,
            # v01.60 : 목록 · 저장 위치는 프로파일과 무관한 라이브러리. 프로파일 값은 첫 실행 시드로만.
            get_seed_prefs=lambda: getattr(self, "_prefs", None),
            log=self.log,
            on_pulled=self.on_scan,
        )
        self.tabs.addTab(self.path_structure_tab, "Path Structure")

        self.lineage_tab = LineageTab(
            get_store=self._make_store,
            get_project_root=self.get_project_root,
            get_store_dir=self.get_store_dir,
            log=self.log,
        )
        self.tabs.addTab(self.lineage_tab, "Lineage")

        # Maya 탭 (v01.35) - 마야 파일 자체를 다룬다. 마야 일은 mayapy 하위 프로세스로.
        self.maya_tab = MayaTab(log=self.log)
        self.tabs.addTab(self.maya_tab, "Maya")

        # File Date 탭 (v01.54 Maya 하위탭 -> v01.65 최상위) - 체크한 .ma / .mb / .fbx / .uasset 의 수정한 날짜만 바꾼다.
        # 마야 · mayapy 를 쓰지 않고 언리얼 파일도 다루므로 Maya 탭 밖에 둔다.
        self.file_date_tab = FileDateTab(log=self.log)
        _idx = self.tabs.addTab(self.file_date_tab, "File Date")
        self.tabs.setTabToolTip(
            _idx, "Change only the modified date of the checked .ma / .mb / .fbx / .uasset files (today by default).\n"
                  "The file contents are not touched.")

        # Sync 탭 (v01.47) - PC 간 작업 파일 동기화 추적. PC 마다 파일 목록(매니페스트)을 데이터 폴더로 주고받아 비교.
        self.sync_tab = SyncTab(
            get_data_dir=self._effective_store_dir,
            get_project_root=self.get_project_root,
            is_git_mode=lambda: (self.cmb_source_mode.currentData() or "git") != "local",
            git_pull=self._sync_git_pull,
            git_push=self._sync_git_push,
            get_author=lambda: self.ipf_author.text().strip(),
            log=self.log,
        )
        self.tabs.addTab(self.sync_tab, "Sync")

        # v01.36 : 탭을 스크롤 칸에 담는다. QTabWidget 의 최소 크기는 **안 보이는 페이지까지 포함한** 모든
        # 페이지 최소 크기의 최댓값이라(File Manager 탭의 세로, Lineage 탭의 가로), 창이 그 크기에 붙어
        # 가장자리를 끌어도 줄지 않았고 화면보다 크면 늘지도 않았다. 스크롤 칸은 최소 크기가 작아 창을
        # 자유롭게 줄일 수 있고, 내용보다 작아지면 스크롤바가 생긴다. 여는 크기는 fit_to_content 가
        # 예전과 같은 값(탭 최소 크기, 화면 작업 영역까지)으로 맞춘다.
        self.tabs_scroll = QScrollArea()
        self.tabs_scroll.setWidgetResizable(True)
        self.tabs_scroll.setFrameShape(QFrame.NoFrame)
        self.tabs_scroll.setWidget(self.tabs)
        root.addWidget(self.tabs_scroll, stretch=1)
        # 탭마다 창 높이를 현재 페이지에 맞춘다 (v01.42, 공용 위젯). 처음 여는 크기(폭 계산)는 fit_to_content 가
        # 예전대로 정하고, 그 끝에서 set_enabled(True) 로 켠다 - 그 뒤로 높이는 현재 탭을 따른다.
        self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs, enabled=False)
        root.addWidget(self.log_widget)
        self._fitted = False

    # ============================================================== Pin / Shrink

    def add_to_start_menu(self):
        """File > Add to Start Menu - 시작 메뉴에 이 툴의 바로가기(.lnk)를 만들고 시작 화면 고정을 시도한다.

        공용 Framework.core.shell_integration (A00240 · A00220 · JUN_Video_Tool 과 같은 방식, Windows 10 · 11).
        바로가기 대상은 pythonw.exe + launch.py(콘솔 창 없음) 또는 exe 자신, AppUserModelID 가
        들어가므로 바로가기로 띄운 창도 같은 작업표시줄 버튼 · 툴 아이콘으로 묶인다.
        툴 폴더를 옮겼으면 다시 눌러 경로를 갱신한다. 고정 동사가 없는 OS/빌드에선 수동 고정을 안내한다.
        """
        error = None
        pinned = "unavailable"
        lnk = ""
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            lnk = shell_integration.add_to_start_menu(
                APP_NAME, APP_USER_MODEL_ID, start_menu_launch_spec(), APP_DESCRIPTION)
            pinned = shell_integration.pin_shortcut(lnk, "start")
        except shell_integration.ShellIntegrationError as exc:
            error = exc
        finally:
            QApplication.restoreOverrideCursor()

        if error is not None:
            self.log("Could not create the Start menu shortcut: {0}".format(error))
            QMessageBox.warning(
                self, "Start Menu",
                "Could not create the Start menu shortcut:\n{0}".format(error))
            return

        self.log("Start menu shortcut: {0} (pin to Start: {1})".format(lnk, pinned))
        QMessageBox.information(
            self, "Start Menu", shell_integration.start_menu_message(APP_NAME, pinned))

    def toggle_always_on_top(self, enabled):
        """Pin - 이 창을 다른 창 위에 고정한다.

        플래그를 바꾸면 창이 숨으므로 **반드시 다시 show()** 한다(Qt 규칙).
        standalone 앱이라 마야 창이 아니라 OS 의 다른 창들 위에 선다.
        """
        self.setWindowFlag(Qt.WindowStaysOnTopHint, enabled)
        self.pin_button.setText("Pinned" if enabled else "Pin")
        self.show()
        self.log("Always on Top: {0}".format("ON" if enabled else "OFF"))

    # ============================================================ shrink animation (v01.62)

    def current_anim(self):
        """지금 고른 Shrink 애니메이션 위젯."""
        return self.anim_widgets[self._anim_kind]

    def set_shrink_anim(self, kind, save=True):
        """Shrink 애니메이션을 바꾼다 ('log' / 'folder'). 줄어든 중이면 바로 새 것으로 이어 돈다."""
        if kind not in self.anim_widgets:
            return
        if kind == self._anim_kind:
            self.anim_actions[kind].setChecked(True)      # 같은 것을 다시 골라도 처음부터 돌리지 않는다
            return
        old = self.anim_widgets.get(self._anim_kind) if self._anim_kind else None
        running = old is not None and old.is_running()
        if old is not None:
            old.stop()
        self._anim_kind = kind
        self.anim_area.setCurrentWidget(self.anim_widgets[kind])
        self.anim_actions[kind].setChecked(True)
        if running or self.shrink_button.isChecked():
            self.current_anim().start()
        if save:
            ui_state.set(SHRINK_ANIM_KEY, kind)

    def toggle_shrink(self, enabled):
        """Shrink 토글 (v01.64) - 줄였을 때의 크기를 기억한다.

        줄어든 창을 사용자가 늘이거나 줄이면 resizeEvent 가 그 크기를 `_shrunk_size` 에 적고, 다음 Shrink 는
        272 x 155 가 아니라 그 크기로 줄인다. 펴기 직전에 설정 파일에도 저장해 다시 실행해도 그대로다.
        전환 중(감추기 · resize)의 크기 변화는 사용자가 정한 크기가 아니므로 `_shrink_switching` 으로 뺀다.
        실제 감추기 · 크기 바꾸기는 `_apply_shrink`.
        """
        if not enabled:
            self._save_shrunk_size()          # 펴기 직전의 크기 = 마지막으로 쓴 줄인 크기
        self._shrink_switching = True
        try:
            self._apply_shrink(enabled)
        finally:
            self._shrink_switching = False

    def _shrink_target(self):
        """Shrink 할 때의 크기 - 기억한 크기, 없으면 SHRINK_WIDTH x SHRINK_HEIGHT."""
        return self._shrunk_size or (SHRINK_WIDTH, SHRINK_HEIGHT)

    def _remember_shrunk_size(self):
        """줄어든 동안 사용자가 바꾼 크기를 기억 (resizeEvent 에서)."""
        button = getattr(self, "shrink_button", None)
        if button is not None and button.isChecked() and not getattr(self, "_shrink_switching", False):
            self._shrunk_size = (self.width(), self.height())

    def _apply_shrink(self, enabled):
        """Shrink 토글 - 메뉴 바 · 탭 · 로그를 감추고 창을 SHRINK_WIDTH x SHRINK_HEIGHT 로.

        A00220 · A00240 · A00370 과 같은 순서다: 감추기 -> 레이아웃 최소 크기 다시 계산 -> resize.
        (다시 계산하지 않으면 옛 최소 크기에 막혀 창이 줄지 않는다.)
        되돌릴 때는 줄이기 전 크기(가로 · 세로 둘 다)로 돌아간다. 감추는 것은 화면뿐이라
        프로파일 · 스캔 결과 · 로그는 그대로다.
        """
        root = self.layout()
        # Pin 버튼 자리: 줄었을 때는 Shrink 아래(1, 0), 평소엔 오른쪽(0, 1).
        self.button_grid.removeWidget(self.pin_button)
        if enabled:
            self._full_size = (self.width(), self.height())
            self.menu_bar.hide()
            self.tabs_scroll.hide()
            self.log_widget.hide()
            self.button_grid.addWidget(self.pin_button, 1, 0)
            self.anim_area.show()
        else:
            self.current_anim().stop()
            self.anim_area.hide()
            self.button_grid.addWidget(self.pin_button, 0, 1)
            self.menu_bar.show()
            self.tabs_scroll.show()
            self.log_widget.show()

        self.shrink_button.setText("Shrunk" if enabled else "Shrink")

        root.invalidate()
        root.activate()
        if enabled:
            self.resize(*self._shrink_target())       # v01.64 기억한 크기 (없으면 272 x 155)
            # 켤 때마다 처음부터 - 닫힌 폴더에서 카드가 올라오기를 되풀이한다.
            self.current_anim().start()
        elif self._full_size:
            self.resize(*self._full_size)

        self.log("Shrink: {0}".format("ON" if enabled else "OFF"))

    # ============================================================== 창 크기

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fitted:
            self._fitted = True
            # 테마가 자식에 입혀진(polish) 뒤에 재야 글자 크기가 맞는다 - 다음 이벤트 루프에서.
            QTimer.singleShot(0, self.fit_to_content)

    def fit_to_content(self):
        """처음 열 때의 크기 = 탭을 스크롤 칸에 담기 전과 같은 크기(탭 최소 크기 + 로그 + 여백),
        단 모니터 작업 영역을 넘지 않는다. 그 뒤로는 사용자가 가장자리를 끌어 자유롭게 바꾼다 (v01.36)."""
        content = self.tabs.minimumSizeHint()
        base = self.minimumSizeHint()
        scroll_min = self.tabs_scroll.minimumSizeHint()
        full_w = base.width() - scroll_min.width() + content.width()
        full_h = base.height() - scroll_min.height() + content.height()

        screen = self.screen() if hasattr(self, "screen") else None
        if screen is None:
            screen = QGuiApplication.screenAt(self.frameGeometry().center())
        if screen is None:
            screen = QGuiApplication.primaryScreen()
        avail = screen.availableGeometry()
        frame_w = self.frameGeometry().width() - self.geometry().width()
        frame_h = self.frameGeometry().height() - self.geometry().height()
        max_w = avail.width() - max(frame_w, 0)
        max_h = avail.height() - max(frame_h, 0)

        width, height = min(full_w, max_w), min(full_h, max_h)
        # 내용보다 작게 열리면 스크롤바가 생긴다 - 그 폭만큼 넓혀 내용이 가로로 잘리지 않게(높이도 같은 이유).
        bar = self.style().pixelMetric(QStyle.PM_ScrollBarExtent)
        if height < full_h:
            width = min(width + bar, max_w)
        if width < full_w:
            height = min(height + bar, max_h)
        self.resize(width, height)

        frame = self.frameGeometry()
        x = min(max(frame.left(), avail.left()), max(avail.left(), avail.right() - frame.width() + 1))
        y = min(max(frame.top(), avail.top()), max(avail.top(), avail.bottom() - frame.height() + 1))
        if (x, y) != (frame.left(), frame.top()):
            self.move(x, y)

        # 처음 여는 크기를 정한 뒤 tabFit 을 켠다 - 이 뒤로는 탭을 바꿀 때마다 높이를 현재 페이지에 맞춘다 (v01.42)
        self.tab_fit.set_enabled(True)

    def _build_file_manager_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addWidget(self._build_profile_group())
        layout.addWidget(self._build_settings_group())

        # 파일 목록 위 이름 필터 바 — 스캔된 파일 중 제목에 키워드가 든 것만 표시.
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Name filter"))
        self.ipf_name_filter = QLineEdit()
        self.ipf_name_filter.setPlaceholderText(
            "Name contains...  (empty = all files)")
        self.ipf_name_filter.returnPressed.connect(self.on_apply_name_filter)
        self.btn_name_filter = QPushButton("Filter")
        self.btn_name_filter.setToolTip(
            "Show only files whose name contains the keyword (empty = all).")
        self.btn_name_filter.clicked.connect(self.on_apply_name_filter)
        filter_row.addWidget(self.ipf_name_filter, stretch=1)
        filter_row.addWidget(self.btn_name_filter)
        layout.addLayout(filter_row)

        splitter = QSplitter(Qt.Horizontal)
        self.file_table = FileTable()
        self.file_table.file_selected.connect(self._on_file_selected)
        self.file_table.reveal_requested.connect(self.on_reveal_in_explorer)
        splitter.addWidget(self.file_table)
        splitter.addWidget(self._build_detail_panel())
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, stretch=1)

        layout.addWidget(self._build_git_group())

        return page

    def _build_profile_group(self):
        """세팅 묶음을 이름붙여 저장/전환하는 Profile 그룹(콤보 + New/Rename/Delete)."""
        group = QGroupBox("Profile")
        self.profile_group = group
        row = QHBoxLayout(group)

        self.cmb_profile = QComboBox()
        self.cmb_profile.setToolTip(
            "Active settings profile. Switching loads its Project Root / Store Repo / Scan Dir / etc.\n"
            "Local = this PC only (~/.jun_filemanager/profiles).\n"
            "[Shared] = same settings on every PC (<data repo>/shared_profiles, sent with Push).")
        self.cmb_profile.currentIndexChanged.connect(self._on_profile_index)

        btn_new = QPushButton("New")
        btn_new.setToolTip("Create a new profile from the current settings")
        btn_new.clicked.connect(self.on_new_profile)
        btn_rename = QPushButton("Rename")
        btn_rename.setToolTip("Rename the current profile")
        btn_rename.clicked.connect(self.on_rename_profile)
        btn_delete = QPushButton("Delete")
        btn_delete.setToolTip("Delete the current profile")
        btn_delete.clicked.connect(self.on_delete_profile)
        # v01.68 : 로컬 <-> 공유. 글자는 지금 프로파일 종류에 따라 Make Shared / Make Local.
        self.btn_profile_scope = QPushButton("Make Shared")
        self.btn_profile_scope.clicked.connect(self.on_toggle_profile_scope)

        row.addWidget(QLabel("Profile"))
        row.addWidget(self.cmb_profile, stretch=1)
        row.addWidget(btn_new)
        row.addWidget(btn_rename)
        row.addWidget(btn_delete)
        row.addWidget(self.btn_profile_scope)

        return group

    def _build_settings_group(self):
        group = QGroupBox("Settings")
        grid = QGridLayout(group)

        # Source Mode — records/thumbnails 를 어디서 읽고 쓰는지 선택한다.
        #   git   : 중앙 git 데이터 리포(Pull/Push) — 기존 동작.
        #   local : 공유/NAS 폴더를 git 없이 직접 사용(폴더 동기화는 NAS 가 담당).
        self.cmb_source_mode = QComboBox()
        self.cmb_source_mode.addItem("Remote (Git)", "git")
        self.cmb_source_mode.addItem("Local (Shared / NAS)", "local")
        self.cmb_source_mode.setToolTip(
            "Where records/thumbnails are read from and written to.\n"
            "Remote (Git): sync a central git data-repo via Pull / Push.\n"
            "Local (Shared / NAS): use a shared folder directly — no git;\n"
            "the NAS keeps it in sync across the team.")
        grid.addWidget(QLabel("Source Mode"), 0, 0)
        grid.addWidget(self.cmb_source_mode, 0, 1)

        # Project Root
        self.ipf_project_root = QLineEdit()
        btn_root = QPushButton("Browse...")
        btn_root.clicked.connect(lambda: self._browse_dir(self.ipf_project_root))
        self.ipf_project_root.editingFinished.connect(lambda: self._tidy_path_edit(self.ipf_project_root))
        grid.addWidget(QLabel("Project Root"), 1, 0)
        grid.addWidget(self.ipf_project_root, 1, 1)
        grid.addWidget(btn_root, 1, 2)

        # Store Repo / Shared Folder — 하나의 입력 칸으로 두 모드를 모두 대응한다.
        #   Remote (Git) : 중앙 데이터 리포의 로컬 clone(= Store Repo).
        #   Local        : NAS 등 공유 폴더를 git 없이 직접 사용(= Shared Folder).
        # 라벨/설명은 Source Mode 에 맞춰 바뀌고, 모드별 경로는 각각 기억한다
        # (self._path_values). 그래서 모드를 오가도 상대 모드의 경로가 지워지지 않는다.
        self.lbl_store = QLabel("Store Repo")
        self.ipf_store_dir = QLineEdit()
        # v01.44 : 붙여넣기 · 타이핑으로 바뀌지 않게 읽기 전용 - 경로는 Browse... 로만 바꾼다(실수 방지).
        # 선택 · 복사는 된다. 코드의 setText(모드 전환 · 기본 경로 · Browse)는 그대로 동작한다.
        self.ipf_store_dir.setReadOnly(True)
        self.btn_store = QPushButton("Browse...")
        self.btn_store.setToolTip("Change the data folder (the only way to edit this path).")
        self.btn_store.clicked.connect(lambda: self._browse_dir(self.ipf_store_dir))
        grid.addWidget(self.lbl_store, 2, 0)
        grid.addWidget(self.ipf_store_dir, 2, 1)
        grid.addWidget(self.btn_store, 2, 2)

        # v01.45 : Data Folder - 저장소 안 profiles/<이름>/ (프로파일마다 브랜치 대신 폴더).
        # 드롭다운 = 지금 저장소의 profiles/ 하위 폴더, 새 이름을 쳐 넣으면 새 폴더. 여러 프로파일이 같은 폴더를 써도 된다.
        self.lbl_data_folder = QLabel("Data Folder")
        self.cmb_data_folder = _BranchComboBox(self._data_folder_names)
        self.cmb_data_folder.setToolTip(
            "Folder under <Store Repo>/profiles/ that holds this profile's records,\n"
            "thumbnails, lineage and path structures. Profiles may share a folder.\n"
            "Push only commits this folder.")
        self.cmb_data_folder.currentTextChanged.connect(lambda *_: self._update_git_title())
        self.cmb_data_folder.lineEdit().editingFinished.connect(self._on_data_folder_committed)
        self.cmb_data_folder.activated.connect(lambda *_: self._on_data_folder_committed())
        grid.addWidget(self.lbl_data_folder, 3, 0)
        grid.addWidget(self.cmb_data_folder, 3, 1, 1, 2)

        # Scan Dir + Scan
        self.ipf_scan_dir = QLineEdit()
        btn_scan_browse = QPushButton("Browse...")
        btn_scan_browse.clicked.connect(lambda: self._browse_dir(self.ipf_scan_dir))
        # v01.43 : Scan 옵션 행을 Scan Dir 행 오른쪽으로 올린다(세로 한 줄 절약). Browse... 까지 한 칸에.
        self.ipf_scan_dir.editingFinished.connect(lambda: self._tidy_path_edit(self.ipf_scan_dir))
        scan_dir_row = QHBoxLayout()
        scan_dir_row.addWidget(self.ipf_scan_dir, stretch=1)
        scan_dir_row.addWidget(btn_scan_browse)
        grid.addWidget(QLabel("Scan Dir"), 4, 0)
        grid.addLayout(scan_dir_row, 4, 1, 1, 2)

        scan_row = scan_dir_row
        self.chk_recursive = QCheckBox("Recursive")
        # 이 툴로 기록(Save Record)한 파일만 목록에 남긴다. Recursive 스캔에서 수많은
        # 파일이 잡힐 때 '관리 중인 파일'만 추리는 용도. 재스캔 없이 즉시 재필터.
        self.chk_recorded_only = QCheckBox("Show Recorded Only")
        self.chk_recorded_only.setToolTip(
            "List only files that have a saved record (created via Save Record).")
        self.chk_recorded_only.stateChanged.connect(self._apply_file_filter)
        # 스캔된 파일들에서 발견된 확장자 중 어떤 것만 표시할지 고르는 체크 드롭다운.
        # 메뉴는 scan 때마다 발견 확장자로 다시 채워진다(_rebuild_type_menu).
        self.btn_file_types = QToolButton()
        self.btn_file_types.setText("File Types")
        self.btn_file_types.setToolTip(
            "Choose which file extensions to list (populated after Scan).")
        self.btn_file_types.setPopupMode(QToolButton.InstantPopup)
        self._types_menu = _CheckableMenu(self.btn_file_types)
        self.btn_file_types.setMenu(self._types_menu)
        btn_scan = QPushButton("Scan")
        btn_scan.clicked.connect(self.on_scan)
        scan_row.addSpacing(8)
        scan_row.addWidget(self.chk_recursive)
        scan_row.addWidget(self.chk_recorded_only)
        scan_row.addWidget(self.btn_file_types)
        scan_row.addWidget(btn_scan)

        # Remote / Branch / Author / Save settings
        meta_row = QHBoxLayout()
        self.ipf_remote = QLineEdit()
        self.ipf_remote.setFixedWidth(120)
        # Branch: 드롭다운에서 현재 브랜치 중 고르거나 직접 입력(editable).
        self.ipf_branch = _BranchComboBox(self._branch_names)
        self.ipf_branch.setFixedWidth(120)
        self.ipf_author = QLineEdit()
        btn_save_settings = QPushButton("Save Settings")
        btn_save_settings.clicked.connect(self.on_save_settings)
        meta_row.addWidget(QLabel("Remote"))
        meta_row.addWidget(self.ipf_remote)
        meta_row.addWidget(QLabel("Branch"))
        meta_row.addWidget(self.ipf_branch)
        meta_row.addWidget(QLabel("Author"))
        meta_row.addWidget(self.ipf_author)
        meta_row.addWidget(btn_save_settings)
        grid.addLayout(meta_row, 5, 0, 1, 3)

        # Remote URL (중앙 데이터 리포 git URL). 보통 번들 기본값 그대로 — 첫 Pull 시
        # Store Repo 가 비어 있으면 이 URL 을 기본 경로로 자동 clone 한다.
        self.ipf_remote_url = QLineEdit()
        self.ipf_remote_url.setPlaceholderText("data repo git URL (auto-clone on first Pull)")
        grid.addWidget(QLabel("Remote URL"), 6, 0)
        grid.addWidget(self.ipf_remote_url, 6, 1, 1, 2)

        return group

    def _build_detail_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        self.lbl_file = QLabel("No file selected")
        self.lbl_file.setStyleSheet("font-weight: bold;")
        layout.addWidget(self.lbl_file)

        self.lbl_thumb = QLabel()
        self.lbl_thumb.setFixedSize(THUMB_W, THUMB_H)
        self.lbl_thumb.setAlignment(Qt.AlignCenter)
        self.lbl_thumb.setStyleSheet("border: 1px solid #555;")
        self.lbl_thumb.setText("No thumbnail")
        layout.addWidget(self.lbl_thumb, alignment=Qt.AlignHCenter)

        thumb_btns = QHBoxLayout()
        self.btn_capture = QPushButton("Capture Region")
        self.btn_capture.clicked.connect(self.on_capture_region)
        self.btn_load_image = QPushButton("Load Image...")
        self.btn_load_image.clicked.connect(self.on_load_image)
        thumb_btns.addWidget(self.btn_capture)
        thumb_btns.addWidget(self.btn_load_image)
        layout.addLayout(thumb_btns)

        layout.addWidget(QLabel("Author"))
        self.ipf_record_author = QLineEdit()
        layout.addWidget(self.ipf_record_author)

        # Log history 헤더 + Expand 버튼(좁은 패널에서 긴 로그를 큰 창으로 보기).
        log_header = QHBoxLayout()
        log_header.addWidget(QLabel("Log history"))
        log_header.addStretch(1)
        self.btn_edit_log = QPushButton("Edit")
        self.btn_edit_log.setToolTip("Edit or delete past log entries")
        self.btn_edit_log.clicked.connect(self.on_edit_log)
        log_header.addWidget(self.btn_edit_log)
        self.btn_expand_log = QPushButton("Expand")
        self.btn_expand_log.setToolTip("Open the log history in a larger window")
        self.btn_expand_log.clicked.connect(self.on_expand_log)
        log_header.addWidget(self.btn_expand_log)
        layout.addLayout(log_header)

        # v01.43 : sizeHint 를 줄여 File Manager 탭을 짧게 연다(Qt 기본 192px). 창을 키우면 늘어난다.
        self.txt_log_history = _ShortPlainTextEdit(100)
        self.txt_log_history.setReadOnly(True)
        layout.addWidget(self.txt_log_history, stretch=1)

        layout.addWidget(QLabel("New note"))
        self.txt_new_note = QPlainTextEdit()
        self.txt_new_note.setMaximumHeight(60)
        layout.addWidget(self.txt_new_note)

        record_btns = QHBoxLayout()
        self.btn_add_log = QPushButton("Add Log Entry")
        self.btn_add_log.clicked.connect(self.on_add_log)
        self.btn_save_record = QPushButton("Save Record")
        self.btn_save_record.clicked.connect(self.on_save_record)
        record_btns.addWidget(self.btn_add_log)
        record_btns.addWidget(self.btn_save_record)
        layout.addLayout(record_btns)

        self._set_detail_enabled(False)

        return panel

    def _build_git_group(self):
        self.git_group = QGroupBox(
            "Git Sync  (records / thumbnails only — originals are never pushed)")
        box = QVBoxLayout(self.git_group)
        row = QHBoxLayout()
        box.addLayout(row)

        self.btn_pull = QPushButton("Pull")
        self.btn_pull.clicked.connect(self.on_pull)
        self.btn_push = QPushButton("Push")
        self.btn_push.clicked.connect(self.on_push)

        self.lbl_git_status = QLabel("")
        # v01.45 : 클론이 옛 프로파일 브랜치(Dnable · SA ...)에 있으면 Pull / Push 대신 이 버튼이 보인다.
        self.btn_switch_branch = QPushButton("Switch to main")
        self.btn_switch_branch.setToolTip(
            "This clone is still on an old per-profile branch. Switch it to the shared branch\n"
            "(refused if there are uncommitted changes - push them on the old branch first).")
        self.btn_switch_branch.clicked.connect(self.on_switch_branch)
        self.btn_switch_branch.setVisible(False)

        row.addWidget(self.btn_pull)
        row.addWidget(self.btn_push)
        row.addWidget(self.btn_switch_branch)
        row.addWidget(self.lbl_git_status, stretch=1)

        # 알림 줄 (v01.67) - Pull 이나 Push 가 필요할 때만 보인다. 'Later' = 수가 늘 때까지 접어 둔다.
        self.git_notice = QFrame()
        self.git_notice.setObjectName("gitNotice")
        notice_row = QHBoxLayout(self.git_notice)
        notice_row.setContentsMargins(8, 3, 4, 3)
        self.lbl_git_notice = QLabel("")
        self.lbl_git_notice.setWordWrap(True)
        self.btn_git_notice = QPushButton("Pull now")
        self.btn_git_notice.clicked.connect(self._git_notice_action)
        self.btn_git_notice_later = QPushButton("Later")
        self.btn_git_notice_later.setToolTip("Hide this until something new comes in")
        self.btn_git_notice_later.clicked.connect(self._git_notice_dismiss)
        notice_row.addWidget(self.lbl_git_notice, stretch=1)
        notice_row.addWidget(self.btn_git_notice)
        notice_row.addWidget(self.btn_git_notice_later)
        self.git_notice.setVisible(False)
        self._git_notice_kind = ""
        box.addWidget(self.git_notice)

        return self.git_group

    # ------------------------------------------------ Pull / Push 알림 (v01.67)

    def _git_check_ready(self):
        """원격 확인을 해도 되는 상태인지 - git 모드 · Store Repo 가 클론 · 창이 아직 살아 있음."""
        if getattr(self, "_closing", False):
            return None
        if (self.cmb_source_mode.currentData() or "git") == "local":
            return None
        git = self._make_git()
        if not git.store_dir or not git.is_repo():
            return None
        return git

    def check_git_status(self, fetch=True):
        """백그라운드로 (git fetch +) 원격과 비교. 이미 확인 중이면 끝난 뒤 한 번 더(fetch 는 OR)."""
        git = self._git_check_ready()
        if git is None:
            self._git_state = {}
            self._refresh_git_indicators()
            return False
        if self._git_checker is not None:
            self._git_check_queued = bool(fetch or self._git_check_queued)
            return False
        if fetch:
            self._git_last_fetch = time.monotonic()
        self._git_checker = GitCheckThread(git, fetch, self)
        self._git_checker.done.connect(self._git_status_done)
        self._git_checker.finished.connect(self._git_checker_finished)
        self._git_checker.start()
        return True

    def _git_status_done(self, st):
        if getattr(self, "_closing", False):
            return
        before = self._git_state.get("behind", 0)
        self._git_state = dict(st or {})
        behind = self._git_state.get("behind", 0)
        if behind and behind != before:
            self.log(pull_text(self._git_state))
        self._refresh_git_indicators()

    def _git_checker_finished(self):
        thread = self._git_checker
        self._git_checker = None
        if thread is not None:
            thread.deleteLater()
        queued = self._git_check_queued
        self._git_check_queued = None
        if queued is not None and not getattr(self, "_closing", False):
            self.check_git_status(fetch=queued)

    def _wait_git_checker(self):
        """Pull / Push 직전 - 확인 중인 fetch 가 있으면 끝날 때까지 기다린다(같은 저장소 ref 잠금 충돌 방지)."""
        if self._git_checker is not None:
            self._git_checker.wait(GitSync.FETCH_TIMEOUT * 1000 + 5000)

    def _git_tick(self):
        """20 초마다 로컬 상태(커밋 안 된 기록), 5 분마다 원격까지."""
        stale = time.monotonic() - self._git_last_fetch > GIT_FETCH_EVERY_SEC
        self.check_git_status(fetch=stale)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.ActivationChange and self.isActiveWindow():
            if time.monotonic() - self._git_last_fetch > GIT_FETCH_ON_ACTIVATE_SEC:
                self.check_git_status(fetch=True)

    def _git_hint(self):
        """'pull' / 'push' / '' - Later 로 접어 둔 것은 뺀다."""
        st = self._git_state
        kind = sync_hint(st)
        if not st.get("behind"):
            self._dismiss_pull = 0
        if not (st.get("pending") or st.get("ahead")):
            self._dismiss_push = None
        if kind == "pull" and st.get("behind", 0) <= self._dismiss_pull:
            kind = "push" if (st.get("pending") or st.get("ahead")) else ""
        if kind == "push" and self._dismiss_push == self._push_key():
            kind = ""
        return kind

    def _push_key(self):
        st = self._git_state
        return (tuple(st.get("pending", [])), st.get("ahead", 0))

    def _refresh_git_indicators(self):
        """Pull ● / Push ● · 버튼 툴팁 · 상태 글자 · 알림 줄을 _git_state 에 맞춘다."""
        if not hasattr(self, "btn_pull"):
            return
        st = self._git_state
        behind = st.get("behind", 0)
        pending = st.get("pending", [])
        ahead = st.get("ahead", 0)
        need_push = bool(pending or ahead)

        self.btn_pull.setText("Pull ●" if behind else "Pull")
        self.btn_push.setText("Push ●" if need_push else "Push")
        self.btn_pull.setStyleSheet("color: #6ab4ff; font-weight: bold;" if behind else "")
        self.btn_push.setStyleSheet("color: #ffb347; font-weight: bold;" if need_push else "")

        tip = "Get the latest records from GitHub (whole data repo)"
        if behind:
            tip += "\n" + pull_text(st)
            incoming = st.get("incoming", [])
            if incoming:
                tip += "\n" + "\n".join(incoming[:12]) + ("\n..." if len(incoming) > 12 else "")
        elif st.get("error"):
            tip += "\nLast check: " + st["error"]
        elif st:
            tip += "\nUp to date with GitHub."
        self.btn_pull.setToolTip(tip)

        tip = "Send this data folder's records to GitHub"
        if need_push:
            tip += "\n" + push_text(st)
            if pending:
                tip += "\n" + "\n".join(pending[:12]) + ("\n..." if len(pending) > 12 else "")
        self.btn_push.setToolTip(tip)

        if st and (self.cmb_source_mode.currentData() or "git") != "local":
            if behind and need_push:
                status = "Pull needed · Push needed"
            elif behind:
                status = "Pull needed"
            elif need_push:
                status = "Push needed"
            elif st.get("error"):
                status = "Could not check GitHub"
            else:
                status = "Up to date" if st.get("fetched") or self._git_last_fetch else ""
            self.lbl_git_status.setText(status)
            self.lbl_git_status.setToolTip(st.get("error", ""))

        kind = self._git_hint()
        self._git_notice_kind = kind
        if kind == "pull":
            self.lbl_git_notice.setText("\u2b07  " + pull_text(st))
            self.btn_git_notice.setText("Pull now")
            self.git_notice.setStyleSheet(
                "#gitNotice { background: #1f3550; border: 1px solid #3d6a9e; border-radius: 4px; }")
        elif kind == "push":
            self.lbl_git_notice.setText("\u2b06  " + push_text(st))
            self.btn_git_notice.setText("Push now")
            self.git_notice.setStyleSheet(
                "#gitNotice { background: #4a3417; border: 1px solid #9e6f2d; border-radius: 4px; }")
        self.lbl_git_notice.setToolTip(self.lbl_git_notice.text())
        self.git_notice.setVisible(bool(kind))

    def _git_notice_action(self):
        if self._git_notice_kind == "pull":
            self.on_pull()
        elif self._git_notice_kind == "push":
            self.on_push()

    def _git_notice_dismiss(self):
        if self._git_notice_kind == "pull":
            self._dismiss_pull = self._git_state.get("behind", 0)
        elif self._git_notice_kind == "push":
            self._dismiss_push = self._push_key()
        self._refresh_git_indicators()

    # ============================================================== prefs

    def _load_prefs_to_ui(self):
        self.ipf_project_root.setText(ui_path(self._prefs.get("project_root", "")))
        self.ipf_scan_dir.setText(ui_path(self._prefs.get("scan_dir", "")))
        self.ipf_remote.setText(self._prefs.get("remote", data_repo.DATA_REPO_REMOTE))
        self.ipf_branch.setCurrentText(self._prefs.get("branch", data_repo.DATA_REPO_BRANCH))
        self.ipf_remote_url.setText(self._prefs.get("remote_url", data_repo.DATA_REPO_URL))
        self.cmb_data_folder.blockSignals(True)
        self.cmb_data_folder.setCurrentText(self._prefs.get("data_folder") or data_repo.DEFAULT_DATA_FOLDER)
        self.cmb_data_folder.blockSignals(False)
        self._last_data_folder = self.cmb_data_folder.currentText().strip()
        self.ipf_author.setText(self._prefs.get("author", ""))
        self.chk_recursive.setChecked(bool(self._prefs.get("recursive", False)))
        self.chk_recorded_only.setChecked(
            bool(self._prefs.get("show_recorded_only", False)))

        # Path Structure 탭의 Recreate To 는 v01.60 부터 프로파일이 아니라 PC 단위 설정(library_settings).

        # Source Mode 별 경로를 슬롯에 채우고, 활성 모드 경로를 공유 입력 칸에 로드한다.
        self._path_values["git"] = ui_path(self._prefs.get("store_dir", ""))
        self._path_values["local"] = ui_path(self._prefs.get("local_dir", ""))

        # Source Mode: 콤보 값 복원 후 git-전용 위젯 활성 상태·라벨을 갱신한다.
        mode = self._prefs.get("source_mode", "git")
        if mode not in self._path_values:
            mode = "git"
        self._active_mode = mode
        idx = self.cmb_source_mode.findData(mode)
        self.cmb_source_mode.blockSignals(True)
        self.cmb_source_mode.setCurrentIndex(idx if idx >= 0 else 0)
        self.cmb_source_mode.blockSignals(False)
        self.ipf_store_dir.setText(self._path_values[mode])
        self._apply_source_mode(mode)

        # Sync 탭의 PC 별 값(루트 실제 경로 · 이 PC 만 제외 · 화면 상태) - 데이터 폴더가 정해진 뒤에 (v01.47)
        self.sync_tab.load_prefs(self._prefs)
        self._prefs_snapshot = self._collect_prefs()

    def _collect_prefs(self):
        # 현재 입력 칸의 값을 활성 모드 슬롯에 먼저 반영(두 모드 경로를 모두 보존).
        self._path_values[self._active_mode] = ui_path(self.ipf_store_dir.text())
        return {
            "project_root": ui_path(self.ipf_project_root.text()),
            "source_mode": self.cmb_source_mode.currentData() or "git",
            "store_dir": self._path_values["git"],
            "local_dir": self._path_values["local"],
            "scan_dir": ui_path(self.ipf_scan_dir.text()),
            "remote": self.ipf_remote.text().strip() or data_repo.DATA_REPO_REMOTE,
            "branch": self.ipf_branch.currentText().strip() or data_repo.DATA_REPO_BRANCH,
            "remote_url": self.ipf_remote_url.text().strip(),
            "data_folder": self.cmb_data_folder.currentText().strip() or data_repo.DEFAULT_DATA_FOLDER,
            "author": self.ipf_author.text().strip(),
            "recursive": self.chk_recursive.isChecked(),
            "show_recorded_only": self.chk_recorded_only.isChecked(),
            **self.sync_tab.prefs_values(),
        }

    def _merged_prefs(self):
        """화면 값 + 화면에 없는 프로파일 값(mayapy · Export 등 다른 탭이 prefs 로 직접 쓰는 값)을 보존 (v01.68)."""
        merged = dict(prefs_mod.load_profile(self._profile, self._scope))
        merged.update(self._collect_prefs())
        return merged

    def on_save_settings(self):
        try:
            path = prefs_mod.save_profile(self._profile, self._merged_prefs(), self._scope)
        except ValueError as exc:
            QMessageBox.warning(self, "Profile", str(exc))
            return
        self._prefs = prefs_mod.load_profile(self._profile, self._scope)
        self._prefs_snapshot = self._collect_prefs()
        self.log(f"Settings saved to {self._scope} profile '{self._profile}': {ui_path(path)}")

    def _save_current_to_active(self):
        """현재 UI 값을 활성 프로파일에 silent 저장(전환/종료 시 편집 유실 방지).
        v01.68 : 불러온 뒤 화면에서 바뀐 게 없으면 저장하지 않는다 - 공유 프로파일을 Pull 로 새로 받았는데
        창에 남은 옛 값이 그걸 덮어쓰지 않게(로컬도 같은 규칙, 결과는 같다)."""
        current = self._collect_prefs()
        if self._prefs_snapshot is not None and current == self._prefs_snapshot:
            return
        try:
            prefs_mod.save_profile(self._profile, self._merged_prefs(), self._scope)
        except ValueError as exc:                 # 공유 저장소가 사라짐 등
            self.log(f"[Warning] Profile not saved: {exc}")
            return
        self._prefs = prefs_mod.load_profile(self._profile, self._scope)
        self._prefs_snapshot = current

    # ============================================================ profiles

    @staticmethod
    def _profile_label(scope, name):
        return name + "  [Shared]" if scope == prefs_mod.SCOPE_SHARED else name

    def _refresh_profiles(self):
        """프로파일 콤보를 현재 목록(공유 먼저, 그다음 로컬 - v01.69)으로 갱신하고 활성 프로파일을 선택한다."""
        self.cmb_profile.blockSignals(True)
        self.cmb_profile.clear()
        refs = prefs_mod.list_all_profiles()
        if (self._scope, self._profile) not in refs:        # 공유 저장소가 안 보이는 등 - 그래도 지금 것은 보이게
            refs.append((self._scope, self._profile))
        for scope, name in refs:
            self.cmb_profile.addItem(self._profile_label(scope, name), (scope, name))
        for i in range(self.cmb_profile.count()):
            if tuple(self.cmb_profile.itemData(i)) == (self._scope, self._profile):
                self.cmb_profile.setCurrentIndex(i)
                break
        self.cmb_profile.blockSignals(False)
        self._update_profile_scope_ui()

    def _update_profile_scope_ui(self):
        """그룹 제목 · Make Shared/Local 버튼을 지금 프로파일 종류에 맞춘다."""
        if not hasattr(self, "btn_profile_scope"):
            return
        if self._scope == prefs_mod.SCOPE_SHARED:
            repo = prefs_mod.shared_repo()
            self.profile_group.setTitle("Profile  -  Shared (same on every PC - Push to send changes)")
            self.profile_group.setToolTip("Shared profile file: {0}\nStore Repo, mayapy and Sync paths stay per PC.".format(
                ui_path(prefs_mod.profile_path(self._profile, self._scope)) or "(shared repo not found)"))
            self.btn_profile_scope.setText("Make Local")
            self.btn_profile_scope.setToolTip(
                "Turn this shared profile into a local one (this PC only).\n"
                "You choose to move it (other PCs lose it after Push) or keep a copy.\nShared repo: {0}".format(repo or "-"))
        else:
            self.profile_group.setTitle("Profile  -  Local (this PC only)")
            self.profile_group.setToolTip("Local profile file: {0}".format(
                ui_path(prefs_mod.profile_path(self._profile, self._scope))))
            self.btn_profile_scope.setText("Make Shared")
            self.btn_profile_scope.setToolTip(
                "Move this profile to the shared profiles (<data repo>/shared_profiles)\n"
                "so every PC gets the same settings after Push / Pull.\n"
                "Store Repo, mayapy and Sync paths stay per PC.")

    def _on_profile_index(self, index):
        ref = self.cmb_profile.itemData(index) if index >= 0 else None
        if ref:
            self.on_profile_changed(ref[1], ref[0])

    def _activate_profile(self, name, scope):
        """프로파일을 활성으로 하고 UI 에 로드(떠나는 프로파일 저장은 부른 쪽이)."""
        self._scope, self._profile = scope, name
        prefs_mod.set_active(name, scope)
        self._prefs = prefs_mod.load_profile(name, scope)
        self._load_prefs_to_ui()
        self._refresh_profiles()
        self._refresh_other_tabs()
        self.check_git_status(fetch=False)

    def on_profile_changed(self, name, scope=None):
        """콤보에서 다른 프로파일 선택 → 현재 값 자동저장 후 새 프로파일 로드.
        scope 가 없으면(옛 호출) 로컬 먼저, 없으면 공유."""
        if not name:
            return
        if scope is None:
            scope = (prefs_mod.SCOPE_LOCAL if prefs_mod.profile_exists(name, prefs_mod.SCOPE_LOCAL)
                     else prefs_mod.SCOPE_SHARED)
        if (scope, name) == (self._scope, self._profile):
            return
        # 1) 떠나는 프로파일에 현재 UI 값을 자동 저장(유실 방지).
        self._save_current_to_active()
        # 2) 새 프로파일을 활성화하고 UI 에 로드 + 3) 다른 탭 새로고침.
        self._activate_profile(name, scope)
        self.log(f"Switched to {scope} profile '{name}'.")

    def _reload_shared_after_pull(self):
        """Pull 로 활성 공유 프로파일이 바뀌었을 수 있다 - 화면에서 바꾼 게 없으면 다시 읽는다 (v01.68)."""
        if self._scope != prefs_mod.SCOPE_SHARED:
            return
        if self._prefs_snapshot is not None and self._collect_prefs() != self._prefs_snapshot:
            self.log("[Warning] Shared profile has unsaved edits on this PC - not reloaded after Pull.")
            return
        if not prefs_mod.profile_exists(self._profile, self._scope):
            self.log(f"Shared profile '{self._profile}' was removed on another PC.")
            self._refresh_profiles()
            return
        fresh = prefs_mod.load_profile(self._profile, self._scope)
        if fresh != self._prefs:
            self._prefs = fresh
            self._load_prefs_to_ui()
            self._refresh_other_tabs()
            self.log(f"Reloaded shared profile '{self._profile}' (updated by Pull).")
        self._refresh_profiles()

    # ------------------------------------------------------------ 공유 저장소 (v01.68)

    def _ensure_shared_repo(self):
        """공유 프로파일을 둘 저장소. 이 PC 에 없으면 지금 Store Repo(git 클론)를 쓸지 묻는다. 반환: 경로 또는 ""."""
        repo = prefs_mod.shared_repo()
        if repo:
            return repo
        git = self._make_git()
        if not git.store_dir or not git.is_repo():
            QMessageBox.warning(
                self, "Shared Profiles",
                "No shared profiles repo on this PC.\n"
                "Pull the data repo first (Store Repo), or use File > Shared Profiles Repo...")
            return ""
        store = ui_path(git.store_dir)
        ok = QMessageBox.question(
            self, "Shared Profiles",
            "Keep shared profiles in this data repo?\n\n{0}/{1}\n\n"
            "They are sent with Push and other PCs get them with Pull.".format(store, prefs_mod.SHARED_PROFILES_REL))
        if ok != QMessageBox.Yes:
            return ""
        prefs_mod.set_shared_repo(store)
        self.log(f"Shared profiles repo: {store}")
        return store

    def on_set_shared_repo(self, *args):
        start = prefs_mod.shared_repo() or self.ipf_store_dir.text().strip() or os.path.expanduser("~")
        folder = QFileDialog.getExistingDirectory(self, "Shared Profiles Repo (data repo clone)", start)
        if not folder:
            return
        if not os.path.isdir(os.path.join(folder, ".git")):
            QMessageBox.warning(self, "Shared Profiles", "Pick the data repo clone (a folder with .git).")
            return
        self._save_current_to_active()
        prefs_mod.set_shared_repo(folder)
        self.log(f"Shared profiles repo: {ui_path(folder)}")
        self._refresh_profiles()
        self.check_git_status(fetch=False)

    def on_show_shared_profiles(self, *args):
        folder = prefs_mod.profiles_dir(prefs_mod.SCOPE_SHARED)
        if not folder:
            missing = prefs_mod.shared_repo_missing()
            QMessageBox.information(
                self, "Shared Profiles",
                ("Shared profiles repo not found on this PC: {0}".format(missing) if missing
                 else "No shared profiles repo on this PC yet.") + "\nUse File > Shared Profiles Repo...")
            return
        os.makedirs(folder, exist_ok=True)
        open_path(folder)
        self.log(f"Shared profiles folder: {ui_path(folder)}")

    def _new_profile_dialog(self):
        """New Profile 대화상자 - (이름, scope) 또는 None. 테스트가 바꿔 끼운다."""
        dlg = NewProfileDialog(prefs_mod.shared_repo() or ui_path(self.ipf_store_dir.text()),
                               default_scope=self._scope, parent=self)
        if dlg.exec() != QDialog.Accepted:
            return None
        return dlg.name(), dlg.scope()

    def on_new_profile(self):
        picked = self._new_profile_dialog()
        if not picked:
            return
        name, scope = picked
        if not name:
            QMessageBox.warning(self, "Profile", "Enter a valid profile name.")
            return
        if scope == prefs_mod.SCOPE_SHARED and not self._ensure_shared_repo():
            return
        if prefs_mod.profile_exists(name, scope):
            QMessageBox.warning(self, "Profile", f"A {scope} profile '{name}' already exists.")
            return
        # 떠나는 프로파일을 저장한 뒤, 현재 세팅을 그대로 담은 새 프로파일을 만든다.
        self._save_current_to_active()
        data = self._merged_prefs()
        prefs_mod.save_profile(name, data, scope)
        self._activate_profile(name, scope)
        self.log(f"Created {scope} profile '{name}' (copied current settings)."
                 + (" Push to send it to other PCs." if scope == prefs_mod.SCOPE_SHARED else ""))

    def on_rename_profile(self):
        old, scope = self._profile, self._scope
        raw, ok = QInputDialog.getText(self, "Rename Profile", "New name:", text=old)
        if not ok:
            return
        new = prefs_mod.sanitize_name(raw)
        if not new or new == old:
            return
        if prefs_mod.profile_exists(new, scope):
            QMessageBox.warning(self, "Profile", f"A {scope} profile '{new}' already exists.")
            return
        self._save_current_to_active()
        prefs_mod.rename_profile(old, new, scope)
        self._profile = new
        self._refresh_profiles()
        self.check_git_status(fetch=False)
        self.log(f"Renamed {scope} profile '{old}' -> '{new}'.")

    def on_delete_profile(self):
        name, scope = self._profile, self._scope
        if len(prefs_mod.list_all_profiles()) <= 1:
            QMessageBox.warning(self, "Profile", "At least one profile must remain.")
            return
        if scope == prefs_mod.SCOPE_SHARED:
            text = (f"Delete shared profile '{name}'?\n\n"
                    "It is removed from the shared profiles - other PCs lose it after you Push.")
        else:
            text = f"Delete profile '{name}'?"
        ok = QMessageBox.question(self, "Profile", text)
        if ok != QMessageBox.Yes:
            return
        prefs_mod.delete_profile(name, scope)
        nxt_scope, nxt = prefs_mod.list_all_profiles()[0]
        self._activate_profile(nxt, nxt_scope)
        self.log(f"Deleted {scope} profile '{name}'. Active is now '{self._profile}'.")

    def on_toggle_profile_scope(self):
        if self._scope == prefs_mod.SCOPE_SHARED:
            self.on_make_local()
        else:
            self.on_make_shared()

    def on_make_shared(self):
        """로컬 프로파일 -> 공유 (옮긴다). 같은 이름의 공유 프로파일이 있으면 덮어쓸지 묻는다."""
        name = self._profile
        if self._scope != prefs_mod.SCOPE_LOCAL:
            return
        if not self._ensure_shared_repo():
            return
        self._save_current_to_active()
        overwrite = False
        if prefs_mod.profile_exists(name, prefs_mod.SCOPE_SHARED):
            ok = QMessageBox.question(
                self, "Make Shared",
                f"A shared profile '{name}' already exists.\nReplace it with this PC's settings?")
            if ok != QMessageBox.Yes:
                return
            overwrite = True
        try:
            path = prefs_mod.share_profile(name, overwrite=overwrite)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Make Shared", str(exc))
            return
        self._activate_profile(name, prefs_mod.SCOPE_SHARED)
        self.log(f"Profile '{name}' is now shared: {ui_path(path)} - Push to send it to other PCs.")

    def _ask_make_local_mode(self, name):
        """'move' / 'copy' / None. 테스트가 바꿔 끼운다."""
        box = QMessageBox(self)
        box.setWindowTitle("Make Local")
        box.setText(f"Make shared profile '{name}' a local profile (this PC only)?")
        box.setInformativeText(
            "Move: remove it from the shared profiles - other PCs lose it after you Push.\n"
            "Copy: keep the shared one and make a local copy.")
        btn_move = box.addButton("Move", QMessageBox.AcceptRole)
        btn_copy = box.addButton("Copy", QMessageBox.ActionRole)
        box.addButton(QMessageBox.Cancel)
        box.exec()
        clicked = box.clickedButton()
        if clicked is btn_move:
            return "move"
        if clicked is btn_copy:
            return "copy"
        return None

    def on_make_local(self):
        """공유 프로파일 -> 로컬 (옮기기 또는 복사)."""
        name = self._profile
        if self._scope != prefs_mod.SCOPE_SHARED:
            return
        mode = self._ask_make_local_mode(name)
        if not mode:
            return
        self._save_current_to_active()
        overwrite = False
        if prefs_mod.profile_exists(name, prefs_mod.SCOPE_LOCAL):
            ok = QMessageBox.question(
                self, "Make Local", f"A local profile '{name}' already exists.\nReplace it?")
            if ok != QMessageBox.Yes:
                return
            overwrite = True
        try:
            path = prefs_mod.make_local_profile(name, keep_shared=(mode == "copy"), overwrite=overwrite)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Make Local", str(exc))
            return
        self._activate_profile(name, prefs_mod.SCOPE_LOCAL)
        self.log(f"Profile '{name}' is now local ({'copied' if mode == 'copy' else 'moved'}): {ui_path(path)}"
                 + (" - Push to remove the shared one on other PCs." if mode == "move" else ""))

    def _refresh_other_tabs(self):
        """프로파일 전환으로 Store Repo 가 바뀌면 Lineage/Sync 목록을 갱신.

        Path Structure 는 v01.60 부터 프로파일과 무관한 라이브러리라 여기서 새로고침하지 않는다.
        """
        try:
            self.lineage_tab.on_refresh()
            self.sync_tab.on_refresh(quiet=True)
        except Exception as exc:  # noqa: BLE001 - 갱신 실패가 전환을 막지 않게
            self.log(f"Tab refresh skipped: {exc}")

    def _save_shrunk_size(self):
        if self._shrunk_size:
            ui_state.set(SHRUNK_SIZE_KEY, list(self._shrunk_size))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._remember_shrunk_size()

    def closeEvent(self, event):
        # v01.67 원격 확인 멈춤 - 스레드가 끝난 뒤 사라진 창을 건드리지 않게
        self._closing = True
        self._git_timer.stop()
        if self._git_checker is not None:
            self._git_checker.wait(GitSync.FETCH_TIMEOUT * 1000 + 5000)
        # v01.64 줄인 채로 닫아도 그 크기를 남긴다
        self._save_shrunk_size()
        # 창을 닫을 때 현재 UI 값을 활성 프로파일에 저장(다음 실행에 복원).
        try:
            self.sync_tab.shutdown()
        except Exception:  # noqa: BLE001
            pass
        try:
            self._save_current_to_active()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.path_structure_tab.save_settings()   # Recreate To 등 PC 단위 설정 (v01.60)
        except Exception:  # noqa: BLE001
            pass
        super().closeEvent(event)

    # ============================================================ helpers

    def get_project_root(self):
        return self.ipf_project_root.text().strip()

    def _effective_store_dir(self):
        """현재 Source Mode 에 따른 실제 데이터 폴더(records/thumbs/lineage/path_structures 의 부모).

        입력 칸(ipf_store_dir)은 항상 활성 모드의 경로를 담는다(git 모드면 Store Repo, local 모드면 Shared Folder).
        v01.45 : git 모드는 그 아래 profiles/<Data Folder> 가 데이터 폴더다(prefs.data_dir_of - A00211 과 같은 규칙).
        store/탭이 모두 이 경로로 읽고 쓰므로 모드 · 폴더 전환이 자동으로 반영된다. git 은 저장소 루트를 따로 쓴다(_make_git).
        """
        path = self.ipf_store_dir.text().strip()
        return prefs_mod.data_dir_of({
            "source_mode": self.cmb_source_mode.currentData() or "git",
            "store_dir": path,
            "local_dir": path,
            "data_folder": self.cmb_data_folder.currentText().strip(),
        })

    def get_store_dir(self):
        return self._effective_store_dir()

    def _make_store(self):
        return MetaStore(
            self._effective_store_dir(),
            self.ipf_project_root.text().strip(),
        )

    def _on_source_mode_changed(self):
        new_mode = self.cmb_source_mode.currentData() or "git"
        # 떠나는 모드의 경로를 슬롯에 저장하고, 오는 모드의 경로를 공유 입력 칸에 로드.
        self._path_values[self._active_mode] = self.ipf_store_dir.text().strip()
        self._active_mode = new_mode
        self.ipf_store_dir.setText(self._path_values.get(new_mode, ""))

        self._apply_source_mode(new_mode)
        # 데이터 폴더 기준이 바뀌었으니 다른 탭의 저장 목록도 새 기준으로 새로고침.
        self._refresh_other_tabs()

    def _apply_source_mode(self, mode):
        """Source Mode 에 맞춰 공유 입력 칸의 라벨/설명, git-전용 위젯 활성 상태를 갱신한다."""
        is_git = (mode != "local")

        # 데이터 폴더 입력(Store Repo / Shared Folder)은 두 모드 모두 필요하므로 항상 활성.
        # 라벨/플레이스홀더만 모드에 맞춰 바꾼다.
        if is_git:
            self.lbl_store.setText("Store Repo")
            self.ipf_store_dir.setPlaceholderText(
                "local clone of the central data repo (git)")
            self.ipf_store_dir.setToolTip(
                "Remote (Git) mode: local clone of the central data-repo.\n"
                "Pull / Push sync records & thumbnails here.\n"
                "Read-only - use Browse... to change it.")
        else:
            self.lbl_store.setText("Shared Folder")
            self.ipf_store_dir.setPlaceholderText(
                "local / NAS folder used directly (no git)")
            self.ipf_store_dir.setToolTip(
                "Local (Shared / NAS) mode: shared folder used directly.\n"
                "No git — the NAS keeps it in sync across the team.\n"
                "Read-only - use Browse... to change it.")

        # git 전용 입력/버튼만 토글(데이터 폴더 입력은 위처럼 항상 활성).
        for w in (
            self.ipf_remote, self.ipf_branch, self.ipf_remote_url,
            self.btn_pull, self.btn_push, self.cmb_data_folder, self.lbl_data_folder,
        ):
            w.setEnabled(is_git)

        if is_git:
            self._update_git_title()
            self.lbl_git_status.setText("")
            if hasattr(self, "_git_timer"):          # 시작 때는 __init__ 의 첫 확인이 한다
                self.check_git_status(fetch=True)
        else:
            self._git_state = {}
            self._refresh_git_indicators()
            self.git_group.setTitle("Git Sync  (disabled in Local mode)")
            self.lbl_git_status.setText(
                "Local mode — records/thumbnails are read/written directly under "
                "the Shared Folder. No git; use Scan to refresh.")

    def _make_git(self):
        store = self.ipf_store_dir.text().strip()
        # v01.68 : 이 저장소가 공유 프로파일 저장소면 Push 가 shared_profiles/ 도 함께 올린다.
        extra = []
        shared = prefs_mod.shared_repo()
        if store and shared and os.path.normcase(os.path.normpath(store)) == os.path.normcase(os.path.normpath(shared)):
            extra.append(prefs_mod.SHARED_PROFILES_REL)
        return GitSync(
            store,
            self.ipf_remote.text().strip() or data_repo.DATA_REPO_REMOTE,
            self.ipf_branch.currentText().strip() or data_repo.DATA_REPO_BRANCH,
            data_folder=self.cmb_data_folder.currentText().strip() or data_repo.DEFAULT_DATA_FOLDER,
            extra_rels=extra,
        )

    def _data_folder_names(self):
        """Store Repo 의 profiles/ 하위 폴더 이름(Data Folder 콤보용)."""
        return self._make_git().list_data_folders()

    def _on_data_folder_committed(self):
        """Data Folder 를 고르거나 입력을 마치면 탭 목록 · 파일 목록을 새 폴더 기준으로."""
        folder = self.cmb_data_folder.currentText().strip()
        if folder == getattr(self, "_last_data_folder", None):
            return
        self._last_data_folder = folder
        self._update_git_title()
        self._refresh_other_tabs()
        self.check_git_status(fetch=False)        # 올릴 범위(내 폴더)가 바뀌었다
        self.log("Data folder: {0}".format(self._effective_store_dir() or "(not set)"))

    def _update_git_title(self):
        """Git 그룹 제목에 지금 올리는 폴더(profiles/<folder>)를 보여 준다."""
        if not hasattr(self, "git_group"):
            return
        if (self.cmb_source_mode.currentData() or "git") == "local":
            return
        folder = self.cmb_data_folder.currentText().strip() or data_repo.DEFAULT_DATA_FOLDER
        self.git_group.setTitle(
            "Git Sync  -  profiles/{0}  (records / thumbnails only — originals are never pushed)".format(folder))

    def _branch_ok(self, git):
        """클론 브랜치가 설정과 같은지. 다르면 Switch 버튼을 보이고 False."""
        ok, msg = git.check_branch()
        self.btn_switch_branch.setText("Switch to {0}".format(git.branch))
        self.btn_switch_branch.setVisible(not ok)
        if not ok:
            self.log("[Warning] " + msg)
            self.lbl_git_status.setText("Wrong branch")
        return ok

    def on_switch_branch(self):
        git = self._make_git()
        ok, out = git.switch_branch()
        self.log(out)
        if not ok:
            self.lbl_git_status.setText("Switch failed")
            QMessageBox.warning(self, "Git", out.splitlines()[0] if out else "Switch failed.")
            return
        self.btn_switch_branch.setVisible(False)
        self.lbl_git_status.setText("Switched to {0}".format(git.branch))
        self._refresh_other_tabs()
        self.on_scan()

    def _branch_names(self):
        """현재 Store Repo 의 git 브랜치 이름 목록(없으면 빈 목록). Branch 콤보용."""
        git = self._make_git()
        if not git.store_dir or not git.is_repo():
            return []
        ok, names = git.list_branches()
        return names if ok else []

    def _ensure_default_store_dir(self):
        """Store Repo 가 비어 있으면 번들 기본 경로로 채운다(배포 사용자 원클릭 Pull)."""
        if not self.ipf_store_dir.text().strip():
            self.ipf_store_dir.setText(data_repo.DEFAULT_STORE_DIR)

    @staticmethod
    def _tidy_path_edit(line_edit):
        """직접 입력한 경로 칸의 표기를 맞춘다(v01.46). 바뀔 때만 setText - 커서 · 편집 흐름을 건드리지 않게."""
        tidy = ui_path(line_edit.text())
        if tidy != line_edit.text():
            line_edit.setText(tidy)

    def _browse_dir(self, line_edit):
        start = line_edit.text().strip() or os.path.expanduser("~")
        path = QFileDialog.getExistingDirectory(self, "Select Directory", start)
        if path:
            line_edit.setText(ui_path(path))

    def _set_detail_enabled(self, enabled):
        for w in (
            self.btn_capture,
            self.btn_load_image,
            self.ipf_record_author,
            self.txt_new_note,
            self.btn_add_log,
            self.btn_save_record,
            self.btn_expand_log,
            self.btn_edit_log,
        ):
            w.setEnabled(enabled)

    def log(self, message):
        # v01.46 : 모든 탭의 로그가 여기로 온다 - 안의 Windows 경로 표기를 슬래시로 통일.
        self.log_widget.appendPlainText(ui_text(str(message)))

    @staticmethod
    def _now_iso():
        return time.strftime("%Y-%m-%d %H:%M:%S")

    # ============================================================== scan

    def on_scan(self):
        store = self._make_store()
        scan_dir = self.ipf_scan_dir.text().strip()

        if not scan_dir or not os.path.isdir(scan_dir):
            QMessageBox.warning(self, "Scan", "Please select a valid Scan Dir.")
            return

        if not store.project_root:
            QMessageBox.warning(self, "Scan", "Please set Project Root first.")
            return

        # extensions=None → .mb/.ma 뿐 아니라 모든 확장자의 파일을 리스트업한다
        # (.fbx/.obj/.png 등도 기록·썸네일 추적 대상이 될 수 있다).
        self._scanned_entries = scanner.scan(
            scan_dir,
            store,
            recursive=self.chk_recursive.isChecked(),
            extensions=None,
        )
        self.log(f"Scanned {len(self._scanned_entries)} file(s) in {scan_dir}")
        self._rebuild_type_menu()
        self._apply_file_filter()
        self.check_git_status(fetch=False)        # 기록 저장 뒤에도 불린다 - Push ● 갱신 (v01.67)

    # --------------------------------------------------- File Types 확장자 필터

    def _rebuild_type_menu(self):
        """마지막 scan 에서 발견된 확장자들로 File Types 메뉴를 다시 만든다.

        이전에 사용자가 끄거나 켠 확장자 선택(self._type_states)은 이름 기준으로
        보존하고(여전히 존재하면), 새로 등장한 확장자는 기본 체크(표시) 상태로 둔다.
        """
        exts = sorted({(e.get("ext") or "") for e in self._scanned_entries})
        # 사라진 확장자는 버리고, 새 확장자는 기본 True 로 채운다.
        self._type_states = {x: self._type_states.get(x, True) for x in exts}

        self._types_menu.clear()
        self._type_actions = {}

        self.act_all_types = self._types_menu.addAction("All")
        self.act_all_types.setCheckable(True)
        self.act_all_types.triggered.connect(self._on_all_types_toggled)
        self._types_menu.addSeparator()

        for x in exts:
            label = ("." + x) if x else "(no ext)"
            act = self._types_menu.addAction(label)
            act.setCheckable(True)
            act.setChecked(self._type_states[x])
            act.triggered.connect(
                lambda checked, ex=x: self._on_type_toggled(ex, checked)
            )
            self._type_actions[x] = act

        self._sync_all_types_action()
        self._update_types_button_text()

    def _on_type_toggled(self, ext, checked):
        self._type_states[ext] = checked
        self._sync_all_types_action()
        self._update_types_button_text()
        self._apply_file_filter()

    def _on_all_types_toggled(self, checked):
        for ext, act in self._type_actions.items():
            act.setChecked(checked)
            self._type_states[ext] = checked
        self._update_types_button_text()
        self._apply_file_filter()

    def _sync_all_types_action(self):
        """'All' 항목 체크 상태를 개별 확장자들이 모두 켜져 있는지로 맞춘다."""
        all_on = all(self._type_states.values()) if self._type_states else True
        self.act_all_types.setChecked(all_on)

    def _update_types_button_text(self):
        """버튼 라벨에 현재 선택 요약을 표시한다(예: 'File Types: mb, ma')."""
        if not self._type_actions:
            self.btn_file_types.setText("File Types")
            return
        selected = [x for x, on in self._type_states.items() if on]
        if len(selected) == len(self._type_actions):
            self.btn_file_types.setText("File Types: All")
        elif not selected:
            self.btn_file_types.setText("File Types: none")
        else:
            shown = ", ".join((x or "(no ext)") for x in selected[:3])
            more = "" if len(selected) <= 3 else f" +{len(selected) - 3}"
            self.btn_file_types.setText(f"File Types: {shown}{more}")

    def on_reveal_in_explorer(self, entry):
        """파일 목록 우클릭 'Show in File Explorer' — 그 파일을 탐색기에서 선택해 연다."""
        if not entry:
            return
        path = entry.get("abs_path", "")
        if not path or not os.path.exists(path):
            QMessageBox.information(
                self, "Show in File Explorer",
                "File no longer exists at its scanned path.",
            )
            return
        if self._reveal_in_explorer(path):
            self.log(f"Shown in File Explorer: {path}")
        else:
            self.log(f"Failed to open File Explorer for: {path}")

    @staticmethod
    def _reveal_in_explorer(path):
        """OS 파일 탐색기에서 파일을 선택 상태로 연다(Framework.file_opener 위임)."""
        try:
            open_path(path)
            return True
        except (OSError, ValueError):
            return False

    def on_apply_name_filter(self):
        """이름 필터 입력값을 '적용 중'으로 확정하고 목록을 다시 거른다.

        비어 있으면 모든 파일, 키워드가 있으면 파일명(제목)에 그 키워드가 포함된
        파일만 남긴다(대소문자 무시). Filter 버튼 클릭 또는 Enter 로 적용한다.
        """
        self._name_filter = self.ipf_name_filter.text().strip()
        self._apply_file_filter()

    def _apply_file_filter(self):
        """마지막 scan 결과에 이름 + 확장자 + 'Show Recorded Only' 필터를 적용해
        테이블을 다시 채운다. 세 필터 모두 재스캔 없이 즉시 반영된다.
        """
        entries = self._scanned_entries

        # 0) 이름(제목) 키워드 필터 — 비어 있으면 전부.
        if self._name_filter:
            kw = self._name_filter.lower()
            entries = [
                e for e in entries if kw in e.get("file_name", "").lower()
            ]

        # 1) 확장자 필터 — 일부만 체크된 경우에만 거른다(전부 체크면 그대로).
        if self._type_actions:
            checked = {x for x, on in self._type_states.items() if on}
            if len(checked) < len(self._type_actions):
                entries = [e for e in entries if (e.get("ext") or "") in checked]

        # 2) record(Save Record)가 있는 파일만 보기.
        if self.chk_recorded_only.isChecked():
            entries = [e for e in entries if e.get("has_record")]

        self.file_table.set_entries(entries)
        # 시작 시 prefs 로드로도 불릴 수 있어, 스캔 결과가 있을 때만 로그를 남긴다.
        if self._scanned_entries:
            self.log(f"Showing {len(entries)} file(s).")

    # ===================================================== file selection

    def _on_file_selected(self, entry):
        self._current_entry = entry
        self._current_record = None

        if entry is None:
            self.lbl_file.setText("No file selected")
            self._clear_detail()
            self._set_detail_enabled(False)
            return

        self.lbl_file.setText(entry["file_name"])

        if not entry.get("in_root", True):
            self._clear_detail()
            self._set_detail_enabled(False)
            self.lbl_thumb.setText("File is outside project root")
            return

        store = self._make_store()
        key = entry["key"]

        record = store.load(key)
        if record is None:
            record = FileRecord(
                key=key,
                file_name=entry["file_name"],
                author=self.ipf_author.text().strip(),
            )

        self._current_record = record
        self._populate_detail(record, store)
        self._set_detail_enabled(True)

    def _populate_detail(self, record, store):
        self.ipf_record_author.setText(record.author)
        self.txt_new_note.clear()
        self._refresh_log_history(record)
        self._refresh_thumb(record, store)

    @staticmethod
    def _log_history_text(record):
        """record.logs 를 'Log history' 표시용 텍스트로 만든다(인라인/Expand 팝업 공용)."""
        lines = []
        for entry in record.logs:
            lines.append(f"[{entry.timestamp}] {entry.author}")
            lines.append(entry.note)
            lines.append("")
        return "\n".join(lines).strip()

    def _refresh_log_history(self, record):
        self.txt_log_history.setPlainText(self._log_history_text(record))

    def on_edit_log(self):
        """선택된 파일의 Log history 를 항목 단위로 편집/삭제한다(구조 보존).

        OK 시 record.logs 를 새 목록으로 교체하고 인라인 표시를 갱신한다. 영속화는
        Add Log Entry 와 동일하게 Save Record 로(메모리 반영 후 안내)."""
        if not self._require_record():
            return
        record = self._current_record
        if not record.logs:
            QMessageBox.information(self, "Edit Log History", "No log entries to edit.")
            return

        dlg = LogEditDialog(record.logs, self)
        if dlg.exec_() != QDialog.Accepted:
            return

        record.logs = dlg.result_logs()
        self._refresh_log_history(record)
        self.log("Log history edited (remember to Save Record).")

    def on_expand_log(self):
        """현재 파일의 Log history 를 큰 읽기전용 창으로 띄운다.

        상세 패널이 좁아 로그가 길어지면 보기 어렵기에, 전체 폭의 리사이즈 가능한
        창에 같은 내용을 크게 보여준다(스냅샷 — 편집은 패널의 New note 로만).
        """
        record = self._current_record
        if record is None:
            QMessageBox.information(self, "Log history", "Select a file first.")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Log history — {record.key}")
        dlg.resize(720, 560)

        v = QVBoxLayout(dlg)
        viewer = QPlainTextEdit()
        viewer.setReadOnly(True)
        viewer.setPlainText(self._log_history_text(record))
        v.addWidget(viewer, stretch=1)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(dlg.reject)
        v.addWidget(buttons)

        dlg.exec_()

    def _refresh_thumb(self, record, store):
        thumb_path = store.thumb_abs(record.key)
        if os.path.isfile(thumb_path):
            pix = QPixmap(thumb_path).scaled(
                THUMB_W,
                THUMB_H,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.lbl_thumb.setPixmap(pix)
        else:
            self.lbl_thumb.setText("No thumbnail")

    def _clear_detail(self):
        self.ipf_record_author.clear()
        self.txt_log_history.clear()
        self.txt_new_note.clear()
        self.lbl_thumb.clear()
        self.lbl_thumb.setText("No thumbnail")

    # ============================================================ thumbnail

    def on_capture_region(self):
        if not self._require_record():
            return

        self._capture = RegionCapture()
        self._capture.captured.connect(self._on_thumb_captured)
        self._capture.cancelled.connect(lambda: self.log("Capture cancelled."))
        self._capture.show()

    def _on_thumb_captured(self, tmp_path):
        try:
            self._apply_thumb(tmp_path)
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    def on_load_image(self):
        if not self._require_record():
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Image",
            self._thumbs_start_dir(),
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if path:
            self._apply_thumb(path)

    def _thumbs_start_dir(self):
        """Load Image 다이얼로그의 시작 경로 = Store Repo 의 thumbs 폴더.

        여기 이미 저장된 썸네일을 여러 파일에 재사용하기 쉽도록 그 폴더에서 열리게
        한다. Store Repo 미설정이거나 thumbs 폴더가 아직 없으면 홈으로 폴백한다.
        """
        store_dir = self.get_store_dir()
        if store_dir:
            thumbs = os.path.join(store_dir, MetaStore.THUMBS_DIR)
            if os.path.isdir(thumbs):
                return thumbs
        return os.path.expanduser("~")

    def _apply_thumb(self, src_path):
        store = self._make_store()
        record = self._current_record

        thumb_rel = store.save_thumb(record.key, src_path)
        record.thumb_rel = thumb_rel

        # 썸네일은 곧바로 기록에 반영해 저장한다.
        self._stamp_and_save(record, store)
        self._refresh_thumb(record, store)
        self._refresh_table_row()
        self.log(f"Thumbnail saved: {thumb_rel}")

    # =============================================================== record

    def on_add_log(self):
        if not self._require_record():
            return

        note = self.txt_new_note.toPlainText().strip()
        if not note:
            QMessageBox.information(self, "Add Log", "Please write a note first.")
            return

        author = self.ipf_record_author.text().strip() or self.ipf_author.text().strip()
        self._current_record.logs.append(
            LogEntry(timestamp=self._now_iso(), author=author, note=note)
        )
        self.txt_new_note.clear()
        self._refresh_log_history(self._current_record)
        self.log("Log entry added (remember to Save Record).")

    def on_save_record(self):
        if not self._require_record():
            return

        store = self._make_store()
        record = self._current_record
        record.author = self.ipf_record_author.text().strip()
        self._stamp_and_save(record, store)
        self._refresh_table_row()
        self.log(f"Record saved: {record.key}")

    def _stamp_and_save(self, record, store):
        # 빈 공유/NAS 폴더라도 첫 저장에서 records/thumbs 가 함께 생기도록 보장.
        store.ensure_store()
        record.updated_by = self.ipf_author.text().strip()
        record.updated_at = self._now_iso()
        store.save(record)

    def _require_record(self):
        if self._current_record is None:
            QMessageBox.warning(self, "File Manager", "Select a file (inside project root) first.")
            return False
        return True

    def _refresh_table_row(self):
        # 간단하게 전체 재스캔으로 상태(작업자/썸네일) 갱신.
        self.on_scan()

    # ================================================================ git

    def on_pull(self):
        if self.cmb_source_mode.currentData() == "local":
            self.log("Local mode: Pull is disabled. Use Scan to refresh.")
            return
        self._ensure_default_store_dir()
        git = self._make_git()
        if not git.store_dir:
            QMessageBox.warning(self, "Git", "Set Store Repo first.")
            return

        if not git.is_repo():
            # repo 가 없으면 Remote URL 로 자동 clone(빈 기본 경로에 받아온다).
            ok, out = git.ensure_repo(self.ipf_remote_url.text().strip())
            self.log(out)
            if not ok:
                self.lbl_git_status.setText("Clone failed")
                return

        if not self._branch_ok(git):
            return
        self._wait_git_checker()
        ok, out = git.pull()
        self.log(out)
        if ok:
            self._git_state = dict(self._git_state, behind=0, incoming=[])
            self._refresh_git_indicators()
        self.lbl_git_status.setText("Pull OK" if ok else "Pull failed")
        self.check_git_status(fetch=False)
        if ok:
            self._reload_shared_after_pull()
            self.on_scan()
            # git pull 은 브랜치 전체를 받는다 - 다른 PC 가 올린 구조 · 카테고리도 들어왔을 수 있다 (v01.60).
            try:
                self.path_structure_tab.on_refresh()
            except Exception as exc:  # noqa: BLE001
                self.log(f"Path Structure refresh skipped: {exc}")

    # ------------------------------------------------------------ Sync 탭용 git (v01.47)

    def _ready_git(self):
        """Pull / Push 전 검사(Store Repo · 클론 · 브랜치) - 통과하면 GitSync, 아니면 None."""
        if self.cmb_source_mode.currentData() == "local":
            return None
        self._ensure_default_store_dir()
        git = self._make_git()
        if not git.store_dir:
            QMessageBox.warning(self, "Git", "Set Store Repo first.")
            return None
        if not git.is_repo():
            ok, out = git.ensure_repo(self.ipf_remote_url.text().strip())
            self.log(out)
            if not ok:
                self.lbl_git_status.setText("Clone failed")
                return None
        if not self._branch_ok(git):
            return None
        return git

    def _sync_git_pull(self):
        git = self._ready_git()
        if git is None:
            return False
        self._wait_git_checker()
        ok, out = git.pull()
        self.log(out)
        self.lbl_git_status.setText("Pull OK" if ok else "Pull failed")
        self.check_git_status(fetch=False)
        if ok:
            self._reload_shared_after_pull()
        return ok

    def _sync_git_push(self, message):
        """이 프로파일 데이터 폴더(profiles/<folder>)째 커밋 · 푸시 - 매니페스트 · 공유 설정이 그 안에 있다."""
        git = self._ready_git()
        if git is None:
            return False
        self._wait_git_checker()
        ok, out = git.push(message)
        self.log(out)
        self.lbl_git_status.setText("Push OK" if ok else "Push failed")
        self.check_git_status(fetch=False)
        return ok

    def on_push(self):
        if self.cmb_source_mode.currentData() == "local":
            self.log("Local mode: Push is disabled. Data is written directly to the Shared Folder.")
            return
        self._ensure_default_store_dir()
        git = self._make_git()
        if not git.store_dir:
            QMessageBox.warning(self, "Git", "Set Store Repo first.")
            return

        if not git.is_repo():
            ok, out = git.ensure_repo(self.ipf_remote_url.text().strip())
            self.log(out)
            if not ok:
                self.lbl_git_status.setText("Clone failed")
                return

        if not self._branch_ok(git):
            return
        author = self.ipf_author.text().strip() or "unknown"
        scope_text = ", ".join(git._push_rels()) or "all"
        message = f"Update records by {author} ({self._now_iso()}) [{scope_text}]"

        self._wait_git_checker()
        ok, out = git.push(message)
        self.log(out)
        self.lbl_git_status.setText("Push OK" if ok else "Push failed")
        self.check_git_status(fetch=False)
