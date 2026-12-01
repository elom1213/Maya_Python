# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Proxy `Cut at planes`: 메시를 plane 경계에서 자른다 (계획서 §7-10, S9)
"""
원본 GeoCut(`splitMesh`) 은 plane 마다 메시를 복제 · polySplit 하고 휜 plane 은 컴파일 플러그인(kt_findClosestPoints)에 기댔다.
여기서는 **분할 결과(버텍스 주인)** 에서 바로 자른다 - plane 계층을 다시 돌지 않는다.

  1. 주인이 다른 두 버텍스를 잇는 에지 = 자를 에지.
  2. 자를 위치 t: 두 주인이 부모 · 자식이면 자식 plane 과 만나는 곳(부호 거리 비율), Between 짝 체인이면 그 판,
     그 밖(가까운 뼈 경계)이나 plane 이 그 에지를 실제로 가르지 않으면 가운데(0.5). t 는 [0.02, 0.98].
  3. polySubdivideEdge 로 에지마다 점 하나 → 그 점을 a + t (b - a) 로 옮긴다(MFnMesh.setPoints - undo 기록 밖에서 부른다).
  4. polyConnectComponents 로 같은 면의 새 점끼리 이어 면을 가른다 → 히스토리 삭제.
  5. 새 점은 경계 위 = 면 주인 투표에서 뺀다(ignore). 기존 버텍스 번호는 그대로(새 점은 뒤에 붙는다 - 위치로 검사).

proxy.make_proxies 가 undo 기록을 끈 구간에서 부른다 - 이 함수 혼자 부를 때도 작업용 복제본에만 쓴다.
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds
import numpy as np

from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import segment_classify as sc

T_MIN = 0.02


def _edges(fn):
    n = fn.numEdges
    out = np.empty((n, 2), dtype=int)
    for e in range(n):
        out[e] = fn.getEdgeVertices(e)
    return out


def _chains(geos):
    """[(A 체인 집합, B 체인 집합, 판 geo)] - Between 짝."""
    out = []
    for g in geos:
        if g.between >= 0 and g.between_geo is not None:
            out.append((set(sc._subtree(geos, g.between)), set(sc._subtree(geos, g.index)), g.between_geo))
    return out


def cut_positions(points, edges, owner, geos):
    """자를 에지 인덱스 (K,) 와 비율 t (K,)."""
    a, b = edges[:, 0], edges[:, 1]
    oa, ob = owner[a], owner[b]
    cross = np.where((oa != ob) & (oa >= 0) & (ob >= 0))[0]
    t = np.full(len(cross), 0.5)
    chains = _chains(geos)
    for k, e in enumerate(cross):
        x, y = oa[e], ob[e]
        geo = None
        if geos[x].parent == y:
            geo = geos[x]
        elif geos[y].parent == x:
            geo = geos[y]
        else:
            for ca, cb, sheet in chains:
                if (x in ca and y in cb) or (x in cb and y in ca):
                    geo = sheet
                    break
        if geo is None:
            continue
        d = sc.side(points[[a[e], b[e]]], geo)
        if d[0] * d[1] < 0:
            t[k] = d[0] / (d[0] - d[1])
    return cross, np.clip(t, T_MIN, 1.0 - T_MIN)


def cut_at_planes(mesh, owner, geos):
    """`(새 owner, ignore bool, 메시지)` - mesh(작업용 복제본)를 경계에서 자른다. owner = 지금 버텍스의 주인."""
    shape = cmds.listRelatives(mesh, s=True, type="mesh", f=True, ni=True)[0]
    fn = om.MFnMesh(sd._dag(shape))
    pts = np.array(fn.getPoints(om.MSpace.kObject))[:, :3]       # 작업 복제본은 트랜스폼이 항등 = 월드
    n0 = len(pts)
    edges = _edges(fn)
    cross, t = cut_positions(pts, edges, owner, geos)
    if not len(cross):
        return owner, np.zeros(n0, bool), ["[Info] Nothing to cut on '{0}'.".format(sd.short_name(mesh))]
    targets = pts[edges[cross, 0]] + t[:, None] * (pts[edges[cross, 1]] - pts[edges[cross, 0]])
    mids = (pts[edges[cross, 0]] + pts[edges[cross, 1]]) * 0.5

    cmds.polySubdivideEdge(["{0}.e[{1}]".format(mesh, int(e)) for e in cross], dv=1, ch=True)
    cmds.delete(mesh, ch=True)
    shape = cmds.listRelatives(mesh, s=True, type="mesh", f=True, ni=True)[0]
    fn = om.MFnMesh(sd._dag(shape))
    new_pts = np.array(fn.getPoints(om.MSpace.kObject))[:, :3]
    messages = []
    if len(new_pts) != n0 + len(cross) or not np.allclose(new_pts[:n0], pts, atol=1e-9):
        messages.append("[Warning] Cut: vertex numbering changed on '{0}' - fell back to whole faces.".format(
            sd.short_name(mesh)))
        return owner, np.zeros(n0, bool), messages
    added = new_pts[n0:]
    # 새 점(에지 가운데) ↔ 자를 에지 짝 - 위치로
    key = {tuple(np.round(m, 6)): k for k, m in enumerate(mids)}
    order = np.array([key.get(tuple(np.round(p, 6)), -1) for p in added])
    if (order < 0).any():
        # 반올림 경계에 걸린 것만 가장 가까운 것으로
        for i in np.where(order < 0)[0]:
            order[i] = int(np.argmin(np.linalg.norm(mids - added[i], axis=1)))
    moved = new_pts.copy()
    moved[n0:] = targets[order]
    fn.setPoints(om.MPointArray([om.MPoint(*p) for p in moved]), om.MSpace.kObject)
    new_ids = ["{0}.vtx[{1}]".format(mesh, i) for i in range(n0, len(moved))]
    cmds.polyConnectComponents(new_ids, ch=True)
    cmds.delete(mesh, ch=True)
    shape = cmds.listRelatives(mesh, s=True, type="mesh", f=True, ni=True)[0]
    fn = om.MFnMesh(sd._dag(shape))
    final = np.array(fn.getPoints(om.MSpace.kObject))[:, :3]
    if len(final) < len(moved) or not np.allclose(final[:n0], pts, atol=1e-9):
        messages.append("[Warning] Cut: vertices changed while connecting on '{0}'.".format(sd.short_name(mesh)))
    owner_new = np.concatenate([owner, np.full(len(final) - n0, -1, dtype=int)])
    ignore = np.zeros(len(final), bool)
    ignore[n0:] = True
    messages.append("Cut '{0}': {1} edges split at the plane boundaries.".format(sd.short_name(mesh), len(cross)))
    return owner_new, ignore, messages
