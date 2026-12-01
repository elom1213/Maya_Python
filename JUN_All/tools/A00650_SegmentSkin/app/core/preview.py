# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Preview Segments: 스킨 없이 분할 결과를 버텍스 색으로 본다 (계획서 §7-8, S6)
"""
원본 메시는 건드리지 않는다(히스토리 · 스킨 · color set 그대로). 메시마다 **임시 복제본**(히스토리 없음, 지금 포즈)을
`segPreview_GRP` 밑에 두고 조인트별 색을 칠한 뒤, 원본은 잠시 숨긴다. hide() 하면 복제본을 지우고 원본 보이기를 되돌린다.

undo 큐에 넣지 않는다(보기 전용 - plane 을 고치는 undo 와 섞이지 않게). 씬 저장 · 새 씬 · 창 닫기 전에 hide() 한다(창이 부른다).
"""

import colorsys

import maya.api.OpenMaya as om
import maya.cmds as cmds
import numpy as np

from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import segment_classify as sc

GROUP = "segPreview_GRP"
COLOR_SET = "segPreview"
MARK = "segPreviewOf"

#: {복제본 풀패스: (원본 풀패스, 원래 visibility)}
_STATE = {}


def joint_color(index):
    """조인트 인덱스 → 서로 잘 구별되는 RGB (황금비 색상환)."""
    h = (index * 0.61803398875) % 1.0
    return colorsys.hsv_to_rgb(h, 0.65, 0.95)


def is_active():
    return bool(_STATE) and cmds.objExists(GROUP)


def _no_undo(fn):
    def wrapper(*args, **kwargs):
        state = cmds.undoInfo(q=True, state=True)
        cmds.undoInfo(stateWithoutFlush=False)
        try:
            return fn(*args, **kwargs)
        finally:
            cmds.undoInfo(stateWithoutFlush=state)
    wrapper.__doc__ = fn.__doc__
    return wrapper


@_no_undo
def show(meshes, group, mode=sc.MODE_AUTO, original_leftover=False):
    """`({조인트: 버텍스 수}, 메시지)` - 이미 켜져 있으면 다시 만든다."""
    _hide()
    messages = []
    geos, msgs = sc.read_planes(group) if group else ([], [])
    messages += msgs
    if not geos:
        messages.append("[Error] No planes in the group - nothing to preview.")
        return {}, messages
    counts = {g.joint: 0 for g in geos}
    grp = cmds.createNode("transform", name=GROUP, skipSelect=True)
    grp = cmds.ls(grp, l=True)[0]
    for mesh in meshes:
        try:
            pts = sc.mesh_points(mesh)
        except ValueError as e:
            messages.append("[Error] {0}".format(e))
            continue
        owner = sc.classify(pts, geos, mode, original_leftover)
        for o in owner[owner >= 0]:
            counts[geos[o].joint] += 1
        dup = cmds.duplicate(mesh, rr=True, name=sd.short_name(mesh).split(":")[-1] + "_segPreview")[0]
        dup = cmds.ls(dup, l=True)[0] if len(cmds.ls(dup, l=True)) == 1 else cmds.ls(sl=True, l=True)[0]
        for a in ("t", "r", "s", "tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz", "v"):
            try:
                cmds.setAttr("{0}.{1}".format(dup, a), lock=False)
            except Exception:                              # noqa: BLE001
                pass
        cmds.delete(dup, ch=True)
        for s in cmds.listRelatives(dup, s=True, f=True) or []:
            if cmds.getAttr(s + ".intermediateObject"):
                cmds.delete(s)
        for c in cmds.listRelatives(dup, c=True, type="transform", f=True) or []:
            cmds.delete(c)
        dup = cmds.parent(dup, grp)[0]
        dup = cmds.ls(dup, l=True)[0] if len(cmds.ls(dup, l=True)) == 1 else grp + "|" + sd.short_name(dup)
        cmds.addAttr(dup, ln=MARK, dt="string")
        cmds.setAttr(dup + "." + MARK, mesh, type="string")
        shape = cmds.listRelatives(dup, s=True, type="mesh", f=True)[0]
        fn = om.MFnMesh(sd._dag(shape))
        fn.createColorSet(COLOR_SET, False)
        fn.setCurrentColorSetName(COLOR_SET)
        palette = np.array([joint_color(i) for i in range(len(geos))] + [(0.2, 0.2, 0.2)])
        rgb = palette[np.where(owner >= 0, owner, len(geos))]
        colors = om.MColorArray([om.MColor((float(r), float(g), float(b), 1.0)) for r, g, b in rgb])
        fn.setVertexColors(colors, list(range(len(pts))))
        cmds.setAttr(shape + ".displayColors", True)
        vis = cmds.getAttr(mesh + ".visibility")
        try:
            cmds.setAttr(mesh + ".visibility", False)
        except Exception:                                  # noqa: BLE001
            messages.append("[Info] Could not hide '{0}' (visibility locked or driven).".format(sd.short_name(mesh)))
        _STATE[dup] = (mesh, vis)
    messages.append("Preview on {0} mesh(es) - colours = joints, grey = no plane. Turn Preview off before saving.".format(
        len(_STATE)))
    return counts, messages


def _hide():
    for dup, (mesh, vis) in list(_STATE.items()):
        if cmds.objExists(mesh):
            try:
                cmds.setAttr(mesh + ".visibility", vis)
            except Exception:                              # noqa: BLE001
                pass
    _STATE.clear()
    for g in cmds.ls(GROUP, l=True) or []:
        cmds.delete(g)


@_no_undo
def hide():
    """복제본을 지우고 원본 보이기를 되돌린다. 씬에 남는 것 없음."""
    _hide()
