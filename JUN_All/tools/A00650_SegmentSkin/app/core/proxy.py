# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - Proxy Meshes: 분할 구역마다 조인트를 따라가는 메시 (계획서 §7-10, S8 · S9)
"""
원본 GeoCut + Proxy 의 대안.

  Faces (S8, 기본)  면 단위로 나눈다 - 면의 주인 = 그 면 버텍스 주인의 다수결(동률은 면 중심의 주인). 자르지 않으니 경계가 면 모양대로.
  Cut   (S9)        먼저 plane 경계에서 메시를 자른 뒤 Faces 와 같이 나눈다 - 경계가 plane 위에 놓인다.

조인트마다(스킨 조인트 기준 - segSkinJoint 가 있으면 그것) 메시 하나 `<조인트>_proxy` 를 `segProxy_GRP` 밑에. 메시가 여럿이면 같은 조인트 조각을 합친다.
**유틸 노드 없이 따라간다**: `joint.worldMatrix[0] → proxy.offsetParentMatrix`, proxy 로컬 행렬 = (만들 때 조인트 월드)⁻¹ → 만들 때는 제자리,
조인트가 움직이면 따라간다. 점은 다시 쓰지 않는다(undo 가 된다). 전체가 undo 한 번.
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds
import numpy as np

from Framework.core.maya_undo import undo_chunk
from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import segment_classify as sc
from tools.A00650_SegmentSkin.app.core import skin_writer as sw

GROUP = "segProxy_GRP"
GROUP_MARK = "segProxyGroup"
JOINT_ATTR = "segProxyJoint"
SPLIT_FACES = 0
SPLIT_CUT = 1
SPLITS = ("Faces (no cut)", "Cut at planes")


def _ids_string(node, kind, ids):
    """연속 구간으로 묶은 컴포넌트 문자열 목록 (node.f[0:9] ...)."""
    ids = sorted(int(i) for i in ids)
    out = []
    start = prev = None
    for i in ids:
        if start is None:
            start = prev = i
        elif i == prev + 1:
            prev = i
        else:
            out.append("{0}.{1}[{2}:{3}]".format(node, kind, start, prev))
            start = prev = i
    if start is not None:
        out.append("{0}.{1}[{2}:{3}]".format(node, kind, start, prev))
    return out


def face_owners(shape, vertex_owner, geos, ignore=None):
    """면마다 주인 (F,). ignore = 투표에서 뺄 버텍스 bool(자른 경계 위 버텍스)."""
    fn = om.MFnMesh(sd._dag(shape))
    counts, verts = fn.getVertices()
    counts = np.array(counts, dtype=int)
    verts = np.array(verts, dtype=int)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    pts = np.array(fn.getPoints(om.MSpace.kWorld))[:, :3]
    out = np.empty(len(counts), dtype=int)
    tie_faces = []
    for f, (s, c) in enumerate(zip(starts, counts)):
        vs = verts[s:s + c]
        if ignore is not None:
            keep = vs[~ignore[vs]]
            vs = keep if len(keep) else vs
        own = vertex_owner[vs]
        own = own[own >= 0]
        if not len(own):
            out[f] = -1
            continue
        vals, n = np.unique(own, return_counts=True)
        best = vals[n == n.max()]
        if len(best) == 1:
            out[f] = best[0]
        else:
            out[f] = -2
            tie_faces.append((f, verts[s:s + c], best))
    if tie_faces:
        centers = np.array([pts[v].mean(0) for _f, v, _b in tie_faces])
        res = sc.classify(centers, geos)
        for (f, _v, best), o in zip(tie_faces, res):
            out[f] = o if o in best else best[0]
    return out


def _clean_copy(mesh, group, name):
    """히스토리 · 중간 셰이프 · 자식 없는 복제본 (월드, 트랜스폼 항등)."""
    dup = cmds.duplicate(mesh, rr=True, name=name)[0]
    dup = (cmds.ls(dup, l=True) or [dup])[0]
    for a in ("t", "r", "s", "tx", "ty", "tz", "rx", "ry", "rz", "sx", "sy", "sz", "v"):
        try:
            cmds.setAttr("{0}.{1}".format(dup, a), lock=False)
        except Exception:                                  # noqa: BLE001
            pass
    cmds.delete(dup, ch=True)
    for s in cmds.listRelatives(dup, s=True, f=True) or []:
        if cmds.getAttr(s + ".intermediateObject"):
            cmds.delete(s)
    for c in cmds.listRelatives(dup, c=True, type="transform", f=True) or []:
        cmds.delete(c)
    if cmds.listRelatives(dup, p=True):
        dup = cmds.parent(dup, world=True)[0]
        dup = (cmds.ls(dup, l=True) or [dup])[0]
    cmds.makeIdentity(dup, apply=True, t=True, r=True, s=True)
    cmds.setAttr(dup + ".v", True)
    return dup


def ensure_group():
    found = cmds.ls("*." + GROUP_MARK, objectsOnly=True, long=True) or []
    if found:
        return found[0]
    g = cmds.createNode("transform", name=GROUP, skipSelect=True)
    g = cmds.ls(g, l=True)[0]
    cmds.addAttr(g, ln=GROUP_MARK, at="bool", dv=True)
    for a in ("t", "r", "s"):
        cmds.setAttr("{0}.{1}".format(g, a), lock=True)
    return g


def current_proxies():
    """{조인트 풀패스: proxy 풀패스} - 씬의 프록시 그룹에서 segProxyJoint 연결로 찾는다(이름 무관)."""
    out = {}
    for grp in cmds.ls("*." + GROUP_MARK, objectsOnly=True, long=True) or []:
        for child in cmds.listRelatives(grp, c=True, type="transform", f=True) or []:
            if cmds.attributeQuery(JOINT_ATTR, node=child, exists=True):
                src = sd._sources(child, JOINT_ATTR)
                if src:
                    out[src[0]] = child
    return out


def delete_proxies():
    """프록시 그룹을 지운다 (undo 한 번). 지운 그룹 수."""
    found = cmds.ls("*." + GROUP_MARK, objectsOnly=True, long=True) or []
    if found:
        with undo_chunk():
            cmds.delete(found)
    return len(found)


def _attach(proxy, joint):
    """조인트를 따라가게: opm ← joint.worldMatrix, 로컬 = (지금 조인트 월드)⁻¹ → 지금은 제자리."""
    inv = om.MMatrix(cmds.getAttr(joint + ".worldMatrix[0]")).inverse()
    cmds.connectAttr(joint + ".worldMatrix[0]", proxy + ".offsetParentMatrix", force=True)
    cmds.xform(proxy, os=True, m=list(inv))
    for a in ("t", "r", "s"):
        cmds.setAttr("{0}.{1}".format(proxy, a), lock=True)
    cmds.addAttr(proxy, ln=JOINT_ATTR, at="message")
    cmds.connectAttr(joint + ".message", proxy + "." + JOINT_ATTR)


RECORD_PLUGIN = "jun_seg_record_created"


def ensure_record_plugin():
    """`segRecordCreated` 명령 플러그인을 읽는다 (undo 묶음 밖에서 - 로드 콜백이 undo 항목을 남긴다)."""
    import os
    try:
        if cmds.pluginInfo(RECORD_PLUGIN, q=True, loaded=True):
            return True
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugin", RECORD_PLUGIN + ".py")
        cmds.loadPlugin(path, quiet=True)
        return bool(cmds.pluginInfo(RECORD_PLUGIN, q=True, loaded=True))
    except Exception:                                      # noqa: BLE001
        return False


def make_proxies(meshes, group, mode=sc.MODE_AUTO, split=SPLIT_FACES, original_leftover=False):
    """`{"proxies": [(조인트, proxy)], "messages": [...]}` - undo 한 번(undo / redo 모두).

    마야는 한 undo 묶음에서 복제 + 면 지우기를 여러 번 하면 redo 를 재현하지 못한다(실측) → undo 기록을 끄고 만든 뒤
    `segRecordCreated` 로 새 최상위 노드만 등록한다(undo = 지움, redo = 연결까지 되살림).
    """
    out = {"proxies": [], "messages": []}
    geos, msgs = sc.read_planes(group) if group else ([], [])
    out["messages"] += msgs
    if not geos:
        out["messages"].append("[Error] No planes in the group - create planes first.")
        return out
    skin_joint = [sw.plane_skin_joint(g.plane, g.joint) for g in geos]
    recordable = ensure_record_plugin()
    undo_on = cmds.undoInfo(q=True, state=True)
    had_group = bool(cmds.ls("*." + GROUP_MARK, objectsOnly=True, long=True))
    cmds.undoInfo(stateWithoutFlush=False)
    try:
        root = ensure_group()
        pieces = {}                                        # 스킨 조인트 → [조각]
        for mesh in meshes:
            try:
                sw.mesh_shape(mesh)
            except ValueError as e:
                out["messages"].append("[Error] {0}".format(e))
                continue
            work = _clean_copy(mesh, root, sd.short_name(mesh).split(":")[-1] + "_segWork")
            shape = cmds.listRelatives(work, s=True, type="mesh", f=True)[0]
            pts = sc.mesh_points(work)
            owner = sc.classify(pts, geos, mode, original_leftover)
            ignore = None
            if split == SPLIT_CUT:
                from tools.A00650_SegmentSkin.app.core import proxy_cut
                owner, ignore, cut_msgs = proxy_cut.cut_at_planes(work, owner, geos)
                out["messages"] += cut_msgs
                shape = cmds.listRelatives(work, s=True, type="mesh", f=True)[0]
            fowner = face_owners(shape, owner, geos, ignore)
            by_joint = {}
            for f, o in enumerate(fowner):
                if o >= 0:
                    by_joint.setdefault(skin_joint[o], []).append(f)
            n_faces = len(fowner)
            for joint, faces in by_joint.items():
                piece = cmds.duplicate(work, rr=True, name=sd.short_name(joint).split(":")[-1] + "_piece")[0]
                piece = (cmds.ls(piece, l=True) or [piece])[0]
                drop = np.setdiff1d(np.arange(n_faces), faces)
                if len(drop):
                    cmds.delete(_ids_string(piece, "f", drop))
                cmds.delete(piece, ch=True)
                pieces.setdefault(joint, []).append(piece)
            cmds.delete(work)
        for joint, parts in pieces.items():
            name = sd.short_name(joint).split(":")[-1] + "_proxy"
            if len(parts) > 1:
                proxy = cmds.polyUnite(parts, ch=False, name=name)[0]
                for p in parts:
                    if cmds.objExists(p):
                        cmds.delete(p)
            else:
                proxy = cmds.rename(parts[0], name)
            proxy = (cmds.ls(proxy, l=True) or [proxy])[0]
            proxy = cmds.parent(proxy, root)[0]
            proxy = [p for p in cmds.ls(sd.short_name(proxy), l=True) if p.startswith(root + "|")][0]
            _attach(proxy, joint)
            out["proxies"].append((joint, proxy))
    finally:
        cmds.undoInfo(stateWithoutFlush=undo_on)
    if undo_on and recordable:
        from tools.A00650_SegmentSkin.app.core import weights_bridge
        weights_bridge.put({"nodes": [p for _j, p in out["proxies"]] if had_group else [root]})
        cmds.segRecordCreated()
    elif undo_on:
        out["messages"].append("[Warning] Undo plugin not loaded - Make Proxies cannot be undone (use Delete Proxies).")
    out["messages"].append("Made {0} proxy mesh(es) in '{1}' ({2}).".format(
        len(out["proxies"]), sd.short_name(root), SPLITS[split]))
    return out
