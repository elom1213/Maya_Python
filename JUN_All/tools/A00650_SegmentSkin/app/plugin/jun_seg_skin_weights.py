# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - undo 되는 skinCluster 웨이트 일괄 쓰기 (OpenMaya 2.0 명령 `segSkinSetWeights`)
"""
`MFnSkinCluster.setWeights` 는 빠르지만 undo 에 잡히지 않는다. 버텍스마다 setAttr 하면 undo 는 되지만
실씬 Body(19,709 vtx · 62 joints)가 5.6 s 걸렸다(계획서 §7-6 7: 3 s 넘으면 이 방식). 이 명령은 doIt 에서 옛 웨이트를 들고
setWeights 로 쓰고, undoIt / redoIt 으로 마야 undo 큐에 들어간다(Ctrl+Z / Ctrl+Y). undo_chunk 안에서 다른 cmds 와 한 스텝이 된다.

데이터는 weights_bridge 로 받는다: {"skin": 이름, "shape": 풀패스, "ids": [int], "weights": [float] (len(ids) × n_inf, 행 우선)}
열 순서 = influenceObjects() 순서(물리 인덱스 - Framework.core.maya_skin 주석 참고).
loadPlugin 으로 읽힌 .py 에는 __file__ 이 없다(메모 maya-loadplugin-no-file) - 경로 계산 없이 canonical import 만.
"""

import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma

from tools.A00650_SegmentSkin.app.core import weights_bridge

maya_useNewAPI = True

PLUGIN_VERSION = "1.0"


def _fn(skin):
    sel = om.MSelectionList()
    sel.add(skin)
    return oma.MFnSkinCluster(sel.getDependNode(0))


def _dag(path):
    sel = om.MSelectionList()
    sel.add(path)
    return sel.getDagPath(0)


class SegSkinSetWeightsCmd(om.MPxCommand):

    kPluginCmdName = "segSkinSetWeights"

    def __init__(self):
        om.MPxCommand.__init__(self)
        self._payload = None
        self._old = None

    @staticmethod
    def creator():
        return SegSkinSetWeightsCmd()

    def _args(self):
        p = self._payload
        comp_fn = om.MFnSingleIndexedComponent()
        comp = comp_fn.create(om.MFn.kMeshVertComponent)
        comp_fn.addElements(p["ids"])
        fn = _fn(p["skin"])
        n = len(fn.influenceObjects())
        return fn, _dag(p["shape"]), comp, om.MIntArray(range(n))

    def doIt(self, args):
        self._payload = weights_bridge.take()
        if not self._payload:
            return
        fn, dag, comp, idx = self._args()
        self._old = fn.getWeights(dag, comp, idx)
        self.redoIt()

    def redoIt(self):
        if not self._payload:
            return
        fn, dag, comp, idx = self._args()
        fn.setWeights(dag, comp, idx, om.MDoubleArray(self._payload["weights"]), False)

    def undoIt(self):
        if not self._payload:
            return
        fn, dag, comp, idx = self._args()
        fn.setWeights(dag, comp, idx, self._old, False)

    def isUndoable(self):
        return bool(self._payload)


def initializePlugin(plugin):
    fn = om.MFnPlugin(plugin, "Ji Hun Park", PLUGIN_VERSION, "Any")
    fn.registerCommand(SegSkinSetWeightsCmd.kPluginCmdName, SegSkinSetWeightsCmd.creator)


def uninitializePlugin(plugin):
    fn = om.MFnPlugin(plugin)
    fn.deregisterCommand(SegSkinSetWeightsCmd.kPluginCmdName)
