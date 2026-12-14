# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-23
# Framework - 폴더 트리 공용 위젯 `JUN_mod_fileTree_qt_v01` (Qt)
#
# A00240_PathTool 의 "Tree" 탭(app/ui/tree_tab.py, v01.19) 을 **그대로** Framework 로 승격했다
# (2026-10-12, A00240 v01.20). A00480_FileTool 의 Maya 탭이 같은 트리로 마야 파일을 고르기 때문이다.
# 릴리즈본은 툴마다 Framework 사본만 동봉하므로 툴 간 import 대신 여기로 올렸다.
# A00240 의 tree_tab.py 는 이 클래스를 TreeTab 이름으로 re-export 만 한다.
#
# 사용자가 입력한 경로를 트리뷰로 보여준다(A00210 Path Structure 의 트리 표시와 동일 취지).
# 기능(아래 v01.NN 은 A00240_PathTool 버전 이력):
#   1) Depth   : 보여줄 트리 깊이 제한(0 = 전체).
#   2) Show files : 폴더만 볼지, 파일까지 볼지 토글.
#   3) File Types : 스캔에서 발견된 확장자 중 표시할 것만 체크(A00210 File Manager 와 동일).
#   4) Expand  : 창이 작을 때 큰 창에서 트리를 본다.
#   5) 우클릭  : Reveal in File Explorer — 그 항목을 탐색기에서 연다(폴더=열기, 파일=선택)
#               Copy file path — 그 항목의 절대 경로를 클립보드로.
#   6) Filter  : 이름 또는 경로로 거른다(맞은 것의 부모까지 보이고 그 자리까지 펼친다).
#   7) Refresh : 디스크를 다시 읽어 갱신한다. Selected(고른 폴더만) · Recursive(아래 전부).
#               **펼침·선택·스크롤은 그대로 둔다** — 갱신했다고 열어 둔 경로가 닫히지 않는다.
#   8) Adaptive (v01.16, 기본 켜짐) : 빌드 때 루트 한 겹만 읽고, 폴더를 펼칠 때 그 폴더 한 겹만
#               읽는다(Depth 무시). 끄면 예전처럼 Depth 까지 미리 읽는다.
#   9) 더블클릭 (v01.16) : 그 경로를 탐색기에서 연다(Reveal 과 같다). 펼치기는 화살표로.
#  10) 선읽기 (v01.17, Adaptive) : 보이는(안 읽은) 폴더의 한 겹을 백그라운드에서 미리 읽는다 -
#               펼칠 때 기다리지 않고, 빈 폴더는 펼치기 전에 화살표가 사라진다.
#  11) Omit (v01.18) : 루트 아래 N 단계(2 이상)를 `...` 한 줄로 접어 생략한다 -
#               A/B/C/D/E 에서 Omit 2 면 A / ... / D / E. 늘 같은 고정 경로를 건너뛰고 본다.
#  12) 정션 (v01.19) : 디렉터리 정션은 폴더 아이콘과 글자를 **연한 빨강**으로 그린다.
#               툴팁에 가리키는 경로. 판별은 tree_scanner 가 노드에 적는다(junction/target).
#
# Framework 로 올리며 덧붙인 것 (2026-10-12, A00480 Maya 탭용 · 기본값은 전부 꺼져 있어 A00240 은 그대로):
#   - checkable_files=True : **파일 행에 체크박스**(폴더 · `...` 에는 없다). Shift 로 여러 행을 고른 뒤
#     체크 하나로 전부 체크/해제 - 공용 `JUN_mod_checkTree_qt_v01` 동작. 체크 상태는 **경로로 기억**해
#     Build · Refresh · 필터 · File Types 로 행이 다시 만들어져도 남고, Expand 창과도 공유한다.
#     `checked_paths()` 가 체크된 파일 절대경로 목록, `checksChanged(list)` 가 바뀔 때의 신호.
#   - default_types=("ma", "mb") : 처음 발견된 확장자 중 **체크해 둘 것**. 나머지는 보이되 꺼진다.
#     None 이면 지금처럼 전부 체크.
#   - 우클릭 메뉴 · 더블클릭은 공용 `Framework/qt/path_context.py` 로 (문구 · 실패 안내 동일).
#   - checkable_folders=True (2026-10-13, A00240 v01.23 Junction "Tree..." 용) : **폴더 행(루트 포함)에 체크박스**.
#     checkable_files 와 같은 기억·신호·다중 체크 규칙이고 둘을 함께 켤 수도 있다. `...` 생략 행은 체크 없음.
#   - zoom_key="툴/트리" (2026-11-23, A00240 v01.34 요청) : **글자 확대 / 축소** - 공용 `JUN_mod_viewZoom_qt_v01`
#     (A00110 View > Layers 와 같은 것). Ctrl + 휠 · Filter 줄 끝 `[-] 100% [+]`, 배율은 그 키로 기억. 메인 트리와
#     Expand 창 트리 모두. 글자 · 행 높이 · 들여쓰기 · 체크박스가 함께 커진다. None(기본) = 예전 그대로.

import os

from Framework.qt.qt import (
    Qt,
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QToolButton,
    QCheckBox,
    QSpinBox,
    QTreeWidget,
    QTreeWidgetItem,
    QMenu,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QMessageBox,
    QStyle,
    QTimer,
    QIcon,
    QPainter,
    QColor,
    QBrush,
    Signal,
)

from Framework.core import tree_scanner
from Framework.core.prefetcher import Prefetcher
from Framework.qt import path_context
from Framework.qt.MOD_checkTree_qt_v01 import JUN_mod_checkTree_qt_v01
from Framework.qt.MOD_viewZoom_qt_v01 import JUN_mod_viewZoom_qt_v01

# 선읽기 (v01.17) - 폴더 하나를 펼쳤을 때 미리 읽을 하위 폴더 수의 상한.
# 하위 폴더가 수만 개인 곳을 열어도 백그라운드가 그것만 붙들지 않게 한다(넘는 것은 펼칠 때 읽는다).
PREFETCH_MAX_PER_FOLDER = 2000
PREFETCH_TICK_MS = 50     # 결과를 모아 화면에 반영하는 주기

# 정션 표시색 (v01.19) - 연한 빨강. 아이콘은 이 색으로 물들이고 글자도 이 색이다.
JUNCTION_COLOR = "#f08a8a"

# Omit (v01.18) - 생략 단계의 최솟값(사용자 요청: 2 이상의 양의 정수) 과 `...` 항목 표시.
OMIT_MIN = 2
OMIT_LABEL = "..."
ROLE_OMIT = Qt.UserRole + 1   # `...` 항목 표식(경로 역할은 비워 둔다 - 열기/복사가 안 되게)


def _tinted_icon(icon, color, size=16):
    """icon 의 픽셀을 color 로 물들인 새 아이콘(모양·음영은 남는다)."""
    pixmap = icon.pixmap(size, size)
    if pixmap.isNull():
        return icon
    painter = QPainter(pixmap)
    painter.setCompositionMode(QPainter.CompositionMode_SourceAtop)
    tint = QColor(color)
    tint.setAlpha(190)
    painter.fillRect(pixmap.rect(), tint)
    painter.end()
    return QIcon(pixmap)


class _CheckableMenu(QMenu):
    """체크 가능한 항목을 토글해도 닫히지 않는 메뉴(여러 확장자 연속 선택용)."""

    def mouseReleaseEvent(self, event):
        action = self.activeAction()
        if action is not None and action.isEnabled() and action.isCheckable():
            action.trigger()
            return
        super().mouseReleaseEvent(event)


