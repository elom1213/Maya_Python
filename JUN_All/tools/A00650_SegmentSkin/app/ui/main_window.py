# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - 툴 창 (계획서 §7)
"""
조인트마다 plane 을 두고, plane 으로 메시를 나눠 바인딩한다 (Kangaroo Segments 의 Create · Mirror · SkinCluster 재구현).
원본 코드는 쓰지 않았다 - 알고리즘을 다시 구현한다. 계획서 docs/plans/A00650_SegmentSkin_plan.md.

탭: Planes(S2) · Mirror(S5) · Skin(S4) · Proxy(S8~S9). 아직 없는 탭은 안내 문구만 둔다.
모든 UI 문자열은 영어. (한국어는 주석/독스트링만)
"""

from Framework.qt.qt import *
from Framework.qt.maya_window import maya_main_window
from Framework.qt.MOD_log_qt_v01 import JUN_mod_log_qt_v01
from Framework.qt.MOD_menuBar_qt_v01 import JUN_mod_menuBar_qt_v01
from Framework.qt.MOD_tabFit_qt_v01 import JUN_mod_tabFit_qt_v01

from tools.A00650_SegmentSkin.app.config.version import VERSION, LAST_UPDATE

WINDOW_OBJECT_NAME = "JUN_A00650_SegmentSkin_window"

#: 탭 (이름, 툴팁) - 순서 = 작업 흐름
TABS = (
    ("Planes", "Make a plane on each joint, edit their shape, priority and normal."),
    ("Mirror", "Mirror plane shapes left <-> right (pairs found by name or position)."),
    ("Skin", "Split the meshes by the planes and bind them (new or existing skinCluster)."),
    ("Proxy", "Make a proxy mesh per joint from the same split."),
)


def _placeholder(note):
    page = QWidget()
    lay = QVBoxLayout(page)
    label = QLabel(note)
    label.setAlignment(Qt.AlignCenter)
    label.setEnabled(False)
    lay.addWidget(label)
    lay.addStretch(1)
    return page


class MainWindow(QWidget):

    def __init__(self):
        super().__init__(maya_main_window())
        self.setObjectName(WINDOW_OBJECT_NAME)
        self.setWindowTitle("A00650 SegmentSkin v{0}".format(VERSION))
        self.setWindowFlags(Qt.Window)
        self.resize(620, 820)
        self.build_ui()
        self._install_scene_callbacks()

    # ==================================================================
    # UI
    # ==================================================================

    def build_ui(self):
        root = QVBoxLayout(self)

        self.menu_bar = JUN_mod_menuBar_qt_v01(tool_file=__file__)
        help_menu = self.menu_bar.addMenu("Help")
        help_menu.addAction("About").triggered.connect(self.show_about)
        root.addWidget(self.menu_bar)

        desc = QLabel(
            "Put a plane on each joint, then split the meshes by the planes\n"
            "and bind them. Works on any joints you list - no naming rules.")
        desc.setAlignment(Qt.AlignCenter)
        root.addWidget(desc)

        # 로그를 먼저 만든다 - 탭들이 만들 때부터 로그를 쓴다
        self.log_view = JUN_mod_log_qt_v01(window_title="SegmentSkin - Log",
                                           object_name="JUN_A00650_SegmentSkin_log_window")
        self.log_view.setMinimumHeight(90)

        self.tabs = QTabWidget()
        self.pages = {}
        for index, (name, tip) in enumerate(TABS):
            page = self._build_page(name)
            self.tabs.addTab(page, name)
            self.tabs.setTabToolTip(index, tip)
            self.pages[name] = page
        root.addWidget(self.tabs, 2)
        root.addWidget(self.log_view, 1)
        self.tab_fit = JUN_mod_tabFit_qt_v01(self, self.tabs)

    def _build_page(self, name):
        if name == "Planes":
            from tools.A00650_SegmentSkin.app.ui.planes_tab import PlanesTab
            self.planes_tab = PlanesTab(self.log)
            return self.planes_tab
        if name == "Mirror":
            from tools.A00650_SegmentSkin.app.ui.mirror_tab import MirrorTab
            self.mirror_tab = MirrorTab(self.log, self.planes_tab)
            return self.mirror_tab
        if name == "Skin":
            from tools.A00650_SegmentSkin.app.ui.skin_tab import SkinTab
            self.skin_tab = SkinTab(self.log, self.planes_tab)
            return self.skin_tab
        from tools.A00650_SegmentSkin.app.ui.proxy_tab import ProxyTab
        self.proxy_tab = ProxyTab(self.log, self.planes_tab)
        return self.proxy_tab

    # ==================================================================
    # 공용
    # ==================================================================

    def log(self, text):
        try:
            self.log_view.appendPlainText(text)
        except Exception:                                  # noqa: BLE001
            print(text)

    def show_about(self):
        QMessageBox.information(
            self, "About",
            "A00650 SegmentSkin v{0}\nLast update : {1}\n\n"
            "Puts a plane on each joint and splits the meshes by the planes to bind them.\n"
            "Works on the joints you list - no group or naming rules, same-named joints are fine.\n\n"
            "An independent implementation of the ideas of the Segments tab of\n"
            "Kangaroo Builder (no original code is used).".format(VERSION, LAST_UPDATE))

    def _install_scene_callbacks(self):
        """Preview 는 보기 전용 임시 복제본 - 저장 · 새 씬 · 열기 전에 끈다(씬에 남기지 않는다)."""
        import maya.api.OpenMaya as om
        self._scene_cbs = []
        for msg in (om.MSceneMessage.kBeforeSave, om.MSceneMessage.kBeforeNew, om.MSceneMessage.kBeforeOpen):
            try:
                self._scene_cbs.append(om.MSceneMessage.addCallback(msg, self._preview_off))
            except Exception:                              # noqa: BLE001
                pass

    def _preview_off(self, *_):
        if getattr(self, "skin_tab", None) is not None:
            self.skin_tab.preview_off()

    def closeEvent(self, event):
        try:
            self._preview_off()
            import maya.api.OpenMaya as om
            for cb in getattr(self, "_scene_cbs", []):
                try:
                    om.MMessage.removeCallback(cb)
                except Exception:                          # noqa: BLE001
                    pass
            self._scene_cbs = []
            for page in self.pages.values():
                if hasattr(page, "shutdown"):
                    page.shutdown()
        finally:
            super().closeEvent(event)
