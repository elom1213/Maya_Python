# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - 메시 리스트 (공용 TSL 하위 클래스, 계획서 §7-4)
"""
공용 TSL 은 컴포넌트를 펼쳐(`ls -fl`) **버텍스마다 한 줄**을 넣는다. Skin / Proxy 탭은 **메시 한 줄 + 고른 버텍스**여야 하므로
`_maya_selection` 을 바꾼다(A00630 GhostMeshList 와 같은 방식). 버텍스 · 에지 · 페이스는 버텍스 id 로 바꿔 기억한다.
같은 메시를 다시 Add 하면 버텍스를 합친다. 행 툴팁에 버텍스 수.

⚠ 공용 위젯의 비공개 메서드 `_maya_selection` 을 덮어쓴다 - tests/test_ui_offscreen.py 의 Skin 탭 시험이 지킨다.
"""

import maya.cmds as cmds

from Framework.qt import JUN_mod_tsl_qt
from Framework.qt.qt import *

from tools.A00650_SegmentSkin.app.core import skin_writer as sw
from tools.A00650_SegmentSkin.app.core import segment_data as sd


class MeshList(JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01):

    def __init__(self, *args, **kwargs):
        #: {메시 트랜스폼 풀패스: 버텍스 id 집합 | None(전체)}
        self.components = {}
        self._mode = None
        super().__init__(*args, **kwargs)

    def _maya_selection(self):
        entries, skipped = sw.entries_from_selection(cmds.ls(sl=True, l=True) or [])
        if skipped:
            self._log("[Info] Not meshes, skipped: {0}".format(
                ", ".join(sd.short_name(s) for s in skipped[:8]) + (" ..." if len(skipped) > 8 else "")))
        if self._mode == "set":
            self.components = {}
        for mesh, ids in entries:
            if ids is None or (mesh in self.components and self.components[mesh] is None):
                self.components[mesh] = None                     # 메시 전체가 이긴다
            else:
                self.components[mesh] = set(ids) | (self.components.get(mesh) or set())
        return [m for m, _ in entries]

    def _on_select(self):
        self._mode = "set"
        super()._on_select()
        self._mode = None
        self._tooltips()

    def _on_add(self):
        self._mode = "add"
        super()._on_add()
        self._mode = None
        self._tooltips()

    def _tooltips(self):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            node = self._node_of(item)
            path = (cmds.ls(node, l=True) or [node])[0] if node else None
            ids = self.components.get(path)
            item.setToolTip("{0}\n{1}".format(path, "whole mesh" if ids is None else "{0} vertices".format(len(ids))))

    def entries(self):
        """[(메시 풀패스, 버텍스 id 집합 | None)] - 씬에서 사라진 것은 빠진다."""
        out = []
        for n in self.get_all_nodes():
            found = cmds.ls(n, l=True) or []
            if len(found) != 1:
                continue
            mesh = found[0]
            out.append((mesh, self.components.get(mesh)))
        return out
