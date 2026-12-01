# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Bind: 분할 → 웨이트 → skinCluster (계획서 §7-6, S4)
"""
bind(entries, group, ...)  - entries = [(메시 트랜스폼 풀패스, 버텍스 id 집합 | None)]

  1. plane 읽기 → 버텍스 월드 좌표(지금 포즈) → classify (Auto / Kangaroo)
  2. 원-핫 웨이트 → 이웃 평균 스무딩 n 회 (Kangaroo smoothSkinWeights 와 같은 꼴) → Max Influences
  3. Target
     New       메시에 skinCluster 가 없어야 한다. 실제로 쓰인 조인트만 인플루언스. 메시 전체.
     Existing  히스토리의 첫 skinCluster. 빠진 인플루언스는 웨이트 0 으로 추가. 고른 버텍스만(없으면 전체).
               Joint Locks(A00275 · Kangaroo 와 같은 4모드) · Blend(옛 웨이트와 섞기).
  4. 쓰기 = 버텍스마다 구간 setAttr (undo 됨). 전체가 undo 한 번.

스킨 조인트 = plane 의 segSkinJoint(있으면, P1) 또는 segJoint. 조인트는 풀패스로 넘긴다(같은 이름 안전).
A00275 를 import 하지 않는다 - 릴리스 빌더가 툴 + Framework 만 복사하므로 툴끼리 의존하면 배포본이 깨진다.
"""

import time

import maya.api.OpenMaya as om
import maya.cmds as cmds
import numpy as np

from Framework.core import maya_skin
from Framework.core.maya_undo import undo_chunk
from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import segment_classify as sc

TARGET_NEW = 0
TARGET_EXISTING = 1
TARGETS = ("New skinCluster", "Existing skinCluster")

# Joint Locks - 값은 A00275 / Kangaroo patch.JointLocks 와 같다
LOCKS_IGNORE = 0
LOCKS_KEEP = 1
LOCKS_ONLY_ADD = 2
LOCKS_ONLY_REMOVE = 3
LOCK_MODES = ("Ignore", "Keep Locked", "Only Add", "Only Remove")

SKIN_JOINT_ATTR = "segSkinJoint"


# ==================================================================
# 메시 · 이웃
# ==================================================================

def mesh_shape(mesh):
    shapes = cmds.listRelatives(mesh, s=True, type="mesh", f=True, ni=True) or []
    if not shapes:
        raise ValueError("'{0}' is not a mesh.".format(sd.short_name(mesh)))
    return shapes[0]


def skin_clusters(mesh):
    """메시를 구동하는 skinCluster (히스토리 순서)."""
    return cmds.ls(cmds.listHistory(mesh, pruneDagObjects=True) or [], type="skinCluster") or []


def neighbors(shape):
    """`(indptr, indices)` CSR 이웃 (면의 이웃 버텍스 - 에지로 이어진 것)."""
    fn = om.MFnMesh(sd._dag(shape))
    counts, verts = fn.getVertices()
    counts = np.array(counts, dtype=int)
    verts = np.array(verts, dtype=int)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    nxt = np.arange(len(verts)) + 1
    ends = starts + counts
    face_of = np.repeat(np.arange(len(counts)), counts)
    nxt[nxt == ends[face_of]] = starts[face_of][nxt == ends[face_of]]
    a, b = verts, verts[nxt]
    pairs = np.unique(np.sort(np.stack([np.concatenate([a, b]), np.concatenate([b, a])], 1), axis=1), axis=0)
    src = np.concatenate([pairs[:, 0], pairs[:, 1]])
    dst = np.concatenate([pairs[:, 1], pairs[:, 0]])
    order = np.argsort(src, kind="stable")
    src, dst = src[order], dst[order]
    n = fn.numVertices
    indptr = np.zeros(n + 1, dtype=int)
    np.add.at(indptr, src + 1, 1)
    return np.cumsum(indptr), dst


