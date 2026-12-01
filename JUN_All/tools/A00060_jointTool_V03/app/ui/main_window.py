# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-10-29
# A00060_jointTool_V03 - Qt UI
#
# v03.15 (2026-10-16) Orient > Orient / Rotate : rotate 와 jointOrient 가 둘 다 값이 있어도
#   버튼 전후 회전이 같다 (축별 덧셈 -> 행렬 합성). 잠김 · 연결 채널은 건너뛰고 로그.
#
# v03.14 (2026-10-12) Create > From Object : `Match Rotation` 체크박스(기본 꺼짐, Separate 에서만 활성)
#   - 켜면 분리 조인트가 오브젝트의 월드 회전을 jointOrient 로 받는다.
#
# A00060_jointTool_V02 의 **탭 재분류판**.
# 기능은 하나도 빼거나 더하지 않고, 평평한 상위 탭 5개(그 안에 접이식 6섹션)를
# **상위 탭 = 카테고리 / 하위 탭 = 기능** 의 2단 구조로 다시 나눈다.
# 계획서: docs/plans/A00060_jointTool_V02_tab_reorg_plan.md
#
#   Create : From Curve  · From Object · Divide          (조인트가 생긴다)
#   Orient : Aim         · Set Orient  · Orient / Rotate (방향만 바뀐다)
#   Chain  : Reverse · Create IK · IK Edit               (체인 구조를 고친다)
#   Curve  : Edit Curve  · Clusters                      (커브·디포머를 다룬다)
#   Select : Unused Joints                               (씬을 바꾸지 않는다)
#
# 이전 이력(v01.00~v01.05)은 A00060_jointTool_V02/CHANGELOG.md 참고.
# 버전은 폴더명(_V03)에 맞춰 03.xx 로 센다 — V02 가 폴더는 _V02 인데
# 버전이 01.xx 로 남아 있던 예외를 여기서 바로잡는다.
# v03.00 : 탭 재분류. V02 의 Curve 탭(조인트 생성 + 오리엔트 + 클러스터가 뒤섞임)과
#          Hair 탭(커브 편집 + 체인 편집 + 선택이 뒤섞임)을 해체하고, 다섯 기능이
#          나눠 쓰던 공용 리스트(tsl_curve / tsl_hair)를 하위 탭마다 자기 리스트로 쪼갰다.
#          접이식(CollapsibleBox)은 전부 하위 탭이 되어 사라졌다.
# v03.01 : Chain > Create IK 하위 탭 추가 - 시작/끝 조인트 쌍마다 ikHandle 을 만들고,
#          폴 타깃이 주어진 체인에만 폴 벡터 컨스트레인트를 건다.
#          MEL JointTool V05.03 의 `JUN_cmd_make_jntAim` 이 하던 일로, V02 포팅 때
#          Aim 탭이 회전 전용으로 다시 설계되면서 사라졌던 경로다.
# v03.11 : Orient > Aim 에 Mode(Chain / Root) 라디오 - Root 는 Start / End 대신 Root 리스트 하나로
#          루트 아래 모든 최하위 자식까지, 줄마다 pole tgt 하나를 향하게 정렬한다.

from Framework.qt.qt import *
from Framework.qt.maya_window import maya_main_window
from Framework.qt import JUN_mod_tsl_qt

print("QT version  :  " + str(QT_VERSION))

import maya.cmds as cmds

from Framework.core.maya_undo import undo_chunk
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.MOD_tabFit_qt_v01 import JUN_mod_tabFit_qt_v01
from tools.A00060_jointTool_V03.app.config.version import VERSION, LAST_UPDATE
from tools.A00060_jointTool_V03.app.core import curve_joint_manager as crv_mgr
from tools.A00060_jointTool_V03.app.core import obj_joint_manager as obj_mgr
from tools.A00060_jointTool_V03.app.core import divide_manager as div_mgr
from tools.A00060_jointTool_V03.app.core import aim_manager as aim_mgr
from tools.A00060_jointTool_V03.app.core import hair_manager as hair_mgr
from tools.A00060_jointTool_V03.app.core import ik_edit_manager as ike_mgr
from tools.A00060_jointTool_V03.app.core import ik_create_manager as ikc_mgr
from tools.A00060_jointTool_V03.app.core import pole_target_manager


# 재실행 시 기존 창을 찾아 닫기 위한 고유 objectName
WINDOW_OBJECT_NAME = "JUN_A00060_jointTool_V03_window"

# point type 라디오 -> core enum
_POINT_TYPES = [
    ("Control Vertex (Omit [1], [-2])", crv_mgr.POINT_TYPE_CV_OMIT),
    ("Control Vertex", crv_mgr.POINT_TYPE_CV),
    ("Edit Point", crv_mgr.POINT_TYPE_EP),
]

# IK Edit 토글 버튼의 상태 표시 (A00275 Edit Mesh 와 같은 규칙)
IK_EDIT_ON_STYLE = (
    "QPushButton { background-color: #c85a28; color: #ffffff;"
    " border: 1px solid #f09050; font-weight: bold; }"
    "QPushButton:hover { background-color: #d96a34; }"
    "QPushButton:pressed { background-color: #a8441c; }"
)
IK_EDIT_ON_TEXT = "EDIT ON  -  move the chain, then press again"
IK_EDIT_OFF_TEXT = "EDIT IK CHAIN"

# 폴 벡터 갱신 방법 라벨 -> core 상수
_PV_MODES = [
    ("Keep offset - fit the chain to the pole plane", ike_mgr.PV_MODE_KEEP),       # v03.13 기본
    ("Constraint offset (keep the target where it is)", ike_mgr.PV_MODE_OFFSET),
    ("Move the pole vector target", ike_mgr.PV_MODE_TARGET),
]

# 핸들을 무엇으로 옮길지
_SNAP_MODES = [
    ("IK handle", ike_mgr.SNAP_HANDLE),
    ("Handle's parent", ike_mgr.SNAP_PARENT),
]


# ==================================================================
# 탭 분류표 — 상위 탭 = 카테고리, 하위 탭 = 기능
#
# 탭을 더할 때는 아래 표에 줄만 넣는다. 상위 탭에 기능 하나를 직접 올리지 않는다.
# (하위 탭 라벨, 툴팁 = 전체 이름/설명, 빌더 메서드 이름)
# ==================================================================

CREATE_PAGES = (
    ("From Curve",
     "From Curve - build a joint chain on the points of a NURBS curve.",
     "_build_create_from_curve_tab"),
    ("From Object",
     "From Object - build a joint at each listed object or vertex, with axis options.",
     "_build_create_from_object_tab"),
    ("Divide",
     "Divide - build evenly spaced joints between a start and an end joint.",
     "_build_divide_tab"),
)

ORIENT_PAGES = (
    ("Aim",
     "Aim - re-orient a chain (Chain mode) or a whole hierarchy under a root "
     "(Root mode) so that the chosen axis points at a pole target.",
     "_build_aim_tab"),
    ("Set Orient",
     "Set Orient - set jointOrient on a chain by axis and degree.",
     "_build_set_orient_tab"),
    ("Orient / Rotate",
     "Orient / Rotate - swap values between jointOrient and rotate.",
     "_build_orient_swap_tab"),
)

CHAIN_PAGES = (
    ("Reverse",
     "Reverse - rebuild a joint chain in the opposite order.",
     "_build_chain_reverse_tab"),
    ("Pole Target",
     "Pole Target - build an object that always sits out along the bend of a "
     "three-object chain, ready to be used as a pole vector target.",
     "_build_pole_target_tab"),
    ("Create IK",
     "Create IK - build an IK handle for each start/end joint pair, and a pole vector "
     "constraint for the chains that were given a target.",
     "_build_chain_create_ik_tab"),
    ("IK Edit",
     "IK Edit - edit the bone chain while the IK handle and its pole vector stay in place.",
     "_build_ik_edit_tab"),
)

CURVE_PAGES = (
    ("Edit Curve",
     "Edit Curve - separate, remove by length, and rebuild NURBS curves.",
     "_build_curve_edit_tab"),
    ("Clusters",
     "Clusters - create one cluster deformer per CV of the listed curves.",
     "_build_curve_cluster_tab"),
)

SELECT_PAGES = (
    ("Unused Joints",
     "Unused Joints - select the listed joints that no skinCluster uses.",
     "_build_select_unused_tab"),
)

# (상위 탭 라벨, 툴팁, 하위 페이지 표, 하위 QTabWidget 을 담을 속성 이름)
CATEGORIES = (
    ("Create",
     "Create new joints.",
     CREATE_PAGES, "create_tabs"),
    ("Orient",
     "Change the orientation of joints that already exist. Nothing is moved and no "
     "joint is added.",
     ORIENT_PAGES, "orient_tabs"),
    ("Chain",
     "Rebuild or edit a joint chain that already exists.",
     CHAIN_PAGES, "chain_tabs"),
    ("Curve",
     "Prepare the curves that joints get built on. No joint is touched.",
     CURVE_PAGES, "curve_tabs"),
    ("Select",
     "Find joints. The scene is not changed.",
     SELECT_PAGES, "select_tabs"),
)

