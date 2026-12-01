# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - plane 저장 · 불러오기 JSON (계획서 §7-9, S6)
"""
스켈레톤이 바뀌거나 다른 캐릭터에 같은 plane 세트를 다시 쓸 때. 원본 Export(.ma)는 잠금을 풀고 안 되돌리고(B9) 이름 규칙(plane↔jnt)에
기댔다. 여기서는 CV 를 **조인트 로컬**로 저장한다 - 조인트가 다른 자리에 있어도 그 조인트를 따라 놓인다.

{"version": 1, "tool": "A00650_SegmentSkin", "group": "segPlanes_GRP",
 "planes": [{"joint": 풀패스, "joint_short": 짧은 이름, "u": .., "v": .., "cvs": [[x, y, z], ...] (u 우선), "priority": ..,
             "normal": .., "skin_joint": 풀패스 | null}]}

불러올 때 조인트 찾기: ① 풀패스 ② 네임스페이스를 뗀 풀패스 ③ 짧은 이름이 씬에서 하나뿐이면 그것 ④ 못 찾으면 건너뛰고 알림.
같은 이름이 여럿이면(Root_Body / Root_Hair) ③ 은 쓰지 않는다 - 엉뚱한 쪽에 붙는 것보다 건너뛰는 게 낫다.
"""

import io
import json

import maya.cmds as cmds

from Framework.core.maya_undo import undo_chunk
from tools.A00650_SegmentSkin.app.core import segment_data as sd
from tools.A00650_SegmentSkin.app.core import plane_builder as pb
from tools.A00650_SegmentSkin.app.core import skin_writer as sw

VERSION = 1


def export_planes(group, path):
    """`(저장한 plane 수, 메시지)`."""
    mapping, messages = sd.joint_planes(group)
    planes = []
    for joint, plane in mapping.items():
        shape = pb.plane_shape(plane)
        nu, nv = pb.cv_counts(plane)
        cvs = cmds.xform(shape + ".cv[*][*]", q=True, os=True, t=True)
        skin = sw.plane_skin_joint(plane, joint)
        planes.append({
            "joint": joint, "joint_short": sd.short_name(joint), "u": nu, "v": nv,
            "cvs": [cvs[i:i + 3] for i in range(0, len(cvs), 3)],
            "priority": cmds.getAttr(plane + "." + sd.PRIORITY_ATTR),
            "normal": cmds.getAttr(plane + "." + sd.NORMAL_ATTR),
            "skin_joint": skin if skin != joint else None,
            "between": _between_of(plane),
        })
    data = {"version": VERSION, "tool": "A00650_SegmentSkin", "group": sd.short_name(group), "planes": planes}
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=1, ensure_ascii=False))
    return len(planes), messages


def _between_of(plane):
    from tools.A00650_SegmentSkin.app.core import between as bt
    return bt.between_joint(plane)


def _strip_ns(path):
    return "|".join(p.rpartition(":")[2] for p in path.split("|"))


def find_joint(entry):
    """저장된 항목의 조인트를 씬에서 찾는다 (풀패스 | None)."""
    path = entry.get("joint") or ""
    if path and cmds.objExists(path) and len(cmds.ls(path, l=True)) == 1:
        return cmds.ls(path, l=True)[0]
    bare = _strip_ns(path)
    for j in cmds.ls(type="joint", l=True) or []:
        if _strip_ns(j) == bare:
            return j
    short = entry.get("joint_short") or sd.short_name(path)
    hits = [j for j in cmds.ls(type="joint", l=True) or [] if sd.short_name(j).rpartition(":")[2] == short]
    return hits[0] if len(hits) == 1 else None


def import_planes(path, group_name=None):
    """`{"made": [...], "updated": [...], "skipped": [(조인트, 이유)], "group": 풀패스}` - undo 한 번.

    그 조인트에 plane 이 이미 있으면 모양 · priority · normal 만 덮는다.
    """
    with io.open(path, encoding="utf-8") as f:
        data = json.load(f)
    out = {"made": [], "updated": [], "skipped": [], "group": None}
    with undo_chunk():
        group = sd.ensure_group(group_name or data.get("group") or sd.DEFAULT_GROUP)
        out["group"] = group
        for entry in data.get("planes", []):
            joint = find_joint(entry)
            if joint is None:
                out["skipped"].append((entry.get("joint"), "joint not found (or the short name is not unique)"))
                continue
            mapping, _ = sd.joint_planes(group)
            plane = mapping.get(joint)
            if plane is None:
                res = pb.create_planes([joint], group, skip_origin_root=False, u=entry["u"], v=entry["v"])
                if not res["made"]:
                    out["skipped"].append((joint, "could not create"))
                    continue
                plane = res["made"][0]
                out["made"].append(plane)
            else:
                out["updated"].append(plane)
            if pb.cv_counts(plane) != (entry["u"], entry["v"]):
                pb._rebuild_counts(pb.plane_shape(plane), entry["u"], entry["v"])
            shape = pb.plane_shape(plane)
            k = 0
            for u in range(entry["u"]):
                for v in range(entry["v"]):
                    cmds.xform("{0}.cv[{1}][{2}]".format(shape, u, v), os=True, t=entry["cvs"][k])
                    k += 1
            cmds.setAttr(plane + "." + sd.PRIORITY_ATTR, int(entry.get("priority", 0)))
            cmds.setAttr(plane + "." + sd.NORMAL_ATTR, int(entry.get("normal", 0)))
            if entry.get("skin_joint"):
                sk = find_joint({"joint": entry["skin_joint"]})
                if sk:
                    set_skin_joint([plane], sk)
            if entry.get("between"):
                from tools.A00650_SegmentSkin.app.core import between as bt
                a = find_joint({"joint": entry["between"]})
                if a:
                    bt.set_between_joint(plane, a)
    return out


def set_skin_joint(planes, joint):
    """plane 의 스킨 조인트를 다른 조인트로 (P1, 원본 sSearchReplace). joint=None 이면 지운다(= plane 조인트). undo 한 번."""
    with undo_chunk():
        for plane in planes:
            attr = plane + "." + sw.SKIN_JOINT_ATTR
            if not cmds.attributeQuery(sw.SKIN_JOINT_ATTR, node=plane, exists=True):
                cmds.addAttr(plane, ln=sw.SKIN_JOINT_ATTR, at="message")
            for src in cmds.listConnections(attr, s=True, d=False, plugs=True) or []:
                cmds.disconnectAttr(src, attr)
            if joint:
                cmds.connectAttr(joint + ".message", attr)