def smooth(weights, indptr, indices, iterations, rows=None):
    """이웃 평균 (자기 포함) n 회. rows 를 주면 그 행만 갱신(이웃 값은 전체에서 읽는다)."""
    if iterations <= 0:
        return weights
    w = weights.copy()
    deg = np.diff(indptr)
    owner = np.repeat(np.arange(len(deg)), deg)
    for _ in range(int(iterations)):
        acc = w.copy()
        np.add.at(acc, owner, w[indices])
        new = acc / (deg + 1)[:, None]
        if rows is None:
            w = new
        else:
            w[rows] = new[rows]
    return w


def cap_influences(weights, max_inf):
    """행마다 큰 순 max_inf 개만 남기고 다시 1 로."""
    if not max_inf or max_inf <= 0 or weights.shape[1] <= max_inf:
        return weights
    w = weights.copy()
    drop = np.argsort(-w, axis=1)[:, max_inf:]
    np.put_along_axis(w, drop, 0.0, axis=1)
    s = w.sum(1, keepdims=True)
    s[s < 1e-12] = 1.0
    return w / s


def apply_locks(new, old, locked, mode):
    """A00275 `_apply_locks_row` 와 같은 공식 (행렬 한 번에)."""
    if mode == LOCKS_IGNORE or not len(locked):
        return new
    w = new.copy()
    free = np.setdiff1d(np.arange(w.shape[1]), locked)
    if mode == LOCKS_KEEP:
        w[:, locked] = old[:, locked]
    elif mode == LOCKS_ONLY_ADD:
        w[:, locked] = np.maximum(w[:, locked], old[:, locked])
    elif mode == LOCKS_ONLY_REMOVE:
        w[:, locked] = np.minimum(w[:, locked], old[:, locked])
    free_sum = w[:, free].sum(1)
    free_sum[free_sum < 1e-9] = 1.0
    required = 1.0 - w[:, locked].sum(1)
    w[:, free] *= (required / free_sum)[:, None]
    return w


# ==================================================================
# skinCluster 읽기 · 쓰기
# ==================================================================

def _component(ids):
    comp_fn = om.MFnSingleIndexedComponent()
    comp = comp_fn.create(om.MFn.kMeshVertComponent)
    comp_fn.addElements([int(i) for i in ids])
    return comp


def read_weights(skin, shape, ids):
    """(len(ids), n_inf) - 열 = influence_paths 순서."""
    fn = maya_skin.skin_fn(skin)
    n = len(fn.influenceObjects())
    w = fn.getWeights(sd._dag(shape), _component(ids), maya_skin.weight_indices(n))
    return np.array(w, dtype="float64").reshape(len(ids), n)


PLUGIN_NAME = "jun_seg_skin_weights"


def ensure_plugin():
    """undo 되는 일괄 쓰기 명령 플러그인을 읽는다. 실패하면 False (그때는 setAttr 로 쓴다)."""
    import os
    try:
        if cmds.pluginInfo(PLUGIN_NAME, q=True, loaded=True):
            return True
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugin", PLUGIN_NAME + ".py")
        cmds.loadPlugin(path, quiet=True)
        return bool(cmds.pluginInfo(PLUGIN_NAME, q=True, loaded=True))
    except Exception:                                      # noqa: BLE001
        return False


def write_weights(skin, shape, ids, rows, old_rows=None):
    """ids 의 행을 쓴다(undo 됨). 열 = influence_paths 순서(물리 인덱스).

    기본: `segSkinSetWeights` 명령(MFnSkinCluster.setWeights + 옛 값 보관 undo) - 실씬 Body 5.6 s → S4 실측 참고.
    플러그인을 못 읽으면 버텍스마다 구간 setAttr.
    """
    if ensure_plugin():
        from tools.A00650_SegmentSkin.app.core import weights_bridge
        weights_bridge.put({"skin": skin, "shape": shape, "ids": [int(i) for i in ids],
                            "weights": np.asarray(rows, dtype="float64").ravel().tolist()})
        cmds.segSkinSetWeights()
        return
    write_weights_setattr(skin, ids, rows, old_rows)


