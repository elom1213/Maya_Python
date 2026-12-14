# Python Script by Ji Hun Park
# last Update date : 2026-12-13
# A00240_PathTool - main window (Qt, standalone)
#
# 사용자가 만든 카테고리/경로 버튼을 눌러 탐색기로 경로를 여는 툴.
# 탭으로 구성되며(현재 "ShortCut" 1개), 탭은 앞으로 계속 늘어날 예정이라
# QTabWidget 에 addTab 만 추가하면 확장된다.
#
# v01.10 : 메뉴 바(Help 공통 항목) + Shrink 토글.
#   Shrink 는 A00220_BackupTool 의 Shrink 를 따른다. 탭을 감추고 창을
#   **A00220 이 줄었을 때와 같은 350 x 155** 로 줄인다(v01.13 - 전에는 세로 절반 78).
#   줄어든 동안 헤더 행 왼쪽 자리(`anim_area`)에 파일 트리 애니메이션이 재생된다(v01.11)
#   - 계획서: docs/plans/A00240_PathTool_shrink_animation_plan.md
# v01.35 : Shrink 애니메이션 선택 - View > Shrink Animation (Path Search 기본 / File Tree 기존).
#   anim_area 는 QStackedWidget, 고른 위젯 하나만 돈다. 계획서: docs/plans/A00240_PathTool_shrink_search_anim_plan.md
# v01.38 : Shrink 했을 때의 크기를 기억 - 줄어든 창 크기를 바꾸면 다음 Shrink 도 그 크기(ui_state.json 의 shrunk_size).
# v01.24 : File > Add to Start Menu (공용 Framework/core/shell_integration, Windows 10 · 11).
# v01.29 : 탭을 QScrollArea 에 담아 창을 자유롭게 줄일 수 있게(A00210 v01.36 과 같은 방식).
#   QTabWidget 의 최소 크기는 안 보이는 페이지까지 포함한 모든 페이지 최소의 최댓값이라(Junction 탭의
#   가로) 창이 그 폭 아래로 줄지 않았다. 여는 크기는 fit_to_content 가 예전과 같게 맞춘다.
# v01.30 : 스크롤 칸을 탭 전체 하나가 아니라 **페이지마다** 둔다. 바깥 하나로 감싸면 창을 좁혀도 탭 위젯이
#   가장 넓은 페이지(Junction) 폭으로 남아 ShortCut 페이지가 좁아지지 않았고(버튼 글자가 잘려 안 보임),
#   페이지마다 두면 각 페이지가 창 폭을 따라 줄다가 자기 최소 폭 아래에서만 가로 스크롤바가 생긴다.
# v01.39 : Tree 탭에서 사용자가 바꾼 창 크기를 기억 - 다른 탭을 봤다가 돌아와도 그 크기 그대로.
#   전에는 탭을 바꿀 때마다 tabFit 이 높이를 페이지에 다시 맞춰, Tree 에서 늘려 둔 창이 원래 높이로 돌아갔다.
# v01.41 : Copy Names 탭 - 트리에서 체크한 폴더 이름으로 목적지에 빈 폴더를 만든다(Replace -> Trim -> Insert 규칙,
#   A00330_NamingTool Quick Rename 과 같은 규칙). Tree 처럼 트리가 있어 바꾼 창 크기를 기억하는 탭에 넣는다.

from Framework.qt.qt import (
    Qt,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QPushButton,
    QTabWidget,
    QIcon,
    QSizePolicy,
    QAction,
    QApplication,
    QMessageBox,
    QScrollArea,
    QFrame,
    QStyle,
    QTimer,
    QGuiApplication,
    QActionGroup,
    QStackedWidget,
)
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.MOD_tabFit_qt_v01 import JUN_mod_tabFit_qt_v01
from Framework.qt.pin_style import apply_pin_style
from Framework.core import shell_integration

from ..config.version import VERSION
from ..config.app_meta import (
    icon_path, APP_NAME, APP_USER_MODEL_ID, APP_DESCRIPTION, start_menu_launch_spec)
from .shortcut_tab import ShortcutTab
from .tree_tab import TreeTab
from .junction_tab import JunctionTab
from .name_copy_tab import NameCopyTab
from .file_tree_anim import FileTreeAnimWidget
from .search_anim import PathSearchAnimWidget
from ..core import prefs as prefs_mod