class _HintTreeWidget(QTreeWidget):
    """sizeHint 높이만 바꾼 QTreeWidget - 기본 192px 은 창을 처음 열 때(tabFit) 페이지를 길게 만든다.
    늘어나는 건 그대로라 창을 키우면 따라 커진다. hint_height=None 이면 QTreeWidget 그대로."""

    def __init__(self, hint_height=None, parent=None):
        super().__init__(parent)
        self._hint_height = hint_height

    def sizeHint(self):
        hint = super().sizeHint()
        if self._hint_height:
            hint.setHeight(int(self._hint_height))
        return hint


class JUN_mod_fileTree_qt_v01(QWidget):
    """폴더 트리 위젯 - A00240 Tree 탭 본체. 생성 후 `on_build()` 전까지는 빈 트리다.

    checkable_files   : 파일 행에 체크박스 (Shift 다중 체크, 경로로 기억). 기본 False.
    checkable_folders : 폴더 행(루트 포함)에 체크박스. 기본 False. 둘을 함께 켤 수도 있다.
                        (2026-10-13, A00240 Junction 의 "Tree..." 폴더 고르기용. `...` 생략 행은 없다.)
    default_types     : 처음 발견된 확장자 중 체크해 둘 것(점 없는 소문자 모음). None = 전부.
    tree_hint_height  : 트리의 sizeHint 높이(px). None = Qt 기본(192). 짧게 열고 싶은 툴이 준다 (2026-11-03, A00210 Maya 탭).
    zoom_key          : 글자 확대 / 축소를 켜고 배율을 기억할 키(예: "A00240_PathTool/tree"). None = 끔 (2026-11-23).
    zoom_default      : 처음 배율 (기본 1.0 = 지금 크기).
    """

    #: 체크 상태가 바뀌었다 - 지금 체크된 절대경로 목록 (checkable_files / checkable_folders 일 때만)
    checksChanged = Signal(list)

    def __init__(self, parent=None, checkable_files=False, default_types=None,
                 checkable_folders=False, tree_hint_height=None, zoom_key=None, zoom_default=1.0):
        super().__init__(parent)
        self._tree_hint_height = tree_hint_height
        self._zoom_key = zoom_key
        self._zoom_default = float(zoom_default)
        self.zoom = None          # 메인 트리의 JUN_mod_viewZoom_qt_v01 (zoom_key 가 있을 때)
        self._zooms = []          # 트리마다 붙인 viewZoom (Expand 창 포함, 참조 유지)
        self.zoom_controls = None # Filter 줄의 [-] 100% [+]

        self.checkable_files = bool(checkable_files)
        self.checkable_folders = bool(checkable_folders)
        self._checkable = self.checkable_files or self.checkable_folders
        self.default_types = (None if default_types is None
                              else {str(x).lstrip(".").lower() for x in default_types})
        self._checked = set()     # 체크된 경로 (행이 다시 만들어져도 남는다)
        self._check_behaviors = []  # 트리마다 붙인 JUN_mod_checkTree_qt_v01 (참조 유지)

        self._root_path = ""      # 마지막으로 빌드한 경로
        self._tree = None         # tree_scanner.build_tree() 결과(모든 파일 포함, 필터 전)
        self._index = {}          # 경로 -> 캐시 노드 (v01.16, _reindex)
        self._type_states = {}    # 확장자(점 없음) -> 체크 여부
        self._type_actions = {}   # 확장자 -> File Types 메뉴 QAction

        # 지금 살아 있는 트리 위젯들(메인 + Expand 창). 필터·접기 규칙을 함께 먹인다.
        self._trees = []
        # Shift 로 한꺼번에 펼치는 중에는 itemExpanded 가 다시 들어와도 무시한다.
        # (안 그러면 자식마다 같은 작업을 반복해 깊은 트리에서 폭발한다)
        self._bulk = False

        # v01.17 : 선읽기 - 스레드가 읽고, 타이머가 메인 스레드에서 모아 반영한다.
        self._prefetcher = Prefetcher()
        self._prefetch_timer = QTimer(self)
        self._prefetch_timer.setInterval(PREFETCH_TICK_MS)
        self._prefetch_timer.timeout.connect(self._on_prefetch_tick)
        self.destroyed.connect(lambda *_a, pf=self._prefetcher: pf.stop())

        # 폴더/파일 구분용 표준 아이콘(테마 무관). 1회 만들어 재사용한다.
        self._icon_dir = self.style().standardIcon(QStyle.SP_DirIcon)
        self._icon_file = self.style().standardIcon(QStyle.SP_FileIcon)
        # 정션용 - 폴더 아이콘을 연한 빨강으로 물들인 것 (v01.19)
        self._icon_junction = _tinted_icon(self._icon_dir, JUNCTION_COLOR)
        self._brush_junction = QBrush(QColor(JUNCTION_COLOR))

        self._build_ui()

    # ============================================================== build UI

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.addWidget(self._build_controls())

        self.tree = self._make_tree_widget()
        if self._tree_hint_height:
            self.tree._hint_height = self._tree_hint_height
        root.addWidget(self.tree, stretch=1)
        if self._zooms:
            self.zoom = self._zooms[0]
            self.zoom_controls = self.zoom.controls()
            self._flt_row.addWidget(self.zoom_controls)        # Filter 줄 끝 [-] 100% [+]

    def _build_controls(self):
        group = QGroupBox("Path Tree")
        layout = QVBoxLayout(group)

        # 경로 입력 + Browse
        path_row = QHBoxLayout()
        self.ipf_path = QLineEdit()
        self.ipf_path.setPlaceholderText("Folder path to show as a tree")
        self.ipf_path.returnPressed.connect(self.on_build)
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._on_browse)
        path_row.addWidget(QLabel("Path"))
        path_row.addWidget(self.ipf_path, stretch=1)
        path_row.addWidget(btn_browse)
        layout.addLayout(path_row)

        # 옵션 행: Depth / Show files / File Types / Build / Expand
        opt_row = QHBoxLayout()

        # v01.16 : Adaptive - 펼치는 폴더만 그때 한 겹씩 읽는다. 켜져 있으면 Depth 는 쓰지 않는다.
        self.chk_adaptive = QCheckBox("Adaptive")
        self.chk_adaptive.setChecked(True)
        self.chk_adaptive.setToolTip(
            "On  : read only the first level now, and each folder when you open it\n"
            "      (one level at a time). Big or deep folders open right away.\n"
            "      Folders on screen are read ahead in the background, so they open\n"
            "      without waiting and empty ones lose their arrow.\n"
            "Off : read everything down to Depth before showing the tree.")
        self.chk_adaptive.toggled.connect(self._on_adaptive_toggled)
        opt_row.addWidget(self.chk_adaptive)

        opt_row.addWidget(QLabel("Depth"))
        self.spn_depth = QSpinBox()
        self.spn_depth.setRange(0, 99)
        self.spn_depth.setValue(3)
        self.spn_depth.setSpecialValueText("All")   # 0 일 때 'All' 로 표시
        self.spn_depth.setToolTip(
            "How many levels deep to read and show (0 = All).\n"
            "Used only when Adaptive is off.")
        self.spn_depth.valueChanged.connect(self._on_depth_changed)
        self.spn_depth.setEnabled(False)              # Adaptive 기본 켜짐
        opt_row.addWidget(self.spn_depth)

        # 폴더만 볼지(해제), 파일까지 볼지(체크).
        self.chk_show_files = QCheckBox("Show files")
        self.chk_show_files.setChecked(True)
        self.chk_show_files.setToolTip("Off = folders only.")
        self.chk_show_files.toggled.connect(self._on_show_files_toggled)
        opt_row.addWidget(self.chk_show_files)

        # 발견된 확장자 중 표시할 것만 고르는 체크 드롭다운(파일 표시일 때만 의미).
        self.btn_file_types = QToolButton()
        self.btn_file_types.setText("File Types")
        self.btn_file_types.setToolTip(
            "Choose which file extensions to show (after Build).")
        self.btn_file_types.setPopupMode(QToolButton.InstantPopup)
        self._types_menu = _CheckableMenu(self.btn_file_types)
        self.btn_file_types.setMenu(self._types_menu)
        opt_row.addWidget(self.btn_file_types)

        opt_row.addStretch(1)

        btn_build = QPushButton("Build Tree")
        btn_build.clicked.connect(self.on_build)
        opt_row.addWidget(btn_build)

        self.btn_expand = QPushButton("Expand")
        self.btn_expand.setToolTip("Open the tree in a larger window")
        self.btn_expand.clicked.connect(self.on_expand)
        opt_row.addWidget(self.btn_expand)

        layout.addLayout(opt_row)

        # 갱신 행: 디스크를 다시 읽어 바뀐 것만 반영한다(펼침·선택은 유지).
        ref_row = QHBoxLayout()

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setToolTip(
            "Read the folders again and update the tree.\n"
            "What is open stays open - only what actually changed on disk moves.")
        self.btn_refresh.clicked.connect(self.on_refresh)
        ref_row.addWidget(self.btn_refresh)

        self.chk_ref_selected = QCheckBox("Selected")
        # 기본으로 켜 둔다 - Refresh 는 대개 "지금 보고 있는 폴더" 를 다시 읽으려고 누른다.
        # 트리 전체를 다시 읽고 싶을 때만 끄면 된다.
        self.chk_ref_selected.setChecked(True)
        self.chk_ref_selected.setToolTip(
            "Refresh only the folder(s) selected in the tree (a selected file means "
            "its folder).\nOff = the whole tree from the root path.")
        ref_row.addWidget(self.chk_ref_selected)

        self.chk_ref_recursive = QCheckBox("Recursive")
        self.chk_ref_recursive.setToolTip(
            "Also refresh everything below the folder(s) being refreshed.\n"
            "Off = that folder's own contents only (what is already known deeper "
            "is kept).")
        ref_row.addWidget(self.chk_ref_recursive)

        ref_row.addStretch(1)

        # v01.18 : Omit - 루트 아래 N 단계를 `...` 한 줄로 접는다(늘 같은 고정 경로를 건너뛴다).
        self.chk_omit = QCheckBox("Omit")
        self.chk_omit.setToolTip(
            "Skip the first N levels under the root and show them as one '...' row.\n"
            "A/B/C/D/E with Omit 2 shows  A / ... / D / E.\n"
            "Branches that end inside the skipped levels are not shown.")
        self.chk_omit.toggled.connect(self._on_omit_toggled)
        ref_row.addWidget(self.chk_omit)

        self.spn_omit = QSpinBox()
        self.spn_omit.setRange(OMIT_MIN, 99)
        self.spn_omit.setValue(OMIT_MIN)
        self.spn_omit.setToolTip("How many levels under the root to skip (2 or more).")
        self.spn_omit.valueChanged.connect(self._on_omit_changed)
        self.spn_omit.setEnabled(False)               # Omit 기본 꺼짐
        ref_row.addWidget(self.spn_omit)

        layout.addLayout(ref_row)

        # 필터 행: 경로/파일 이름으로 찾기
        flt_row = QHBoxLayout()
        flt_row.addWidget(QLabel("Filter"))
        self.ipf_filter = QLineEdit()
        self.ipf_filter.setPlaceholderText("Find by name or path (space = AND)")
        self.ipf_filter.setToolTip(
            "Type part of a file/folder name, or part of the path.\n"
            "Several words separated by spaces must all match (AND).\n"
            "Matches stay visible with their parent folders, opened down to the hit.\n"
            "With Adaptive on, only folders opened so far are searched.")
        self.ipf_filter.textChanged.connect(self._on_filter_changed)
        flt_row.addWidget(self.ipf_filter, stretch=1)

        btn_clear = QPushButton("Clear")
        btn_clear.setToolTip("Clear the filter and fold the tree back.")
        btn_clear.clicked.connect(self.ipf_filter.clear)
        flt_row.addWidget(btn_clear)

        self.lbl_filter_count = QLabel("")
        flt_row.addWidget(self.lbl_filter_count)
        self._flt_row = flt_row                 # 확대 / 축소 버튼 자리 (2026-11-23)

        layout.addLayout(flt_row)
        return group

    def _make_tree_widget(self):
        """우클릭 Reveal 컨텍스트 메뉴가 붙은 QTreeWidget 을 만든다(메인/Expand 공용)."""
        tree = _HintTreeWidget()
        tree.setHeaderLabels(["Name"])
        # 우클릭 Reveal / Copy file path + 더블클릭 = Reveal (v01.16) - 공용 헬퍼.
        # Qt 기본인 "더블클릭으로 펼치기/접기" 는 헬퍼가 끈다 - 열 때마다 트리까지 같이 펼쳐졌다 접힌다
        # (Adaptive 면 펼치기가 디스크 읽기까지 부른다). 펼치기는 화살표 · 키보드(←/→) 로 한다.
        # `...` 은 경로가 비어 있어 메뉴도 더블클릭도 무시된다 (v01.18).
        path_context.attach_path_context(
            tree, lambda item: item.data(0, Qt.UserRole) or "", title="Tree")
        tip = ("Double-click: open in File Explorer.\n"
               "Click the arrow to open a folder (Shift = everything below).")
        if self._checkable:
            what = ("files and folders" if self.checkable_files and self.checkable_folders
                    else "folders" if self.checkable_folders else "files")
            tip += ("\nCheck {0} to pick them. Select several rows (Shift / Ctrl) and\n"
                    "click one check box to check or uncheck them all.".format(what))
            behavior = JUN_mod_checkTree_qt_v01(tree)
            behavior.checksChanged.connect(self._on_items_checked)
            self._check_behaviors.append(behavior)
        if self._zoom_key:
            # 글자 확대 / 축소 (2026-11-23) - 메인 · Expand 창이 같은 키라 Expand 창도 지금 배율로 열린다
            self._zooms.append(JUN_mod_viewZoom_qt_v01(tree, key=self._zoom_key, default=self._zoom_default))
            tip += "\nCtrl + Mouse Wheel: bigger / smaller text."
        tree.setToolTip(tip)
        # Shift 를 누른 채 펼치면/접으면 그 아래 전부에 같은 것을 적용한다.
        tree.itemExpanded.connect(self._on_item_expanded)
        tree.itemCollapsed.connect(self._on_item_collapsed)
        self._trees.append(tree)
        return tree

    # =============================================== 펼치기 규칙 (Shift 재귀)

    def _shift_held(self):
        return bool(QApplication.keyboardModifiers() & Qt.ShiftModifier)

    def _on_item_expanded(self, item):
        # Adaptive : 아직 읽지 않은 폴더면 지금 그 폴더 한 겹만 읽는다 (v01.16).
        # (_bulk 중에는 _set_expanded_deep 이 직접 읽으므로 여기서 하지 않는다)
        if self._adaptive() and not self._bulk:
            if self._load_item(item):
                self._after_load()
            # 이제 보이게 된 하위 폴더들을 미리 읽어 둔다 (v01.17)
            self._prefetch_children(self._node(item.data(0, Qt.UserRole)))
        if self._shift_held():
            self._set_expanded_deep(item, True)

    def _on_item_collapsed(self, item):
        if self._shift_held():
            self._set_expanded_deep(item, False)

    def _set_expanded_deep(self, item, expanded):
        """item 아래 **전부**를 펼치거나 접는다.

        ★ 재귀를 쓰지 않는다 - 경로는 수십 단계로 깊어질 수 있고, 더 중요하게는
        `setExpanded` 가 `itemExpanded` 를 **다시 쏘기** 때문이다. Shift 는 여전히
        눌려 있으므로 핸들러가 또 불려 같은 일을 반복한다. `_bulk` 로 한 번만 돌게 막고,
        명시적 스택으로 훑는다.

        접을 때 자손까지 접어 두는 것이 이 규칙의 핵심이다 - 그래야 **다시 그냥 펼쳤을 때
        한 단계만** 열린다(Qt 는 접어도 자식의 펼침 상태를 기억한다).
        """
        if self._bulk:
            return

        self._bulk = True
        loaded_any = False
        try:
            stack = [item]
            while stack:
                node = stack.pop()
                # Adaptive : 펼치는 쪽이면 아직 안 읽은 폴더를 먼저 읽어야 자식이 생긴다 (v01.16).
                # Shift 펼치기는 "아래 전부" 라는 명시적 요청이라 그만큼 읽는다.
                if expanded and self._adaptive():
                    loaded_any = self._load_item(node) or loaded_any
                node.setExpanded(expanded)
                for i in range(node.childCount()):
                    stack.append(node.child(i))
        finally:
            self._bulk = False
        if loaded_any:
            self._after_load()

    def _fold_to_default(self, tree):
        """기본 상태로 접는다 - **루트만 펼치고 그 아래는 전부 접는다.**

        예전에는 `expandAll()` 이라 최하위까지 전부 열린 채로 나왔다. 루트(입력한 경로)만
        열어 두는 것은 빌드 직후 한 줄만 보이는 것을 막기 위해서다 - 루트 아래의 폴더는
        하나도 펼쳐져 있지 않다. Depth 를 바꾸면 다시 빌드되므로 그때도 이 상태로 돌아온다.
        """
        tree.collapseAll()
        root = tree.topLevelItem(0)
        if root is not None:
            self._set_expanded_deep(root, False)
            root.setExpanded(True)
            self._expand_omit_row(root)

    # ============================================================== actions

    def _on_browse(self):
        start = self.ipf_path.text().strip() or os.path.expanduser("~")
        path = QFileDialog.getExistingDirectory(self, "Select Folder", start)
        if path:
            self.ipf_path.setText(path)
            self.on_build()

    def on_build(self):
        """입력 경로를 (모든 파일 포함) 스캔해 캐시하고, File Types 메뉴를 갱신 후 그린다."""
        path = self.ipf_path.text().strip()
        if not path or not os.path.isdir(path):
            QMessageBox.warning(self, "Tree", "Select a valid folder path.")
            return

        self._root_path = os.path.abspath(path)
        self._prefetcher.reset()                  # 이전 트리의 선읽기는 버린다 (v01.17)
        # 확장자 필터는 뷰 단계에서 적용하므로 스캔은 항상 전체 파일을 담는다.
        if self._adaptive():
            # v01.16 : 루트 바로 아래 한 겹만. 나머지는 펼칠 때 읽는다.
            self._tree = tree_scanner.build_tree_lazy(self._root_path)
        else:
            self._tree = tree_scanner.build_tree(
                self._root_path, max_depth=self.spn_depth.value())
        self._reindex()
        self._rebuild_type_menu(sorted(tree_scanner.collect_extensions(self._tree)))
        self._fill_tree(self.tree)
        if self._adaptive():
            self._prefetch_children(self._tree)

    def _on_depth_changed(self, _value):
        # 깊이는 스캔에 영향 → 이미 빌드한 경로가 있으면 다시 빌드한다(Adaptive 면 Depth 는 안 쓴다).
        if self._root_path and not self._adaptive():
            self.on_build()

    # ------------------------------------------------- Adaptive (v01.16)

    def _adaptive(self):
        return self.chk_adaptive.isChecked()

    def _on_adaptive_toggled(self, checked):
        self.spn_depth.setEnabled(not checked)
        # 읽는 방식이 바뀌므로 다시 빌드한다(지연 캐시 <-> Depth 캐시는 섞지 않는다).
        if self._root_path:
            self.on_build()

    # ------------------------------------------------- Omit (v01.18)

    def _omit_levels(self):
        """생략할 단계 수. 꺼져 있으면 0."""
        return self.spn_omit.value() if self.chk_omit.isChecked() else 0

    def _on_omit_toggled(self, checked):
        self.spn_omit.setEnabled(checked)
        self._on_omit_changed(self.spn_omit.value())

    def _on_omit_changed(self, _value):
        # 캐시는 그대로, 보이는 모양만 바뀐다 - 다시 그린다(Show files 토글과 같은 길).
        if self._tree is None:
            return
        self._fill_tree(self.tree)
        if self._adaptive():
            self._prefetch_children(self._tree)

    def _is_omit_item(self, item):
        return bool(item.data(0, ROLE_OMIT))

    def _item_key(self, item):
        """펼침·선택 상태를 적어 둘 때 쓰는 열쇠 - 경로. `...` 항목은 경로가 없어 OMIT_LABEL."""
        path = item.data(0, Qt.UserRole)
        if path:
            return path
        return OMIT_LABEL if self._is_omit_item(item) else None

    def _expand_omit_row(self, root):
        """`...` 줄은 펼쳐 둔다 - 접히면 루트와 `...` 만 남아 아무것도 안 보인다."""
        for i in range(root.childCount()):
            child = root.child(i)
            if self._is_omit_item(child):
                child.setExpanded(True)

    def _ensure_omit_loaded(self):
        """Omit 이 켜져 있으면(Adaptive) 루트 아래 생략 단계까지의 폴더를 **지금** 읽는다.

        생략한 단계는 화면에 없어 펼칠 수 없으니, 그 아래를 보이려면 여기서 읽어야 한다.
        항목을 만들기 **전에** 부른다 - 새 확장자를 File Types 에 먼저 넣기 위해(_load_item 과 같은
        이유). 이미 읽은 폴더는 다시 읽지 않는다.
        """
        omit = self._omit_levels()
        if not omit or self._tree is None or not self._adaptive():
            return
        new_exts = set()
        level = [self._tree]
        for _ in range(omit + 1):               # 0(루트) ~ omit 단계의 폴더 - 그 자식이 omit+1 단계
            nxt = []
            for node in level:
                if not node["is_dir"]:
                    continue
                if not node.get("loaded", True):
                    node["children"] = tree_scanner.scan_children(node["path"])
                    node["loaded"] = True
                    for child in node["children"]:
                        self._index[child["path"]] = child
                        if not child["is_dir"]:
                            new_exts.add(child["ext"])
                nxt.extend(node["children"])
            level = nxt
        new_exts -= set(self._type_states)
        if new_exts:
            self._rebuild_type_menu(sorted(set(self._type_states) | new_exts))

    def _nodes_at_depth(self, depth):
        """루트에서 정확히 depth 단계 아래의 노드들(폴더·파일, 부모 순서대로). 읽지는 않는다."""
        level = [self._tree]
        for _ in range(depth):
            level = [c for n in level if n["is_dir"] for c in n["children"]]
        return level

    def _reindex(self):
        """경로 -> 캐시 노드 색인을 다시 만든다 (v01.16).

        Adaptive 는 폴더를 펼칠 때마다 노드를 찾는데, 매번 캐시를 처음부터 훑으면 Shift 로
        한꺼번에 펼칠 때 폴더 수의 **제곱**으로 느려진다(실측: 폴더 6천 개에 16 초).
        """
        self._index = {}
        if self._tree is None:
            return
        stack = [self._tree]
        while stack:
            node = stack.pop()
            self._index[node["path"]] = node
            stack.extend(node["children"])

    def _node(self, path):
        """경로의 캐시 노드(없으면 None) - 색인으로 바로 찾는다."""
        if not path:
            return None
        return self._index.get(path)

    def _load_item(self, item):
        """item(폴더) 을 펼칠 준비 - 아직 안 읽었으면 **그 폴더 한 겹만** 읽고, 이 항목에 자식을 단다.

        반환: 디스크에서 새로 읽었으면 True (File Types · 필터를 다시 맞출 신호).

        자식은 **이 항목(이 트리)에만** 단다. 메인 트리와 Expand 창은 같은 캐시를 쓰므로,
        다른 창에서 이미 읽은 폴더면 디스크는 다시 읽지 않고 캐시에서 이 항목만 채운다.
        (모든 트리를 매번 훑어 같은 경로의 항목을 찾으면 그것도 제곱으로 느려진다.)
        """
        if self._tree is None or item is None:
            return False
        node = self._node(item.data(0, Qt.UserRole))
        if node is None or not node["is_dir"]:
            return False

        newly = False
        if not node.get("loaded", True):
            node["children"] = tree_scanner.scan_children(node["path"])
            node["loaded"] = True
            for child in node["children"]:
                self._index[child["path"]] = child
            newly = True
            # 새 확장자는 항목을 만들기 **전에** File Types 에 넣는다 - 일부만 체크한 상태에서
            # 나중에 넣으면 메뉴엔 켜짐으로 들어오는데 이 폴더의 그 파일은 숨겨진 채로 남는다.
            new_exts = {c["ext"] for c in node["children"]
                        if not c["is_dir"]} - set(self._type_states)
            if new_exts:
                self._rebuild_type_menu(sorted(set(self._type_states) | new_exts))

        if newly or (item.childCount() == 0 and node["children"]):
            fresh = self._make_item(node, self.chk_show_files.isChecked(), self._checked_exts())
            item.takeChildren()
            item.addChildren(fresh.takeChildren())
            item.setChildIndicatorPolicy(fresh.childIndicatorPolicy())
        return newly

    def _after_load(self):
        """새로 읽은 폴더가 생긴 뒤: 이름 필터를 다시 건다(새 항목도 걸러지게).

        File Types 는 _load_item 이 폴더마다 바로 더한다 - 여기서 캐시 전체를 다시 훑으면
        Shift 로 한꺼번에 펼칠 때 폴더 수만큼 반복된다.
        """
        for tree in list(self._trees):
            self._apply_filter(tree, fold=False)

    # ------------------------------------------------- 선읽기 (v01.17)

    def _prefetch_children(self, node):
        """node 바로 아래의 **안 읽은 폴더**들을 백그라운드에서 한 겹씩 읽도록 요청한다.

        한 단계 앞만 읽는다 - 미리 읽은 폴더의 하위까지 또 읽으면 결국 트리 전체를 읽는다.
        (그 하위는 그 폴더를 펼칠 때 요청된다.)
        """
        if node is None or not node.get("loaded"):
            return
        children = node["children"]
        # Omit : 루트 바로 아래는 화면에 없다 - `...` 밑에 보이는 노드들을 미리 읽는다 (v01.18)
        omit = self._omit_levels() if node is self._tree else 0
        if omit:
            children = self._nodes_at_depth(omit + 1)
        paths = [c["path"] for c in children if c["is_dir"] and not c.get("loaded")]
        if not paths:
            return
        self._prefetcher.request(paths[:PREFETCH_MAX_PER_FOLDER])
        if not self._prefetch_timer.isActive():
            self._prefetch_timer.start()

    def _on_prefetch_tick(self):
        """백그라운드에서 읽힌 폴더들을 캐시와 트리에 **한꺼번에** 반영한다(메인 스레드).

        - 그새 펼쳐서 이미 읽은 폴더는 버린다(펼칠 때 동기로 읽은 쪽이 이긴다).
        - 항목에 자식을 바로 달아 둔다 - 그래야 화살표가 **실제 자식 수**를 따른다
          (빈 폴더 · 다 걸러지는 폴더는 화살표가 사라진다). 접혀 있으므로 보이지는 않는다.
        - 결과마다가 아니라 틱마다 한 번만 트리를 훑는다 - 수천 개가 오면 매번 훑기는 제곱이다.
        """
        if not self._prefetcher.busy():
            self._prefetch_timer.stop()
        results = self._prefetcher.take_results()
        if not results or self._tree is None or not self._adaptive():
            return

        changed = []
        found_exts = set()
        for path, children in results:
            node = self._index.get(path)
            if node is None or node.get("loaded", True):
                continue
            node["children"] = children
            node["loaded"] = True
            for child in children:
                self._index[child["path"]] = child
                if not child["is_dir"]:
                    found_exts.add(child["ext"])
            changed.append(node)
        if not changed:
            return

        # 새 확장자는 항목을 만들기 전에 (_load_item 과 같은 이유)
        new_exts = found_exts - set(self._type_states)
        if new_exts:
            self._rebuild_type_menu(sorted(set(self._type_states) | new_exts))

        show_files = self.chk_show_files.isChecked()
        exts = self._checked_exts()
        filtering = bool(self._filter_tokens())
        for tree in list(self._trees):
            items = self._item_map(tree)
            for node in changed:
                item = items.get(node["path"])
                if item is None or item.childCount():
                    continue
                fresh = self._make_item(node, show_files, exts)
                item.addChildren(fresh.takeChildren())
                item.setChildIndicatorPolicy(fresh.childIndicatorPolicy())
            if filtering:
                self._apply_filter(tree, fold=False)   # 새 항목도 걸러지게

    def _item_map(self, tree):
        """tree 의 경로 -> 항목 사전(한 번 훑어서 만든다)."""
        out = {}
        root = tree.topLevelItem(0)
        if root is None:
            return out
        stack = [root]
        while stack:
            item = stack.pop()
            path = item.data(0, Qt.UserRole)
            if path:
                out[path] = item
            for i in range(item.childCount()):
                stack.append(item.child(i))
        return out

    def _on_show_files_toggled(self, checked):
        # 파일을 안 보이면 File Types 선택은 의미가 없으므로 비활성화.
        self.btn_file_types.setEnabled(checked)
        self._fill_tree(self.tree)

    # ------------------------------------------------- File Types 확장자 필터

    def _rebuild_type_menu(self, exts):
        """발견된 확장자들로 File Types 메뉴를 다시 만든다(이전 선택은 이름 기준 보존)."""
        # 처음 보는 확장자의 기본값 - default_types 가 있으면 그 안의 것만 켠다.
        self._type_states = {
            x: self._type_states.get(
                x, True if self.default_types is None else (x in self.default_types))
            for x in exts}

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
                lambda checked, ex=x: self._on_type_toggled(ex, checked))
            self._type_actions[x] = act

        self._sync_all_types_action()
        self._update_types_button_text()
        self.btn_file_types.setEnabled(self.chk_show_files.isChecked())

    def _on_type_toggled(self, ext, checked):
        self._type_states[ext] = checked
        self._sync_all_types_action()
        self._update_types_button_text()
        self._fill_tree(self.tree)

    def _on_all_types_toggled(self, checked):
        for ext, act in self._type_actions.items():
            act.setChecked(checked)
            self._type_states[ext] = checked
        self._update_types_button_text()
        self._fill_tree(self.tree)

    def _sync_all_types_action(self):
        all_on = all(self._type_states.values()) if self._type_states else True
        self.act_all_types.setChecked(all_on)

    def _update_types_button_text(self):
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

    def _checked_exts(self):
        """표시할 확장자 집합. 전부 체크(또는 메뉴 비어있음)면 None(=필터 없음)."""
        if not self._type_actions:
            return None
        checked = {x for x, on in self._type_states.items() if on}
        if len(checked) == len(self._type_actions):
            return None
        return checked

    # ------------------------------------------------------- tree rendering

    def _fill_tree(self, tree):
        """캐시된 트리에 현재 필터(Show files / File Types)를 적용해 위젯을 채운다."""
        tree.clear()
        if self._tree is None:
            return

        self._ensure_omit_loaded()              # 확장자 메뉴보다 먼저 (v01.18)
        show_files = self.chk_show_files.isChecked()
        exts = self._checked_exts()

        root_item = self._make_item(self._tree, show_files, exts)
        tree.addTopLevelItem(root_item)

        # 기본은 접힌 상태. 필터가 걸려 있으면 그 규칙이 다시 펼쳐 준다.
        self._fold_to_default(tree)
        self._apply_filter(tree)

    def _make_item(self, node, show_files, exts):
        """node(폴더 가정)와 그 자식을 필터에 맞춰 QTreeWidgetItem 트리로 만든다."""
        item = QTreeWidgetItem([node["name"]])
        item.setData(0, Qt.UserRole, node["path"])
        item.setIcon(0, self._icon_dir)
        if self.checkable_folders:
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(0, Qt.Checked if node["path"] in self._checked else Qt.Unchecked)
        elif self.checkable_files:
            # 폴더는 고를 대상이 아니다 - 기본 플래그의 ItemIsUserCheckable 을 벗긴다(체크박스 없음).
            item.setFlags(item.flags() & ~Qt.ItemIsUserCheckable)
        if node.get("junction"):
            self._paint_junction(item, node)
        # Adaptive : 아직 안 읽은 폴더는 자식이 없어도 펼침 화살표를 단다(눌러야 읽는다) (v01.16).
        if self._adaptive() and not node.get("loaded", True):
            item.setChildIndicatorPolicy(QTreeWidgetItem.ShowIndicator)

        # v01.18 : 루트에 Omit 이 걸려 있으면 아래 N 단계를 `...` 한 줄로 접는다.
        omit = self._omit_levels() if node is self._tree else 0
        if omit:
            self._add_omitted_children(item, omit, show_files, exts)
        else:
            self._add_child_items(item, node["children"], show_files, exts)
        return item

    def _add_child_items(self, item, children, show_files, exts):
        """children(노드들)을 필터에 맞춰 item 의 자식 항목으로 단다(폴더는 재귀)."""
        for child in children:
            if child["is_dir"]:
                item.addChild(self._make_item(child, show_files, exts))
            else:
                if not show_files:
                    continue
                if exts is not None and child.get("ext", "") not in exts:
                    continue
                leaf = QTreeWidgetItem([child["name"]])
                leaf.setData(0, Qt.UserRole, child["path"])
                leaf.setIcon(0, self._icon_file)
                if self.checkable_files:
                    leaf.setFlags(leaf.flags() | Qt.ItemIsUserCheckable)
                    leaf.setCheckState(0, Qt.Checked if child["path"] in self._checked
                                       else Qt.Unchecked)
                elif self.checkable_folders:
                    # 폴더만 고르는 트리 - 파일 행엔 체크박스를 두지 않는다.
                    leaf.setFlags(leaf.flags() & ~Qt.ItemIsUserCheckable)
                item.addChild(leaf)

    def _add_omitted_children(self, root_item, omit, show_files, exts):
        """루트 항목 아래에 `...` 한 줄을 달고, 그 밑에 루트에서 omit+1 단계의 노드들을 단다 (v01.18).

        - 가지가 여럿이어도 `...` 은 **하나**다 - 생략한 단계의 모든 가지에서 모은다. 어느 가지에서
          왔는지는 항목 툴팁(루트 기준 상대 경로)으로 보인다.
        - 생략한 단계보다 얕게 끝나는 가지(와 중간 단계의 파일)는 보이지 않는다 - 그 단계가 통째로
          생략되므로.
        - `...` 은 경로가 없다 - 더블클릭/우클릭 열기·복사는 되지 않고, 펼침 상태는 OMIT_LABEL 로 적는다.
        """
        if not self._tree["children"]:
            return                              # 루트가 비어 있으면 `...` 도 없다
        ell = QTreeWidgetItem([OMIT_LABEL])
        ell.setData(0, Qt.UserRole, "")
        ell.setData(0, ROLE_OMIT, True)
        if self._checkable:
            ell.setFlags(ell.flags() & ~Qt.ItemIsUserCheckable)   # `...` 은 경로가 없다 - 체크 없음
        ell.setToolTip(0, "{0} level(s) under the root are omitted.".format(omit))
        root_item.addChild(ell)

        self._add_child_items(ell, self._nodes_at_depth(omit + 1), show_files, exts)
        for i in range(ell.childCount()):
            child = ell.child(i)
            rel = os.path.relpath(child.data(0, Qt.UserRole), self._root_path)
            tip = rel.replace("\\", "/")
            if child.toolTip(0):                 # 정션 툴팁은 뒤에 붙인다 (v01.19)
                tip += "\n" + child.toolTip(0)
            child.setToolTip(0, tip)

    def _paint_junction(self, item, node):
        """정션 항목 - 아이콘·글자를 연한 빨강으로, 툴팁에 가리키는 경로 (v01.19)."""
        item.setIcon(0, self._icon_junction)
        item.setForeground(0, self._brush_junction)
        target = node.get("target") or ""
        item.setToolTip(0, "Junction -> {0}".format(target) if target else "Junction")

    # ============================================================== Refresh

    def on_refresh(self):
        """디스크를 다시 읽어 트리를 갱신한다. **펼침·선택·스크롤은 그대로 둔다.**

        갱신 범위는 체크박스 둘이 정한다.

          Selected  : 트리에서 고른 폴더만(파일을 골랐으면 그 폴더). 끄면 루트 전체.
          Recursive : 그 폴더 **아래 전부**. 끄면 그 폴더의 **바로 아래 한 겹**만 —
                      이때 더 깊은 곳은 **이미 알고 있는 것을 그대로 둔다**(다시 읽지 않는다).

        ★ 이 기능의 핵심은 "다시 그리지 않는 것" 이 아니라 **"상태를 잃지 않는 것"** 이다.
        항목을 지웠다 새로 만들면 `QTreeWidgetItem` 객체가 바뀌어 펼침 상태가 날아간다.
        그래서 **경로로 상태를 적어 두고 다시 입힌다** - 객체가 바뀌어도 열려 있던 경로는
        그대로 열린 채로 남는다(없어진 경로는 자연히 빠진다).
        """
        if self._tree is None:
            QMessageBox.information(self, "Tree", "Build the tree first.")
            return

        recursive = self.chk_ref_recursive.isChecked()
        nodes = self._refresh_target_nodes()
        if nodes is None:
            return

        for node in nodes:
            self._rescan_node(node, recursive)
        self._reindex()                         # 새로 생기고 없어진 경로를 색인에 반영
        # 새로 생긴 확장자도 File Types 에 (v01.16 - 예전에는 Refresh 뒤에도 메뉴가 그대로였다)
        self._rebuild_type_menu(sorted(tree_scanner.collect_extensions(self._tree)))

        # Omit : 생략된 단계(루트 ~ N 단계) 를 갱신했으면 `...` 아래가 바뀐다. 그 항목들은 화면에
        # 없으므로 루트의 자식(`...` 포함)을 통째로 다시 만든다 (v01.18).
        omit = self._omit_levels()
        if omit and any(self._rel_depth(n["path"]) <= omit for n in nodes):
            view_nodes = [self._tree]
        else:
            view_nodes = nodes

        for tree in list(self._trees):
            state = self._capture_view_state(tree)
            for node in view_nodes:
                self._rebuild_children(tree, node)
            self._restore_view_state(tree, state)
            self._apply_filter(tree, fold=False)

        # 갱신으로 새로 생긴(안 읽은) 폴더도 미리 읽는다 (v01.17)
        if self._adaptive():
            for node in nodes:
                self._prefetch_children(node)

    def _refresh_target_nodes(self):
        """갱신할 캐시 노드 목록. 고를 수 없으면 안내하고 None."""
        if not self.chk_ref_selected.isChecked():
            return [self._tree]

        paths = []
        for item in self.tree.selectedItems():
            path = item.data(0, Qt.UserRole)
            if not path:
                continue
            node = self._node(path)
            # 파일을 골랐으면 그 파일이 든 폴더를 갱신한다.
            # (경로로 찾는다 - Omit 이면 부모 항목이 `...` 이라 항목에는 폴더가 없다, v01.18)
            if node is not None and not node["is_dir"]:
                node = self._node(os.path.dirname(node["path"]))
            if node is not None and node["is_dir"] and node["path"] not in paths:
                paths.append(node["path"])

        if not paths:
            QMessageBox.information(
                self, "Tree",
                "Select a folder in the tree first, or uncheck 'Selected'.")
            return None

        # 이미 다른 대상의 안쪽이면 뺀다 - 같은 곳을 두 번 읽지 않는다.
        roots = [p for p in paths
                 if not any(p != q and p.startswith(q + os.sep) for q in paths)]
        return [self._node(p) for p in roots]

    def _find_node(self, node, path):
        """캐시 트리에서 path 인 노드를 찾는다(없으면 None). 재귀 대신 스택."""
        if not path:
            return None
        stack = [node]
        while stack:
            cur = stack.pop()
            if cur["path"] == path:
                return cur
            stack.extend(cur["children"])
        return None

    def _rel_depth(self, path):
        """루트에서 몇 단계 아래인가(루트 자신 = 0)."""
        rel = os.path.relpath(path, self._root_path)
        if rel in (".", ""):
            return 0
        return len(rel.replace("\\", "/").split("/"))

    def _rescan_node(self, node, recursive):
        """node 의 자식을 디스크에서 다시 읽어 캐시에 반영한다.

        Depth 설정을 넘어서까지 읽지 않는다 - 화면에 안 보이는 것을 캐시에만 쌓아 두면
        Depth 를 줄였다 늘렸을 때 결과가 달라진다.

        Adaptive(v01.16)면 Depth 대신 **이미 읽어 둔 곳까지만** 다시 읽는다 - _rescan_lazy.
        """
        if self._adaptive():
            self._rescan_lazy(node, recursive)
            return

        limit = self.spn_depth.value()          # 0 = All
        rel = self._rel_depth(node["path"])

        if limit and rel >= limit:
            node["children"] = []               # Depth 상 더 보여 줄 것이 없다
            return

        if recursive:
            max_depth = 0 if limit == 0 else (limit - rel)
        else:
            max_depth = 1

        fresh = tree_scanner.build_tree(node["path"], max_depth=max_depth)
        self._merge_children(node, fresh, recursive)

    def _rescan_lazy(self, node, recursive):
        """Adaptive 캐시의 Refresh (v01.16) - node 한 겹을 다시 읽고 합친다.

        - 이미 알던 폴더는 노드를 그대로 둔다(읽어 둔 하위 · 열림 상태 유지).
        - Recursive 면 **읽어 둔(loaded) 하위 폴더만** 같은 방식으로 다시 읽는다 -
          한 번도 연 적 없는 폴더까지 새로 읽지는 않는다(그건 펼칠 때 읽는다).
        - 새로 생긴 폴더는 loaded=False 로 들어와 펼칠 때 읽힌다.
        """
        if not node.get("loaded"):
            return                              # 연 적 없는 폴더 - 펼칠 때 읽는다
        known = {c["path"]: c for c in node["children"]}
        merged = []
        for child in tree_scanner.scan_children(node["path"]):
            old = known.get(child["path"])
            if old is not None and child["is_dir"] and old["is_dir"]:
                old["name"] = child["name"]
                if recursive:
                    self._rescan_lazy(old, True)
                merged.append(old)
            else:
                merged.append(child)
        node["children"] = merged

    def _merge_children(self, old_node, fresh_node, recursive):
        """새로 읽은 자식 목록을 캐시에 합친다.

        ★ Recursive 가 꺼져 있으면 **이미 알고 있는 하위는 그대로 둔다.** 한 겹만 읽었으므로
        그 결과로 덮어쓰면 밑에 있던 것이 통째로 사라져 **열어 두었던 폴더가 비어 보인다.**
        """
        known = {c["path"]: c for c in old_node["children"]}
        merged = []

        for child in fresh_node["children"]:
            old = known.get(child["path"])
            if old is not None and child["is_dir"] and not recursive:
                old["name"] = child["name"]
                merged.append(old)              # 하위는 캐시 유지
            else:
                merged.append(child)            # 새로 생긴 것 · 파일 · 재귀 결과

        old_node["children"] = merged

    # ---- 위젯 반영 (상태 보존)

    def _find_item(self, tree, path):
        root = tree.topLevelItem(0)
        if root is None:
            return None
        stack = [root]
        while stack:
            item = stack.pop()
            if item.data(0, Qt.UserRole) == path:
                return item
            for i in range(item.childCount()):
                stack.append(item.child(i))
        return None

    def _rebuild_children(self, tree, node):
        """node 에 해당하는 항목의 **자식만** 다시 만든다(항목 자신은 그대로)."""
        item = self._find_item(tree, node["path"])
        if item is None:
            return

        if node is self._tree:
            self._ensure_omit_loaded()          # 확장자 메뉴보다 먼저 (v01.18)
        show_files = self.chk_show_files.isChecked()
        exts = self._checked_exts()

        # 새 자식들을 임시 항목에 만들고 통째로 옮긴다.
        fresh = self._make_item(node, show_files, exts)
        item.takeChildren()
        item.addChildren(fresh.takeChildren())
        # 화살표도 새 상태로 - 읽고 나서 비어 있으면 화살표가 사라진다 (v01.16)
        item.setChildIndicatorPolicy(fresh.childIndicatorPolicy())

    def _capture_view_state(self, tree):
        """펼친 경로 · 고른 경로 · 스크롤 위치를 적어 둔다."""
        expanded, selected = set(), set()
        root = tree.topLevelItem(0)
        if root is not None:
            stack = [root]
            while stack:
                item = stack.pop()
                path = self._item_key(item)      # `...` 도 적는다 (v01.18)
                if path:
                    if item.isExpanded():
                        expanded.add(path)
                    if item.isSelected():
                        selected.add(path)
                for i in range(item.childCount()):
                    stack.append(item.child(i))
        return (expanded, selected, tree.verticalScrollBar().value())

    def _restore_view_state(self, tree, state):
        """적어 둔 상태를 다시 입힌다. 사라진 경로는 자연히 빠진다."""
        expanded, selected, scroll = state
        root = tree.topLevelItem(0)
        if root is None:
            return

        self._bulk = True                        # Shift 규칙이 끼어들지 않게
        try:
            stack = [root]
            while stack:
                item = stack.pop()
                path = self._item_key(item)
                if path:
                    item.setExpanded(path in expanded)
                    item.setSelected(path in selected)
                for i in range(item.childCount()):
                    stack.append(item.child(i))
        finally:
            self._bulk = False

        root.setExpanded(True)                   # 루트는 늘 열려 있다
        tree.verticalScrollBar().setValue(scroll)

    # ============================================================== 필터

    def _on_filter_changed(self, _text):
        # v01.09 : 필터는 펼침을 건드리지 않으므로, 지울 때도 접지 않는다 -
        # 검색하는 동안 사용자가 직접 열어 둔 폴더가 그대로 남는다.
        for tree in list(self._trees):
            self._apply_filter(tree, fold=False)

    def _filter_tokens(self):
        """공백으로 나눈 토큰들(소문자). 비어 있으면 빈 리스트 = 필터 없음.

        ★ 구분자를 `/` 로 통일한다. 저장된 경로는 윈도우라 `\\` 인데 사람은 `tex/deep` 처럼
        `/` 로도 친다 - 안 맞춰 두면 같은 경로를 쳐도 안 걸린다(실측으로 밟았다).
        """
        text = self.ipf_filter.text().strip().lower().replace("\\", "/")
        return [t for t in text.split() if t]

    def _apply_filter(self, tree, fold=True):
        """이름 **또는 경로**로 걸러 맞는 것과 그 부모만 남긴다.

        `fold` 는 **필터가 비어 있을 때** 기본 접힘으로 되돌릴지다. 트리를 새로 그릴 때는
        True(접고 시작), **Refresh 처럼 지금 상태를 지켜야 할 때는 False** 다 — 그러지
        않으면 갱신할 때마다 열어 둔 경로가 전부 닫힌다(실제로 밟았다).

        - 토큰은 **AND** 다(`char tex` -> 둘 다 들어간 것만). 공용 필터 위젯과 같은 규칙.
        - **전체 경로**로 본다. 이름은 경로의 일부라 이름 검색도 그대로 되고, 폴더 이름을
          치면 그 아래가 통째로 남는다("경로로 찾기").
        - 맞은 항목의 **부모는 함께 보여 준다** - 안 그러면 트리에서 닿을 수가 없다.
        - ★ **펼침은 건드리지 않는다**(v01.09). 예전에는 맞은 곳까지 펼쳐 줬는데, 폴더 이름으로
          찾으면 그 아래 경로가 전부 맞은 것이 되어 **트리가 통째로 펼쳐졌다.** 이제는 걸러진
          트리가 **지금 접힘 상태 그대로** 보이고, 필요한 곳만 직접 연다(Shift 로 한꺼번에).
        - 필터를 지워도 펼침은 그대로다. 트리를 새로 그릴 때(`fold=True`)만 기본 접힘으로.

        재귀 대신 후위 순회 스택을 쓴다 - 자식의 판정이 부모에 올라와야 하므로 아래에서
        위로 접어 올린다.
        """
        if tree is None:
            return

        tokens = self._filter_tokens()
        root = tree.topLevelItem(0)
        if root is None:
            self.lbl_filter_count.setText("")
            return

        if not tokens:
            # 필터 없음 - 전부 보이게 하고 기본 접힘으로.
            stack = [root]
            while stack:
                node = stack.pop()
                node.setHidden(False)
                for i in range(node.childCount()):
                    stack.append(node.child(i))
            if fold:
                self._fold_to_default(tree)
            self.lbl_filter_count.setText("")
            return

        matched = self._mark_matches(root, tokens)

        # 맞은 것이 하나도 없으면 루트만 남는다(빈 화면보다 낫다).
        self.lbl_filter_count.setText("{0} match(es)".format(matched))

    def _mark_matches(self, root, tokens):
        """맞는 항목/조상만 보이게 하고 맞은 개수를 돌려준다."""
        # 1) 후위 순회 순서를 만든다(자식 -> 부모).
        order = []
        stack = [root]
        while stack:
            node = stack.pop()
            order.append(node)
            for i in range(node.childCount()):
                stack.append(node.child(i))
        order.reverse()

        matched = 0
        keep = {}          # id(item) -> 보여야 하는가

        for node in order:
            if self._is_omit_item(node):
                path = ""                            # `...` 은 글자로 맞지 않는다 (v01.18)
            else:
                path = (node.data(0, Qt.UserRole) or node.text(0) or "")
            path = path.lower().replace("\\", "/")   # 토큰과 같은 구분자로
            self_hit = all(t in path for t in tokens)
            child_hit = any(keep.get(id(node.child(i)), False)
                            for i in range(node.childCount()))

            keep[id(node)] = self_hit or child_hit
            if self_hit:
                matched += 1

        # 2) 보이기/숨기기만 한다. 펼침은 건드리지 않는다(v01.09).
        for node in order:
            node.setHidden(not keep.get(id(node), False))

        root.setHidden(False)      # 루트는 언제나 보인다(닿는 길)
        root.setExpanded(True)
        return matched

    # ----------------------------------------------------- expand / reveal

    def on_expand(self):
        if self._tree is None:
            QMessageBox.information(self, "Tree", "Build the tree first.")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Tree — {self._root_path}")
        dlg.resize(800, 620)

        v = QVBoxLayout(dlg)
        big = self._make_tree_widget()
        self._fill_tree(big)
        v.addWidget(big, stretch=1)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(dlg.reject)
        v.addWidget(buttons)

        try:
            dlg.exec_()
        finally:
            # 닫힌 창의 트리를 목록에 남겨 두면 다음 필터 입력이 죽은 위젯을 건드린다.
            if big in self._trees:
                self._trees.remove(big)

    def _on_tree_context_menu(self, pos):
        """(호환) 우클릭 메뉴 - 지금은 path_context 가 트리에 직접 붙인다."""
        tree = self.sender()
        item = tree.itemAt(pos)
        if item is None:
            return
        path_context.show_path_menu(
            tree, tree.viewport().mapToGlobal(pos), item.data(0, Qt.UserRole) or "", "Tree")

    def _copy_path(self, path):
        path_context.copy_path(self, path, "Tree")

    def _reveal(self, path):
        path_context.reveal_path(self, path, "Tree")

    # ====================================================== 파일 체크 (checkable_files)

    def _on_items_checked(self, items):
        """사용자가 체크를 바꿨다(한 트리에서) - 경로 집합을 고치고 다른 트리에도 같은 상태를 입힌다."""
        changed = {}
        for item in items:
            path = item.data(0, Qt.UserRole)
            if not path:
                continue
            on = item.checkState(0) == Qt.Checked
            changed[path] = on
            if on:
                self._checked.add(path)
            else:
                self._checked.discard(path)
        if not changed:
            return
        sender_tree = items[0].treeWidget() if items else None
        for tree in list(self._trees):
            if tree is sender_tree:
                continue
            self._apply_checks(tree, changed)
        self.checksChanged.emit(self.checked_paths())

    def _apply_checks(self, tree, states):
        """tree 의 체크 가능한 행들에 {path: bool} 을 신호 없이 입힌다."""
        if not self._checkable:
            return
        tree.blockSignals(True)
        try:
            for path, item in self._item_map(tree).items():
                if path in states and item.flags() & Qt.ItemIsUserCheckable:
                    item.setCheckState(0, Qt.Checked if states[path] else Qt.Unchecked)
        finally:
            tree.blockSignals(False)

    def root_path(self):
        """마지막으로 빌드한 트리의 루트 절대경로. 아직 빌드 전이면 ''."""
        return self._root_path

    def checked_paths(self):
        """체크된 파일 절대경로 목록(대소문자 무시 정렬). 캐시에 없어진 경로는 뺀다."""
        return sorted((p for p in self._checked if p in self._index), key=str.lower)

    def set_checked_paths(self, paths, checked=True):
        """코드로 체크/해제한다(모든 트리에 반영, checksChanged 를 쏜다)."""
        if not self._checkable:
            return
        states = {}
        for path in paths:
            states[path] = bool(checked)
            if checked:
                self._checked.add(path)
            else:
                self._checked.discard(path)
        for tree in list(self._trees):
            self._apply_checks(tree, states)
        self.checksChanged.emit(self.checked_paths())

    def clear_checks(self):
        """전부 해제."""
        self.set_checked_paths(list(self._checked), False)


# A00240 tree_tab.py 가 쓰던 이름 - 기존 호출부 호환.
TreeTab = JUN_mod_fileTree_qt_v01
