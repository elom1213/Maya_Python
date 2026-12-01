# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - 분할: 버텍스마다 어느 plane(조인트)의 몫인가 (계획서 §5, S3)
"""
read_planes(group)          씬에서 plane 형상을 읽는다(월드). 평면이면 점 + 법선, 휘었으면 샘플 격자 + 정밀 판정용 셰이프.
side(points, geo)           부호 거리 - 앞(법선 쪽) = d >= 0 (원본과 같은 등호)
classify(points, geos, mode)
    MODE_AUTO      가까운 뼈 선분의 조인트 → 각 조인트 plane 으로 관절 경계만 다시 가른다 (기본, §5-3)
    MODE_KANGAROO  원본과 같은 중첩 반공간 (§5-4). leftover = 가까운 뼈의 조인트(사용자 결정), 또는 원본처럼 최저 priority 루트
→ owner (N,) = geos 인덱스.

원본(Kangaroo segments.py)과 다른 점: plane 을 복제하지 않는다 · 휜 plane 도 버텍스별 Python 루프는 경계 띠 안의 점만 ·
메시별 배열 리스트를 np.copy 하지 않는다(원본 B1) · 전역 상태 없음.
씬을 바꾸지 않는다. 휜 plane 정밀 판정에만 OpenMaya 를 쓴다.
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds
import numpy as np

from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import plane_builder as pb

MODE_AUTO = 0
MODE_KANGAROO = 1
MODES = ("Auto (nearest bone + planes)", "Kangaroo (nested planes)")

#: 휜 plane 샘플 - CV 하나당 격자 수
SAMPLES_PER_CV = 8
#: 평면 판정: SVD 최소 특이값 < 크기 × 이 값
FLAT_TOL = 1e-4
CHUNK = 4096


class PlaneGeo(object):
    """plane 하나의 월드 형상 + 계층 (계획서 §5-1)."""

    __slots__ = ("index", "plane", "shape", "joint", "parent", "children", "priority", "pos", "center", "normal",
                 "flat", "samples", "snormals", "spacing", "between")

    def __repr__(self):
        return "PlaneGeo({0}, {1}, parent={2}, flat={3})".format(self.index, sd.short_name(self.joint), self.parent,
                                                                 self.flat)


# ==================================================================
# 씬 읽기
# ==================================================================

def _surface_fn(shape):
    return om.MFnNurbsSurface(sd._dag(shape))


def read_planes(group):
    """`([PlaneGeo], 메시지)` - 그룹의 plane 들 (월드 공간, 지금 포즈)."""
    infos, messages = sd.collect(group)
    geos = []
    for i, info in enumerate(infos):
        g = PlaneGeo()
        g.index = i
        g.plane = info.plane
        g.shape = pb.plane_shape(info.plane)
        g.joint = info.joint
        g.parent = info.parent
        g.children = list(info.children)
        g.priority = int(info.priority)
        g.pos = np.array([info.pos.x, info.pos.y, info.pos.z])
        g.between = -1
        fn = _surface_fn(g.shape)
        cvs = np.array([[p.x, p.y, p.z] for p in fn.cvPositions(om.MSpace.kWorld)], dtype="float64")
        g.center = cvs.mean(axis=0)
        size = max(np.linalg.norm(cvs.max(0) - cvs.min(0)), 1e-6)
        sv = np.linalg.svd(cvs - g.center, compute_uv=False)
        surf_n = np.array(list(pb.plane_normal(info.plane, world=True)))
        g.flat = bool(len(sv) < 3 or sv[-1] < FLAT_TOL * size * np.sqrt(len(cvs)))
        if g.flat:
            _, _, vt = np.linalg.svd(cvs - g.center)
            n = vt[-1]
            if n @ surf_n < 0:
                n = -n
            g.normal = n / np.linalg.norm(n)
            g.samples = g.snormals = None
            g.spacing = 0.0
        else:
            g.normal = surf_n
            g.samples, g.snormals, g.spacing = _sample_surface(fn)
        geos.append(g)
    return geos, messages


def _sample_surface(fn):
    nu = max(2, (fn.numCVsInU - 1) * SAMPLES_PER_CV + 1)
    nv = max(2, (fn.numCVsInV - 1) * SAMPLES_PER_CV + 1)
    u0, u1 = fn.knotDomainInU
    v0, v1 = fn.knotDomainInV
    pts, nrm = [], []
    for u in np.linspace(u0, u1, nu):
        for v in np.linspace(v0, v1, nv):
            p = fn.getPointAtParam(u, v, om.MSpace.kWorld)
            n = fn.normal(u, v, om.MSpace.kWorld)
            pts.append((p.x, p.y, p.z))
            ln = n.length() or 1.0
            nrm.append((n.x / ln, n.y / ln, n.z / ln))
    pts = np.array(pts)
    grid = pts.reshape(nu, nv, 3)
    du = np.linalg.norm(np.diff(grid, axis=0), axis=-1).max() if nu > 1 else 0.0
    dv = np.linalg.norm(np.diff(grid, axis=1), axis=-1).max() if nv > 1 else 0.0
    return pts, np.array(nrm), float(max(du, dv))


# ==================================================================
# 부호 거리
# ==================================================================

def side(points, geo, exact=True):
    """부호 거리 (N,). 앞(법선 쪽) >= 0.

    평평: 무한 평면 (원본과 같다 - 크기 무관).
    휨: 가장 가까운 샘플 점 · 법선으로 근사 → |d| < 2 × 샘플 간격 인 점만 MFnNurbsSurface.closestPoint 로 정밀(원본 O1).
    """
    points = np.asarray(points, dtype="float64")
    if geo.flat:
        return (points - geo.center) @ geo.normal
    d = np.empty(len(points))
    for s in range(0, len(points), CHUNK):
        p = points[s:s + CHUNK]
        dist = ((p[:, None, :] - geo.samples[None]) ** 2).sum(-1)
        k = np.argmin(dist, axis=1)
        d[s:s + CHUNK] = ((p - geo.samples[k]) * geo.snormals[k]).sum(-1)
    if exact:
        near = np.where(np.abs(d) < 2.0 * geo.spacing)[0]
        if len(near):
            fn = _surface_fn(geo.shape)
            for i in near:
                p = om.MPoint(*points[i])
                cp, u, v = fn.closestPoint(p, space=om.MSpace.kWorld)
                n = fn.normal(u, v, om.MSpace.kWorld)
                d[i] = (p - cp) * n.normal()
    return d


# ==================================================================
# 뼈 선분 (Auto · leftover)
# ==================================================================

def bone_segments(geos):
    """`(A (S,3), B (S,3), owner (S,), pairs [(geo, child_geo|-1)])` - plane 마다 (자기 → 자식) 선분.

    자식이 없으면 자기 → 자기 + 법선 × 0.5 × 부모 뼈 길이 (부모도 없으면 bbox 대각선 × 0.05).
    """
    pos = np.array([g.pos for g in geos]) if geos else np.zeros((0, 3))
    diag = float(np.linalg.norm(pos.max(0) - pos.min(0))) if len(geos) > 1 else 1.0
    A, B, own, pairs = [], [], [], []
    for g in geos:
        kids = [c for c in g.children if np.linalg.norm(geos[c].pos - g.pos) > 1e-6]
        if kids:
            for c in kids:
                A.append(g.pos)
                B.append(geos[c].pos)
                own.append(g.index)
                pairs.append((g.index, c))
        else:
            if g.parent >= 0:
                length = 0.5 * float(np.linalg.norm(g.pos - geos[g.parent].pos))
            else:
                length = 0.05 * diag
            length = length if length > 1e-6 else 0.05 * max(diag, 1e-3)
            A.append(g.pos)
            B.append(g.pos + g.normal * length)
            own.append(g.index)
            pairs.append((g.index, -1))
    return np.array(A).reshape(-1, 3), np.array(B).reshape(-1, 3), np.array(own, dtype=int), pairs


def nearest_segment(points, A, B, allowed=None):
    """버텍스마다 가장 가까운 선분 인덱스 (N,). allowed = 쓸 선분 인덱스 배열(없으면 전부)."""
    points = np.asarray(points, dtype="float64")
    idx = np.arange(len(A)) if allowed is None else np.asarray(allowed, dtype=int)
    a, b = A[idx], B[idx]
    ab = b - a
    L = np.maximum((ab * ab).sum(1), 1e-12)
    out = np.empty(len(points), dtype=int)
    for s in range(0, len(points), CHUNK):
        p = points[s:s + CHUNK]
        t = np.clip(np.einsum("vsk,sk->vs", p[:, None, :] - a[None], ab) / L, 0.0, 1.0)
        q = a[None] + t[..., None] * ab[None]
        out[s:s + CHUNK] = idx[np.argmin(((p[:, None, :] - q) ** 2).sum(-1), axis=1)]
    return out


# ==================================================================
# 분할
# ==================================================================

def _depth(geos, i):
    d = 0
    while geos[i].parent >= 0:
        i = geos[i].parent
        d += 1
    return d


def classify_auto(points, geos, exact=True):
    A, B, own, pairs = bone_segments(geos)
    nseg = nearest_segment(points, A, B)
    owner = own[nseg].copy()
    segs_of = {}
    pair_index = {}
    for si, (j, k) in enumerate(pairs):
        segs_of.setdefault(j, []).append(si)
        pair_index[(j, k)] = si
    for c in sorted(range(len(geos)), key=lambda i: (_depth(geos, i), -geos[i].priority, i)):
        p = geos[c].parent
        if p < 0:
            continue
        spc = pair_index.get((p, c))
        cand = np.where(((nseg == spc) & (owner == p)) | ((owner == c) & np.isin(nseg, segs_of.get(c, []))))[0] \
            if spc is not None else np.where((owner == c) & np.isin(nseg, segs_of.get(c, [])))[0]
        if not len(cand):
            continue
        d = side(points[cand], geos[c], exact)
        if spc is not None:
            m = (nseg[cand] == spc) & (owner[cand] == p) & (d >= 0)
            owner[cand[m]] = c
        m = np.isin(nseg[cand], segs_of.get(c, [])) & (owner[cand] == c) & (d < 0)
        owner[cand[m]] = p
    _apply_between(points, geos, owner, A, B, own, pairs, exact)
    return owner


def _subtree(geos, i):
    out = [i]
    for c in geos[i].children:
        out += _subtree(geos, c)
    return out


def _apply_between(points, geos, owner, A, B, own, pairs, exact):
    """Between Chains plane(§7-7): 두 체인 선분에 가까운 버텍스를 그 plane 앞 = B 체인 / 뒤 = A 체인으로 다시 가른다."""
    for g in geos:
        if g.between < 0:
            continue
        chain_b = set(_subtree(geos, g.index))
        chain_a = set(_subtree(geos, g.between))
        segs_b = [si for si, (j, _k) in enumerate(pairs) if j in chain_b]
        segs_a = [si for si, (j, _k) in enumerate(pairs) if j in chain_a]
        if not segs_a or not segs_b:
            continue
        cand = np.where(np.isin(owner, list(chain_a | chain_b)))[0]
        if not len(cand):
            continue
        d = side(points[cand], g, exact)
        front = cand[d >= 0]
        back = cand[d < 0]
        if len(front):
            owner[front] = own[nearest_segment(points[front], A, B, segs_b)]
        if len(back):
            owner[back] = own[nearest_segment(points[back], A, B, segs_a)]


def classify_kangaroo(points, geos, original_leftover=False, exact=True, return_leftover=False):
    """원본 createSkinCluster 의 분할(웨이트 쓰기 전)과 같은 의미. return_leftover = (owner, 어느 plane 도 안 가져간 버텍스 bool)."""
    owner = np.full(len(points), -1, dtype=int)

    def ordered(ids):
        return sorted(ids, key=lambda i: -geos[i].priority)        # 안정 정렬 - 같은 priority 는 수집 순서

    def rec_child(mine, c):
        """mine 중 plane c 의 앞쪽을 c 에 주고, c 의 자식들이 그 안에서 차례로(priority 순) 다시 가져간다.
        돌려주는 것 = c 의 뒤쪽 (원본 xBackIds - 다음 형제가 이것을 받는다)."""
        d = side(points[mine], geos[c], exact)
        took = mine[d >= 0]
        owner[took] = c
        rest = took
        for cc in ordered(geos[c].children):
            if not len(rest):
                break
            rest = rec_child(rest, cc)
        return mine[d < 0]

    roots = ordered([g.index for g in geos if g.parent < 0])
    remaining = np.arange(len(points))
    for r in roots:
        if not len(remaining):
            break
        remaining = rec_child(remaining, r)

    left = np.where(owner < 0)[0]
    left_mask = owner < 0
    if len(left) and geos:
        if original_leftover:
            prios = [geos[r].priority for r in [g.index for g in geos if g.parent < 0]]
            root_ids = [g.index for g in geos if g.parent < 0]
            owner[left] = root_ids[int(np.argmin(prios))]
        else:
            A, B, own, _pairs = bone_segments(geos)
            owner[left] = own[nearest_segment(points[left], A, B)]
    return (owner, left_mask) if return_leftover else owner


def classify(points, geos, mode=MODE_AUTO, original_leftover=False, exact=True, return_leftover=False):
    """owner (N,) = geos 인덱스. geos 가 비면 전부 -1.

    return_leftover=True 면 (owner, leftover bool 배열) - Kangaroo 모드에서 어느 plane 도 안 가져간 버텍스(Select Unassigned).
    Auto 는 가까운 뼈가 늘 있으므로 leftover 가 없다(전부 False).
    """
    points = np.asarray(points, dtype="float64").reshape(-1, 3)
    if not geos:
        owner = np.full(len(points), -1, dtype=int)
        return (owner, np.ones(len(points), bool)) if return_leftover else owner
    if mode == MODE_KANGAROO:
        return classify_kangaroo(points, geos, original_leftover, exact, return_leftover)
    owner = classify_auto(points, geos, exact)
    return (owner, np.zeros(len(points), bool)) if return_leftover else owner


# ==================================================================
# 메시 점
# ==================================================================

def mesh_points(mesh):
    """메시(트랜스폼 · 셰이프)의 월드 버텍스 (N,3) - 지금 포즈."""
    shapes = cmds.listRelatives(mesh, s=True, type="mesh", f=True, ni=True) or ([mesh] if cmds.objectType(
        mesh) == "mesh" else [])
    if not shapes:
        raise ValueError("'{0}' is not a mesh.".format(mesh))
    fn = om.MFnMesh(sd._dag(shapes[0]))
    return np.array(fn.getPoints(om.MSpace.kWorld), dtype="float64")[:, :3]


def counts(owner, geos):
    """{조인트 풀패스: 버텍스 수} - 0 인 plane 도 넣는다(Select Empty Planes)."""
    c = np.bincount(owner[owner >= 0], minlength=len(geos)) if len(owner) else np.zeros(len(geos), int)
    return {g.joint: int(c[g.index]) for g in geos}
