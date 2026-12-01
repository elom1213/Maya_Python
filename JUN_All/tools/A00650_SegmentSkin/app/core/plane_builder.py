# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - plane 만들기 · 고치기 (계획서 §7-1 · §7-2 · §7-3, S1)
"""
plane = 그룹 밑 transform(t/r/s 0 잠금) + nurbsSurface(히스토리 없음).
**조인트를 유틸 노드 없이 따라간다**: `joint.worldMatrix[0] → plane.offsetParentMatrix`. 그래서 CV 는 **조인트 로컬 좌표**이고,
Delete 키로 지우면 남는 노드가 없다(계획서 §4-3 실측).

법선(`segNormal`):
  Auto - 조인트 → (그 그룹에서 plane 을 받는) 자식 조인트들 방향의 평균. 그런 자식이 없으면 실제 자식 조인트들,
         자식이 아예 없으면 부모 → 조인트, 그것도 없으면 로컬 +X.
         왼쪽 +X · 오른쪽 −X 처럼 축이 미러된 스켈레톤에서도 이름 없이 "자식 쪽" 이 된다(원본의 `_r_` 뒤집기 대신).
  ±X/Y/Z - 조인트 로컬 축 고정.
씬을 바꾸는 공개 함수는 각자 undo 한 번. CV 는 cmds 로만 쓴다(OpenMaya setCVPositions 는 undo 가 안 된다).
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds

from Framework.core.maya_undo import undo_chunk
from tools.A00650_SegmentSkin.app.core import segment_data as sd

NORMAL_AUTO = 0
_AXES = {1: (0, 1.0), 2: (0, -1.0), 3: (1, 1.0), 4: (1, -1.0), 5: (2, 1.0), 6: (2, -1.0)}

DEFAULT_U = 4
DEFAULT_V = 4
DEFAULT_SIZE = 0.6
PLANE_SUFFIX = "_segPlane"
#: 형제 priority 간격 (사이에 끼워 넣기 쉽게)
PRIORITY_STEP = 10


# ==================================================================
# 수학 · 조회
# ==================================================================

def spans_degree(cv_count):
    """CV 수 → (spans, degree). 4 이상 = 3차, 3 = 2차, 2 = 1차."""
    cv_count = max(2, int(cv_count))
    if cv_count >= 4:
        return cv_count - 3, 3
    if cv_count == 3:
        return 1, 2
    return 1, 1


def _world_matrix(joint):
    return om.MMatrix(cmds.getAttr(joint + ".worldMatrix[0]"))


def _axis(matrix, row):
    return om.MVector(matrix.getElement(row, 0), matrix.getElement(row, 1), matrix.getElement(row, 2))


def _world_scale(joint):
    m = _world_matrix(joint)
    s = sum(_axis(m, r).length() for r in range(3)) / 3.0
    return s if s > 1e-9 else 1.0


def to_local_direction(joint, world_vec):
    """월드 방향 → 조인트 로컬 방향(정규화)."""
    v = om.MVector(world_vec) * _world_matrix(joint).inverse()
    return v.normal() if v.length() > 1e-12 else om.MVector(1, 0, 0)


def listed_children(joint, targets):
    """targets(풀패스 집합) 중 joint 를 '가장 가까운 조상' 으로 가진 조인트들."""
    prefix = joint + "|"
    return [t for t in targets if t.startswith(prefix) and sd.nearest_listed_ancestor(t, targets) == joint]


def aim_direction(joint, targets, mode=NORMAL_AUTO):
    """plane 법선(월드, 정규화). targets = 그 그룹에서 plane 을 받는(받은) 조인트 풀패스 집합."""
    if mode in _AXES:
        row, sign = _AXES[mode]
        return (_axis(_world_matrix(joint), row) * sign).normal()
    here = sd.joint_world_position(joint)
    dirs = []
    for child in listed_children(joint, targets):
        d = sd.joint_world_position(child) - here
        if d.length() > 1e-6:
            dirs.append(d.normal())
    if not dirs:
        # plane 을 받는 자식이 없으면 실제 자식 조인트 쪽 (끝 조인트에 plane 이 없어도 무릎 plane 은 발 쪽을 본다 - 원본과 같다)
        for child in cmds.listRelatives(joint, c=True, type="joint", f=True) or []:
            d = sd.joint_world_position(child) - here
            if d.length() > 1e-6:
                dirs.append(d.normal())
    if dirs:
        mean = om.MVector()
        for d in dirs:
            mean += d
        if mean.length() > 1e-3:
            return mean.normal()
        return dirs[0]
    parent = sd.nearest_listed_ancestor(joint, targets)
    if parent is not None:
        d = here - sd.joint_world_position(parent)
        if d.length() > 1e-6:
            return d.normal()
    return _axis(_world_matrix(joint), 0).normal()


def _bbox_diag(joints):
    pts = [sd.joint_world_position(j) for j in joints]
    if not pts:
        return 1.0
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return max(om.MVector(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]).length(), 1e-3)


def plane_width(joint, targets, size=DEFAULT_SIZE, fallback=None):
    """월드 폭 = (조인트 → 첫 자식 거리) × size. 자식 없음 = 부모 뼈 × 0.5 × size. 0 이면 fallback(bbox × 0.05)."""
    here = sd.joint_world_position(joint)
    kids = listed_children(joint, targets)
    length = 0.0
    if kids:
        length = (sd.joint_world_position(kids[0]) - here).length()
    else:
        parent = sd.nearest_listed_ancestor(joint, targets)
        if parent is not None:
            length = (here - sd.joint_world_position(parent)).length() * 0.5
    if length < 1e-6:
        length = fallback if fallback else _bbox_diag(list(targets)) * 0.05
    return length * size


def plane_shape(plane):
    shapes = cmds.listRelatives(plane, s=True, type="nurbsSurface", f=True, ni=True) or []
    return shapes[0] if shapes else None


def plane_normal(plane, world=True):
    """plane 가운데의 법선(정규화). world=False 면 오브젝트(= 조인트 로컬) 공간."""
    fn = om.MFnNurbsSurface(sd._dag(plane_shape(plane)))
    u0, u1 = fn.knotDomainInU
    v0, v1 = fn.knotDomainInV
    space = om.MSpace.kWorld if world else om.MSpace.kObject
    return om.MVector(fn.normal((u0 + u1) * 0.5, (v0 + v1) * 0.5, space)).normal()


def cv_counts(plane):
    shape = plane_shape(plane)
    return cmds.getAttr(shape + ".spansU") + cmds.getAttr(shape + ".degreeU"), \
        cmds.getAttr(shape + ".spansV") + cmds.getAttr(shape + ".degreeV")


# ==================================================================
# 모양
# ==================================================================

def _rebuild_counts(surface, u, v):
    su, du = spans_degree(u)
    sv, dv = spans_degree(v)
    cmds.rebuildSurface(surface, ch=False, rpo=True, rt=0, end=1, kr=0, kcp=False, kc=False,
                        su=su, du=du, sv=sv, dv=dv, tol=0.01, fr=0, dir=2)


def _build_shape(plane, local_aim, width_local, u, v):
    """plane 의 셰이프를 새 평평한 판으로 바꾼다 (트랜스폼 · 연결 · 어트리뷰트는 그대로)."""
    for old in cmds.listRelatives(plane, s=True, f=True) or []:
        cmds.delete(old)
    temp = cmds.nurbsPlane(ax=(local_aim.x, local_aim.y, local_aim.z), w=width_local, lr=1.0,
                           d=3, u=1, v=1, ch=False)[0]
    _rebuild_counts(temp, u, v)
    shape = cmds.listRelatives(temp, s=True, f=True)[0]
    shape = cmds.parent(shape, plane, r=True, s=True)[0]
    cmds.delete(temp)
    shape = cmds.rename(shape, sd.short_name(plane) + "Shape")
    for attr, value in (("primaryVisibility", False), ("castsShadows", False), ("receiveShadows", False)):
        try:
            cmds.setAttr("{0}.{1}".format(shape, attr), value)
        except Exception:                                  # noqa: BLE001
            pass
    return shape


def _set_cvs_object(plane, points):
    """CV 를 오브젝트 공간 값으로 쓴다 (undo 됨). points = [(u, v, MPoint)]."""
    shape = plane_shape(plane)
    for u, v, p in points:
        cmds.xform("{0}.cv[{1}][{2}]".format(shape, u, v), os=True, t=(p.x, p.y, p.z))


def _cvs_object(plane):
    shape = plane_shape(plane)
    nu, nv = cv_counts(plane)
    out = []
    for u in range(nu):
        for v in range(nv):
            p = cmds.xform("{0}.cv[{1}][{2}]".format(shape, u, v), q=True, os=True, t=True)
            out.append((u, v, om.MPoint(p)))
    return out


# ==================================================================
# 만들기
# ==================================================================

def _add_plane_attrs(plane, joint, mode):
    cmds.addAttr(plane, ln=sd.JOINT_ATTR, at="message")
    cmds.addAttr(plane, ln=sd.PRIORITY_ATTR, at="long", dv=0, k=False)
    cmds.setAttr(plane + "." + sd.PRIORITY_ATTR, channelBox=True)
    cmds.addAttr(plane, ln=sd.NORMAL_ATTR, at="enum", en=":".join(sd.NORMAL_MODES), dv=0)
    cmds.setAttr(plane + "." + sd.NORMAL_ATTR, mode, channelBox=True)
    cmds.connectAttr(joint + ".message", plane + "." + sd.JOINT_ATTR)


def _new_plane(joint, group, targets, u, v, size, mode):
    name = cmds.createNode("transform", name=sd.short_name(joint) + PLANE_SUFFIX, parent=group, skipSelect=True)
    plane = cmds.ls(name, l=True)
    plane = [p for p in plane if p.startswith(group + "|")][0]
    _add_plane_attrs(plane, joint, mode)
    cmds.connectAttr(joint + ".worldMatrix[0]", plane + ".offsetParentMatrix")
    for a in ("t", "r", "s"):
        cmds.setAttr("{0}.{1}".format(plane, a), lock=True)
    _shape_for_joint(plane, joint, targets, u, v, size, mode)
    return plane


def _shape_for_joint(plane, joint, targets, u, v, size, mode):
    aim = to_local_direction(joint, aim_direction(joint, targets, mode))
    width = plane_width(joint, targets, size) / _world_scale(joint)
    _build_shape(plane, aim, width, u, v)


def _assign_priorities(group, new_planes):
    """새 plane 의 priority: 형제(같은 부모 plane) 중 부모 법선 방향으로 더 멀리 있을수록 높게 (계획서 §7-2)."""
    mapping, _ = sd.joint_planes(group)
    targets = set(mapping)
    new_joints = {sd.plane_joint(p) for p in new_planes}
    by_parent = {}
    for joint in targets:
        by_parent.setdefault(sd.nearest_listed_ancestor(joint, targets), []).append(joint)
    for parent, siblings in by_parent.items():
        if not new_joints.intersection(siblings):
            continue
        if parent is None:
            ranked = sorted(siblings)
        else:
            base = sd.joint_world_position(parent)
            normal = plane_normal(mapping[parent])
            ranked = sorted(siblings, key=lambda j: (sd.joint_world_position(j) - base) * normal)
        for rank, joint in enumerate(ranked):
            if joint in new_joints:
                cmds.setAttr(mapping[joint] + "." + sd.PRIORITY_ATTR, (rank + 1) * PRIORITY_STEP)


def create_planes(joints, group_name=sd.DEFAULT_GROUP, exclude=(), skip_origin_root=True, u=DEFAULT_U, v=DEFAULT_V,
                  size=DEFAULT_SIZE, normal_mode=NORMAL_AUTO, recreate=False):
    """리스트 조인트마다 plane (계획서 §7-1 `Create Planes`). undo 한 번.

    돌려주는 dict: group · made(새 plane) · reset(Recreate 로 모양을 다시 만든 plane) · skipped([(조인트, 이유)]) · messages.
    """
    exclude = set(exclude)
    result = {"group": None, "made": [], "reset": [], "skipped": [], "messages": []}
    wanted = []
    for j in sd._unique(joints):
        if not cmds.objExists(j) or not cmds.objectType(j, isAType="joint"):
            result["skipped"].append((j, "not a joint"))
        elif j in exclude:
            result["skipped"].append((j, "in Exclude Joints"))
        else:
            wanted.append(j)
    if skip_origin_root:
        roots = set(sd.origin_root(wanted))
        for j in roots:
            result["skipped"].append((j, "top joint at the world origin (Skip origin root)"))
        wanted = [j for j in wanted if j not in roots]

    with undo_chunk():
        group = sd.ensure_group(group_name)
        result["group"] = group
        existing, messages = sd.joint_planes(group)
        result["messages"] += messages
        targets = set(existing) | set(wanted)
        for joint in wanted:
            if joint in existing:
                if recreate:
                    plane = existing[joint]
                    cmds.setAttr(plane + "." + sd.NORMAL_ATTR, normal_mode)
                    _shape_for_joint(plane, joint, targets, u, v, size, normal_mode)
                    result["reset"].append(plane)
                else:
                    result["skipped"].append((joint, "already has a plane"))
                continue
            result["made"].append(_new_plane(joint, group, targets, u, v, size, normal_mode))
        if result["made"]:
            _assign_priorities(group, result["made"])
    return result


def add_planes(joints, group_name=sd.DEFAULT_GROUP, u=DEFAULT_U, v=DEFAULT_V, size=DEFAULT_SIZE,
               normal_mode=NORMAL_AUTO):
    """마야에서 고른 조인트에 plane 을 더한다 (계획서 §7-1 `Add Planes to Selected`) - 리스트 · Exclude 무관."""
    return create_planes(joints, group_name, exclude=(), skip_origin_root=False, u=u, v=v, size=size,
                         normal_mode=normal_mode, recreate=False)


# ==================================================================
# 고치기
# ==================================================================

def _targets_of(plane):
    group = sd.plane_group(plane)
    mapping, _ = sd.joint_planes(group) if group else ({}, [])
    return set(mapping)


def rebuild(planes, u, v):
    """CV 수를 u × v 로 (지금 모양을 따라 다시 맞춤, 히스토리 없음)."""
    with undo_chunk():
        for plane in planes:
            _rebuild_counts(plane_shape(plane), u, v)


def reset_shape(planes, u=None, v=None, size=DEFAULT_SIZE):
    """평평한 기본 모양으로 (지금 Normal 모드 · CV 수 유지, u/v 를 주면 그 수로)."""
    with undo_chunk():
        for plane in planes:
            joint = sd.plane_joint(plane)
            if joint is None:
                continue
            nu, nv = cv_counts(plane)
            mode = cmds.getAttr(plane + "." + sd.NORMAL_ATTR)
            _shape_for_joint(plane, joint, _targets_of(plane), u or nu, v or nv, size, mode)


def reaim(planes, mode):
    """법선만 mode 방향으로 돌린다 (모양은 plane 가운데 기준으로 함께 회전). Normal 열 콤보."""
    with undo_chunk():
        for plane in planes:
            joint = sd.plane_joint(plane)
            if joint is None:
                continue
            target = to_local_direction(joint, aim_direction(joint, _targets_of(plane), mode))
            current = plane_normal(plane, world=False)
            rot = om.MQuaternion(current, target)
            cvs = _cvs_object(plane)
            center = om.MVector()
            for _u, _v, p in cvs:
                center += om.MVector(p)
            center /= float(len(cvs))
            moved = [(cu, cv_, om.MPoint(center + (om.MVector(p) - center).rotateBy(rot))) for cu, cv_, p in cvs]
            _set_cvs_object(plane, moved)
            cmds.setAttr(plane + "." + sd.NORMAL_ATTR, mode)


def flip(planes):
    """법선 뒤집기 (U 방향 CV 순서 반전, 히스토리 없음)."""
    with undo_chunk():
        for plane in planes:
            cmds.reverseSurface(plane_shape(plane), d=0, rpo=True, ch=False)
