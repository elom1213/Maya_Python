# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00220_BackupTool - main window (Qt, standalone)
#
# 컴퓨터 비정상 종료에 대비해 지정 파일들을 주기적으로 자동 백업한다.
#  - 대상 파일 목록 / 백업 폴더명 / 접미사 / 분·초 주기 설정
#  - 덮어쓰기 또는 버전업(최근 N개 유지) 모드
#  - 상태 표시: Chrome-Dino 애니메이션(정지=서있음 / 동작=달리기 /
#    저장 감지=강조색 톡 점프 / 백업 성공=공중 360° 회전)
#  - 대상 파일은 Add... 외에 탐색기에서 Target Files 로 드래그&드롭해도 담긴다(v01.18)
#  - File > Add to Start Menu : 시작 메뉴 바로가기 (공용 shell_integration, Windows 10 · 11) (v01.19)
#  - Shrink 했을 때의 크기를 기억 (v01.23) : 줄어든 창 크기를 바꾸면 다음 Shrink 도 그 크기(prefs.json 의 shrunk_size).
#  - View > Status Animation (v01.22) : Marble(기본, 옵저버 + 디바운스 마블 다이어그램 - app/ui/marble_widget.py) / Dino.
#    둘을 QStackedWidget(`status_anim`)에 담아 평소 자리 · Shrink 자리로 함께 옮기고, 상태 신호는 둘 다에 보낸다.

import os
import time

from Framework.core.file_opener import open_path
from Framework.qt.qt import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QSpinBox,
    QPlainTextEdit,
    QFileDialog,
    QMessageBox,
    QTimer,
    QEvent,
    QFileSystemWatcher,
    QApplication,
    QIcon,
    QAction,
    QActionGroup,
    QStackedWidget,
    Qt,
)
from Framework.core import shell_integration

from Framework.qt import JUN_mod_collapsible_qt
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.pin_style import apply_pin_style

from ..config.version import VERSION
from ..config.app_meta import (
    icon_path, APP_NAME, APP_USER_MODEL_ID, APP_DESCRIPTION, start_menu_launch_spec)
from ..core import backup_manager, prefs as prefs_mod
from .dino_widget import DinoWidget
from .marble_widget import MarbleWidget

#: 상태 애니메이션 (v01.22) - (prefs 값, 메뉴 라벨, 툴팁). 첫 항목이 기본.
STATUS_ANIMS = (
    ("marble", "Marble",
     "Observer + debounce marble diagram: each save drops a marble on its file lane,\n"
     "waits for the Save Delay, then a gold star falls on the backup lane."),
    ("dino", "Dino",
     "The classic running dino."),
)


def _valid_size(value):
    """저장된 [가로, 세로] 가 쓸 만한지 (양의 정수 두 개)."""
    return (isinstance(value, (list, tuple)) and len(value) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in value))


# 상태 상수
STATE_DEACTIVE = "deactive"
STATE_ACTIVE = "active"
STATE_SAVING = "saving"

#: 줄어든 창 크기 - A00240_PathTool · A00370_ToolLauncher 가 줄었을 때와 같다(v01.20).
#: 세로 155 는 v01.15 의 green_mid 실측, 가로는 Pin 이 Shrunk 아래로 내려가 350 → 272.
SHRINK_WIDTH = 272
SHRINK_HEIGHT = 155


def _dropped_paths(event):
    """드롭 이벤트에서 로컬 경로들을 꺼낸다(파일 URL 만, A00240 과 같은 모양)."""
    mime = event.mimeData()
    if mime is None or not mime.hasUrls():
        return []
    out = []
    for url in mime.urls():
        if url.isLocalFile():
            out.append(os.path.normpath(url.toLocalFile()))
    return out


