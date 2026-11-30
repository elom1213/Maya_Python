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
        self.node_cbs = {}          # v01.25 {경로 키: dirty 콜백 id} - 대상이 dirty 가 되면 check_live
        self.live_pending = False
        self.interactive = om.MGlobal.mayaState() == om.MGlobal.kInteractive
        self.queue_pending = False  # v01.26 나눠 굽기 idle 예약
        self.time_tick = False      # v01.27 이번 틱에 시간이 바뀌었다 (스크럽 - 커브 패스를 건너뛴다)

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
        self.manager.request_idle = self.schedule_queue        # v01.26
        if self.sync_nodes not in self.manager.listeners:
            self.manager.listeners.append(self.sync_nodes)     # v01.25 경로가 바뀌면(그릴 때마다 싸게 비교) 콜백도 맞춘다
        self.sync_nodes()

    def stop(self):
        for cid in self.ids:
            try:
                om.MMessage.removeCallback(cid)
            except Exception:                              # noqa: BLE001
                pass
        self.ids = []
        if self.sync_nodes in self.manager.listeners:
            self.manager.listeners.remove(self.sync_nodes)
        if self.manager.request_idle == self.schedule_queue:
            self.manager.request_idle = None
        self._drop_node_cbs(list(self.node_cbs))

    # ---------------------------------------------------------------- v01.25 키가 아닌 수정 (계획서 §9 V2)
    # 표시용 속성 - 이것만 dirty 면 움직임과 무관
    QUIET_ATTRS = ("visibility", "lodVisibility", "intermediateObject", "template", "ghosting", "instObjGroups",
                   "message", "isHistoricallyInteresting", "caching", "frozen", "nodeState", "overrideEnabled",
                   "drawOverride", "overrideDisplayType", "overrideColor", "useOutlinerColor", "outlinerColor",
                   "hiddenInOutliner", "selectionChildHighlighting", "renderInfo", "renderLayerInfo", "identification",
                   "boundingBox", "center", "objectColor", "wireColorRGB", "useObjectColor", "displayHandle",
                   "displayLocalAxis", "displayRotatePivot", "displayScalePivot", "showManipDefault")

    def sync_nodes(self):
        """경로 대상과 **그 DAG 조상 전부**에 dirty 콜백 (노드마다 하나, 여러 경로가 같이 쓴다).
        조상의 정적 값을 바꾸면 자식(대상) 쪽 콜백은 오지 않는다(실측: holder.scaleX → j3 콜백 0건) - 그래서 조상에도 건다.
        연결로 들어오는 변화(컨스트레인트 등)는 그 연결을 받는 조상 · 대상에서 온다."""
        want = set()
        for c in self.manager.cache_list():
            try:
                sel = om.MSelectionList()
                sel.add(c.node)
                path = sel.getDagPath(0)
            except Exception:                              # noqa: BLE001
                continue
            while path.length() > 0:
                want.add(path.fullPathName())
                path.pop()
        self._drop_node_cbs([k for k in self.node_cbs if k not in want])
        for name in want:
            if name in self.node_cbs:
                continue
            try:
                sel = om.MSelectionList()
                sel.add(name)
                self.node_cbs[name] = om.MNodeMessage.addNodeDirtyPlugCallback(sel.getDependNode(0), self._node_dirty)
            except Exception:                              # noqa: BLE001
                pass

    def _drop_node_cbs(self, keys):
        for k in keys:
            cid = self.node_cbs.pop(k, None)
            if cid is not None:
                try:
                    om.MMessage.removeCallback(cid)
                except Exception:                          # noqa: BLE001
                    pass

    def _node_dirty(self, node, plug, *args):
        """dirty 전파 도중에 불린다 - 여기서 평가하지 않는다. 표시만 하고 idle 에 check_live."""
        if self.busy or self.live_pending:
            return
        try:
            if oma.MAnimControl.isPlaying():
                return                                     # 재생 중엔 매 프레임 dirty - 보지 않는다
            name = plug.partialName(useLongNames=True)
        except Exception:                                  # noqa: BLE001
            return
        if name.startswith(self.QUIET_ATTRS):
            return
        self.live_pending = True
        if self.interactive:
            cmds.evalDeferred(self.check_live, lowestPriority=True)
        # 배치(mayapy)는 evalDeferred 가 바로 돈다 = dirty 전파 도중 평가 → 표시만, 시험이 check_live() 를 직접 부른다

    # ---------------------------------------------------------------- v01.26 나눠 굽기 (계획서 §9 V3)
    def schedule_queue(self):
        """큐가 생겼다 - idle 에 조금씩 굽는다. 배치(mayapy)는 evalDeferred 가 바로 돌아 나눠지지 않으므로 시험이 직접 부른다."""
        if self.queue_pending or not self.interactive:
            return
        self.queue_pending = True
        cmds.evalDeferred(self.run_queue, lowestPriority=True)

    def run_queue(self):
        self.queue_pending = False
        if not self.manager.queue:
            return
        if self.busy:                                      # 편집 중 - 끝나면 다시
            self.schedule_queue()
            return
        try:
            more = self.manager.process_queue()
        except Exception as exc:                           # noqa: BLE001
            self.manager.log("[WARN] Background re-bake failed : {0}".format(exc))
            self.manager.queue = {}
            return
        if more:
            self.schedule_queue()

    def check_live(self):
        """idle: 밀린 커브 갱신을 먼저 하고(같은 편집을 영구 변화로 오판하지 않게) 경로마다 실제 위치와 맞춰 본다."""
        self.live_pending = False
        if self.busy:
            return
        flushed = False
        if self._pending or self._edited or self._edited_all:
            self.flush()
            flushed = True
        # v01.27 - 끄는 도중엔 커브 알림이 오지 않는다 → 커브를 직접 비교(커브 패스). 시간만 바뀐 틱 · 방금 알림을 처리한 틱은 건너뛴다
        curve_pass = not self.time_tick and not flushed
        self.time_tick = False
        try:
            self.manager.check_live(curve_pass=curve_pass)
        except Exception as exc:                           # noqa: BLE001
            self.manager.log("[WARN] Live check failed : {0}".format(exc))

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
        self.time_tick = True
        if not self.busy:
            self.manager.clear_live()                      # v01.25 키 없는 포즈는 시간이 바뀌면 사라진다
            self.manager.redraw()

    def _before_save(self, *args):
        self.manager.hide_for_save()

    def _after_save(self, *args):
        self.manager.show_after_save()

    def _scene_change(self, *args):
        if self.on_scene_change is not None:
            self.on_scene_change()
