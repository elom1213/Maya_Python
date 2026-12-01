# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - plane 미러 (계획서 §7-5, S5)
"""
짝 찾기 mirror_pair(joint)
  ① 이름: 풀패스를 '|' 로 쪼개 **조각마다** Framework mirror_tokens.opposite_name (네임스페이스는 그대로) → 그 경로가 있으면 짝.
     `|…|Root_Body|root|pelvis|thigh_l` → `|…|Root_Body|root|pelvis|thigh_r` - 같은 이름의 Root_Hair 로 새지 않는다.
  ② 위치: 같은 **루트 조인트** 아래 조인트 중 미러 위치(축 반전)에서 허용 오차 안의 가장 가까운 것.
     (최상위 그룹이 아니라 루트 조인트 - 테스트 씬은 Body · Hair 가 한 그룹 밑에 같은 자리로 겹쳐 있다)
  ③ 조인트가 미러 축 위(|좌표| < 오차)면 가운데.
  수동 지정(overrides) 이 있으면 그것이 먼저.

사이드 미러: 원본 월드 CV → 축 반전 → **V 방향 CV 순서 반전**(반사로 뒤집힌 법선 복구) → 대상 조인트 로컬 → CV 쓰기.
  대상 plane 이 없으면 Create 규칙으로 만든다(원본 B6: duplicate 라 구속 없이 왼쪽 부모 밑에 남던 것을 고침).
  priority · Normal 모드도 복사(원본 B7). 쓴 뒤 대상 법선이 원본 법선의 미러와 반대면 Flip(안전장치).
가운데 미러: CV 마다 미러 위치에 가장 가까운 CV 를 짝으로, Direction 쪽 절반을 반대 절반에 복사, 축 위 CV 는 축 좌표 0.
undo 한 번. CV 는 cmds.xform 으로만 쓴다.
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds
import numpy as np

from Framework.core.maya_undo import undo_chunk
from Framework.core.mirror_tokens import MirrorTokenStore
from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import plane_builder as pb

AXES = ("X", "Y", "Z")
LEFT_TO_RIGHT = 0           # 축 + 쪽 → - 쪽 (마야 캐릭터의 왼쪽 = +X)
RIGHT_TO_LEFT = 1
DIRECTIONS = ("L -> R", "R -> L")

BY_NAME = "Name"
BY_POSITION = "Position"
BY_MIDDLE = "Middle"
BY_MANUAL = "Manual"


# ==================================================================
# 짝
# ==================================================================

def _mirror_point(p, axis):
    q = np.array(p, dtype="float64").copy()
    q[..., axis] *= -1.0
    return q


def _root_joint(joint):
    """그 조인트가 속한 체인의 맨 위 조인트 (부모가 조인트가 아닐 때까지 올라간다)."""
    cur = joint
    while True:
        parent = cmds.listRelatives(cur, p=True, f=True) or []
        if not parent or not cmds.objectType(parent[0], isAType="joint"):
            return cur
        cur = parent[0]


def mirrored_path(joint, token_pairs=None):
    """조각마다 미러한 풀패스 (바뀐 게 없으면 None)."""
    parts = joint.split("|")
    out = []
    changed = False
    for part in parts:
        if not part:
            out.append(part)
            continue
        ns, _, short = part.rpartition(":")
        new, _tok = MirrorTokenStore.opposite_name(short, token_pairs)
        if new and new != short:
            changed = True
            short = new
        out.append((ns + ":" if ns else "") + short)
    return "|".join(out) if changed else None


def _tolerance(joints):
    pts = np.array([cmds.xform(j, q=True, ws=True, t=True) for j in joints]) if joints else np.zeros((1, 3))
    diag = float(np.linalg.norm(pts.max(0) - pts.min(0))) if len(pts) > 1 else 1.0
    return max(diag * 0.002, 1e-3)


def mirror_pair(joint, axis=0, token_pairs=None, overrides=None, tol=None):
    """`(대상 조인트 풀패스 | None, 방법)` - 방법 = Manual / Name / Middle / Position / "" (못 찾음)."""
    if overrides and joint in overrides:
        return overrides[joint], BY_MANUAL
    path = mirrored_path(joint, token_pairs)
    if path and cmds.objExists(path) and cmds.objectType(path, isAType="joint"):
        return path, BY_NAME
    root = _root_joint(joint)
    pool = [root] + (cmds.listRelatives(root, ad=True, type="joint", f=True) or [])
    if tol is None:
        tol = _tolerance(pool)
    here = np.array(cmds.xform(joint, q=True, ws=True, t=True))
    if abs(here[axis]) < tol:
        return joint, BY_MIDDLE
    want = _mirror_point(here, axis)
    best, best_d = None, None
    for j in pool:
        if j == joint:
            continue
        d = float(np.linalg.norm(np.array(cmds.xform(j, q=True, ws=True, t=True)) - want))
        if d < tol and (best_d is None or d < best_d):
            best, best_d = j, d
    return (best, BY_POSITION) if best else (None, "")


def side_of(joint, axis=0, tol=None):
    """+1 = 축 + 쪽(왼쪽), -1 = - 쪽, 0 = 가운데."""
    x = cmds.xform(joint, q=True, ws=True, t=True)[axis]
    tol = tol if tol is not None else 1e-3
    return 0 if abs(x) < tol else (1 if x > 0 else -1)


def pairs_for_group(group, axis=0, overrides=None):
    """[(원본 조인트, 대상 조인트 | None, 방법)] - 그룹의 plane 조인트마다. 표(Mirror 탭)용."""
    mapping, _ = sd.joint_planes(group)
    tokens, _ = MirrorTokenStore.load()
    out = []
    for joint in mapping:
        target, by = mirror_pair(joint, axis, tokens, overrides)
        out.append((joint, target, by))
    return out


# ==================================================================
# CV
# ==================================================================

def _world_cvs(plane):
    shape = pb.plane_shape(plane)
    nu, nv = pb.cv_counts(plane)
    pts = np.array(cmds.xform(shape + ".cv[*][*]", q=True, ws=True, t=True), dtype="float64").reshape(nu, nv, 3)
    return pts


def _set_world_cvs(plane, grid):
    """grid (nu, nv, 3) 월드 좌표를 plane 의 CV 로 (오브젝트 공간으로 바꿔 쓴다, undo 됨)."""
    shape = pb.plane_shape(plane)
    inv = om.MMatrix(cmds.xform(plane, q=True, ws=True, m=True)).inverse()
    nu, nv = grid.shape[:2]
    for u in range(nu):
        for v in range(nv):
            p = om.MPoint(*grid[u, v]) * inv
            cmds.xform("{0}.cv[{1}][{2}]".format(shape, u, v), os=True, t=(p.x, p.y, p.z))


def _copy_attrs(src, dst):
    for attr in (sd.PRIORITY_ATTR, sd.NORMAL_ATTR):
        cmds.setAttr(dst + "." + attr, cmds.getAttr(src + "." + attr))


def mirror_side(src_plane, dst_plane, axis=0):
    """원본 plane 모양을 대상 plane 으로 (사이드)."""
    grid = _world_cvs(src_plane)
    nu, nv = grid.shape[:2]
    if pb.cv_counts(dst_plane) != (nu, nv):
        pb._rebuild_counts(pb.plane_shape(dst_plane), nu, nv)
    mirrored = _mirror_point(grid, axis)[:, ::-1, :]                  # V 방향 반전 → 법선 방향 유지
    _set_world_cvs(dst_plane, mirrored)
    want = _mirror_point(np.array(list(pb.plane_normal(src_plane))), axis)
    if np.array(list(pb.plane_normal(dst_plane))) @ want < 0:
        cmds.reverseSurface(pb.plane_shape(dst_plane), d=0, rpo=True, ch=False)
    _copy_attrs(src_plane, dst_plane)
    from tools.A00650_SegmentSkin.app.core import between as bt
    a = bt.between_joint(src_plane)
    if a is not None:
        target, _by = mirror_pair(a, axis)
        bt.set_between_joint(dst_plane, target)


def mirror_middle(plane, axis=0, direction=LEFT_TO_RIGHT, tol=None):
    """가운데 plane 을 축 대칭으로 (Direction 쪽 절반이 원본)."""
    grid = _world_cvs(plane)
    flat = grid.reshape(-1, 3)
    size = float(np.linalg.norm(flat.max(0) - flat.min(0))) or 1.0
    tol = tol if tol is not None else size * 1e-3
    sign = 1.0 if direction == LEFT_TO_RIGHT else -1.0
    out = flat.copy()
    mirrored = _mirror_point(flat, axis)
    for i, p in enumerate(flat):
        if abs(p[axis]) < tol:
            out[i, axis] = 0.0
        elif p[axis] * sign > 0:
            d = np.linalg.norm(mirrored[i][None] - flat, axis=1)
            d[i] = np.inf
            j = int(np.argmin(d))
            out[j] = mirrored[i]
    _set_world_cvs(plane, out.reshape(grid.shape))


# ==================================================================
# 실행
# ==================================================================

def mirror_planes(planes, axis=0, direction=LEFT_TO_RIGHT, create_missing=True, overrides=None, selected=True,
                  u=pb.DEFAULT_U, v=pb.DEFAULT_V, size=pb.DEFAULT_SIZE):
    """`{"mirrored": [(원본, 대상)], "middle": [plane], "created": [plane], "skipped": [(plane, 이유)]}` - undo 한 번.

    selected=True (Mirror Selected): 준 plane 이 원본(어느 쪽이든). 가운데는 Direction 으로 대칭.
    selected=False (Mirror All): Direction 쪽 사이드 plane 만 원본, 가운데는 대칭.
    """
    out = {"mirrored": [], "middle": [], "created": [], "skipped": []}
    tokens, _ = MirrorTokenStore.load()
    with undo_chunk():
        for plane in planes:
            joint = sd.plane_joint(plane)
            group = sd.plane_group(plane)
            if joint is None or group is None:
                out["skipped"].append((plane, "no joint / not in a plane group"))
                continue
            target, by = mirror_pair(joint, axis, tokens, overrides)
            if by == BY_MIDDLE:
                mirror_middle(plane, axis, direction)
                out["middle"].append(plane)
                continue
            if target is None:
                out["skipped"].append((plane, "no mirror joint found"))
                continue
            if not selected:
                side = side_of(joint, axis)
                if (direction == LEFT_TO_RIGHT and side < 0) or (direction == RIGHT_TO_LEFT and side > 0):
                    continue                                           # 반대쪽은 대상이 된다
            mapping, _ = sd.joint_planes(group)
            dst = mapping.get(target)
            if dst is None:
                if not create_missing:
                    out["skipped"].append((plane, "the mirror joint has no plane (Create missing is off)"))
                    continue
                res = pb.create_planes([target], group, skip_origin_root=False, u=u, v=v, size=size,
                                       normal_mode=cmds.getAttr(plane + "." + sd.NORMAL_ATTR))
                if not res["made"]:
                    out["skipped"].append((plane, "could not create the mirror plane"))
                    continue
                dst = res["made"][0]
                out["created"].append(dst)
            mirror_side(plane, dst, axis)
            out["mirrored"].append((plane, dst))
    return out
