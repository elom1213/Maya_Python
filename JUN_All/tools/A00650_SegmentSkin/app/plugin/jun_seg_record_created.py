# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - "이미 만든 노드" 를 undo 한 번으로 등록하는 명령 `segRecordCreated` (S8 Proxy)
"""
마야는 한 undo 묶음 안에서 **복제 + 면 지우기를 두 번 이상** 하면 redo 때 두 번째부터 재현하지 못한다(2026-12-01 실측:
undo 는 되지만 redo 하면 그룹만 남고 조각이 없다). 그래서 프록시는 undo 기록을 끄고 만든 뒤, 이 명령으로 결과 노드만 등록한다.

  doIt   : 노드는 이미 있다. MDagModifier.deleteNode(DAG 는 즉시 지운다) 뒤 바로 undoIt 으로 되살려 둔다.
  undoIt : modifier.doIt()   → 노드를 지운다
  redoIt : modifier.undoIt() → 노드를 연결까지 그대로 되살린다

데이터는 weights_bridge 로 받는다: {"nodes": [풀패스, ...]} (DAG 최상위만 - 자식은 함께 지워지고 함께 돌아온다).
"""

import maya.api.OpenMaya as om

from tools.A00650_SegmentSkin.app.core import weights_bridge

maya_useNewAPI = True

PLUGIN_VERSION = "1.0"


class SegRecordCreatedCmd(om.MPxCommand):

    kPluginCmdName = "segRecordCreated"

    def __init__(self):
        om.MPxCommand.__init__(self)
        self._mod = None

    @staticmethod
    def creator():
        return SegRecordCreatedCmd()

    def doIt(self, args):
        payload = weights_bridge.take()
        if not payload or not payload.get("nodes"):
            return
        self._mod = om.MDagModifier()
        sel = om.MSelectionList()
        for path in payload["nodes"]:
            try:
                sel.add(path)
            except Exception:                              # noqa: BLE001
                continue
        for i in range(sel.length()):
            self._mod.deleteNode(sel.getDependNode(i))
        # DAG 노드의 deleteNode 는 **바로 지운다**(2026-12-01 실측) - 곧바로 되살려 둔다. 이후 doIt / undoIt 를 번갈아 부르면 된다.
        self._mod.undoIt()

    def undoIt(self):
        if self._mod is not None:
            self._mod.doIt()

    def redoIt(self):
        if self._mod is not None:
            self._mod.undoIt()

    def isUndoable(self):
        return self._mod is not None


def initializePlugin(plugin):
    fn = om.MFnPlugin(plugin, "Ji Hun Park", PLUGIN_VERSION, "Any")
    fn.registerCommand(SegRecordCreatedCmd.kPluginCmdName, SegRecordCreatedCmd.creator)


def uninitializePlugin(plugin):
    fn = om.MFnPlugin(plugin)
    fn.deregisterCommand(SegRecordCreatedCmd.kPluginCmdName)
