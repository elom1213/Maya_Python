# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - 바인드 포즈 검사 · 복귀 (계획서 §7-6 1, 원본 B13)
"""
분할 · 미러는 **지금 포즈의 월드 좌표**로 한다(원본과 같다). 포즈를 잡은 채로 누르면 조용히 틀리므로 먼저 확인한다.

판정은 dagPose 가 아니라 **skinCluster 의 bindPreMatrix** 로 한다 - 테스트 씬처럼 dagPose(bindPose1~90)가 여러 개면
어느 것이 맞는지 알 수 없다. 인플루언스 i 의 바인드 월드 행렬 = inverse(bindPreMatrix[논리 i]).
메시에 skinCluster 가 없으면(New 바인드) 검사할 것이 없다.
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds

from Framework.core import maya_skin
from Framework.core.maya_undo import undo_chunk
from tools.A00650_SegmentSkin.app.core import segment_data as sd

TOL = 1e-3


def _skins(mesh):
    return cmds.ls(cmds.listHistory(mesh, pruneDagObjects=True) or [], type="skinCluster") or []


def bind_matrices(skin):
    """{인플루언스 풀패스: 바인드 월드 MMatrix}."""
    fn = maya_skin.skin_fn(skin)
    out = {}
    for path, logical in zip(maya_skin.influence_paths(fn), maya_skin.logical_indices(fn)):
        bpm = om.MMatrix(cmds.getAttr("{0}.bindPreMatrix[{1}]".format(skin, logical)))
        out[path] = bpm.inverse()
    return out


def moved_joints(meshes, tol=TOL):
    """바인드 포즈에서 벗어난 인플루언스 풀패스 (메시들의 skinCluster 기준)."""
    moved = []
    for mesh in meshes:
        for skin in _skins(mesh):
            for path, m in bind_matrices(skin).items():
                if not cmds.objectType(path, isAType="transform"):
                    continue
                cur = om.MMatrix(cmds.getAttr(path + ".worldMatrix[0]"))
                if not cur.isEquivalent(m, tol) and path not in moved:
                    moved.append(path)
    return moved


def go_to_bind_pose(meshes):
    """`(되돌린 조인트, 메시지)` - 바인드 월드 행렬로 (부모 먼저). 잠김 · 연결된 채널이 있으면 건너뛰고 알린다. undo 한 번."""
    targets = {}
    for mesh in meshes:
        for skin in _skins(mesh):
            targets.update(bind_matrices(skin))
    messages = []
    done = []
    with undo_chunk():
        for path in sorted(targets, key=lambda p: p.count("|")):
            if not cmds.objExists(path):
                continue
            blocked = [a for a in ("tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz")
                       if cmds.getAttr("{0}.{1}".format(path, a), lock=True)
                       or cmds.listConnections("{0}.{1}".format(path, a), s=True, d=False)]
            cur = om.MMatrix(cmds.getAttr(path + ".worldMatrix[0]"))
            if cur.isEquivalent(targets[path], TOL):
                continue
            if blocked:
                messages.append("[Warning] '{0}' has locked or driven channels ({1}) - not moved.".format(
                    sd.short_name(path), ", ".join(blocked[:4])))
                continue
            cmds.xform(path, ws=True, m=list(targets[path]))
            done.append(path)
    return done, messages