class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(f"JUN Backup Tool  v{VERSION}")

        # 창/작업표시줄 아이콘. launch.py 가 app 전역으로도 설정하지만, 다른 진입점으로
        # 이 창을 직접 띄우는 경우까지 대비해 창 자체에도 지정한다(없으면 조용히 무시).
        _sIcon = icon_path()
        if _sIcon:
            self.setWindowIcon(QIcon(_sIcon))
        # 원본(560)보다 좁은 세로형 창. (좌우 나열 grid 구조라 정확히 절반까지는
        # 못 줄지만, 라디오/분·초를 세로로 쌓아 최대한 좁혔다.)
        self.resize(350, 680)

        self._prefs = prefs_mod.load()
        self._state = STATE_DEACTIVE
        self._next_save_ts = 0.0     # 다음 저장 예정 시각(time.monotonic 기준)
        # Settings 가 접혀 있을 때의 최신 창 높이(펼칠 때 정확히 복원하기 위함).
        self._collapsed_h = None
        # Auto Backup 용: 파일별 '마지막으로 백업한 시점의 mtime'. 이 값과 달라졌을
        # 때만(=사용자가 수정) 백업한다. 시작할 때 비우므로 첫 사이클은 전부 백업된다.
        self._last_mtimes = {}

        # 주기 백업 타이머
        self._backup_timer = QTimer(self)
        self._backup_timer.timeout.connect(self._do_backup_cycle)

        # Auto Backup 용 파일 감시자: 대상 파일이 디스크에서 바뀌는 순간(=사용자가
        # 저장하는 순간)을 감지한다. 주기 타이머는 감시자가 놓친 변경을 잡는 fallback.
        self._fs_watcher = QFileSystemWatcher(self)
        self._fs_watcher.fileChanged.connect(self._on_fs_changed)
        # 저장을 감지해도 '즉시' 백업하지 않고 파일별로 (지금 + Save Delay)초 뒤에
        # 백업을 예약한다({path: due_monotonic}). PC 가 저장 직후 크래시로 종료되면
        # 이 예약 백업도 프로세스와 함께 사라져 손상된 파일을 백업하지 않는다(직전의
        # 정상 백업본이 보존됨). 지연 중 같은 파일이 다시 저장되면 그 파일만 재예약해
        # '마지막 저장 + Delay' 시점에 settle 된 상태로 백업한다.
        self._pending_backup = {}
        self._delay_timer = QTimer(self)
        self._delay_timer.setInterval(1000)   # 1초 폴링(예약이 있을 때만 동작)
        self._delay_timer.timeout.connect(self._process_pending_backups)

        # 저장 감지 mtime 폴링(fallback). QFileSystemWatcher.fileChanged 는 Windows 10
        # 이나 임시파일 교체식(atomic replace) 저장에서 안정적으로 발화하지 않아, 저장
        # 순간을 놓치는 일이 있다. 감시 중인 파일의 mtime 을 주기적으로 직접 확인해
        # 변화를 잡으면 OS/저장 방식과 무관하게 저장을 감지한다(공룡 톡 점프 + 백업 예약).
        # {path: 마지막으로 관측한 mtime} — 저장 감지 전용 기준선(백업용 _last_mtimes 와 별개).
        self._watch_mtimes = {}
        self._save_poll_timer = QTimer(self)
        self._save_poll_timer.setInterval(500)   # 0.5초 폴링(감시 중일 때만 동작)
        self._save_poll_timer.timeout.connect(self._poll_saves)

        # (상태 표시는 텍스트 대신 Chrome-Dino 애니메이션. 자체 타이머로 동작.)

        # 다음 저장까지 남은 시간 카운트다운 타이머(1초)
        self._countdown_timer = QTimer(self)
        self._countdown_timer.setInterval(1000)
        self._countdown_timer.timeout.connect(self._tick_countdown)

        self._build_ui()
        # Settings 가 접힌 채로 시작하므로 그 본문 높이만큼 창을 줄여 둔다 - 안 줄이면 남는
        # 높이를 파일 목록이 먹어, 펼칠 때 창이 680 을 넘어 커진다(v01.17).
        self.resize(350, 680 - self._settings_section.body_height())
        self._load_prefs_to_ui()
        self._set_state(STATE_DEACTIVE)

    # ============================================================== build

    def _build_ui(self):
        root = QVBoxLayout(self)

        # 메뉴 바 (v01.16) - 공용 위젯이라 모든 툴과 같은 Help 공통 항목(Copy Tool Name 등)이
        # 저절로 붙는다. setMenuBar 는 레이아웃 항목이 아니라서 아래 인덱스(0 = 헤더 행)가 그대로다.
        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        self.menu_bar.addMenu("Help")
        root.setMenuBar(self.menu_bar)

        # File 메뉴 (v01.19) - 시작 메뉴 바로가기. 공용 메뉴 바라 Help 의 **왼쪽**에 끼워진다.
        file_menu = self.menu_bar.addMenu("File")
        self.act_start_menu = QAction("Add to Start Menu", self)
        self.act_start_menu.setToolTip(
            "Create a Start menu shortcut for this tool (and try to pin it to Start).\n"
            "Windows 10 / 11. Click again after moving the tool folder.")
        self.act_start_menu.setEnabled(shell_integration.is_supported())
        self.act_start_menu.triggered.connect(self.add_to_start_menu)
        file_menu.addAction(self.act_start_menu)

        # View 메뉴 (v01.22) - 상태 애니메이션 고르기(평소 자리 · Shrink 자리 모두). A00240 · A00210 의 Shrink Animation 과 같은 모양.
        view_menu = self.menu_bar.addMenu("View")
        anim_menu = view_menu.addMenu("Status Animation")
        anim_menu.setToolTipsVisible(True)
        self.anim_group = QActionGroup(self)
        self.anim_group.setExclusive(True)
        self.anim_actions = {}
        for key, label, tip in STATUS_ANIMS:
            act = QAction(label, self)
            act.setCheckable(True)
            act.setToolTip(tip)
            act.setData(key)
            self.anim_group.addAction(act)
            anim_menu.addAction(act)
            self.anim_actions[key] = act
        self.anim_group.triggered.connect(lambda act: self.set_status_anim(act.data()))

        # -------------------------
        # 상단 헤더 행 : Always on Top(Pin) 토글(우측). A00110_animTool 과 동일 패턴 —
        # 켜면 이 창이 다른 창들보다 항상 위에 유지된다(Qt.WindowStaysOnTopHint).
        # 기본은 정상 Z-order 라, 필요할 때만 켠다.
        # -------------------------
        self.pin_button = QPushButton("Pin")
        self.pin_button.setCheckable(True)
        self.pin_button.setToolTip("Keep this window above other windows")
        # 고정 크기 — "Pin"/"Pinned" 토글 시 버튼 크기가 변하지 않도록 (넓은 라벨 기준)
        self.pin_button.setFixedSize(72, 28)
        self.pin_button.toggled.connect(self.toggle_always_on_top)
        # 켜진 동안(Pinned) 연한 빨강 - 공용 Framework/qt/pin_style (v01.21).
        apply_pin_style(self.pin_button)

        # Shrink : 켜면 공룡만 남기고 나머지를 감춰 창 세로를 줄인다(아래 toggle_shrink).
        self.shrink_button = QPushButton("Shrink")
        self.shrink_button.setCheckable(True)
        self.shrink_button.setToolTip(
            "Hide everything but the dino and make the window short.\n"
            "Backups keep running - press again to bring the controls back.")
        self.shrink_button.setFixedSize(72, 28)
        self.shrink_button.toggled.connect(self.toggle_shrink)

        # 버튼 둘은 작은 그리드에 둔다 - 평소엔 한 줄 [Shrink][Pin], 줄었을 때는 Pin 을
        # Shrink 아래 칸으로 옮겨 세로로 쌓는다(v01.20). 그래서 줄었을 때 가로가 한 칸 좁다.
        self.button_grid = QGridLayout()
        self.button_grid.setContentsMargins(0, 0, 0, 0)
        self.button_grid.addWidget(self.shrink_button, 0, 0)
        self.button_grid.addWidget(self.pin_button, 0, 1)

        # 줄었을 때 공룡이 이 행의 왼쪽(인덱스 0)으로 들어온다 - 그래서 행을 기억해 둔다.
        self.header_row = QHBoxLayout()
        self.header_row.setContentsMargins(0, 0, 0, 0)
        self.header_row.addStretch(1)
        self.header_row.addLayout(self.button_grid)
        self.header_row.setAlignment(self.button_grid, Qt.AlignTop)
        root.addLayout(self.header_row)

        self._files_group = self._build_files_group()
        self._control_group = self._build_control_group()
        root.addWidget(self._files_group)
        root.addWidget(self._build_settings_group())
        root.addWidget(self._control_group)

        self.lbl_log = QLabel("Log")
        root.addWidget(self.lbl_log)
        self.log_widget = JUN_mod_log_qt_v01(
            window_title="Backup Tool - Log",
            object_name="JUN_A00220_BackupTool_log_window")
        self.log_widget.setMaximumHeight(140)
        root.addWidget(self.log_widget)

        # Shrink 가 감추는 것들 (공룡과 헤더 버튼 둘만 남는다)
        self._shrink_hidden = (
            self._files_group, self._settings_section, self._control_group,
            self.lbl_log, self.log_widget)
        # Shrink 전 창 크기 (되돌릴 때 쓴다 - v01.20 부터 가로도 줄이므로 둘 다)
        self._full_size = None
        # Shrink 했을 때의 크기 (v01.23) - 사용자가 줄어든 창 크기를 바꾸면 기억해 다음 Shrink 에 쓴다
        saved = self._prefs.get("shrunk_size")
        self._shrunk_size = tuple(saved) if _valid_size(saved) else None
        self._shrink_switching = False

    def _on_settings_toggled(self, expanded):
        """Settings 를 접고/펼칠 때, 사라지거나 나타나는 본문 높이만큼만 '창'을
        줄이거나 늘린다. 창을 sizeHint 로 다시 맞추면 늘어난 공간을 위쪽 파일 목록
        (expanding)이 흡수해 크기가 변하므로, 그 대신 정확히 본문 높이만큼만 창을
        움직여 파일 목록 등 다른 위젯의 크기는 그대로 유지한다.
        (사용자가 직접 창 크기를 바꿀 때는 파일 목록이 expanding 으로 그에 맞춰 늘고
        줄어드는 동작은 그대로다 — resizeEvent 가 접힘 상태 높이를 계속 추적한다.)

        - 접을 때: 현재(펼친) 높이에서 본문 높이를 뺀다. 단, 본문을 숨긴 직후엔 창의
          최소 높이가 아직 갱신되지 않아 곧바로 줄이면 옛 최소값에 막히므로(clamp),
          invalidate()+activate() 로 레이아웃 최소 크기를 먼저 강제로 다시 계산한다.
        - 펼칠 때: 본문을 보이는 순간 창이 새 최소 높이로 자동으로 커져버려 현재 높이를
          그대로 쓰면 본문 높이를 두 번 더하게 된다. 그래서 '마지막 접힘 높이'에 본문
          높이를 더해 복원한다."""
        delta = self._settings_section.body_height()
        if expanded:
            base = self._collapsed_h if self._collapsed_h is not None \
                else (self.height() - delta)
            target_h = base + delta
        else:
            target_h = self.height() - delta

        self._settings_section.updateGeometry()
        self.layout().invalidate()
        self.layout().activate()
        self.resize(self.width(), target_h)

    def resizeEvent(self, event):
        """접힘 상태에서의 창 높이를 기억해 둔다(펼칠 때 그만큼 복원하기 위함).
        사용자가 직접 창 크기를 바꿔도 이 값이 갱신되므로 파일 목록은 창에 맞춰 변한다."""
        super().resizeEvent(event)
        self._remember_shrunk_size()          # v01.23 줄어든 동안 바꾼 크기
        section = getattr(self, "_settings_section", None)
        if section is not None and not section.is_expanded():
            self._collapsed_h = self.height()

    def _build_files_group(self):
        group = QGroupBox("Target Files")
        layout = QVBoxLayout(group)

        self.list_files = QListWidget()
        self.list_files.setSelectionMode(QListWidget.ExtendedSelection)
        # 우클릭 → Reveal in File Explorer 컨텍스트 메뉴
        self.list_files.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_files.customContextMenuRequested.connect(
            self._on_files_context_menu)
        self.list_files.setToolTip(
            "Drag files here from File Explorer, or use Add...")
        layout.addWidget(self.list_files)

        # 탐색기 드래그&드롭(v01.18). 드롭 이벤트는 QListWidget 본체가 아니라 **뷰포트**에
        # 오므로 뷰포트에 이벤트 필터를 건다(A00240 Junction 탭과 같은 방식). 실행 중에는
        # 목록이 비활성이라 뷰포트가 드롭을 받지 못하므로, 그룹 박스에도 같은 필터를 걸어
        # 그룹 어디에 떨어뜨려도(버튼 줄 · 여백 포함) 담기게 한다 - Add... 가 실행 중에도
        # 되는 것과 맞춘다.
        group.setAcceptDrops(True)
        group.installEventFilter(self)
        self.list_files.setAcceptDrops(True)
        self.list_files.viewport().setAcceptDrops(True)
        self.list_files.viewport().installEventFilter(self)
        self._files_group = group

        btn_row = QHBoxLayout()
        btn_add = QPushButton("Add...")
        btn_add.clicked.connect(self.on_add_files)
        btn_remove = QPushButton("Remove")
        btn_remove.clicked.connect(self.on_remove_selected)
        btn_clear = QPushButton("Clear")
        btn_clear.clicked.connect(self.on_clear_files)
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_remove)
        btn_row.addWidget(btn_clear)
        layout.addLayout(btn_row)

        return group

    def _build_settings_group(self):
        # 접이식 Settings 섹션(A00110 의 JUN_mod_collapsible_qt 패턴).
        # 헤더 클릭으로 접고/펼치며, 토글 시 접힌/펼친 높이만큼 창을 줄이거나 늘린다.
        # 기본은 접힘 (v01.17) - 설정은 한 번 정하면 거의 안 건드린다.
        section = JUN_mod_collapsible_qt.JUN_mod_collapsible_qt_v01(
            "Settings", expanded=False)
        self._settings_section = section
        section.toggled.connect(self._on_settings_toggled)

        grid = QGridLayout()

        # Backup folder name
        grid.addWidget(QLabel("Folder Name"), 0, 0)
        self.ipf_folder = QLineEdit("backup")
        grid.addWidget(self.ipf_folder, 0, 1, 1, 3)

        # Suffix
        grid.addWidget(QLabel("Suffix"), 1, 0)
        self.ipf_suffix = QLineEdit("BU")
        grid.addWidget(self.ipf_suffix, 1, 1, 1, 3)

        # Save mode
        grid.addWidget(QLabel("Save Mode"), 2, 0)
        self.rb_overwrite = QRadioButton("Overwrite")
        self.rb_version = QRadioButton("Version Up")
        self.rb_overwrite.setChecked(True)
        self._mode_group = QButtonGroup(self)
        self._mode_group.addButton(self.rb_overwrite)
        self._mode_group.addButton(self.rb_version)
        self.rb_version.toggled.connect(self._on_mode_changed)
        # 라디오를 세로로 쌓아 가로폭을 줄인다(원본은 좌우 나열이었음).
        mode_col = QVBoxLayout()
        mode_col.addWidget(self.rb_overwrite)
        mode_col.addWidget(self.rb_version)
        grid.addLayout(mode_col, 2, 1, 1, 3)

        # Max versions
        grid.addWidget(QLabel("Max Versions"), 3, 0)
        self.spn_max = QSpinBox()
        self.spn_max.setRange(1, 999)
        self.spn_max.setValue(10)
        self.spn_max.setEnabled(False)
        self.spn_max.setFixedWidth(70)
        grid.addWidget(self.spn_max, 3, 1)

        # Interval (minutes / seconds)
        grid.addWidget(QLabel("Interval"), 4, 0)
        self.spn_min = QSpinBox()
        self.spn_min.setRange(0, 999)
        self.spn_min.setValue(5)
        self.spn_min.setFixedWidth(60)
        self.spn_sec = QSpinBox()
        self.spn_sec.setRange(0, 59)
        self.spn_sec.setValue(0)
        self.spn_sec.setFixedWidth(56)
        # 분/초를 두 줄로 나눠 가로폭을 줄인다(라디오 세로 배치와 같은 취지).
        min_row = QHBoxLayout()
        min_row.addWidget(self.spn_min)
        min_row.addWidget(QLabel("min"))
        min_row.addStretch(1)
        grid.addLayout(min_row, 4, 1, 1, 3)
        sec_row = QHBoxLayout()
        sec_row.addWidget(self.spn_sec)
        sec_row.addWidget(QLabel("sec"))
        sec_row.addStretch(1)
        grid.addLayout(sec_row, 5, 1, 1, 3)

        # Save Delay (Auto Backup 전용): 저장 감지 후 실제 백업까지의 지연.
        grid.addWidget(QLabel("Save Delay"), 6, 0)
        self.spn_delay = QSpinBox()
        self.spn_delay.setRange(0, 600)
        self.spn_delay.setValue(10)
        self.spn_delay.setFixedWidth(60)
        self.spn_delay.setToolTip(
            "Auto Backup only. Wait this many seconds after a save is detected "
            "before backing the file up. If the PC crashes within this window "
            "the pending backup dies with the tool, so a corrupted half-saved "
            "file is not copied over the last good backup. 0 = back up on the "
            "next poll (~1s).")
        delay_row = QHBoxLayout()
        delay_row.addWidget(self.spn_delay)
        delay_row.addWidget(QLabel("sec"))
        delay_row.addStretch(1)
        grid.addLayout(delay_row, 6, 1, 1, 3)

        section.add_layout(grid)
        return section

    def _build_control_group(self):
        group = QGroupBox("Control")
        layout = QVBoxLayout(group)

        # Auto Backup: 켜져 있으면 '마지막 백업 이후 수정된(변경된) 파일만' 백업하고,
        # 변경이 없으면 아무 동작도 하지 않는다. 끄면 매 주기마다 전 파일을 백업.
        self.chk_auto = QCheckBox("Auto Backup")
        self.chk_auto.setChecked(True)
        self.chk_auto.setToolTip(
            "Back up each file the moment it is saved (changed on disk); idle "
            "files are skipped. Off = back up every file each interval.")
        self.chk_auto.toggled.connect(self._on_auto_toggled)
        layout.addWidget(self.chk_auto)

        row = QHBoxLayout()
        self.btn_toggle = QPushButton("Start")
        self.btn_toggle.setMinimumHeight(36)
        self.btn_toggle.clicked.connect(self.on_toggle)
        row.addWidget(self.btn_toggle)
        layout.addLayout(row)

        # 상태 표시: 글자 대신 Chrome-Dino. Active 면 달리며 주기적으로 점프,
        # 정지면 가만히 서 있는다. 저장 감지 순간엔 강조색 톡 점프(notify_save),
        # 실제 백업 순간엔 360° 스핀(spin)으로 구분해 알린다.
        self.dino = DinoWidget(px=3)
        # v01.22 : 마블 다이어그램 - 공룡과 같은 신호를 받는다. 둘을 한 묶음(status_anim)으로 두고 고른 것만 보인다.
        self.marble = MarbleWidget()
        self.marble.set_sources(
            files_fn=self._files,
            # Control 그룹이 Settings 보다 먼저 만들어진다 - 위젯은 그릴 때 읽는다(람다).
            auto_fn=lambda: self.chk_auto.isChecked(),
            delay_fn=lambda: self.spn_delay.value(),
            interval_fn=self._interval_progress)
        self.anim_widgets = {"marble": self.marble, "dino": self.dino}
        self.status_anim = QStackedWidget()
        for key, _label, _tip in STATUS_ANIMS:
            self.status_anim.addWidget(self.anim_widgets[key])
        self._anim_kind = None
        saved = self._prefs.get("status_anim", STATUS_ANIMS[0][0])
        self.set_status_anim(saved if saved in self.anim_widgets else STATUS_ANIMS[0][0], save=False)
        # Shrink 때 애니메이션만 창에 남기려면 이 자리에서 빼내야 한다 - 돌려놓을 자리를 기억해 둔다.
        self._dino_layout = layout
        self._dino_index = layout.count()
        layout.addWidget(self.status_anim)

        # 다음 저장까지 남은 시간 카운트다운
        self.lbl_countdown = QLabel()
        self.lbl_countdown.setStyleSheet("font-size: 13px;")
        self.lbl_countdown.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_countdown)

        return group

    # ============================================================ start menu

    def add_to_start_menu(self):
        """File > Add to Start Menu - 시작 메뉴에 이 툴의 바로가기(.lnk)를 만들고 시작 화면 고정을 시도한다.

        공용 Framework.core.shell_integration (JUN_Video_Tool 과 같은 방식, Windows 10 · 11).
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

    # ========================================================== always-on-top

    def toggle_always_on_top(self, enabled):
        """Always on Top(Pin) 토글. WindowStaysOnTopHint 를 켜고/끄고, 플래그 변경 후
        다시 show() 한다(플래그를 바꾸면 창이 숨는 Qt 특성 회피). A00110_animTool 과 동일."""
        self.setWindowFlag(Qt.WindowStaysOnTopHint, enabled)
        self.pin_button.setText("Pinned" if enabled else "Pin")
        self.show()
        self.log(f"Always on Top: {'ON' if enabled else 'OFF'}")

    # ============================================================== shrink

    # ============================================================ status animation (v01.22)

    def current_anim(self):
        """지금 고른 상태 애니메이션 위젯."""
        return self.anim_widgets[self._anim_kind]

    def set_status_anim(self, kind, save=True):
        """상태 애니메이션을 바꾼다 ('marble' / 'dino'). 둘 다 같은 신호를 늘 받으므로 보이는 것만 바꾸면 된다."""
        if kind not in self.anim_widgets:
            return
        self._anim_kind = kind
        self.status_anim.setCurrentWidget(self.anim_widgets[kind])
        self.anim_actions[kind].setChecked(True)
        if save:
            self._save_prefs()

    def _interval_progress(self):
        """(지난 초, 주기 초) - 주기 백업(Auto Backup 끔)일 때 마블의 interval 링."""
        period = self._interval_ms() / 1000.0
        remaining = max(0.0, self._next_save_ts - time.monotonic())
        return max(0.0, period - remaining), period

    def toggle_shrink(self, enabled):
        """Shrink 토글 (v01.23) - 줄였을 때의 크기를 기억한다.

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
        """Shrink 토글 — 공룡(과 Shrink · Pin 버튼)만 남기고 창을 SHRINK_WIDTH x SHRINK_HEIGHT 로.

        공룡은 `Control` 그룹 안에 있는데 그 그룹을 통째로 숨기면 공룡도 사라지므로,
        **공룡만 헤더 행의 왼쪽으로 잠깐 옮긴다**(복제가 아니라 이동 - 애니메이션과
        타이머가 그대로 이어진다). 되돌릴 때 원래 자리(`_dino_index`)로 돌려놓는다.
        v01.20 부터 Pin 이 Shrunk 아래로 내려가고(그리드 칸 이동) 공룡은 그 왼쪽, 같은 행에
        선다 - 비는 Pin 칸만큼 가로도 줄어 A00240 · A00370 과 같은 272 x 155 가 된다.
        (v01.15 ~ 01.19 는 공룡을 헤더 행 아래에 두고 세로만 줄였다 - 350 x 155.)

        백업은 계속 돈다 - 감추는 것은 화면뿐이다.
        """
        root = self.layout()
        # 메뉴 바도 줄어든 동안은 감춘다 - 줄인 크기(155px)를 메뉴 바가 생기기 전과 같게 둔다.
        self.menu_bar.setVisible(not enabled)
        # Pin 버튼 자리: 줄었을 때는 Shrink 아래(1, 0), 평소엔 오른쪽(0, 1).
        self.button_grid.removeWidget(self.pin_button)
        if enabled:
            self._full_size = (self.width(), self.height())
            for widget in self._shrink_hidden:
                widget.hide()
            self.button_grid.addWidget(self.pin_button, 1, 0)
            self._dino_layout.removeWidget(self.status_anim)
            # 버튼 왼쪽. v01.24 : 늘어남 비율 1 + 빈 공간(stretch) 0 - 창을 넓히면 애니메이션이 끝까지 따라 커진다.
            # (전에는 비율 0 으로 들어가 권장 폭 220px 까지만 크고 남는 폭은 빈 공간이 가져갔다 - A00240 은 처음부터 이 방식)
            self.header_row.insertWidget(0, self.status_anim, 1)
            self.header_row.setStretch(1, 0)
            self.status_anim.show()
        else:
            self.header_row.removeWidget(self.status_anim)
            self.header_row.setStretch(0, 1)                       # 평소: 빈 공간이 버튼을 오른쪽으로 민다
            self._dino_layout.insertWidget(self._dino_index, self.status_anim)
            self.button_grid.addWidget(self.pin_button, 0, 1)
            for widget in self._shrink_hidden:
                # 접혀 있던 Settings 본문까지 펼치지 않도록 섹션 자체만 보이게 한다.
                widget.show()
            self.status_anim.show()

        self.shrink_button.setText("Shrunk" if enabled else "Shrink")

        # 숨김/보임 뒤에는 레이아웃 최소 높이를 다시 계산해야 창이 그만큼 줄어든다
        # (Settings 접기와 같은 이유 - 옛 최소값에 막힌다).
        root.invalidate()
        root.activate()
        if enabled:
            self.resize(*self._shrink_target())       # v01.23 기억한 크기 (없으면 272 x 155)
        elif self._full_size:
            self.resize(*self._full_size)

        self.log(f"Shrink: {'ON' if enabled else 'OFF'}")

    # ============================================================== prefs

    def _load_prefs_to_ui(self):
        for path in self._prefs.get("files", []):
            self._add_file_item(path)
        self.ipf_folder.setText(self._prefs.get("folder_name", "backup"))
        self.ipf_suffix.setText(self._prefs.get("suffix", "BU"))
        versioned = bool(self._prefs.get("versioned", False))
        self.rb_version.setChecked(versioned)
        self.rb_overwrite.setChecked(not versioned)
        self.spn_max.setValue(int(self._prefs.get("max_versions", 10)))
        self.spn_min.setValue(int(self._prefs.get("minutes", 5)))
        self.spn_sec.setValue(int(self._prefs.get("seconds", 0)))
        self.spn_delay.setValue(int(self._prefs.get("save_delay", 10)))
        self.chk_auto.setChecked(bool(self._prefs.get("auto_backup", True)))

    def _collect_prefs(self):
        return {
            "files": self._files(),
            "folder_name": self.ipf_folder.text().strip() or "backup",
            "suffix": self.ipf_suffix.text().strip() or "BU",
            "versioned": self.rb_version.isChecked(),
            "max_versions": self.spn_max.value(),
            "minutes": self.spn_min.value(),
            "seconds": self.spn_sec.value(),
            "save_delay": self.spn_delay.value(),
            "auto_backup": self.chk_auto.isChecked(),
            "status_anim": self._anim_kind or STATUS_ANIMS[0][0],
            "shrunk_size": list(self._shrunk_size) if getattr(self, "_shrunk_size", None) else None,
        }

    def _save_shrunk_size(self):
        """펴기 직전 - 기억한 줄인 크기를 prefs.json 에 (다른 설정과 함께)."""
        if self._shrunk_size:
            self._save_prefs()

    def _save_prefs(self):
        self._prefs = self._collect_prefs()
        prefs_mod.save(self._prefs)

    # ============================================================ helpers

    def _add_file_item(self, path):
        """파일을 목록에 추가한다. 표시는 파일명만, 전체 경로는 UserRole 에 보관한다.

        목록이 좁아도 이름만 보이게 하고, 실제 경로(백업·중복검사·탐색기 열기용)는
        Qt.UserRole 로 들고 있는다. 같은 이름의 다른 폴더 파일을 구분할 수 있도록
        전체 경로를 툴팁으로 보여준다."""
        item = QListWidgetItem(os.path.basename(path))
        item.setData(Qt.UserRole, path)
        item.setToolTip(path)
        self.list_files.addItem(item)

    def _files(self):
        return [self.list_files.item(i).data(Qt.UserRole)
                for i in range(self.list_files.count())]

    def _interval_ms(self):
        return (self.spn_min.value() * 60 + self.spn_sec.value()) * 1000

    def log(self, message):
        self.log_widget.appendPlainText(str(message))

    def _on_mode_changed(self, checked):
        self.spn_max.setEnabled(self.rb_version.isChecked())

    # ============================================================ file list

    def on_add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Select Files to Back Up", os.path.expanduser("~")
        )
        self.add_paths(paths)

    def add_paths(self, paths, source="Added"):
        """경로들을 대상 목록에 담는다(Add... 와 드롭이 함께 쓴다).

        - 파일은 그대로, **폴더는 그 안의 파일만**(하위 폴더로 내려가지 않음) 담는다.
          폴더째 떨어뜨렸을 때 하위 트리 전체를 끌어오면 수백 개가 들어올 수 있어 1단계만.
        - 이미 있는 경로(정규화 후 대소문자 무시, Windows)는 건너뛴다.
        - 실행 중(Active)이면 새 파일을 감시 목록에도 바로 올린다. mtime 폴링은 처음 본
          파일을 기준선만 잡고 넘어가므로 바로 저장으로 오인하지 않는다.
        반환: 실제로 추가된 경로 리스트."""
        files, folders, missing = [], 0, 0
        for path in paths or []:
            if not path:
                continue
            path = os.path.normpath(path)
            if os.path.isfile(path):
                files.append(path)
            elif os.path.isdir(path):
                folders += 1
                try:
                    names = sorted(os.listdir(path))
                except OSError:
                    names = []
                files.extend(
                    os.path.join(path, n) for n in names
                    if os.path.isfile(os.path.join(path, n)))
            else:
                missing += 1

        existing = {os.path.normcase(f) for f in self._files()}
        added, dup = [], 0
        for f in files:
            key = os.path.normcase(f)
            if key in existing:
                dup += 1
                continue
            existing.add(key)
            self._add_file_item(f)
            added.append(f)

        if added and self._state != STATE_DEACTIVE and self.chk_auto.isChecked():
            self._rewatch_files()

        if files or folders or missing:
            parts = [f"{source}: {len(added)} file(s)"]
            if folders:
                parts.append(f"{folders} folder(s) expanded")
            if dup:
                parts.append(f"{dup} already listed")
            if missing:
                parts.append(f"{missing} not found")
            self.log(", ".join(parts) + ".")
        return added

    def eventFilter(self, watched, event):
        """Target Files 그룹 · 목록 뷰포트에 떨어지는 탐색기 드롭을 받는다(v01.18)."""
        et = event.type()
        if et in (QEvent.DragEnter, QEvent.DragMove):
            mime = event.mimeData()
            if mime is not None and mime.hasUrls():
                event.acceptProposedAction()
                return True
        elif et == QEvent.Drop:
            paths = _dropped_paths(event)
            if paths:
                self.add_paths(paths, source="Dropped")
                event.acceptProposedAction()
                return True
        return super().eventFilter(watched, event)

    def on_remove_selected(self):
        for item in self.list_files.selectedItems():
            self.list_files.takeItem(self.list_files.row(item))

    def on_clear_files(self):
        self.list_files.clear()

    def _on_files_context_menu(self, pos):
        """Target Files 우클릭 메뉴 — 'Reveal in File Explorer'.

        클릭한 항목의 전체 경로(UserRole)를 탐색기에서 선택 상태로 연다."""
        item = self.list_files.itemAt(pos)
        if item is None:
            return

        menu = QMenu(self.list_files)
        act_reveal = menu.addAction("Reveal in File Explorer")
        chosen = menu.exec_(self.list_files.viewport().mapToGlobal(pos))
        if chosen != act_reveal:
            return

        path = item.data(Qt.UserRole)
        if not path or not os.path.exists(path):
            QMessageBox.warning(
                self, "Reveal in File Explorer",
                "File not found:\n%s" % path)
            return
        if not self._reveal_in_explorer(path):
            QMessageBox.warning(
                self, "Reveal in File Explorer",
                "Failed to open File Explorer for:\n%s" % path)

    @staticmethod
    def _reveal_in_explorer(path):
        """OS 파일 탐색기에서 파일을 선택 상태로 연다(Framework.file_opener 위임)."""
        try:
            open_path(path)
            return True
        except (OSError, ValueError):
            return False

    # ============================================================== control

    def on_toggle(self):
        if self._state == STATE_DEACTIVE:
            self.on_start()
        else:
            self.on_stop()

    def on_start(self):
        if self.list_files.count() == 0:
            QMessageBox.warning(self, "Backup", "Please add at least one file.")
            return

        interval = self._interval_ms()
        if interval <= 0:
            QMessageBox.warning(self, "Backup", "Interval must be greater than 0.")
            return

        self._save_prefs()
        self._set_settings_enabled(False)
        self.btn_toggle.setText("Stop")

        # 새 세션이므로 변경 추적을 초기화 → 첫 사이클은 전 파일을 백업(기준선).
        self._last_mtimes = {}

        self._set_state(STATE_ACTIVE)
        self._countdown_timer.start()
        self._backup_timer.start(interval)
        # Auto Backup 이면 저장 즉시 백업하도록 파일 감시 시작.
        if self.chk_auto.isChecked():
            self._start_watching()

        m, s = self.spn_min.value(), self.spn_sec.value()
        mode = "Auto Backup (on save)" if self.chk_auto.isChecked() \
            else "every file"
        self.log(
            f"Started. Watching {self.list_files.count()} file(s), interval "
            f"{m}m {s}s - {mode}.")

        # 즉각 피드백을 위해 시작 직후 1회 백업.
        self._do_backup_cycle()

    def on_stop(self):
        self._backup_timer.stop()
        self._countdown_timer.stop()
        self._stop_watching()
        self.btn_toggle.setText("Start")
        self._set_settings_enabled(True)
        self._set_state(STATE_DEACTIVE)
        self.log("Stopped.")

    def _do_backup_cycle(self):
        # 다음 저장 예정 시각을 갱신(주기 타이머 fire 시점 기준).
        self._next_save_ts = time.monotonic() + self._interval_ms() / 1000.0

        auto = self.chk_auto.isChecked()
        files = self._files()
        # Auto Backup: 마지막 백업 이후 수정된 파일만 대상으로. (변경 추적이 비어 있는
        # 첫 사이클은 모든 파일이 '변경'으로 잡혀 전부 백업된다.)
        targets = [f for f in files if self._is_changed(f)] if auto else files

        if not targets:
            # 변경된 파일이 없으면 아무 동작도 하지 않는다(방치 상태 = 명령 없음).
            return

        self._backup_targets(targets)

    def _backup_targets(self, targets):
        """주어진 파일들을 1회 백업한다(주기 사이클 / 저장 감지 공용)."""
        if not targets:
            return

        # Saving 상태를 화면에 보이게 갱신 후 복사.
        self._set_state(STATE_SAVING)
        QApplication.processEvents()

        folder = self.ipf_folder.text().strip() or "backup"
        suffix = self.ipf_suffix.text().strip() or "BU"
        versioned = self.rb_version.isChecked()
        max_versions = self.spn_max.value()

        ok = 0
        done = []
        for src in targets:
            try:
                dst = backup_manager.backup_one(
                    src, folder, suffix, versioned, max_versions
                )
                # 백업 성공한 파일의 mtime 을 기록해 다음부터 변경 여부를 비교.
                self._last_mtimes[src] = self._safe_mtime(src)
                self.log(f"Backed up: {os.path.basename(dst)}")
                ok += 1
                done.append(src)
            except FileNotFoundError:
                self.log(f"[skip] File not found: {src}")
            except Exception as exc:  # noqa: BLE001 - 어떤 IO 오류도 다음 파일로 진행
                self.log(f"[error] {src}: {exc}")

        self.log(f"Cycle done ({ok}/{len(targets)} backed up).")

        # 파일이 실제로 한 개라도 백업됐으면 공룡이 공중에서 360° 회전해 알린다.
        if ok:
            self.dino.spin()
            self.marble.spin(done)        # 마블: 백업된 파일마다 출력 레인에 금색 별

        # 백업 종료 후 다시 Active 로(정지되지 않았다면).
        if self._backup_timer.isActive() or self._state == STATE_SAVING:
            if self.btn_toggle.text() == "Stop":
                self._set_state(STATE_ACTIVE)

    # ============================================================ file watch

    def _on_auto_toggled(self, checked):
        """실행 중에 Auto Backup 을 켜고/끌 때 파일 감시를 시작/정지한다."""
        if self._state == STATE_DEACTIVE:
            return
        if checked:
            self._start_watching()
        else:
            self._stop_watching()

    def _start_watching(self):
        """대상 파일들을 감시 목록에 올린다(기존 목록은 비우고 다시 등록)."""
        current = self._fs_watcher.files()
        if current:
            self._fs_watcher.removePaths(current)
        paths = [f for f in self._files() if os.path.isfile(f)]
        if paths:
            self._fs_watcher.addPaths(paths)

        # mtime 폴링 fallback 기준선을 현재 값으로 잡고(=지금은 '변경 없음') 폴링 시작.
        self._watch_mtimes = {f: self._safe_mtime(f) for f in paths}
        self._save_poll_timer.start()

    def _stop_watching(self):
        self._delay_timer.stop()
        self._save_poll_timer.stop()
        self._watch_mtimes = {}
        self._pending_backup.clear()
        current = self._fs_watcher.files()
        if current:
            self._fs_watcher.removePaths(current)

    def _on_fs_changed(self, path):
        """QFileSystemWatcher 가 파일 변경(저장 순간)을 알릴 때 호출된다."""
        self._on_save_detected(path)

    def _poll_saves(self):
        """mtime 폴링 fallback — 감시 중인 파일의 수정시각이 바뀌면 저장으로 감지한다.

        QFileSystemWatcher 가 (특히 Windows 10 / 임시파일 교체식 저장에서) 놓치는 저장을
        여기서 잡는다. 기준선(_watch_mtimes)과 달라진 파일만 저장으로 처리한다.
        """
        for f in self._files():
            if not os.path.isfile(f):
                continue
            mtime = self._safe_mtime(f)
            if mtime is None:
                continue
            if f not in self._watch_mtimes:
                # 감시 중 새로 나타난 파일: 기준선만 잡고 이번엔 저장으로 치지 않는다.
                self._watch_mtimes[f] = mtime
                continue
            if mtime != self._watch_mtimes[f]:
                self._on_save_detected(f)

    def _on_save_detected(self, path):
        """파일이 디스크에서 바뀐(저장) 순간의 공통 처리. QFileSystemWatcher 와 mtime
        폴링 양쪽에서 호출되며, 같은 저장이 양쪽에서 중복 발화해도 mtime 으로 한 번만 처리한다.

        곧바로 백업하지 않고 (지금 + Save Delay)초 뒤로 백업을 예약한다. 지연 중 같은
        파일이 다시 저장되면 due 를 갱신해 '마지막 저장 + Delay' 시점으로 미룬다(settle).
        지연 중 PC 가 크래시로 종료되면 이 예약 백업도 함께 사라져, 손상된(반쯤 저장된)
        파일이 정상 백업본을 덮어쓰는 사고를 막는다."""
        # 중복 발화 방지: 이미 같은 mtime 을 처리했으면(watcher+폴링 동시 발화 등) 무시.
        mtime = self._safe_mtime(path)
        if mtime is not None:
            if self._watch_mtimes.get(path) == mtime:
                return
            self._watch_mtimes[path] = mtime

        delay = self.spn_delay.value()
        self._pending_backup[path] = time.monotonic() + delay
        if not self._delay_timer.isActive():
            self._delay_timer.start()
        # 사용자가 파일을 저장한 '순간' 을 공룡이 강조색 톡 점프로 알린다(실제 백업 순간의
        # 360° 스핀과 눈으로 구분되게). 실제 백업은 Save Delay 뒤 _backup_targets 에서 일어난다.
        self.dino.notify_save()
        self.marble.notify_save(path)     # 마블: 그 파일 레인에 저장 구슬 + 디바운스 대기
        # 임시파일 교체식 저장은 감시 경로를 떨궈내므로, 다음 저장을 놓치지 않도록
        # 지연을 기다리지 말고 곧바로 다시 등록한다.
        self._rewatch_files()

    def _process_pending_backups(self):
        """1초마다 폴링 — due 시각이 지난 예약 파일을 백업한다.

        due 가 지난 파일만 골라 백업하고, 아직 남은 예약이 없으면 타이머를 멈춘다.
        (예약이 있을 때만 타이머가 돈다.)"""
        if self._state == STATE_DEACTIVE or not self.chk_auto.isChecked():
            self._pending_backup.clear()
            self._delay_timer.stop()
            return

        now = time.monotonic()
        due = [p for p, due_ts in self._pending_backup.items() if due_ts <= now]
        for p in due:
            self._pending_backup.pop(p, None)

        targets = [p for p in due if os.path.isfile(p)]
        if targets:
            self._backup_targets(targets)
            # 임시파일 교체식 저장 대비 감시 경로 복원.
            self._rewatch_files()

        if not self._pending_backup:
            self._delay_timer.stop()

    def _rewatch_files(self):
        """현재 감시되지 않는 대상 파일을 다시 감시 목록에 올린다."""
        watched = set(self._fs_watcher.files())
        to_add = [f for f in self._files()
                  if f not in watched and os.path.isfile(f)]
        if to_add:
            self._fs_watcher.addPaths(to_add)

    def _is_changed(self, src):
        """src 가 마지막 백업 이후 수정됐는지(mtime 변화). 접근 불가/없음이면 False."""
        mtime = self._safe_mtime(src)
        if mtime is None:
            return False
        return self._last_mtimes.get(src) != mtime

    @staticmethod
    def _safe_mtime(src):
        try:
            return os.path.getmtime(src)
        except OSError:
            return None

    # =============================================================== status

    def _set_state(self, state):
        self._state = state
        if state == STATE_DEACTIVE:
            self.dino.set_running(False)             # 공룡 정지(서 있음)
            self.marble.set_running(False)
            self.lbl_countdown.setText("Next save in  --:--")
        elif state == STATE_SAVING:
            self.dino.set_running(True)
            self.marble.set_running(True)
            # 회전(360° spin)은 파일이 '실제로' 백업된 순간(_backup_targets)에 트리거한다.
            # Auto Backup 모드는 카운트다운 대신 'Auto save' 문구.
            self.lbl_countdown.setText(
                "Auto save" if self.chk_auto.isChecked() else "Next save in  00:00")
        else:                                        # ACTIVE: 달리기 + 주기적 점프
            self.dino.set_running(True)
            self.marble.set_running(True)
            self._tick_countdown()

    def _tick_countdown(self):
        if self._state == STATE_DEACTIVE:
            return
        # Auto Backup 모드: 다음 저장까지 카운트다운 대신 'Auto save' 만 표시.
        if self.chk_auto.isChecked():
            self.lbl_countdown.setText("Auto save")
            return
        remaining = max(0, int(round(self._next_save_ts - time.monotonic())))
        m, s = divmod(remaining, 60)
        self.lbl_countdown.setText(f"Next save in  {m:02d}:{s:02d}")

    def _set_settings_enabled(self, enabled):
        for w in (
            self.list_files,
            self.ipf_folder,
            self.ipf_suffix,
            self.rb_overwrite,
            self.rb_version,
            self.spn_max,
            self.spn_min,
            self.spn_sec,
            self.spn_delay,
        ):
            w.setEnabled(enabled)
        # Max Versions 는 Version Up 일 때만 켠다.
        if enabled:
            self.spn_max.setEnabled(self.rb_version.isChecked())

    # ================================================================ close

    def closeEvent(self, event):
        self._backup_timer.stop()
        try:
            self._save_prefs()
        finally:
            super().closeEvent(event)