#: 줄어든 창 크기. A00220_BackupTool · A00370_ToolLauncher 가 줄었을 때와 **같게**.
#: 세로 155 는 A00220 의 green_mid 테마 실측(v01.10 ~ 01.12 는 절반(78)이라 너무 작다는 피드백으로
#: v01.13 에 155 로). 가로는 v01.25 에 350 → 272 - 줄었을 때 Pin 이 Shrunk 아래로 내려가
#: 비는 Pin 칸(72 + 간격 6)만큼 좁혔다(A00370 v01.12 와 같은 모양).
SHRINK_WIDTH = 272
SHRINK_HEIGHT = 155

#: 줄어든 동안의 애니메이션 (v01.35) - (ui_state 값, 메뉴 라벨, 툴팁). 첫 항목이 기본.
SHRINK_ANIMS = (
    ("search", "Path Search",
     "A folder graph is searched node by node until the target file lights up."),
    ("tree", "File Tree",
     "The classic file tree that unfolds step by step."),
)
SHRINK_ANIM_KEY = "shrink_anim"
#: 줄였을 때의 크기 (v01.38) - ui_state.json
SHRUNK_SIZE_KEY = "shrunk_size"


def _valid_size(value):
    """저장된 [가로, 세로] 가 쓸 만한지 (양의 정수 두 개)."""
    return (isinstance(value, (list, tuple)) and len(value) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in value))


