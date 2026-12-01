# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Place Between Chains: 두 체인(손가락 · 발가락) 사이에 휜 plane (계획서 §7-7, S7)
"""
원본 `_placePlaneBetweenHierarchies` 의 수학을 다시 구현:
  체인 = 루트에서 첫 자식(그 그룹에서 plane 이 있는 자식 우선)을 따라 최대 5 조인트, 두 체인 중 짧은 쪽 길이 n (>= 2).
  B 의 plane 을 U = n, V = 3 CV 로: 행 u 의 V 0/1/2 = 중점 + cross / 중점 / 중점 - cross
    중점 = (A_u + B_u) / 2, cross = (A_u - 중점) × (다음 중점 - 중점), 길이 = 0.25 × |B_u - A_u|
  원본은 길이에 행렬 전체 노름(np.linalg.norm(B - A), 축 없음)을 써서 체인이 길수록 판이 커졌다 → 행마다의 거리로.
법선은 B 쪽(앞 = B 체인). `segBetween` ← A.message 로 짝을 기억한다.

분할에서의 뜻(segment_classify):
  Auto     - 두 체인 뼈에 가까운 버텍스를 이 면의 앞 = B 체인 / 뒤 = A 체인으로 다시 가른다. B 와 부모 사이의 관절 경계는
             조인트 위치의 가상 평면(Auto 법선)이 맡는다.
  Kangaroo - 원본처럼 이 면이 B 의 plane 그 자체.
"""

import maya.cmds as cmds
import numpy as np

from Framework.core.maya_undo import undo_chunk
from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import plane_builder as pb

BETWEEN_ATTR = "segBetween"
MAX_JOINTS = 5


def chain(root, planned=(), max_joints=MAX_JOINTS):
    """root 부터 첫 자식을 따라 (plane 있는 자식 우선) 최대 max_joints 개 (풀패스)."""
    out = [root]
    while len(out) < max_joints:
        kids = cmds.listRelatives(out[-1], c=True, type="joint", f=True) or []
        if not kids:
            break
        pick = [k for k in kids if k in planned] or kids
        out.append(pick[0])
    return out


def between_joint(plane):
    """plane 이 기억하는 짝 체인 루트(A) 풀패스 | None."""
    if not cmds.attributeQuery(BETWEEN_ATTR, node=plane, exists=True):
        return None
    src = sd._sources(plane, BETWEEN_ATTR)
    return src[0] if src else None


def set_between_joint(plane, joint):
    attr = plane + "." + BETWEEN_ATTR
    if not cmds.attributeQuery(BETWEEN_ATTR, node=plane, exists=True):
        cmds.addAttr(plane, ln=BETWEEN_ATTR, at="message")
    for src in cmds.listConnections(attr, s=True, d=False, plugs=True) or []:
        cmds.disconnectAttr(src, attr)
    if joint:
        cmds.connectAttr(joint + ".message", attr)


def between_grid(points_a, points_b):
    """(n, 3, 3) 월드 CV 격자 - 원본 공식, 길이는 행마다."""
    a = np.asarray(points_a, dtype="float64")
    b = np.asarray(points_b, dtype="float64")
    mid = (a + b) * 0.5
    va = a - mid
    vb = np.zeros_like(va)
    vb[:-1] = mid[1:] - mid[:-1]
    vb[-1] = vb[-2]
    cross = np.cross(va, vb)
    lens = np.linalg.norm(cross, axis=1)
    lens[lens < 1e-12] = 1.0
    cross *= (0.25 * np.linalg.norm(b - a, axis=1) / lens)[:, None]
    return np.stack([mid + cross, mid, mid - cross], axis=1)


def place_between(joint_a, joint_b, group_name=sd.DEFAULT_GROUP, max_joints=MAX_JOINTS):
    """`(plane, 메시지)` - B 의 plane 을 두 체인 사이 휜 면으로 (없으면 만든다). undo 한 번."""
    messages = []
    with undo_chunk():
        group = sd.ensure_group(group_name)
        mapping, _ = sd.joint_planes(group)
        planned = set(mapping)
        ca = chain(joint_a, planned, max_joints)
        cb = chain(joint_b, planned, max_joints)
        n = min(len(ca), len(cb))
        if n < 2:
            raise ValueError("Each chain needs at least 2 joints.")
        ca, cb = ca[:n], cb[:n]
        plane = mapping.get(joint_b)
        if plane is None:
            plane = pb.add_planes([joint_b], group)["made"][0]
            messages.append("Made a plane on '{0}'.".format(sd.short_name(joint_b)))
        pa = [cmds.xform(j, q=True, ws=True, t=True) for j in ca]
        pb_ = [cmds.xform(j, q=True, ws=True, t=True) for j in cb]
        grid = between_grid(pa, pb_)
        pb._rebuild_counts(pb.plane_shape(plane), n, 3)
        from tools.A00650_SegmentSkin.app.core.plane_mirror import _set_world_cvs
        _set_world_cvs(plane, grid)
        toward_b = np.mean(pb_, axis=0) - np.mean(pa, axis=0)
        if np.array(list(pb.plane_normal(plane))) @ toward_b < 0:
            cmds.reverseSurface(pb.plane_shape(plane), d=0, rpo=True, ch=False)
        set_between_joint(plane, joint_a)
        messages.append("Placed '{0}' between {1} and {2} ({3} joints each).".format(
            sd.short_name(plane), sd.short_name(joint_a), sd.short_name(joint_b), n))
    return plane, messages


def clear_between(planes):
    """Between 짝을 지운다(모양은 그대로 - Reset Shape 로 평평하게)."""
    with undo_chunk():
        for plane in planes:
            if cmds.attributeQuery(BETWEEN_ATTR, node=plane, exists=True):
                set_between_joint(plane, None)