def write_weights_setattr(skin, ids, rows, old_rows=None):
    """ids 의 행만 구간 setAttr 로 쓴다(undo 됨). 열 = influence_paths 순서.

    구간은 새 값과 옛 값 양쪽의 0 아닌 논리 인덱스를 덮는다 - 옛 인플루언스 값이 남아 합이 1 을 넘지 않게.
    """
    fn = maya_skin.skin_fn(skin)
    logical = np.array(maya_skin.logical_indices(fn), dtype=int)
    template = "{0}.weightList[{{0}}].weights[{{1}}:{{2}}]".format(skin)
    for k, vertex in enumerate(ids):
        row = rows[k]
        nz = row > 1e-12
        if old_rows is not None:
            nz = nz | (old_rows[k] > 1e-12)
        cols = np.where(nz)[0]
        if not len(cols):
            continue
        lo = int(logical[cols].min())
        hi = int(logical[cols].max())
        dense = np.zeros(hi - lo + 1)
        dense[logical[cols] - lo] = row[cols]
        cmds.setAttr(template.format(int(vertex), lo, hi), *dense.tolist())


def plane_skin_joint(plane, joint):
    """plane 의 스킨 조인트 - segSkinJoint 가 연결돼 있으면 그것, 아니면 plane 조인트."""
    src = sd._sources(plane, SKIN_JOINT_ATTR) if cmds.attributeQuery(SKIN_JOINT_ATTR, node=plane, exists=True) else []
    return src[0] if src else joint


# ==================================================================
# Bind
# ==================================================================

def compute(mesh, geos, mode=sc.MODE_AUTO, original_leftover=False):
    """`(owner (V,), points)` - 메시 전체 버텍스."""
    pts = sc.mesh_points(mesh)
    return sc.classify(pts, geos, mode, original_leftover), pts


