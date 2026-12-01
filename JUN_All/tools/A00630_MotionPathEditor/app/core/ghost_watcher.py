# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00630_MotionPathEditor - 메시 고스트 전용 감시 (v01.29, 경로 Watcher 와 독립)
"""
경로 Watcher(watcher.py) 와 **콜백 · idle 예약이 따로**다 - 고스트 계산이 경로 갱신 뒤에 줄 서거나 경로를 다시 굽게 하지 않고,
경로 쪽 무거운 갱신도 고스트를 부르지 않는다 (사용자 결정 2026-12-01: 서로의 성능에 영향이 없게).

| 바뀌는 것 | 감지 | 처리 |
| 애님 커브 (어느 커브든 - 리그 전체가 메시에 닿을 수 있다) | MAnimMessage.addAnimCurveEditedCallback | 캐시 버림 → idle 에 굽기 |
| undo / redo | MEventMessage Undo / Redo | 캐시 버림 + prime → idle 두 번 미룬 뒤 굽기 |
| 뷰포트 조작 놓기 (키 없는 컨트롤러 이동 포함) | MEventMessage DragRelease | 캐시 버림 → idle |
| 현재 시간 | timeChanged | 있는 프레임은 바로 그리기, 없는 것만 idle 에 |
| 재생 멈춤 | MConditionMessage playingBack (GUI 만, 없으면 건너뜀) | 다시 그리기 |
| 저장 | before / after save | 그리기 노드를 지웠다가 다시 |

굽기는 idle 에 BUDGET(30 ms) 씩 - 가까운 프레임부터. 편집 세션이 도는 동안(is_busy)은 미룬다.
**스크럽 중에는 굽지 않는다**: 시간이 바뀐 뒤 SETTLE(0.25 초) 동안 그대로일 때만 굽는다. 무거운 리그는 고스트 한 프레임이
리그 한 프레임 평가와 같아서(실측 Vivian 씬 메시 3 개 236 ms/프레임) 끄는 중에 구우면 타임 슬라이더가 끊긴다.
"""

import time


import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma
import maya.cmds as cmds

from . import mesh_ghost

#: 시간 변경 뒤 이만큼 조용해야 굽는다 (초)
SETTLE = 0.25


class GhostWatcher(object):

    def __init__(self, ghost, is_busy=None):
        self.ghost = ghost
        self.is_busy = is_busy or (lambda: False)
        self.ids = []
        self.pending = False
        self.interactive = om.MGlobal.mayaState() == om.MGlobal.kInteractive
        self.last_time_change = 0.0         # time.perf_counter() - 스크럽 중인지

    def start(self):
        if self.ids:
            return
        self.ids.append(oma.MAnimMessage.addAnimCurveEditedCallback(self._curves_edited))
        for event in ("Undo", "Redo"):
            self.ids.append(om.MEventMessage.addEventCallback(event, self._undo_redo))
        self.ids.append(om.MEventMessage.addEventCallback("DragRelease", self._dirty))
        self.ids.append(om.MEventMessage.addEventCallback("timeChanged", self._time_changed))
        self.ids.append(om.MSceneMessage.addCallback(om.MSceneMessage.kBeforeSave, self._before_save))
        self.ids.append(om.MSceneMessage.addCallback(om.MSceneMessage.kAfterSave, self._after_save))
        try:                                               # GUI 마야에만 있는 조건 (mayapy 목록에는 없다)
            self.ids.append(om.MConditionMessage.addConditionCallback("playingBack", self._playing))
        except Exception:                                  # noqa: BLE001
            pass

    def stop(self):
        for cid in self.ids:
            try:
                om.MMessage.removeCallback(cid)
            except Exception:                              # noqa: BLE001
                pass
        self.ids = []

    # ---------------------------------------------------------------- idle
    def schedule(self):
        """idle 에 굽기 한 번. mayapy 는 evalDeferred 가 바로 돌아 나눠지지 않으므로 시험은 run 을 직접 부른다."""
        if self.pending:
            return
        self.pending = True
        cmds.evalDeferred(self.run, lowestPriority=True)

    def run(self):
        self.pending = False
        if self.is_busy():                                 # 경로 드래그 · Speed 획 중 - 끝나면 다시
            if self.interactive:
                self.schedule()
            return
        if self.interactive and time.perf_counter() - self.last_time_change < SETTLE:
            self.schedule()                                # 스크럽 중 - 시간이 멈추면 굽는다
            return
        try:
            more = self.ghost.update(budget=mesh_ghost.BUDGET)
        except Exception as exc:                           # noqa: BLE001
            self.ghost.log("[WARN] Ghost update failed : {0}".format(exc))
            return
        for fn in list(self.ghost.listeners):
            try:
                fn()
            except Exception:                              # noqa: BLE001
                pass
        if more and self.interactive:
            self.schedule()

    # ---------------------------------------------------------------- 콜백 (씬을 바꾸지 않고 표시만)
    def _curves_edited(self, *args):
        if not self.ghost.items:
            return
        self.ghost.invalidate()
        self.schedule()

    def _dirty(self, *args):
        if not self.ghost.items:
            return
        self.ghost.invalidate()
        self.schedule()

    def _undo_redo(self, *args):
        if not self.ghost.items:
            return
        self.ghost.invalidate(prime=True)
        if self.pending:
            return
        self.pending = True
        # 경로 Watcher 와 같은 이유로 idle 을 한 번 더 미룬다 (마야가 undo 뒤처리를 끝낸 뒤 굽는다)
        cmds.evalDeferred(lambda: cmds.evalDeferred(self.run, lowestPriority=True), lowestPriority=True)

    def _time_changed(self, *args):
        if not self.ghost.items:
            return
        self.last_time_change = time.perf_counter()
        try:
            more = self.ghost.update(compute=False)        # 이미 구운 프레임은 이 틱에 바로 그린다
        except Exception:                                  # noqa: BLE001
            return
        if more:
            self.schedule()

    def _playing(self, *args):
        if self.ghost.items:
            self.schedule()

    def _before_save(self, *args):
        self.ghost.hide_for_save()

    def _after_save(self, *args):
        self.ghost.show_after_save()
        if self.ghost.items:
            self.schedule()