# CHAIN_PAGES 안에서 IK Edit 의 자리. 하위 탭은 위젯이 아니라 이 인덱스로 판단한다
# (chain_tabs.widget(i) 는 페이지가 아니라 QScrollArea 래퍼를 돌려준다).
# **표에서 찾는다** - 숫자를 박아 두면 표에 줄을 넣을 때 조용히 어긋난다
# (v03.01 에서 Create IK 를 앞에 끼우며 실제로 1 -> 2 로 밀렸다).
IKE_SUB_INDEX = [label for label, _tip, _b in CHAIN_PAGES].index("IK Edit")


class MainWindow(QWidget):

    def __init__(self):
        super(MainWindow, self).__init__(maya_main_window())

        self.setObjectName(WINDOW_OBJECT_NAME)

        self.win_width = 560
        self.win_height = 760
        self.win_title = "Joint Tool v{0}".format(VERSION)

        self.resize(self.win_width, self.win_height)

        self.build_ui()

    # ==============================================================
    # UI
    # ==============================================================

    def build_ui(self):
        self.setWindowTitle(self.win_title)
        self.setWindowFlags(Qt.Window)

        main_layout = QVBoxLayout(self)

        # 메뉴 바 (Help > About)
        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        help_menu = self.menu_bar.addMenu("Help")
        act_about = help_menu.addAction("About")
        act_about.triggered.connect(self.show_about)
        main_layout.setMenuBar(self.menu_bar)

        # 공유 로그창 (탭 빌더가 self.log 를 호출할 수 있어 탭보다 먼저 생성)
        self.te_log = JUN_mod_log_qt_v01(
            window_title="Joint Tool V03 - Log",
            object_name="JUN_A00060_jointTool_V03_log_window")
        self.te_log.setMaximumHeight(120)

        # 탭 : 상위 = 카테고리, 하위 = 기능
        self.tabs = QTabWidget()
        self.tabs.tabBar().setElideMode(Qt.ElideRight)

        for label, tip, pages, attr in CATEGORIES:
            index = self.tabs.addTab(self._build_category_tab(pages, attr), label)
            self.tabs.setTabToolTip(index, tip)
            if label == "Chain":
                self.chain_page = self.tabs.widget(index)

        # IK 편집 상태는 UI 가 아니라 씬(ikHandle 노드)에 있다. 탭이 보일 때 다시 읽는다.
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.chain_tabs.currentChanged.connect(self._on_tab_changed)

        main_layout.addWidget(self.tabs)
        # 탭마다 창 높이를 현재 페이지에 맞춘다 (v03.16, 공용 위젯 - 중첩 탭 · 스크롤 페이지 모두 따라간다)
        self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs)

        main_layout.addWidget(self.te_log)

        self.lbl_copyright = QLabel("Copyright (c) Park Ji Hun. All rights reserved.")
        self.lbl_copyright.setAlignment(Qt.AlignRight)
        main_layout.addWidget(self.lbl_copyright)

    # --------------------------------------------------------------
    # 탭 골격 (A00110 / A00145 / A00275 와 같은 구성)
    # --------------------------------------------------------------

    def _build_category_tab(self, pages, attr):
        """카테고리 상위 탭 하나 - 기능들을 하위 탭으로 담는다."""
        tabs = self._build_sub_tabs(pages)
        setattr(self, attr, tabs)
        return tabs

    def _build_sub_tabs(self, pages):
        tabs = QTabWidget()
        tabs.tabBar().setElideMode(Qt.ElideRight)   # 폭이 모자라면 라벨을 자른다
        for label, tip, builder in pages:
            index = tabs.addTab(self._scrolled(getattr(self, builder)()), label)
            tabs.setTabToolTip(index, tip)
        return tabs

    def _scrolled(self, widget):
        """페이지를 스크롤 영역에 담는다 (창이 작아도 위젯이 겹치지 않도록).

        스크롤은 **하위 페이지에만** 건다 - 상위 카테고리 페이지는 QTabWidget 자체라
        스크롤이 두 겹으로 겹치지 않는다.
        """
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(widget)
        return scroll

    def _tsl(self, title):
        """이 툴의 하위 탭이 쓰는 리스트 위젯 - 하위 탭마다 자기 것을 갖는다.

        V02 는 리스트 하나를 다섯 기능이 나눠 썼고, 그래서 같은 리스트에 커브 ·
        오브젝트 · 조인트가 번갈아 담겼다. 탭마다 자기 리스트를 두면 제목이 곧
        무엇을 담아야 하는지를 말해 준다.
        """
        return JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01(
            title=title, select_label="Select",
            show_sort=False, list_min_height=160, log_callback=self.log)

    # --------------------------------------------------------------
    # Create > From Curve
    # --------------------------------------------------------------

    def _build_create_from_curve_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_create_crv = self._tsl("Curves")
        layout.addWidget(self.tsl_create_crv)

        self.rb_point_group = QButtonGroup(self)
        for i, (label, _enum) in enumerate(_POINT_TYPES):
            rb = QRadioButton(label)
            if i == 0:
                rb.setChecked(True)
            self.rb_point_group.addButton(rb, i)
            layout.addWidget(rb)

        self.btn_joints_to_crv = QPushButton("Joints to Crv")
        self.btn_joints_to_crv.setToolTip(
            "Create a joint at each point of the listed NURBS curves, in order.")
        self.btn_joints_to_crv.clicked.connect(self.on_joints_to_crv)
        layout.addWidget(self.btn_joints_to_crv)

        layout.addWidget(self._build_curve_count_group())

        layout.addStretch(1)
        return tab

    def _build_curve_count_group(self):
        """개수를 정해 커브를 따라 조인트를 만드는 칸 (v03.12~).

        자리는 `pointOnCurveInfo` 의 `parameter`(turnOnPercentage 켠 0~1)를 등분한 곳이다 -
        3 을 넣으면 POCI 입력 0 · 0.5 · 1.0 자리. **길이 등분이 아니다**(core 주석 참고).
        """
        box = QGroupBox("By Count (parameter 0 ~ 1)")
        layout = QVBoxLayout(box)

        note = QLabel(
            "Put N joints on each listed curve, at the same places a\n"
            "pointOnCurveInfo gives for parameter 0 ~ 1 in N equal steps\n"
            "(N = 3 -> 0, 0.5, 1.0). Parameter steps, not arc length.")
        note.setAlignment(Qt.AlignCenter)
        layout.addWidget(note)

        row = QHBoxLayout()
        row.addWidget(QLabel("Joint Count"))
        self.sb_crv_count = QSpinBox()
        self.sb_crv_count.setRange(crv_mgr.MIN_JOINT_COUNT, 1000)
        self.sb_crv_count.setValue(3)
        self.sb_crv_count.setKeyboardTracking(False)
        self.sb_crv_count.setToolTip(
            "How many joints per curve. 2 or more - the first sits at parameter 0\n"
            "and the last at parameter 1, the rest evenly in between.")
        row.addWidget(self.sb_crv_count)

        self.cb_crv_chain = QCheckBox("Create as chain")
        self.cb_crv_chain.setChecked(True)
        self.cb_crv_chain.setToolTip(
            "On (default) : the joints are parented one under the next and\n"
            "               oriented down the chain (aim x, up y).\n"
            "Off          : a separate root joint at each place, no parenting\n"
            "               and no aiming.")
        row.addWidget(self.cb_crv_chain)
        row.addStretch(1)
        layout.addLayout(row)

        self.btn_joints_by_count = QPushButton("Joints by Count")
        self.btn_joints_by_count.setToolTip(
            "Build the joints on every curve in the list above.\n"
            "One click = one undo step.")
        self.btn_joints_by_count.clicked.connect(self.on_joints_by_count)
        layout.addWidget(self.btn_joints_by_count)

        return box

    # --------------------------------------------------------------
    # Create > From Object
    # --------------------------------------------------------------

    def _build_create_from_object_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_create_obj = self._tsl("Objects")
        layout.addWidget(self.tsl_create_obj)

        self.rb_match_group = QButtonGroup(self)
        match_row = QHBoxLayout()
        for i, label in enumerate(["Connect", "Separate"]):
            rb = QRadioButton(label)
            if i == 0:
                rb.setChecked(True)
            self.rb_match_group.addButton(rb, i)
            match_row.addWidget(rb)

        # v03.14 : Separate 일 때만 - 조인트의 회전을 오브젝트의 월드 회전과 맞춘다 (기본 꺼짐).
        # 체인(Connect)은 조인트가 다음 조인트를 보도록 orient 되므로 여기서는 쓰지 않는다.
        self.cb_match_rotation = QCheckBox("Match Rotation")
        self.cb_match_rotation.setChecked(False)
        self.cb_match_rotation.setEnabled(False)
        self.cb_match_rotation.setToolTip(
            "Separate only : each joint takes the WORLD rotation of its object\n"
            "(stored in jointOrient, rotate stays 0). Vertices have no rotation and\n"
            "are left as they are. Off : joints are created with zero orientation.\n"
            "Connect ignores this - a chain is oriented along the chain.")
        match_row.addWidget(self.cb_match_rotation)
        match_row.addStretch(1)
        self.rb_match_group.buttonToggled.connect(
            lambda _btn, _on: self.cb_match_rotation.setEnabled(
                self.rb_match_group.checkedId() == 1))
        layout.addLayout(match_row)

        self.cmb_fwd_axis = self._axis_combo(["+X", "+Y", "+Z"], "+X")
        self.cmb_secd_axis = self._axis_combo(["+X", "+Y", "+Z"], "+Y")
        self.cmb_secd_ori = self._axis_combo(
            ["+X", "-X", "+Y", "-Y", "+Z", "-Z"], "+Y")

        layout.addLayout(self._labeled("Foward axis :", self.cmb_fwd_axis))
        layout.addLayout(self._labeled("Secondary axis :", self.cmb_secd_axis))
        layout.addLayout(self._labeled("Secondary axis orient :", self.cmb_secd_ori))

        # 왼쪽 = 리스트에 담긴 항목 / 오른쪽 = 지금 씬에서 선택한 것
        match_btn_row = QHBoxLayout()
        self.btn_match_obj = QPushButton("Match to Obj")
        self.btn_match_obj.setToolTip(
            "Create joints at the objects/vertices listed above.")
        self.btn_match_obj.clicked.connect(self.on_match_to_obj)
        self.btn_match_sel = QPushButton("Match to Sel")
        self.btn_match_sel.setToolTip(
            "Create joints at the objects/vertices selected in the scene right now,\n"
            "without listing them first.\n"
            "With 'Order' checked, vertices are processed in the order you picked them.")
        self.btn_match_sel.clicked.connect(self.on_match_to_sel)
        match_btn_row.addWidget(self.btn_match_obj)
        match_btn_row.addWidget(self.btn_match_sel)
        layout.addLayout(match_btn_row)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Create > Divide
    # --------------------------------------------------------------

    def _build_divide_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_div_start = self._tsl("Start")
        self.tsl_div_start.set_order_tracking(True, quiet=True)      # v03.17 Select/Add Start End = 찍은 순서
        self.tsl_div_end = self._tsl("End")

        list_row = QHBoxLayout()
        list_row.addWidget(self.tsl_div_start)
        list_row.addWidget(self.tsl_div_end)
        layout.addLayout(list_row)

        pair_row = QHBoxLayout()
        btn_sel_se = QPushButton("Select Start End")
        btn_add_se = QPushButton("Add Start End")
        btn_sel_se.clicked.connect(self.on_div_select_startend)
        btn_add_se.clicked.connect(self.on_div_add_startend)
        pair_row.addWidget(btn_sel_se)
        pair_row.addWidget(btn_add_se)
        layout.addLayout(pair_row)

        num_row = QHBoxLayout()
        num_row.addWidget(QLabel("Joints Number"))
        self.sb_div_num = QSpinBox()
        self.sb_div_num.setRange(1, 1000)
        self.sb_div_num.setValue(5)
        num_row.addWidget(self.sb_div_num)
        btn_make_div = QPushButton("Make Joint Divided")
        btn_make_div.clicked.connect(self.on_make_divided)
        num_row.addWidget(btn_make_div)
        layout.addLayout(num_row)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Orient > Aim
    # --------------------------------------------------------------

    def _build_aim_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # --- 모드 (v03.11) : A00145_RigConnect Mirror 탭의 Mode 와 같은 모양.
        # 모드가 바꾸는 것은 왼쪽 리스트(Start / End 두 개 <-> Root 하나)와 Start End 버튼뿐이다.
        # pole tgt 리스트와 Aim axis 는 두 모드가 같이 쓴다.
        mode_box = QGroupBox("Mode")
        mode_row = QHBoxLayout(mode_box)
        self.rb_aim_chain = QRadioButton("Chain")
        self.rb_aim_chain.setToolTip(
            "Aim each Start -> End chain in the same row at the pole target in that row.")
        self.rb_aim_root = QRadioButton("Root")
        self.rb_aim_root.setToolTip(
            "Aim every joint under each Root, down to every last child,\n"
            "at the pole target in that row. Where the hierarchy branches,\n"
            "a joint aims at its first child (like Maya's Orient Joint).")
        self.rb_aim_chain.setChecked(True)
        self.rb_aim_mode = QButtonGroup(self)
        self.rb_aim_mode.addButton(self.rb_aim_chain, 0)
        self.rb_aim_mode.addButton(self.rb_aim_root, 1)
        mode_row.addWidget(self.rb_aim_chain)
        mode_row.addWidget(self.rb_aim_root)
        mode_row.addStretch(1)
        layout.addWidget(mode_box)

        self.tsl_aim_start = self._tsl("Start")
        self.tsl_aim_start.set_order_tracking(True, quiet=True)      # v03.17 Select/Add Start End = 찍은 순서
        self.tsl_aim_end = self._tsl("End")
        # Root 모드 : Start / End 자리에 리스트 하나
        self.tsl_aim_root = self._tsl("Root")
        self.tsl_aim_root.setToolTip(
            "Root joints. Each one is aimed together with everything under it,\n"
            "at the pole target in the same row (the last one if there are fewer).")
        self.tsl_aim_pole = self._tsl("pole tgt")

        list_row = QHBoxLayout()
        list_row.addWidget(self.tsl_aim_start)
        list_row.addWidget(self.tsl_aim_end)
        list_row.addWidget(self.tsl_aim_root)
        list_row.addWidget(self.tsl_aim_pole)
        layout.addLayout(list_row)

        self.w_aim_pair = QWidget()
        pair_row = QHBoxLayout(self.w_aim_pair)
        pair_row.setContentsMargins(0, 0, 0, 0)
        btn_sel_se = QPushButton("Select Start End")
        btn_add_se = QPushButton("Add Start End")
        btn_sel_se.clicked.connect(self.on_aim_select_startend)
        btn_add_se.clicked.connect(self.on_aim_add_startend)
        pair_row.addWidget(btn_sel_se)
        pair_row.addWidget(btn_add_se)
        layout.addWidget(self.w_aim_pair)

        self.rb_aim_mode.buttonToggled.connect(self._on_aim_mode_changed)
        self._on_aim_mode_changed()

        # 옵션 : pole tgt 을 향할 보조축 (primary 는 +X down-bone 고정)
        opt_row = QHBoxLayout()
        opt_row.addWidget(QLabel("Aim axis :"))
        self.cmb_aim_axis = self._axis_combo(["X", "Y", "Z"], "Y")
        opt_row.addWidget(self.cmb_aim_axis)
        opt_row.addStretch(1)
        layout.addLayout(opt_row)

        btn_make_aim = QPushButton("Make Joint Aim")
        btn_make_aim.clicked.connect(self.on_make_aim)
        layout.addWidget(btn_make_aim)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Orient > Set Orient
    # --------------------------------------------------------------

    def _build_set_orient_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_orient_set = self._tsl("Joints")
        layout.addWidget(self.tsl_orient_set)

        self.cmb_orient_axis = self._axis_combo(["X", "Y", "Z"], "X")
        layout.addLayout(self._labeled("Orient axis :", self.cmb_orient_axis))

        self.dsb_orient_deg = QDoubleSpinBox()
        self.dsb_orient_deg.setRange(-360.0, 360.0)
        self.dsb_orient_deg.setDecimals(3)
        layout.addLayout(self._labeled("Orient degree :", self.dsb_orient_deg))

        self.btn_set_orient = QPushButton("Set joints orientation")
        self.btn_set_orient.setToolTip(
            "Unparent the chain from the leaf up, write jointOrient on every joint,\n"
            "then parent it back.")
        self.btn_set_orient.clicked.connect(self.on_set_orient)
        layout.addWidget(self.btn_set_orient)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Orient > Orient / Rotate
    # --------------------------------------------------------------

    def _build_orient_swap_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_orient_swap = self._tsl("Joints")
        layout.addWidget(self.tsl_orient_swap)

        self.btn_ori_to_rot = QPushButton("joint orient to rotate")
        self.btn_ori_to_rot.setToolTip(
            "Zero jointOrient and fold it into rotate.\n"
            "The joint keeps the same orientation even when both have values.")
        self.btn_ori_to_rot.clicked.connect(self.on_swap_ori_to_rot)
        layout.addWidget(self.btn_ori_to_rot)

        self.btn_rot_to_ori = QPushButton("rotate to joint orient")
        self.btn_rot_to_ori.setToolTip(
            "Zero rotate and fold it into jointOrient.\n"
            "The joint keeps the same orientation even when both have values.")
        self.btn_rot_to_ori.clicked.connect(self.on_swap_rot_to_ori)
        layout.addWidget(self.btn_rot_to_ori)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Chain > Reverse
    # --------------------------------------------------------------

    def _build_chain_reverse_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_chain_reverse = self._tsl("Root Joints")
        layout.addWidget(self.tsl_chain_reverse)

        self.cb_remove_origin = QCheckBox("Remove origin")
        self.cb_remove_origin.setChecked(True)
        self.cb_remove_origin.setToolTip(
            "Delete the original chain once the reversed one is built.")
        layout.addWidget(self.cb_remove_origin)

        self.btn_reverse = QPushButton("Reverse joint chain")
        self.btn_reverse.setToolTip(
            "Rebuild each listed root chain in the opposite order, keeping the world\n"
            "position and the radius of every joint.")
        self.btn_reverse.clicked.connect(self.on_chain_reverse)
        layout.addWidget(self.btn_reverse)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Chain : Pole Target
    # --------------------------------------------------------------

    def _build_pole_target_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        note = QLabel(
            "Pick three objects in chain order - end, middle, end. The new object sits "
            "on the line between the two ends, pushed out towards the middle one by "
            "Distance, and it stays there when the chain moves.\n"
            "With Fixed distance on, Distance is how far the object stays from the "
            "middle object, in scene units - bending the chain no longer moves it "
            "closer or further away. With it off, Distance is a multiple of the bend: "
            "0 is the midpoint, 1 is the middle object itself, 2 is twice as far out. "
            "Negative flips it to the other side either way.\n"
            "Slide moves it along the line between the two ends: positive towards "
            "the FIRST object in the list, negative towards the LAST one, 10 being "
            "all the way there. It is kept as 'poleSlide' and stays live too.")
        note.setWordWrap(True)
        layout.addWidget(note)

        self.tsl_pole = self._tsl("Objects  (end - middle - end)")
        layout.addWidget(self.tsl_pole, 1)

        grp = QGroupBox("New object")
        grid = QGridLayout(grp)

        grid.addWidget(QLabel("Distance"), 0, 0)
        self.spn_pole_distance = QDoubleSpinBox()
        self.spn_pole_distance.setRange(-1000.0, 1000.0)
        self.spn_pole_distance.setDecimals(3)
        self.spn_pole_distance.setSingleStep(0.5)
        self.spn_pole_distance.setValue(1.0)
        self.spn_pole_distance.setKeyboardTracking(False)
        self.spn_pole_distance.setToolTip(
            "How far out along the bend.\n"
            "Fixed distance ON  : a scene distance from the middle object, kept the\n"
            "                     same however the chain bends.\n"
            "Fixed distance OFF : a multiple of the bend itself, so a straighter\n"
            "                     chain gives a smaller step.\n"
            "The value is kept on the new object as 'poleDistance' and stays live.")
        grid.addWidget(self.spn_pole_distance, 0, 1)

        grid.addWidget(QLabel("Slide"), 1, 0)
        self.spn_pole_slide = QDoubleSpinBox()
        self.spn_pole_slide.setRange(-100.0, 100.0)
        # 0.1 한 칸이 반현의 1% 라 소수점 세 자리로는 거칠다 — 네 자리로 둔다.
        self.spn_pole_slide.setDecimals(4)
        self.spn_pole_slide.setSingleStep(0.1)
        self.spn_pole_slide.setValue(0.0)
        self.spn_pole_slide.setKeyboardTracking(False)
        self.spn_pole_slide.setToolTip(
            "Where it sits between the two END objects.\n"
            "  0 : halfway (the default)\n"
            "+10 : all the way at the FIRST object in the list\n"
            "-10 : all the way at the LAST object in the list\n"
            "So a positive value brings it closer to the first object and a\n"
            "negative one closer to the last. One step of 0.1 moves it by 1/200\n"
            "of the distance between the two ends, and the value is relative to\n"
            "that distance, so it keeps its meaning at any rig scale.\n"
            "The value is kept on the object as 'poleSlide' and stays live.")
        grid.addWidget(self.spn_pole_slide, 1, 1)

        grid.addWidget(QLabel("Type"), 0, 2)
        self.cmb_pole_kind = QComboBox()
        self.cmb_pole_kind.addItems(list(pole_target_manager.KINDS))
        self.cmb_pole_kind.setToolTip(
            "locator : easy to see in the viewport (default)\n"
            "joint   : when the rig is built out of joints\n"
            "group   : an empty transform, nothing drawn")
        grid.addWidget(self.cmb_pole_kind, 0, 3)

        grid.addWidget(QLabel("Name"), 2, 0)
        self.le_pole_name = QLineEdit()
        self.le_pole_name.setPlaceholderText("<middle object>_polTgt")
        self.le_pole_name.setToolTip(
            "Leave it empty to name it after the middle object.")
        grid.addWidget(self.le_pole_name, 2, 1, 1, 3)

        self.cb_pole_fixed = QCheckBox(
            "Fixed distance  -  stay this far from the middle object")
        self.cb_pole_fixed.setChecked(True)
        self.cb_pole_fixed.setToolTip(
            "ON  : Distance is a scene distance from the middle object and the\n"
            "      object keeps it - straightening or bending the chain no longer\n"
            "      pulls it in or pushes it out. This is what a pole vector target\n"
            "      usually wants.\n"
            "OFF : Distance is a multiple of the bend (how it worked before v03.05),\n"
            "      so the object moves in as the chain straightens.\n"
            "It decides how the object is wired, so changing it and pressing Create\n"
            "Selected again rebuilds the wiring.")
        grid.addWidget(self.cb_pole_fixed, 3, 0, 1, 4)

        layout.addWidget(grp)

        row = QHBoxLayout()
        self.btn_pole_check = QPushButton("Check")
        self.btn_pole_check.setToolTip(
            "Say where it would go and what is in the way. Changes nothing.")
        self.btn_pole_check.clicked.connect(self.on_pole_check)
        row.addWidget(self.btn_pole_check)

        # Create 는 남는 폭을 통째로 쓰던 버튼이었다. 폭을 반으로 나눠 그 옆에
        # 'Create Selected' 를 세운다 - 같은 배선을 **새 노드에** 거느냐 **고른
        # 오브젝트에** 거느냐의 차이라 나란히 서 있는 편이 읽기 쉽다.
        self.btn_pole_create = QPushButton("Create")
        self.btn_pole_create.setMinimumHeight(30)
        self.btn_pole_create.setToolTip(
            "Build the object and keep it on the bend. One undo step.")
        self.btn_pole_create.clicked.connect(self.on_pole_create)
        row.addWidget(self.btn_pole_create, 1)

        self.btn_pole_create_selected = QPushButton("Create Selected")
        self.btn_pole_create_selected.setMinimumHeight(30)
        self.btn_pole_create_selected.setToolTip(
            "Same wiring as Create, but on the objects you have selected in the\n"
            "scene instead of on a new one - nothing is created and nothing is\n"
            "renamed or reparented, they just start following the bend.\n"
            "Put the three chain objects in the list above first. One undo step.")
        self.btn_pole_create_selected.clicked.connect(self.on_pole_create_selected)
        row.addWidget(self.btn_pole_create_selected, 1)

        layout.addLayout(row)

        row2 = QHBoxLayout()
        self.btn_pole_update = QPushButton("Update Selected")
        self.btn_pole_update.setToolTip(
            "Set Distance and Slide on the pole targets you have selected.\n"
            "Nothing is rebuilt.")
        self.btn_pole_update.clicked.connect(self.on_pole_update)
        row2.addWidget(self.btn_pole_update)

        self.btn_pole_bake = QPushButton("Bake Selected")
        self.btn_pole_bake.setToolTip(
            "Freeze the selected pole targets where they are and delete the\n"
            "constraint and helper nodes. Undo brings them back.")
        self.btn_pole_bake.clicked.connect(self.on_pole_bake)
        row2.addWidget(self.btn_pole_bake)
        layout.addLayout(row2)

        return tab

    # --------------------------------------------------------------

    def _pole_nodes(self):
        return self.tsl_pole.get_all_nodes()

    def on_pole_check(self):
        nodes = self._pole_nodes()
        row = pole_target_manager.plan(
            nodes, self.spn_pole_distance.value(),
            name=self.le_pole_name.text().strip() or None,
            kind=self.cmb_pole_kind.currentText(),
            fixed=self.cb_pole_fixed.isChecked(),
            slide=self.spn_pole_slide.value())
        for p in row["problems"]:
            self.log("[Warning] " + p)
        if row["note"]:
            self.log("[Warning] " + row["note"] + ".")
        if row["position"] is not None:
            p = row["position"]
            self.log("[Info] '{0}' would sit at {1:.3f}, {2:.3f}, {3:.3f}.".format(
                row["name"], p.x, p.y, p.z))
        if row["ok"] and not row["problems"]:
            self.log("[OK] Ready to create.")

    def on_pole_create(self):
        node, messages = pole_target_manager.create(
            self._pole_nodes(), distance=self.spn_pole_distance.value(),
            name=self.le_pole_name.text().strip() or None,
            kind=self.cmb_pole_kind.currentText(),
            fixed=self.cb_pole_fixed.isChecked(),
            slide=self.spn_pole_slide.value())
        for m in messages:
            self.log(m)
        if node:
            cmds.select(node)

    def on_pole_create_selected(self):
        """리스트의 세 오브젝트에 맞춰 **씬에서 고른 오브젝트**를 폴 타깃으로 만든다.

        `Create` 와 같은 배선이지만 노드를 만들지 않는다 - 이미 만들어 둔 컨트롤러를
        그대로 폴 타깃으로 쓰는 경우가 더 흔하다.
        """
        selection = cmds.ls(selection=True, long=True) or []
        rows, messages = pole_target_manager.create_on(
            selection, self._pole_nodes(), distance=self.spn_pole_distance.value(),
            fixed=self.cb_pole_fixed.isChecked(),
            slide=self.spn_pole_slide.value())
        for m in messages:
            self.log(m)
        if rows:
            wired = sum(1 for r in rows if r["status"] == "wired")
            self.log("[Info] {0} of {1} selected object(s) wired.".format(
                wired, len(rows)))

    def on_pole_update(self):
        selection = cmds.ls(selection=True, long=False) or []
        if not selection:
            self.log("[Warning] Select the pole target(s) to update.")
            return
        for node in selection:
            _ok, messages = pole_target_manager.update(
                node, self.spn_pole_distance.value(),
                slide=self.spn_pole_slide.value())
            for m in messages:
                self.log(m)

    def on_pole_bake(self):
        selection = cmds.ls(selection=True, long=False) or []
        if not selection:
            self.log("[Warning] Select the pole target(s) to bake.")
            return
        for node in selection:
            _ok, messages = pole_target_manager.bake(node)
            for m in messages:
                self.log(m)

    # --------------------------------------------------------------
    # Chain > Create IK
    # --------------------------------------------------------------

    def _build_chain_create_ik_tab(self):
        """시작/끝 조인트 쌍마다 ikHandle 을 만든다 (+ 폴 타깃이 있으면 컨스트레인트).

        레이아웃은 MEL JointTool V05.03 의 Aim 탭(Start / End / pole tgt 3분할)을
        그대로 따른다 - 손이 기억하는 자리를 지키기 위해서다. 그 아래 옵션 줄과
        검증·로그가 이 버전에서 더해진 부분이다.
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_ikc_start = self._tsl("Start")
        self.tsl_ikc_start.set_order_tracking(True, quiet=True)      # v03.17 Select/Add Start End = 찍은 순서
        self.tsl_ikc_end = self._tsl("End")
        self.tsl_ikc_pole = self._tsl("pole tgt")
        self.tsl_ikc_pole.setToolTip(
            "Optional. A chain with no target here gets an IK handle and no pole "
            "vector constraint.")

        list_row = QHBoxLayout()
        list_row.addWidget(self.tsl_ikc_start)
        list_row.addWidget(self.tsl_ikc_end)
        list_row.addWidget(self.tsl_ikc_pole)
        layout.addLayout(list_row)

        pair_row = QHBoxLayout()
        btn_sel_se = QPushButton("Select Start End")
        btn_sel_se.setToolTip(
            "Fill Start and End from the current selection, in the order you picked.")
        btn_sel_se.clicked.connect(self.on_ikc_select_startend)
        btn_add_se = QPushButton("Add Start End")
        btn_add_se.setToolTip("Select exactly 2 joints - start first, then end.")
        btn_add_se.clicked.connect(self.on_ikc_add_startend)
        self.btn_ikc_add_pole = QPushButton("Add with Pole")
        self.btn_ikc_add_pole.setToolTip(
            "Select exactly 3 objects - start joint, end joint, pole target - and add\n"
            "one row to all three lists at once.")
        self.btn_ikc_add_pole.clicked.connect(self.on_ikc_add_with_pole)
        pair_row.addWidget(btn_sel_se)
        pair_row.addWidget(btn_add_se)
        pair_row.addWidget(self.btn_ikc_add_pole)
        layout.addLayout(pair_row)

        grp_opt = QGroupBox("Options")
        opt_layout = QVBoxLayout(grp_opt)

        self.cmb_ikc_solver = QComboBox()
        self.cmb_ikc_solver.addItems(list(ikc_mgr.SOLVERS))
        self.cmb_ikc_solver.setToolTip(
            "ikRPsolver   : the Maya default. Uses a pole vector.\n"
            "ikSCsolver   : single chain - has no pole vector, so a target is ignored.\n"
            "ikSpringSolver : plug-in solver for chains with more than two bones.")
        opt_layout.addLayout(self._labeled("Solver :", self.cmb_ikc_solver))

        self.le_ikc_suffix = QLineEdit(ikc_mgr.DEFAULT_HANDLE_SUFFIX)
        self.le_ikc_suffix.setToolTip(
            "The handle is named <start joint><suffix>. Maya adds a number if that "
            "name is taken.")
        opt_layout.addLayout(self._labeled("Handle suffix :", self.le_ikc_suffix))

        self.chk_ikc_rename_eff = QCheckBox(
            "Rename the effector to match the handle")
        self.chk_ikc_rename_eff.setChecked(True)
        self.chk_ikc_rename_eff.setToolTip(
            "Maya leaves the effector as 'effector1'. With this on it becomes "
            "<start joint>_effector.")
        opt_layout.addWidget(self.chk_ikc_rename_eff)

        self.chk_ikc_sticky = QCheckBox("Sticky")
        self.chk_ikc_sticky.setToolTip(
            "Keep the handle solved while the rest of the skeleton is dragged around.")
        opt_layout.addWidget(self.chk_ikc_sticky)

        self.chk_ikc_select = QCheckBox("Select the new handles when done")
        self.chk_ikc_select.setChecked(True)
        opt_layout.addWidget(self.chk_ikc_select)

        layout.addWidget(grp_opt)

        self.btn_ikc_create = QPushButton("Create IK Handle")
        self.btn_ikc_create.setMinimumHeight(32)
        self.btn_ikc_create.setToolTip(
            "One IK handle per Start/End pair. A pole vector constraint is created only\n"
            "for the chains that have a target in the third list.\n"
            "Everything is one undo step.")
        self.btn_ikc_create.clicked.connect(self.on_ikc_create)
        layout.addWidget(self.btn_ikc_create)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Chain > IK Edit
    # --------------------------------------------------------------

    def _build_ik_edit_tab(self):
        """이미 설치된 ikHandle 을 그대로 둔 채 본 체인을 고치는 탭.

        토글 한 번으로 IK 를 내리고, 다시 눌러 확정할 때 핸들과 폴 벡터를 편집된 체인에
        맞춘다. 상태는 UI 가 아니라 ikHandle 노드에 있으므로 툴을 껐다 켜도 이어진다.
        """
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.ike_targets = []

        # ---- 대상 ----
        grp_tgt = QGroupBox("IK Handle")
        tgt_layout = QVBoxLayout(grp_tgt)

        row = QHBoxLayout()
        self.btn_ike_load = QPushButton("Load Selection")
        self.btn_ike_load.setToolTip(
            "Pick up IK handles from the current selection. You can select the handle\n"
            "itself, any joint of the IK chain, or the control that drives the handle.")
        self.btn_ike_load.clicked.connect(self.on_ike_load)
        row.addWidget(self.btn_ike_load)

        self.btn_ike_clear = QPushButton("Clear")
        self.btn_ike_clear.clicked.connect(self.on_ike_clear)
        row.addWidget(self.btn_ike_clear)

        self.btn_ike_select = QPushButton("Select Handle")
        self.btn_ike_select.setToolTip("Select the loaded handles in the viewport.")
        self.btn_ike_select.clicked.connect(self.on_ike_select)
        row.addWidget(self.btn_ike_select)
        tgt_layout.addLayout(row)

        self.lbl_ike_target = QLabel("No IK handle loaded.")
        self.lbl_ike_target.setWordWrap(True)
        tgt_layout.addWidget(self.lbl_ike_target)

        layout.addWidget(grp_tgt)

        # ---- 옵션 ----
        grp_opt = QGroupBox("On Finish")
        opt_layout = QVBoxLayout(grp_opt)

        self.cmb_ike_pv = QComboBox()
        for label, _ in _PV_MODES:
            self.cmb_ike_pv.addItem(label)
        self.cmb_ike_pv.setToolTip(
            "How the chain and the pole vector are made to agree.\n\n"
            "Keep offset (default) : the pole vector is NOT touched - its constraint\n"
            "  offset stays exactly as it is. The pole target decides the plane and the\n"
            "  chain goes to it: every mid joint is projected onto the pole plane\n"
            "  (mirrored to the pole side if it was on the far side), so the bone\n"
            "  lengths change. The end joint stays where you put it.\n"
            "Constraint offset : the constraint and its target stay exactly where they\n"
            "  are and only the offset is updated - the same idea as the Update Offset\n"
            "  button on a parent constraint in Maya 2024.\n"
            "Move the pole vector target : the target object is moved onto the new\n"
            "  chain plane and the offset is left at zero. Cleaner for a rig that\n"
            "  should carry no baked offsets, but it moves an animator's control.")
        opt_layout.addLayout(self._labeled("Pole vector", self.cmb_ike_pv))
        self.cmb_ike_pv.currentIndexChanged.connect(self._on_ike_pv_changed)

        # v03.13 - Keep offset 모드에서만 뜻이 있다
        self.chk_ike_reorient = QCheckBox("Re-orient joints to the new bones")
        self.chk_ike_reorient.setChecked(True)
        self.chk_ike_reorient.setToolTip(
            "Keep offset mode only.\n\n"
            "X aims at the next joint (a chain whose -X runs down the bone, like a\n"
            "mirrored right arm, keeps -X). Of Y and Z, the axis that points more toward\n"
            "world +Y is turned to the pole plane normal. When the bone is near vertical\n"
            "neither points up, so the axis already closest to the normal is used.\n"
            "A two-joint chain has no mid joint - its turn about the bone is taken from\n"
            "the solver so nothing moves when IK comes back.\n"
            "A joint rotated by a parent constraint gets that constraint's offsets\n"
            "refitted instead.")
        opt_layout.addWidget(self.chk_ike_reorient)

        self.cmb_ike_snap = QComboBox()
        for label, _ in _SNAP_MODES:
            self.cmb_ike_snap.addItem(label)
        self.cmb_ike_snap.setToolTip(
            "What to move so that the handle sits on the new end of the chain.\n\n"
            "IK handle : move the handle itself.\n"
            "Handle's parent : move the parent instead, so a handle that sits at local\n"
            "  zero under an IK control stays at local zero.")
        opt_layout.addLayout(self._labeled("Snap", self.cmb_ike_snap))

        self.chk_ike_preferred = QCheckBox("Set preferred angles from the edited pose")
        self.chk_ike_preferred.setChecked(True)
        self.chk_ike_preferred.setToolTip(
            "Runs Set Preferred Angle on every chain joint, so later solves keep bending\n"
            "the way the edited chain bends.")
        opt_layout.addWidget(self.chk_ike_preferred)

        layout.addWidget(grp_opt)

        # ---- 토글 ----
        self.btn_ike_edit = QPushButton(IK_EDIT_OFF_TEXT)
        self.btn_ike_edit.setCheckable(True)
        self.btn_ike_edit.setMinimumHeight(44)
        self.btn_ike_edit.setToolTip(
            "ON  : IK is switched off for this handle so the chain joints move freely.\n"
            "OFF : the handle is snapped to the new end of the chain. With Keep offset\n"
            "      the chain is fitted to the pole plane and the pole vector is left\n"
            "      alone; with the other two the pole vector is re-derived from the\n"
            "      edited chain. The pole vector constraint is kept either way.\n"
            "Each press is a single undo step.")
        self.btn_ike_edit.clicked.connect(self.on_ike_edit_clicked)
        layout.addWidget(self.btn_ike_edit)

        self.btn_ike_cancel = QPushButton("Cancel Edit (restore chain)")
        self.btn_ike_cancel.setToolTip(
            "Leave edit mode and put the chain, the handle and the pole vector back the\n"
            "way they were when EDIT IK CHAIN was pressed.")
        self.btn_ike_cancel.clicked.connect(self.on_ike_cancel)
        layout.addWidget(self.btn_ike_cancel)

        self.btn_ike_update = QPushButton("Update Now (no edit session)")
        self.btn_ike_update.setToolTip(
            "Match the handle and the pole vector to the chain as it is right now,\n"
            "without starting an edit session. Use this when the chain was already\n"
            "edited some other way.")
        self.btn_ike_update.clicked.connect(self.on_ike_update_now)
        layout.addWidget(self.btn_ike_update)

        self.lbl_ike_state = QLabel("")
        self.lbl_ike_state.setAlignment(Qt.AlignCenter)
        self.lbl_ike_state.setWordWrap(True)
        layout.addWidget(self.lbl_ike_state)

        layout.addStretch(1)

        self._adopt_scene_ik_edits()
        self._update_ike_state()

        return tab

    # --------------------------------------------------------------
    # Curve > Edit Curve
    # --------------------------------------------------------------

    def _build_curve_edit_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_curve_edit = self._tsl("Curves")
        layout.addWidget(self.tsl_curve_edit)

        self.btn_curve_separate = QPushButton("Separate Curve")
        self.btn_curve_separate.setToolTip(
            "Split every curve shape out into its own transform (hairCrv).")
        self.btn_curve_separate.clicked.connect(self.on_curve_separate)
        layout.addWidget(self.btn_curve_separate)

        len_row = QHBoxLayout()
        len_row.addWidget(QLabel("Max Length :"))
        self.dsb_max_len = QDoubleSpinBox()
        self.dsb_max_len.setRange(0.0, 100000.0)
        self.dsb_max_len.setDecimals(3)
        self.dsb_max_len.setValue(0.8)
        len_row.addWidget(self.dsb_max_len)
        self.btn_curve_remove = QPushButton("Remove Curve")
        self.btn_curve_remove.setToolTip(
            "Delete every listed curve shorter than Max Length.")
        self.btn_curve_remove.clicked.connect(self.on_curve_remove)
        len_row.addWidget(self.btn_curve_remove)
        layout.addLayout(len_row)

        intv_row = QHBoxLayout()
        intv_row.addWidget(QLabel("Interval :"))
        self.dsb_interval = QDoubleSpinBox()
        self.dsb_interval.setRange(0.001, 100000.0)
        self.dsb_interval.setDecimals(3)
        self.dsb_interval.setValue(2.5)
        intv_row.addWidget(self.dsb_interval)
        intv_row.addWidget(QLabel("Max joints :"))
        self.sb_max_jnts = QSpinBox()
        self.sb_max_jnts.setRange(1, 1000)
        self.sb_max_jnts.setValue(5)
        intv_row.addWidget(self.sb_max_jnts)
        layout.addLayout(intv_row)

        self.btn_curve_rebuild = QPushButton("Rebuild Curve")
        self.btn_curve_rebuild.setToolTip(
            "Rebuild every listed curve, deriving the span count from its length and\n"
            "the Interval, capped by Max joints.")
        self.btn_curve_rebuild.clicked.connect(self.on_curve_rebuild)
        layout.addWidget(self.btn_curve_rebuild)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Curve > Clusters
    # --------------------------------------------------------------

    def _build_curve_cluster_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_curve_cluster = self._tsl("Curves")
        layout.addWidget(self.tsl_curve_cluster)

        self.btn_clusters = QPushButton("Clusters")
        self.btn_clusters.setToolTip(
            "Create one cluster deformer per CV of the listed curves, so the curve can\n"
            "be shaped by hand. No joint is created.")
        self.btn_clusters.clicked.connect(self.on_clusters)
        layout.addWidget(self.btn_clusters)

        layout.addStretch(1)
        return tab

    # --------------------------------------------------------------
    # Select > Unused Joints
    # --------------------------------------------------------------

    def _build_select_unused_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.tsl_select_unused = self._tsl("Joints")
        layout.addWidget(self.tsl_select_unused)

        self.btn_select_unused = QPushButton("Select Unused Joints")
        self.btn_select_unused.setToolTip(
            "Highlight the listed joints that no skinCluster uses, and select them in\n"
            "the scene. Nothing is deleted.")
        self.btn_select_unused.clicked.connect(self.on_select_unused)
        layout.addWidget(self.btn_select_unused)

        layout.addStretch(1)
        return tab

    # ==============================================================
    # 탭 전환
    # ==============================================================

    def _on_tab_changed(self, *_):
        """IK 편집 상태는 씬에 있다. Chain > IK Edit 이 보일 때 다시 읽어 화면을 맞춘다.

        상위/하위 두 QTabWidget 이 같은 슬롯에 물려 있다. 상위는 **위젯 동일성**으로,
        하위는 CHAIN_PAGES 순서와 묶인 상수로 판단한다 - 상위 탭 인덱스로 비교하면
        탭이 늘고 줄 때 뜻이 조용히 변한다.
        """
        if self.tabs.currentWidget() is not self.chain_page:
            return
        if self.chain_tabs.currentIndex() != IKE_SUB_INDEX:
            return

        self._adopt_scene_ik_edits()
        self._update_ike_state()

    # ==============================================================
    # Handlers : IK Edit
    # ==============================================================

    def _ike_pv_mode(self):
        return _PV_MODES[self.cmb_ike_pv.currentIndex()][1]

    def _on_ike_pv_changed(self, _index=None):
        self.chk_ike_reorient.setEnabled(self._ike_pv_mode() == ike_mgr.PV_MODE_KEEP)

    def _ike_snap_mode(self):
        return _SNAP_MODES[self.cmb_ike_snap.currentIndex()][1]

    def _log_all(self, messages):
        for m in messages or []:
            self.log(m)

    def _adopt_scene_ik_edits(self):
        """툴 밖(다른 세션 / 툴 재실행)에서 시작된 편집을 되찾는다."""
        if self.ike_targets:
            return
        editing = ike_mgr.find_editing_in_scene()
        if not editing:
            return
        self.ike_targets = editing
        self.log("[Info] Found {0} IK handle(s) still in edit mode: {1}".format(
            len(editing), ", ".join(h.split("|")[-1] for h in editing)))
        # ikSystem 의 solve 플래그는 씬이 아니라 세션 상태라 마야를 다시 켜면 살아난다.
        self._log_all(ike_mgr.reassert_disabled(editing))

    def _update_ike_state(self):
        """씬의 실제 편집 상태를 읽어 버튼/라벨을 맞춘다."""
        editing = ike_mgr.editing_of(self.ike_targets)
        on = bool(editing)

        self.btn_ike_edit.setChecked(on)
        self.btn_ike_edit.setText(IK_EDIT_ON_TEXT if on else IK_EDIT_OFF_TEXT)
        self.btn_ike_edit.setStyleSheet(IK_EDIT_ON_STYLE if on else "")
        self.btn_ike_edit.setEnabled(bool(self.ike_targets))

        self.btn_ike_cancel.setEnabled(on)
        self.btn_ike_update.setEnabled(bool(self.ike_targets) and not on)
        self.btn_ike_select.setEnabled(bool(self.ike_targets))
        # 편집 중에 대상을 바꾸면 IK 가 꺼진 핸들이 씬에 남는다. 끝낼 때까지 잠근다.
        self.btn_ike_load.setEnabled(not on)
        self.btn_ike_clear.setEnabled(not on)

        self.lbl_ike_target.setText(ike_mgr.describe(self.ike_targets))

        if on:
            self.lbl_ike_state.setText(
                "Edit mode is ON - IK is off, so the chain moves freely. Move it, then "
                "press the button again to keep it.")
        elif self.ike_targets:
            self.lbl_ike_state.setText("Ready.")
        else:
            self.lbl_ike_state.setText(
                "Select an IK handle, a chain joint or the IK control, then press "
                "Load Selection.")

    def on_ike_load(self):
        try:
            self.ike_targets = ike_mgr.resolve_targets()
        except Exception as e:
            self.ike_targets = []
            self.log("[ERR] {0}".format(e))
        self._update_ike_state()

        if not self.ike_targets:
            return

        self.log("[OK] Loaded {0} IK handle(s): {1}".format(
            len(self.ike_targets),
            ", ".join(h.split("|")[-1] for h in self.ike_targets)))
        # 편집을 시작하기 전에 무엇이 막히는지 미리 알려 준다.
        for h in self.ike_targets:
            info = ike_mgr.inspect(h)
            for b in info["blockers"]:
                self.log("[Warning] {0}: {1}".format(h.split("|")[-1], b))
            for n in info["notes"]:
                self.log("[Info] {0}: {1}".format(h.split("|")[-1], n))

    def on_ike_clear(self):
        self.ike_targets = []
        self._update_ike_state()
        self.log("IK Edit target cleared.")

    def on_ike_select(self):
        alive = [h for h in self.ike_targets if cmds.objExists(h)]
        if alive:
            cmds.select(alive, replace=True)

    def on_ike_edit_clicked(self):
        if not self.ike_targets:
            self._update_ike_state()
            return

        editing = ike_mgr.editing_of(self.ike_targets)
        try:
            if editing:
                results, messages = ike_mgr.end_edit(
                    editing,
                    snap_mode=self._ike_snap_mode(),
                    pv_mode=self._ike_pv_mode(),
                    set_preferred=self.chk_ike_preferred.isChecked(),
                    reorient=self.chk_ike_reorient.isChecked())
                self._log_all(messages)
            else:
                self._log_all(ike_mgr.begin_edit(self.ike_targets))
        except Exception as e:
            self.log("[ERR] {0}".format(e))
            cmds.warning(str(e))

        self._update_ike_state()

    def on_ike_cancel(self):
        try:
            self._log_all(ike_mgr.cancel_edit(ike_mgr.editing_of(self.ike_targets)))
        except Exception as e:
            self.log("[ERR] {0}".format(e))
            cmds.warning(str(e))
        self._update_ike_state()

    def on_ike_update_now(self):
        if not self.ike_targets:
            return
        try:
            results, messages = ike_mgr.update_now(
                self.ike_targets,
                snap_mode=self._ike_snap_mode(),
                pv_mode=self._ike_pv_mode(),
                set_preferred=self.chk_ike_preferred.isChecked(),
                reorient=self.chk_ike_reorient.isChecked())
            self._log_all(messages)
        except Exception as e:
            self.log("[ERR] {0}".format(e))
            cmds.warning(str(e))
        self._update_ike_state()

    # ==============================================================
    # UI helpers
    # ==============================================================

    def _axis_combo(self, items, default):
        cmb = QComboBox()
        cmb.addItems(items)
        cmb.setCurrentText(default)
        return cmb

    def _labeled(self, text, widget):
        row = QHBoxLayout()
        lbl = QLabel(text)
        lbl.setMinimumWidth(150)
        row.addWidget(lbl)
        row.addWidget(widget)
        return row

    def log(self, text):
        self.te_log.append(text)

    def show_about(self):
        QMessageBox.information(
            self, "About",
            "Joint Tool v{0}\nWritten by Ji Hun Park\nUpdate date : {1}".format(
                VERSION, LAST_UPDATE))

    def _run(self, label, func):
        """undo chunk 로 감싸 실행하고 결과를 로그에 남긴다."""
        with undo_chunk():
            try:
                func()
                self.log("[OK] {0}".format(label))
            except Exception as e:
                self.log("[ERR] {0} : {1}".format(label, e))
                cmds.warning(str(e))

    # ==============================================================
    # Handlers : Create
    # ==============================================================

    def _selected_point_type(self):
        return _POINT_TYPES[self.rb_point_group.checkedId()][1]

    def on_joints_to_crv(self):
        curves = self.tsl_create_crv.get_all_items()
        pt = self._selected_point_type()
        self._run("Joints to Crv",
                  lambda: crv_mgr.joints_to_curves(curves, pt))

    def on_joints_by_count(self):
        """개수만큼 커브를 따라 조인트를 만든다 (v03.12~).

        core 가 커브마다 메시지를 돌려주므로 그것을 로그에 그대로 옮긴다 -
        리스트에 커브가 아닌 것이 섞여 있으면 어느 것이 빠졌는지 알아야 한다.
        """
        curves = self.tsl_create_crv.get_all_items()
        if not curves:
            self.log("[WARN] Joints by Count : put some curves in the list first")
            return

        count = self.sb_crv_count.value()
        chain = self.cb_crv_chain.isChecked()

        with undo_chunk():
            try:
                created, messages = crv_mgr.joints_by_count(
                    curves, count, chain=chain)
            except Exception as e:                          # noqa: BLE001
                self.log("[ERR] Joints by Count : {0}".format(e))
                cmds.warning(str(e))
                return

        for message in messages:
            self.log(message)

        total = sum(len(joints) for joints in created)
        if total:
            self.log("[OK] Joints by Count : {0} joint(s) on {1} curve(s), "
                     "{2} per curve, {3}".format(
                         total, len(created), count,
                         "chain" if chain else "separate"))

    def _match_to_objs(self, label, objs):
        """From Object 축 옵션을 읽어 objs 순서대로 조인트를 만든다."""
        separate = (self.rb_match_group.checkedId() == 1)
        fwd = self.cmb_fwd_axis.currentIndex() + 1
        secd = self.cmb_secd_axis.currentIndex() + 1
        secd_ori = self.cmb_secd_ori.currentIndex() + 1
        match_rotation = separate and self.cb_match_rotation.isChecked()
        self._run(label,
                  lambda: obj_mgr.joints_to_objs(objs, separate, fwd, secd, secd_ori,
                                                 match_rotation=match_rotation))

    def on_match_to_obj(self):
        self._match_to_objs("Match to Obj", self.tsl_create_obj.get_all_items())

    def on_match_to_sel(self):
        """리스트를 거치지 않고 **지금 씬에서 선택한** 오브젝트/버텍스로 바로 실행.

        읽는 것은 리스트 내용이 아니라 **이 탭 리스트 위젯의 Order 체크박스**다.
        켜져 있으면 `ls(orderedSelection=True)` 로 **고른 순서**를 그대로 쓴다
        (버텍스 여러 개를 찍은 순서대로 체인이 생긴다). 꺼져 있으면 Maya 기본 순서
        - 컴포넌트는 인덱스 순서다.
        """
        objs = self.tsl_create_obj.maya_selection()
        if not objs:
            self.log("[ERR] Match to Sel : nothing selected in the scene")
            cmds.warning("Select objects or vertices first")
            return

        if not self.tsl_create_obj.is_order_tracking() and len(objs) > 1:
            self.log("[INFO] Match to Sel : 'Order' is off - using Maya's default order "
                     "(components come in index order).")

        self._match_to_objs("Match to Sel ({0})".format(len(objs)), objs)

    def _picked(self, tsl):
        """v03.17 - 지금 선택을 **찍은 순서 그대로**(컴포넌트는 하나씩 펼쳐서).

        `cmds.ls(sl=True)` 는 버텍스 같은 컴포넌트를 찍은 순서가 아니라 **인덱스 순서**로 준다 - vtx[12] 를 먼저
        찍고 vtx[5] 를 찍어도 [vtx[5], vtx[12]] 라 Start / End 가 뒤바뀌어 조인트가 반대로 생겼다(사용자 보고).
        이웃한 인덱스는 `vtx[5:6]` 처럼 한 줄로 합쳐 오기도 한다. Start 리스트가 Maya 의 Track Selection Order 를
        켜 두고(만들 때 set_order_tracking) 그 리스트의 `maya_selection()` = `ls(orderedSelection, flatten)` 으로 읽는다.
        (툴 창을 열기 **전에** 한 선택은 순서가 기록되지 않는다 - 다시 고르면 된다.)
        """
        return tsl.maya_selection() or []

    def on_div_select_startend(self):
        sel = self._picked(self.tsl_div_start)
        starts, ends = div_mgr.pairs_from_selection(sel)
        self.tsl_div_start.set_items(starts)
        self.tsl_div_end.set_items(ends)
        self.log("[OK] Select Start End : {0} pair(s)".format(len(starts)))

    def on_div_add_startend(self):
        sel = self._picked(self.tsl_div_start)
        if len(sel) != 2:
            self.log("[ERR] Add Start End : must select exactly 2 objects")
            cmds.warning("Must select 2 objects to Add")
            return
        self.tsl_div_start.append_unique([sel[0]])
        self.tsl_div_end.append_unique([sel[1]])
        self.log("[OK] Add Start End")

    def on_make_divided(self):
        starts = self.tsl_div_start.get_all_items()
        ends = self.tsl_div_end.get_all_items()
        num = self.sb_div_num.value()
        self._run("Make Joint Divided",
                  lambda: div_mgr.make_joints_divided(starts, ends, num))

    # ==============================================================
    # Handlers : Orient
    # ==============================================================

    def on_aim_select_startend(self):
        sel = self._picked(self.tsl_aim_start)
        starts, ends = div_mgr.pairs_from_selection(sel)
        self.tsl_aim_start.set_items(starts)
        self.tsl_aim_end.set_items(ends)
        self.log("[OK] Select Start End : {0} pair(s)".format(len(starts)))

    def on_aim_add_startend(self):
        sel = self._picked(self.tsl_aim_start)
        if len(sel) != 2:
            self.log("[ERR] Add Start End : must select exactly 2 objects")
            cmds.warning("Must select 2 objects to Add")
            return
        self.tsl_aim_start.append_unique([sel[0]])
        self.tsl_aim_end.append_unique([sel[1]])
        self.log("[OK] Add Start End")

    def _aim_root_mode(self):
        return self.rb_aim_root.isChecked()

    def _on_aim_mode_changed(self, *_args):
        """Chain : Start / End 리스트 + Start End 버튼, Root : Root 리스트 하나.

        buttonToggled 는 한 번 바꿀 때 두 번(꺼짐 / 켜짐) 온다 - 상태만 다시 읽으므로 무해하다.
        """
        root = self._aim_root_mode()
        self.tsl_aim_start.setVisible(not root)
        self.tsl_aim_end.setVisible(not root)
        self.w_aim_pair.setVisible(not root)
        self.tsl_aim_root.setVisible(root)

    def on_make_aim(self):
        poles = self.tsl_aim_pole.get_all_items()
        aim_axis = self.cmb_aim_axis.currentIndex() + 1  # 1-base (1=X,2=Y,3=Z)

        if self._aim_root_mode():
            roots = self.tsl_aim_root.get_all_items()
            if not roots:
                self.log("[ERR] Make Joint Aim : Root list is empty")
                return
            result = {}

            def _do():
                result["done"], result["messages"] = aim_mgr.make_joint_aim_roots(
                    roots, poles, aim_axis)

            self._run("Make Joint Aim (Root)", _do)
            for message in result.get("messages", []):
                self.log(message)
            if "done" in result:
                self.log("[OK] Make Joint Aim (Root) : {0} joint(s) under {1} root(s)".format(
                    result["done"], len(roots)))
            return

        starts = self.tsl_aim_start.get_all_items()
        ends = self.tsl_aim_end.get_all_items()
        result = {}

        def _do():
            result["done"], result["messages"] = aim_mgr.make_joint_aim(
                starts, ends, poles, aim_axis)

        self._run("Make Joint Aim", _do)
        for message in result.get("messages", []):
            self.log(message)

    def on_set_orient(self):
        joints = self.tsl_orient_set.get_all_items()
        axis_idx = self.cmb_orient_axis.currentIndex() + 1
        deg = self.dsb_orient_deg.value()
        self._run("Set joints orientation",
                  lambda: obj_mgr.set_joint_orient(joints, axis_idx, deg))

    def on_swap_ori_to_rot(self):
        self._swap_orient("joint orient -> rotate", "jointOrient", "rotate")

    def on_swap_rot_to_ori(self):
        self._swap_orient("rotate -> joint orient", "rotate", "jointOrient")

    def _swap_orient(self, title, attr_zero, attr_sum):
        """v03.15 - 두 값을 행렬로 합쳐 보이는 회전은 그대로 (core 참고)"""
        joints = self.tsl_orient_swap.get_all_items()
        result = {}

        def _do():
            result["messages"] = obj_mgr.swap_rotate_orient(joints, attr_zero, attr_sum)

        self._run(title, _do)
        for message in result.get("messages", []):
            self.log(message)

    # ==============================================================
    # Handlers : Chain
    # ==============================================================

    def on_chain_reverse(self):
        roots = self.tsl_chain_reverse.get_all_items()
        remove_origin = self.cb_remove_origin.isChecked()
        self._run("Reverse joint chain",
                  lambda: hair_mgr.reverse_joints(roots, remove_origin))

    def on_ikc_select_startend(self):
        sel = self._picked(self.tsl_ikc_start)
        starts, ends = div_mgr.pairs_from_selection(sel)
        self.tsl_ikc_start.set_items(starts)
        self.tsl_ikc_end.set_items(ends)
        self.log("[OK] Select Start End : {0} pair(s)".format(len(starts)))

    def on_ikc_add_startend(self):
        sel = self._picked(self.tsl_ikc_start)
        if len(sel) != 2:
            self.log("[ERR] Add Start End : must select exactly 2 objects")
            cmds.warning("Must select 2 objects to Add")
            return
        self.tsl_ikc_start.append_unique([sel[0]])
        self.tsl_ikc_end.append_unique([sel[1]])
        self.log("[OK] Add Start End")

    def on_ikc_add_with_pole(self):
        """start / end / pole 셋을 한 번에 한 줄씩 넣는다.

        MEL 원본에는 없던 경로다. 폴 타깃까지 있는 체인은 세 리스트를 따로 채우는 것이
        번거롭고, 순서가 어긋나면 엉뚱한 체인에 폴이 걸린다.
        """
        sel = self._picked(self.tsl_ikc_start)
        if len(sel) != 3:
            self.log("[ERR] Add with Pole : must select exactly 3 objects "
                     "(start joint, end joint, pole target)")
            cmds.warning("Must select 3 objects: start, end, pole target")
            return
        self.tsl_ikc_start.append_unique([sel[0]])
        self.tsl_ikc_end.append_unique([sel[1]])
        self.tsl_ikc_pole.append_unique([sel[2]])
        self.log("[OK] Add with Pole : {0} / {1} / {2}".format(*sel))

    def on_ikc_create(self):
        results, messages = ikc_mgr.create_ik_handles(
            self.tsl_ikc_start.get_all_items(),
            self.tsl_ikc_end.get_all_items(),
            self.tsl_ikc_pole.get_all_items(),
            solver=self.cmb_ikc_solver.currentText(),
            handle_suffix=self.le_ikc_suffix.text(),
            rename_effector=self.chk_ikc_rename_eff.isChecked(),
            sticky=self.chk_ikc_sticky.isChecked())
        self._log_all(messages)

        handles = [r["handle"] for r in results
                   if r["handle"] and cmds.objExists(r["handle"])]
        if handles and self.chk_ikc_select.isChecked():
            cmds.select(handles, replace=True)

    # ==============================================================
    # Handlers : Curve
    # ==============================================================

    def on_curve_separate(self):
        curves = self.tsl_curve_edit.get_all_items()
        self._run("Separate Curve",
                  lambda: hair_mgr.separate_curves(curves))

    def on_curve_remove(self):
        curves = self.tsl_curve_edit.get_all_items()
        max_len = self.dsb_max_len.value()
        self._run("Remove Curve",
                  lambda: hair_mgr.remove_curves_by_length(curves, max_len))

    def on_curve_rebuild(self):
        curves = self.tsl_curve_edit.get_all_items()
        interval = self.dsb_interval.value()
        max_jnts = self.sb_max_jnts.value()
        self._run("Rebuild Curve",
                  lambda: hair_mgr.rebuild_curves_by_interval(curves, interval, max_jnts))

    def on_clusters(self):
        curves = self.tsl_curve_cluster.get_all_items()
        self._run("Clusters", lambda: crv_mgr.clusters_to_curves(curves))

    # ==============================================================
    # Handlers : Select
    # ==============================================================

    def on_select_unused(self):
        joints = self.tsl_select_unused.get_all_items()
        unused = hair_mgr.unused_joints(joints)
        self.tsl_select_unused.select_by_texts(unused)
        if unused:
            cmds.select(unused)
        else:
            cmds.select(clear=True)
        self.log("[OK] Select Unused Joints : {0}".format(len(unused)))