def bind(entries, group, mode=sc.MODE_AUTO, smooth_iterations=2, max_influences=0, target=TARGET_NEW,
         joint_locks=LOCKS_IGNORE, blend=1.0, original_leftover=False, log=None):
    """`{"messages": [...], "counts": {조인트: n}, "meshes": [(mesh, skin, n_vtx, n_joints, sec)]}` - undo 한 번."""
    log = log or (lambda *_: None)
    out = {"messages": [], "counts": {}, "meshes": []}
    geos, msgs = sc.read_planes(group) if group else ([], [])
    out["messages"] += msgs
    if not geos:
        out["messages"].append("[Error] No planes in '{0}' - create planes first.".format(group))
        return out
    skin_joint = [plane_skin_joint(g.plane, g.joint) for g in geos]
    total = {g.joint: 0 for g in geos}
    ensure_plugin()                       # undo 묶음 밖에서 읽는다 (로드 콜백이 undo 항목을 남긴다)

    with undo_chunk():
        for mesh, ids in entries:
            t0 = time.time()
            try:
                shape = mesh_shape(mesh)
            except ValueError as e:
                out["messages"].append("[Error] {0}".format(e))
                continue
            skins = skin_clusters(mesh)
            if target == TARGET_NEW and skins:
                out["messages"].append("[Error] '{0}' already has a skinCluster ({1}) - use Existing or unbind first.".format(
                    sd.short_name(mesh), skins[0]))
                continue
            if target == TARGET_EXISTING and not skins:
                out["messages"].append("[Error] '{0}' has no skinCluster - use New.".format(sd.short_name(mesh)))
                continue
            owner, pts = compute(mesh, geos, mode, original_leftover)
            n = len(pts)
            rows = np.arange(n) if (ids is None or target == TARGET_NEW) else np.array(sorted(ids), dtype=int)
            if target == TARGET_NEW and ids is not None:
                out["messages"].append("[Info] New skinCluster binds the whole mesh '{0}' (component selection is "
                                       "used with Existing).".format(sd.short_name(mesh)))
            used = sorted({skin_joint[o] for o in owner[rows] if o >= 0})
            for o in owner[rows]:
                if o >= 0:
                    total[geos[o].joint] += 1

            if target == TARGET_NEW:
                name = sd.short_name(mesh).split(":")[-1] + "_segSkin"
                skin = cmds.skinCluster(used, mesh, toSelectedBones=True, bindMethod=0, normalizeWeights=1,
                                        obeyMaxInfluences=False, maximumInfluences=max(len(used), 1),
                                        name=name)[0]
                old = None
                initial = read_weights(skin, shape, np.arange(n))     # 마야가 넣은 초기 웨이트 - 쓸 때 그 칸까지 덮는다
            else:
                skin = skins[0]
                have = set(maya_skin.influence_paths(maya_skin.skin_fn(skin)))
                for j in used:
                    if j not in have:
                        cmds.skinCluster(skin, e=True, addInfluence=j, weight=0.0, lockWeights=False)
                old = read_weights(skin, shape, np.arange(n))
                initial = old

            infl = maya_skin.influence_paths(maya_skin.skin_fn(skin))
            col = {j: i for i, j in enumerate(infl)}
            w = np.zeros((n, len(infl)))
            valid = owner >= 0
            w[np.where(valid)[0], [col[skin_joint[o]] if skin_joint[o] in col else 0 for o in owner[valid]]] = 1.0
            if old is not None and ids is not None:
                untouched = np.setdiff1d(np.arange(n), rows)
                w[untouched] = old[untouched]
            if smooth_iterations > 0:
                indptr, indices = neighbors(shape)
                w = smooth(w, indptr, indices, smooth_iterations, None if old is None and ids is None else rows)
            if old is not None:
                if blend < 1.0:
                    w[rows] = w[rows] * blend + old[rows] * (1.0 - blend)
                if joint_locks != LOCKS_IGNORE:
                    locked = [i for i, j in enumerate(infl) if cmds.getAttr(j + ".liw")]
                    w[rows] = apply_locks(w[rows], old[rows], np.array(locked, dtype=int), joint_locks)
            w = cap_influences(w, max_influences)
            write_weights(skin, shape, rows, w[rows], initial[rows])
            sec = time.time() - t0
            out["meshes"].append((mesh, skin, len(rows), len(used), sec))
            out["messages"].append("Bound '{0}': {1} verts, {2} joints ({3:.2f} s) - {4}.".format(
                sd.short_name(mesh), len(rows), len(used), sec, skin))
    out["counts"] = total
    empty = [sd.short_name(j) for j, v in total.items() if v == 0]
    if empty and out["meshes"]:
        out["messages"].append("Empty planes ({0}): {1}".format(len(empty), ", ".join(empty[:15]) + (" ..." if len(empty) > 15 else "")))
    return out


# ==================================================================
# 입력 (메시 · 컴포넌트)
# ==================================================================

def entries_from_selection(items=None):
    """`([(메시 트랜스폼 풀패스, 버텍스 id 집합 | None)], 건너뛴 것)` - 컴포넌트(vtx · edge · face)는 버텍스로 바꾼다."""
    if items is None:
        items = cmds.ls(sl=True, l=True) or []
    found = {}
    skipped = []
    for item in items:
        if "." in item:
            node = item.split(".")[0]
            verts = cmds.polyListComponentConversion(item, toVertex=True) or []
            ids = set()
            for v in cmds.ls(verts, fl=True) or []:
                ids.add(int(v.split("[")[-1].rstrip("]")))
            tr = _transform(node)
            if tr is None:
                skipped.append(item)
                continue
            cur = found.setdefault(tr, set())
            if cur is not None:
                cur |= ids
        else:
            tr = _transform(item)
            if tr is None:
                skipped.append(item)
                continue
            found[tr] = None
    return list(found.items()), skipped


def _transform(node):
    found = cmds.ls(node, l=True) or []
    if not found:
        return None
    node = found[0]
    if cmds.objectType(node) == "mesh":
        node = cmds.listRelatives(node, p=True, f=True)[0]
    if not cmds.listRelatives(node, s=True, type="mesh", ni=True):
        return None
    return node
