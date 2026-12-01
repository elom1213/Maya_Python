# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - 씬 데이터: plane 그룹 · plane ↔ 조인트 링크 · 계층 · 제외 목록 (계획서 §6, S1)
"""
씬에 남는 것 (계획서 §6):

    <group>                 transform, segPlaneGroup=True (마커), t/r/s 잠금(항등)
    │   .segExclude[]       message ← 제외 조인트.message   (Exclude Joints 리스트)
    └─ <joint>_segPlane     transform, t/r/s 0 잠금, offsetParentMatrix ← joint.worldMatrix[0]
          .segJoint         message ← joint.message   (필수 링크 - 이름은 보기용)
          .segPriority      long
          .segNormal        enum Auto:+X:-X:+Y:-Y:+Z:-Z

**이름 규칙이 없다.** 조인트는 언제나 **풀패스**로 다룬다 - 같은 이름 조인트(예: Root_Body / Root_Hair)가 있어도 안전.
plane 계층은 씬에 저장하지 않고 매번 계산한다(= 그 그룹 안에서 plane 이 있는 가장 가까운 조상 조인트).
그래서 plane 을 더하거나 Delete 키로 지워도 다음 계산에 그대로 반영된다.
UI 비의존. 씬을 바꾸는 함수는 각자 undo 한 번으로 묶는다.
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds

from Framework.core.maya_undo import undo_chunk

GROUP_MARK = "segPlaneGroup"
EXCLUDE_ATTR = "segExclude"
JOINT_ATTR = "segJoint"
PRIORITY_ATTR = "segPriority"
NORMAL_ATTR = "segNormal"

#: segNormal enum 순서 - 값 = 인덱스 (plane_builder 와 공유)
NORMAL_MODES = ("Auto", "+X", "-X", "+Y", "-Y", "+Z", "-Z")
DEFAULT_GROUP = "segPlanes_GRP"


# ==================================================================
# 이름 · 경로
# ==================================================================

def long_name(node):
    """풀패스 (없으면 None). 짧은 이름이 여럿이면 ValueError - 호출부는 풀패스를 넘겨야 한다."""
    found = cmds.ls(node, l=True) or []
    if not found:
        return None
    if len(found) > 1:
        raise ValueError("More than one node is named '{0}' - use the full path.".format(node))
    return found[0]


def short_name(path):
    return path.split("|")[-1]


def _dag(path):
    sel = om.MSelectionList()
    sel.add(path)
    return sel.getDagPath(0)


def _mobject(path):
    sel = om.MSelectionList()
    sel.add(path)
    return sel.getDependNode(0)


def _sources(node, attr):
    """node.attr (단일 또는 multi) 에 연결된 소스 노드들의 풀패스 (OpenMaya - 같은 이름에도 정확)."""
    fn = om.MFnDependencyNode(_mobject(node))
    if not fn.hasAttribute(attr):
        return []
    plug = fn.findPlug(attr, False)
    plugs = [plug.elementByPhysicalIndex(i) for i in range(plug.numElements())] if plug.isArray else [plug]
    out = []
    for p in plugs:
        for src in p.connectedTo(True, False):
            mobj = src.node()
            if mobj.hasFn(om.MFn.kDagNode):
                out.append(om.MFnDagNode(mobj).getPath().fullPathName())
            else:
                out.append(om.MFnDependencyNode(mobj).name())
    return out


def joint_world_position(joint):
    return om.MVector(cmds.xform(joint, q=True, ws=True, t=True))


# ==================================================================
# 그룹
# ==================================================================

def is_group(node):
    return bool(node) and cmds.objExists(node) and cmds.attributeQuery(GROUP_MARK, node=node, exists=True)


def find_groups():
    """씬의 plane 그룹(마커 어트리뷰트로 찾는다) 풀패스 목록."""
    found = cmds.ls("*." + GROUP_MARK, objectsOnly=True, long=True, recursive=True) or []
    return sorted(set(found))


def find_group(name):
    """이름(짧은 이름 · 풀패스)으로 plane 그룹 찾기. 없으면 None."""
    for g in find_groups():
        if g == name or short_name(g) == short_name(name):
            return g
    return None


def ensure_group(name=DEFAULT_GROUP):
    """그 이름의 plane 그룹(풀패스). 없으면 월드에 만든다. 같은 이름의 다른 노드가 있으면 ValueError."""
    group = find_group(name)
    if group:
        return group
    if cmds.objExists(name):
        raise ValueError("'{0}' exists but is not a plane group - pick another group name.".format(name))
    with undo_chunk():
        group = cmds.createNode("transform", name=name)
        cmds.addAttr(group, ln=GROUP_MARK, at="bool", dv=True)
        cmds.setAttr(group + "." + GROUP_MARK, True, lock=True)
        cmds.addAttr(group, ln=EXCLUDE_ATTR, at="message", multi=True, indexMatters=False)
        for a in ("t", "r", "s"):
            cmds.setAttr("{0}.{1}".format(group, a), lock=True)
    return long_name(group)


# ==================================================================
# 제외 목록 (Exclude Joints - 그룹 노드에 저장)
# ==================================================================

def get_exclude(group):
    """그룹에 저장된 제외 조인트 풀패스 목록(저장 순서)."""
    if not is_group(group):
        return []
    return [j for j in _sources(group, EXCLUDE_ATTR) if cmds.objectType(j, isAType="joint")]


def set_exclude(group, joints):
    """그룹의 제외 목록을 joints 로 바꾼다(undo 한 번). joints = 풀패스."""
    attr = "{0}.{1}".format(group, EXCLUDE_ATTR)
    with undo_chunk():
        for index in cmds.getAttr(attr, multiIndices=True) or []:
            cmds.removeMultiInstance("{0}[{1}]".format(attr, index), b=True)
        for i, joint in enumerate(_unique(joints)):
            cmds.connectAttr(joint + ".message", "{0}[{1}]".format(attr, i), force=True)


def _unique(items):
    seen = set()
    out = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


# ==================================================================
# 조인트 모으기
# ==================================================================

def set_member_joints(object_set, _seen=None):
    """세트(안의 세트까지)의 조인트 멤버 풀패스."""
    _seen = _seen if _seen is not None else set()
    if object_set in _seen:
        return []
    _seen.add(object_set)
    out = []
    for m in cmds.sets(object_set, q=True) or []:
        for item in cmds.ls(m, l=True) or []:
            if cmds.objectType(item) == "objectSet":
                out += set_member_joints(item, _seen)
            elif cmds.objectType(item, isAType="joint"):
                out.append(item)
    return out


def joints_from_selection(items=None):
    """`(조인트 풀패스, 건너뛴 것)` - 세트는 멤버 조인트로 펼친다. items 가 없으면 지금 마야 선택.

    Exclude Joints 리스트의 Set / Add 가 쓴다(계획서 §7-1): auxJnt 세트를 골라 Add 한 번.
    """
    if items is None:
        items = cmds.ls(sl=True, l=True) or []
    joints, skipped = [], []
    for item in items:
        for node in cmds.ls(item, l=True) or [item]:
            if not cmds.objExists(node):
                skipped.append(node)
            elif cmds.objectType(node) == "objectSet":
                joints += set_member_joints(node)
            elif cmds.objectType(node, isAType="joint"):
                joints.append(node)
            else:
                skipped.append(node)
    return _unique(joints), skipped


def expand_hierarchy(joints, exclude=()):
    """고른 조인트 + 자손 조인트 (풀패스, DAG 순서). exclude 의 조인트는 뺀다(그 자손은 남는다)."""
    exclude = set(exclude)
    out = []
    for j in joints:
        out.append(j)
        out += list(reversed(cmds.listRelatives(j, ad=True, type="joint", f=True) or []))
    return [j for j in _unique(out) if j not in exclude]


def nearest_listed_ancestor(joint, listed):
    """listed(풀패스 집합) 안에서 joint 의 가장 가까운 조상, 없으면 None. 조인트 아닌 트랜스폼도 건너 올라간다."""
    path = joint
    while "|" in path.rstrip("|"):
        path = path.rsplit("|", 1)[0]
        if not path:
            break
        if path in listed:
            return path
    return None


def origin_root(joints, tol=None):
    """리스트의 최상위 조인트 중 월드 원점에 있는 것(풀패스) - `Skip origin root` (계획서 §4-4: 바닥 root 가 다리를 가져간다)."""
    listed = set(joints)
    if not joints:
        return []
    if tol is None:
        pts = [joint_world_position(j) for j in joints]
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        diag = om.MVector(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]).length()
        tol = max(diag * 0.001, 1e-4)
    return [j for j in joints
            if nearest_listed_ancestor(j, listed) is None and joint_world_position(j).length() < tol]


# ==================================================================
# plane
# ==================================================================

def is_plane(node):
    return (bool(node) and cmds.objExists(node) and cmds.objectType(node) == "transform"
            and cmds.attributeQuery(JOINT_ATTR, node=node, exists=True))


def planes_in(group):
    """그룹 바로 밑의 plane 풀패스(아웃라이너 순서)."""
    if not is_group(group):
        return []
    return [c for c in cmds.listRelatives(group, c=True, type="transform", f=True) or [] if is_plane(c)]


def plane_joint(plane):
    """plane 이 따라가는 조인트 풀패스. 끊겼으면 None."""
    src = _sources(plane, JOINT_ATTR)
    return src[0] if src else None


def plane_group(plane):
    parent = cmds.listRelatives(plane, p=True, f=True) or []
    return parent[0] if parent and is_group(parent[0]) else None


def joint_planes(group):
    """`({조인트: plane}, 메시지)` - 조인트가 없는 plane 은 건너뛰고, 같은 조인트 plane 이 둘이면 첫 번째만."""
    out = {}
    messages = []
    for plane in planes_in(group):
        joint = plane_joint(plane)
        if joint is None:
            messages.append("[Warning] Plane '{0}' has no joint - skipped.".format(short_name(plane)))
            continue
        if joint in out:
            messages.append("[Warning] Joint '{0}' has more than one plane in '{1}' - using '{2}'.".format(
                short_name(joint), short_name(group), short_name(out[joint])))
            continue
        out[joint] = plane
    return out, messages


class PlaneInfo(object):
    """분할 · UI 가 쓰는 plane 하나 (계획서 §5-1). S3 에서 법선 · 샘플을 더한다."""

    __slots__ = ("plane", "joint", "parent", "children", "priority", "pos")

    def __init__(self, plane, joint):
        self.plane = plane
        self.joint = joint
        self.parent = -1
        self.children = []
        self.priority = cmds.getAttr(plane + "." + PRIORITY_ATTR) if cmds.attributeQuery(
            PRIORITY_ATTR, node=plane, exists=True) else 0
        self.pos = joint_world_position(joint)

    def __repr__(self):
        return "PlaneInfo({0} -> {1}, parent={2})".format(short_name(self.plane), short_name(self.joint), self.parent)


def collect(group):
    """`([PlaneInfo], 메시지)` - parent / children = 그 그룹에서 plane 이 있는 가장 가까운 조상 조인트 기준."""
    mapping, messages = joint_planes(group)
    infos = [PlaneInfo(plane, joint) for joint, plane in mapping.items()]
    index = {info.joint: i for i, info in enumerate(infos)}
    listed = set(index)
    for i, info in enumerate(infos):
        parent = nearest_listed_ancestor(info.joint, listed)
        if parent is not None:
            info.parent = index[parent]
            infos[info.parent].children.append(i)
    return infos, messages
