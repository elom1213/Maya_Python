# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00630_MotionPathEditor - 바뀌면 다시 그리기 (계획서 §4-8)
"""
| 바뀌는 것 | 감지 | 처리 |
| 애님 커브 (그래프 에디터 · 다른 툴) | MAnimMessage.addAnimCurveEditedCallback | idle 에 refresh_all 한 번 (v01.16 바뀐 커브 목록을 넘긴다 - 위쪽 컨트롤러 커브면 그 프레임만 다시 굽기) |
| undo / redo | MEventMessage "Undo" / "Redo" | idle 에 refresh_all 한 번 (v01.16 무엇이 바뀌었는지 모른다 → 상류 전부 비교) |
| 현재 시간 | MEventMessage "timeChanged" | 현재 프레임 점만 (redraw) |
| 저장 | MSceneMessage before / after save | 그리기 노드를 잠깐 지웠다 다시 (파일에 플러그인 requires 가 안 써지게) |
| 새 씬 · 열기 | MSceneMessage before new / open | 툴 상태 정리 (on_scene_change 콜백) |

콜백 안에서는 씬을 바꾸지 않고 "다시 할 일" 만 표시한다. 실제 계산은 `evalDeferred(lowestPriority)` 로 idle 에서 한 번
(여러 콜백이 몰려도 한 번). 편집 세션이 도는 동안(busy)은 무시한다 - 세션이 직접 갱신한다.
"""

import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma
import maya.cmds as cmds


class Watcher(object):

    def __init__(self, manager, on_scene_change=None):
        self.manager = manager
        self.on_scene_change = on_scene_change
        self.ids = []
        self.busy = False
        self._pending = False
        self._edited = []           # v01.16 idle 까지 모은 바뀐 커브 (MObjectHandle)
        self._edited_all = False    # v01.16 undo / redo - 무엇이 바뀌었는지 모른다
        self._after_undo = False    # v01.17 undo / redo 뒤 - 굽고 나서 현재 프레임 실제 값과 맞춰 본다
        self.on_after_undo = None   # v01.19 undo / redo 뒤 갱신이 끝나면 부른다 (Debug > Undo probe)

    def start(self):
        if self.ids:
            return
        self.ids.append(oma.MAnimMessage.addAnimCurveEditedCallback(self._curves_edited))
        for event in ("Undo", "Redo"):
            self.ids.append(om.MEventMessage.addEventCallback(event, self._undo_redo))
        self.ids.append(om.MEventMessage.addEventCallback("timeChanged", self._time_changed))
        self.ids.append(om.MSceneMessage.addCallback(om.MSceneMessage.kBeforeSave, self._before_save))
        self.ids.append(om.MSceneMessage.addCallback(om.MSceneMessage.kAfterSave, self._after_save))
        for msg in (om.MSceneMessage.kBeforeNew, om.MSceneMessage.kBeforeOpen):
            self.ids.append(om.MSceneMessage.addCallback(msg, self._scene_change))

    def stop(self):
        for cid in self.ids:
            try:
                om.MMessage.removeCallback(cid)
            except Exception:                              # noqa: BLE001
                pass
        self.ids = []

    # ---------------------------------------------------------------- 콜백
    def _curves_edited(self, curves, *args):
        if self.busy:
            return
        self.note_curves(curves)
        self._schedule()

    def note_curves(self, curves):
        """바뀐 커브를 모아 둔다 (시험은 헤드리스에서 콜백 대신 직접 부른다)."""
        for i in range(len(curves)):
            try:
                self._edited.append(om.MObjectHandle(curves[i]))
            except Exception:                              # noqa: BLE001
                self._edited_all = True

    def _undo_redo(self, *args):
        if self.busy:
            return
        self._edited_all = True
        self._after_undo = True
        if self._pending:
            return
        self._pending = True
        # v01.17 - idle 을 한 번 더 미룬다: 마야가 undo 뒤처리(다시 계산 표시)를 끝낸 다음 굽는다 (사용자 GUI 보고:
        # Ctrl+Z 뒤 경로가 안 따라오고 Refresh 하면 맞음). mayapy 에서는 evalDeferred 가 바로 돈다.
        cmds.evalDeferred(lambda: cmds.evalDeferred(self.flush, lowestPriority=True), lowestPriority=True)

    def _schedule(self, *args):
        if self.busy or self._pending:
            return
        self._pending = True
        cmds.evalDeferred(self.flush, lowestPriority=True)

    def _take_edited(self):
        """refresh_all 에 넘길 edited : 모은 커브 목록, 모르면(undo · redo · 아무것도 안 모임) None."""
        handles, everything = self._edited, self._edited_all
        self._edited, self._edited_all = [], False
        if everything or not handles:
            return None
        seen, out = set(), []
        for h in handles:
            if not h.isValid() or not h.isAlive():
                return None                                # 지워진 커브 - 전부 비교
            if h.hashCode() not in seen:
                seen.add(h.hashCode())
                out.append(h.object())
        return out

    def flush(self):
        """미뤄 둔 갱신 (idle). 시험에서는 직접 부른다."""
        self._pending = False
        if self.busy:
            return
        after_undo, self._after_undo = self._after_undo, False
        edited = self._take_edited()
        try:
            self.manager.refresh_all(edited=edited, after_undo=after_undo)
            if after_undo and self.on_after_undo is not None:
                self.on_after_undo()
        except Exception as exc:                           # noqa: BLE001
            self.manager.log("[WARN] Path refresh failed : {0}".format(exc))

    def _time_changed(self, *args):
        if not self.busy:
            self.manager.redraw()

    def _before_save(self, *args):
        self.manager.hide_for_save()

    def _after_save(self, *args):
        self.manager.show_after_save()

    def _scene_change(self, *args):
        if self.on_scene_change is not None:
            self.on_scene_change()