class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(f"JUN Path Tool  v{VERSION}")
        self.resize(360, 560)

        # 창/작업표시줄 아이콘. launch.py 가 app 전역으로도 설정하지만, 다른 진입점으로
        # 이 창을 직접 띄우는 경우까지 대비해 창 자체에도 지정한다(없으면 조용히 무시).
        _sIcon = icon_path()
        if _sIcon:
            self.setWindowIcon(QIcon(_sIcon))

        # Shrink 전 창 크기 (되돌릴 때 쓴다)
        self._full_size = None
        # Shrink 했을 때의 크기 (v01.38) - 사용자가 줄어든 창 크기를 바꾸면 기억해 다음 Shrink 에 쓴다
        saved = prefs_mod.get_ui_state(SHRUNK_SIZE_KEY)
        self._shrunk_size = tuple(saved) if _valid_size(saved) else None
        self._shrink_switching = False
        # 첫 show 에 한 번만 fit_to_content (v01.29)
        self._fitted = False
        # 탭별로 사용자가 바꾼 창 크기 (v01.39) - {탭 인덱스: (가로, 세로)}. 기억하는 탭은 _keep_size_tabs.
        self._tab_sizes = {}
        self._tab_entry_size = None      # 지금 탭에 들어왔을 때(맞춘 직후)의 창 크기
        self._prev_tab = 0
        self._keep_size_tabs = set()

        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)

        # 메뉴 바 - 공용 위젯이라 모든 툴과 같은 Help 공통 항목(Copy Tool Name 등)이 저절로 붙는다.
        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        self.menu_bar.addMenu("Help")
        root.setMenuBar(self.menu_bar)

        # File 메뉴 (v01.24) - 시작 메뉴 바로가기. 공용 메뉴 바라 Help 의 **왼쪽**에 끼워진다.
        file_menu = self.menu_bar.addMenu("File")
        self.act_start_menu = QAction("Add to Start Menu", self)
        self.act_start_menu.setToolTip(
            "Create a Start menu shortcut for this tool (and try to pin it to Start).\n"
            "Windows 10 / 11. Click again after moving the tool folder.")
        self.act_start_menu.setEnabled(shell_integration.is_supported())
        self.act_start_menu.triggered.connect(self.add_to_start_menu)
        file_menu.addAction(self.act_start_menu)

        # View 메뉴 (v01.35) - 줄어든 동안의 애니메이션 고르기. 고른 값은 data/ui_state.json 에 기억.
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
        self.anim_group.triggered.connect(
            lambda act: self.set_shrink_anim(act.data()))

        # 상단 헤더 행 : Shrink · Pin(항상 위) 토글.
        # 탭의 코너 위젯 대신 별도 행에 둔다 - 토글로 라벨이 바뀌어도 위치·크기가 흔들리지
        # 않는다(다른 Qt 툴들과 같은 방식).
        self.pin_button = QPushButton("Pin")
        self.pin_button.setCheckable(True)
        self.pin_button.setToolTip("Keep this window above other windows")
        # 고정 크기 - "Pin"/"Pinned" 토글 시 버튼 크기가 변하지 않도록(넓은 라벨 기준).
        self.pin_button.setFixedSize(72, 28)
        self.pin_button.toggled.connect(self.toggle_always_on_top)
        # 켜진 동안(Pinned) 연한 빨강 - 공용 Framework/qt/pin_style (v01.26).
        apply_pin_style(self.pin_button)

        self.shrink_button = QPushButton("Shrink")
        self.shrink_button.setCheckable(True)
        self.shrink_button.setToolTip(
            "Hide the tabs and make the window small.\n"
            "Press again to bring the tabs back.")
        self.shrink_button.setFixedSize(72, 28)
        self.shrink_button.toggled.connect(self.toggle_shrink)

        # 줄어든 동안만 보이는 자리 - 파일 트리 애니메이션(v01.11).
        # 버튼 행 아래가 아니라 **같은 행의 왼쪽**에 둔다 - 창 높이를 트리가 전부 쓴다
        # (v01.10 의 세로 78px 에선 아래로 두면 20px 뿐이었다, 계획서 2장).
        # v01.35 : 자리는 QStackedWidget - View > Shrink Animation 으로 고른 위젯 하나만 보이고 돈다.
        self.anim_widgets = {
            "search": PathSearchAnimWidget(),
            "tree": FileTreeAnimWidget(),
        }
        self.anim_area = QStackedWidget()
        self.anim_area.setObjectName("A00240_shrink_anim_area")
        for key, _label, _tip in SHRINK_ANIMS:
            self.anim_area.addWidget(self.anim_widgets[key])
        # 남는 가로 · 세로를 전부 차지해야 그릴 자리가 나온다(안 그러면 버튼 높이 28px 로 묶인다).
        self.anim_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.anim_area.hide()
        self._anim_kind = None
        saved = prefs_mod.get_ui_state(SHRINK_ANIM_KEY, SHRINK_ANIMS[0][0])
        self.set_shrink_anim(saved if saved in self.anim_widgets else SHRINK_ANIMS[0][0], save=False)

        # 버튼 둘은 작은 그리드에 둔다 - 평소엔 한 줄 [Shrink][Pin], 줄었을 때는 Pin 을
        # Shrink 아래 칸으로 옮겨 세로로 쌓는다(v01.25). 그래서 줄었을 때 가로가 한 칸 좁다.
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

        self.tabs = QTabWidget()
        # 페이지마다의 스크롤 칸 (v01.30). fit_to_content 가 페이지 최소 크기를 여기서 읽는다.
        self._page_scrolls = []

        # ShortCut 탭. 탭 추가 시 여기에 addTab 한 줄만 더하면 된다.
        self.shortcut_tab = ShortcutTab()
        self.tabs.addTab(self._wrap_page(self.shortcut_tab), "ShortCut")

        # Tree 탭: 입력 경로를 트리뷰로(깊이 제한·파일 토글·확장자 필터·Expand·우클릭 Reveal).
        # v01.34 : 글자 확대 / 축소 (공용 viewZoom - A00110 View > Layers 와 같은 것, 배율 기억)
        self.tree_tab = TreeTab(zoom_key="A00240_PathTool/tree")
        # 트리는 정해진 높이가 없어 사용자가 창을 늘려 쓴다 - 여기서 바꾼 창 크기는 탭을 오가도 유지 (v01.39)
        self._keep_size_tabs.add(self.tabs.addTab(self._wrap_page(self.tree_tab), "Tree"))

        # Junction 탭 (v01.19): mklink /J 를 화면에서 - Create / Remove 하위 탭.
        # Create 의 Tree 팝업은 처음 열 때 Tree 탭에 적힌 경로로 시작한다 (v01.23).
        self.junction_tab = JunctionTab(
            tree_path_getter=lambda: self.tree_tab.ipf_path.text())
        self.tabs.addTab(self._wrap_page(self.junction_tab), "Junction")

        # Copy Folders 탭 (v01.41, v01.44 전 이름 Copy Names): 체크한 폴더 이름(규칙으로 바꾼)으로 목적지에
        # 빈 폴더를 만든다. v01.44 부터 원본 구조 그대로(Structure 'Same as source')도 만든다.
        # 트리가 있어 Tree 탭처럼 사용자가 바꾼 창 크기를 기억한다.
        self.name_copy_tab = NameCopyTab(
            tree_path_getter=lambda: self.tree_tab.ipf_path.text())
        self._keep_size_tabs.add(
            self.tabs.addTab(self._wrap_page(self.name_copy_tab), "Copy Folders"))

        root.addWidget(self.tabs, stretch=1)
        # 탭마다 창 높이를 현재 페이지에 맞춘다 (v01.31, 공용 위젯). 처음 여는 크기(폭 계산)는 fit_to_content 가
        # 예전대로 정하고, 그 끝에서 set_enabled(True) 로 켠다 - 그 뒤로 높이는 현재 탭을 따른다.
        self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs, enabled=False)
        # v01.39 : 떠나는 탭의 크기를 적고(_on_tab_changed), tabFit 이 맞춘 직후 기억한 크기로 되돌린다(_on_tab_fitted).
        # tabFit 은 다음 이벤트 루프에서 맞추므로 currentChanged 시점의 창은 아직 떠나는 탭의 크기다.
        self._prev_tab = self.tabs.currentIndex()
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tab_fit.fitted.connect(self._on_tab_fitted)

    def _wrap_page(self, page):
        """탭 페이지를 자기 스크롤 칸에 담는다 (v01.30).

        v01.29 는 탭 위젯 전체를 스크롤 칸 하나에 담았는데, 그러면 창을 좁혀도 탭 위젯이 가장 넓은
        페이지 폭으로 남아 ShortCut 페이지가 좁아지지 않았다. 페이지마다 담으면 QTabWidget 의 최소 크기가
        작아져 창이 자유롭고, 각 페이지는 창 폭을 따라 줄다가 **자기** 최소 폭 아래에서만 가로 스크롤바가
        생긴다. 스크롤 칸에 최소 폭을 걸지 않는다(걸면 그 아래로 못 줄인다 - A00550 v01.04).
        """
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(page)
        self._page_scrolls.append(scroll)
        return scroll

    def _pages_min_size(self):
        """모든 페이지 최소 크기의 축별 최댓값과, 스크롤 칸 자체의 최소 크기 (fit_to_content 용)."""
        width = height = 0
        for scroll in self._page_scrolls:
            hint = scroll.widget().minimumSizeHint()
            width = max(width, hint.width())
            height = max(height, hint.height())
        scroll_min = self._page_scrolls[0].minimumSizeHint() if self._page_scrolls else None
        return width, height, scroll_min

    # ------------------------------------------------------------------

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fitted:
            self._fitted = True
            # 테마가 자식에 입혀진(polish) 뒤에 재야 글자 크기가 맞는다 - 다음 이벤트 루프에서.
            QTimer.singleShot(0, self.fit_to_content)

    def fit_to_content(self):
        """처음 열 때의 크기 = 페이지를 스크롤 칸에 담기 전과 같은 크기(가장 넓은/높은 페이지 최소 + 탭 바 +
        헤더 행 + 여백), 단 모니터 작업 영역을 넘지 않는다. 그 뒤로는 사용자가 가장자리를 끌어 자유롭게 바꾼다
        (v01.29, A00210 v01.36 의 fit_to_content 와 같은 흐름 · v01.30 부터 페이지별 스크롤 칸 기준)."""
        base = self.minimumSizeHint()
        page_w, page_h, scroll_min = self._pages_min_size()
        if scroll_min is None:
            return
        full_w = base.width() - scroll_min.width() + page_w
        full_h = base.height() - scroll_min.height() + page_h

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

        # 처음 여는 크기를 정한 뒤 tabFit 을 켠다 - 이 뒤로는 탭을 바꿀 때마다 높이를 현재 페이지에 맞춘다 (v01.31)
        self.tab_fit.set_enabled(True)

    # ============================================================ per-tab size (v01.39)

    def _on_tab_changed(self, index):
        """떠나는 탭이 크기를 기억하는 탭이고, 들어왔을 때와 창 크기가 다르면(= 사용자가 바꿨다) 그 크기를 적는다.

        들어왔을 때 그대로면 적지 않는다 - 다른 탭에서 바꾼 폭이 이 탭의 크기로 굳지 않게.
        """
        prev, self._prev_tab = self._prev_tab, index
        entry, self._tab_entry_size = self._tab_entry_size, None
        if self.shrink_button.isChecked() or prev not in self._keep_size_tabs or entry is None:
            return
        size = (self.width(), self.height())
        if size != entry:
            self._tab_sizes[prev] = size

    def _on_tab_fitted(self, _height=None):
        """tabFit 이 창 높이를 맞춘 직후 - 이 탭에 기억한 크기가 있으면 그 크기로 (같은 이벤트 안이라 깜빡이지 않는다)."""
        saved = self._tab_sizes.get(self.tabs.currentIndex())
        if saved and not self.shrink_button.isChecked():
            self.resize(*saved)
        self._tab_entry_size = (self.width(), self.height())

    # ============================================================ shrunk size (v01.38)

    def _save_shrunk_size(self):
        if self._shrunk_size:
            prefs_mod.set_ui_state(SHRUNK_SIZE_KEY, list(self._shrunk_size))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._remember_shrunk_size()

    def closeEvent(self, event):
        # 줄인 채로 닫아도 그 크기를 남긴다
        try:
            self._save_shrunk_size()
        except OSError:
            pass
        super().closeEvent(event)

    # ============================================================ start menu

    def _log(self, message):
        """이 창엔 로그창이 없다 - 공용 메뉴 바의 log(로그창이 있으면 거기, 없으면 print)."""
        self.menu_bar.log(message)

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
            self._log("Could not create the Start menu shortcut: {0}".format(error))
            QMessageBox.warning(
                self, "Start Menu",
                "Could not create the Start menu shortcut:\n{0}".format(error))
            return

        self._log("Start menu shortcut: {0} (pin to Start: {1})".format(lnk, pinned))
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

    # ============================================================ shrink animation (v01.35)

    def current_anim(self):
        """지금 고른 Shrink 애니메이션 위젯."""
        return self.anim_widgets[self._anim_kind]

    def set_shrink_anim(self, kind, save=True):
        """Shrink 애니메이션을 바꾼다 ('search' / 'tree'). 줄어든 중이면 바로 새 것으로 이어 돈다."""
        if kind not in self.anim_widgets:
            return
        if kind == self._anim_kind:
            self.anim_actions[kind].setChecked(True)      # 같은 것을 다시 골라도 처음부터 돌리지 않는다
            return
        old =self.anim_widgets.get(self._anim_kind) if self._anim_kind else None
        running = old is not None and old.is_running()
        if old is not None and old is not self.anim_widgets[kind]:
            old.stop()
        self._anim_kind = kind
        self.anim_area.setCurrentWidget(self.anim_widgets[kind])
        self.anim_actions[kind].setChecked(True)
        if running or (self.shrink_button.isChecked() and not self.current_anim().is_running()):
            self.current_anim().start()
        if save:
            prefs_mod.set_ui_state(SHRINK_ANIM_KEY, kind)

    def toggle_shrink(self, enabled):
        """Shrink 토글 (v01.38) - 줄였을 때의 크기를 기억한다.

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
        """Shrink 토글 - 탭과 메뉴 바를 감추고 창을 SHRINK_WIDTH x SHRINK_HEIGHT 로.

        A00220 과 같은 순서다: 감추기 -> 레이아웃 최소 크기 다시 계산 -> resize.
        (다시 계산하지 않으면 옛 최소 크기에 막혀 창이 줄지 않는다.)
        되돌릴 때는 줄이기 전 크기(가로 · 세로 둘 다)로 돌아간다.
        """
        root = self.layout()
        # Pin 버튼 자리: 줄었을 때는 Shrink 아래(1, 0), 평소엔 오른쪽(0, 1).
        self.button_grid.removeWidget(self.pin_button)
        if enabled:
            self._full_size = (self.width(), self.height())
            self.tabs.hide()
            self.menu_bar.hide()
            self.button_grid.addWidget(self.pin_button, 1, 0)
            self.anim_area.show()
        else:
            self.current_anim().stop()
            self.anim_area.hide()
            self.button_grid.addWidget(self.pin_button, 0, 1)
            self.menu_bar.show()
            self.tabs.show()

        self.shrink_button.setText("Shrunk" if enabled else "Shrink")

        root.invalidate()
        root.activate()
        if enabled:
            self.resize(*self._shrink_target())       # v01.38 기억한 크기 (없으면 272 x 155)
            # 켤 때마다 처음부터 (고른 애니메이션만 - 다른 하나는 멈춘 채)
            self.current_anim().start()
        elif self._full_size:
            self.resize(*self._full_size)
