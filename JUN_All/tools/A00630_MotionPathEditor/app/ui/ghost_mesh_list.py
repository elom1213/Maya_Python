# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00630_MotionPathEditor - 고스트 메시 리스트 (v01.29, mesh ghost 계획서 §3-10)
"""
공용 TSL(JUN_mod_tsl_qt_v01) 의 하위 클래스. 공용 위젯은 선택을 펼쳐(`ls -fl`) **페이스마다 한 줄**을 넣는다 -
손 페이스 2,000 개 = 2,000 줄. 고스트는 **메시 한 줄 + 그 메시의 페이스 부분집합**이어야 하므로
`Set Selected` / `Add` 가 읽는 선택만 바꾼다.

⚠ 공용 위젯의 비공개 메서드 `_maya_selection` · `_on_select` · `_on_add` 를 덮어쓴다. 공용 위젯이 바뀌면
tests/test_mesh_ghost_ui.py 의 페이스 Set Selected 시험이 깨지게 해 두었다.
super() 는 인자 없이만 쓴다 (메모 reload-stale-instance-super).
"""

from Framework.qt import JUN_mod_tsl_qt

from tools.A00630_MotionPathEditor.app.core import mesh_ghost


class GhostMeshList(JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01):

    def __init__(self, *args, **kwargs):
        self.picked = {}                    # {트랜스폼 긴 이름: {셰이프 긴 이름: set 또는 None}} - 마지막 Set / Add 의 선택
        self.skipped = []                   # 메시가 아니어서 뺀 것
        self.last_action = None             # "set" / "add"
        #: 버튼 처리 직후 부른다 on_picked(action, [(셰이프, faces)], skipped). 이미 있는 메시를 Add 하면 줄이 늘지 않아
        #: 모델 신호가 오지 않으므로(공용 위젯 append_unique) 신호 대신 이 콜백으로 넘긴다.
        self.on_picked = None
        super().__init__(*args, **kwargs)

    def _maya_selection(self):
        """현재 선택 → 메시 트랜스폼 이름 (메시마다 한 줄). 페이스는 picked 에 남긴다 (펼치지 않는다)."""
        self.picked, self.skipped = mesh_ghost.faces_from_selection()
        return list(self.picked)

    def _on_select(self):
        self.last_action = "set"
        super()._on_select()
        self._emit()

    def _on_add(self):
        self.last_action = "add"
        super()._on_add()
        self._emit()

    def _emit(self):
        if self.on_picked is not None:
            self.on_picked(*self.take())

    def take(self):
        """창이 리스트 변경을 처리할 때 한 번 가져간다: (action, [(셰이프, faces)], skipped). 버튼이 아닌 변경이면 action None."""
        action, picked, skipped = self.last_action, self.picked, self.skipped
        self.last_action, self.picked, self.skipped = None, {}, []
        entries = [(shape, faces) for per in picked.values() for shape, faces in per.items()]
        return action, entries, skipped
