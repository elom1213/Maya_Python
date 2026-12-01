# -*- coding: utf-8 -*-
# A00650 시험 공용 합성 씬 (계획서 §10-1) - 이름 규칙 없음 · 같은 이름 · 네임스페이스 · 축 방향이 다른 체인
import maya.cmds as cmds


_TMP = [0]


def _chain(points, parent=None, orient=None):
    """points 를 잇는 조인트 체인 (풀패스 목록, 임시 유일 이름). orient = joint -oj 값 (예 'xyz' = X 가 자식 방향)."""
    cmds.select(clear=True)
    if parent:
        cmds.select(parent)
    out = []
    for p in points:
        _TMP[0] += 1
        cmds.joint(p=p, name="tmpJ{0}".format(_TMP[0]))
        out.append(cmds.ls(sl=True, l=True)[0])
    if orient and len(out) > 1:
        cmds.joint(out[0], e=True, oj=orient, secondaryAxisOrient="yup", ch=True, zso=True)
    cmds.select(clear=True)
    return out


def body(group="grpA"):
    """임의 이름 바디. 돌려주는 dict: 이름 → 풀패스.

    hipsA(0,10,0) ─ spineA(0,13) ─ chestA(0,16) ─ headA(0,19)
                   ├ legLeft_1(3,9) ─ legLeft_2(3,5) ─ legLeft_3(3,1)      X 가 자식 방향 (xyz)
                   └ legRight_1(-3,9) ─ legRight_2(-3,5) ─ legRight_3(-3,1)
    chestA ─ armL_1(2,16) ─ armL_2(6,16) ─ armL_3(10,16)                  Y 가 자식 방향 (yzx)
    chestA ─ tailZ_1(0,15,-2) ─ tailZ_2(0,15,-6)                          Z 가 자식 방향 (zxy)
    """
    grp = cmds.createNode("transform", name=group)
    grp = cmds.ls(grp, l=True)[0]
    cmds.select(clear=True)
    cmds.joint(p=(0, 10, 0), name="hipsA")
    cmds.parent(cmds.ls(sl=True, l=True)[0], grp)
    hips = grp + "|hipsA"
    spine = _rename(_chain([(0, 13, 0), (0, 16, 0), (0, 19, 0)], hips, "xyz"), ["spineA", "chestA", "headA"])
    cmds.joint(hips, e=True, oj="xyz", secondaryAxisOrient="yup", zso=True)
    _rename(_chain([(3, 9, 0), (3, 5, 0), (3, 1, 0)], hips, "xyz"), ["legLeft_1", "legLeft_2", "legLeft_3"])
    _rename(_chain([(-3, 9, 0), (-3, 5, 0), (-3, 1, 0)], hips, "xyz"), ["legRight_1", "legRight_2", "legRight_3"])
    chest = joints_under(grp)["chestA"]
    _rename(_chain([(2, 16, 0), (6, 16, 0), (10, 16, 0)], chest, "yzx"), ["armL_1", "armL_2", "armL_3"])
    _rename(_chain([(0, 15, -2), (0, 15, -6)], chest, "zxy"), ["tailZ_1", "tailZ_2"])
    return joints_under(grp)


def _rename(paths, names):
    """체인을 위에서부터 이름 바꾸기 (위가 바뀌면 아래 풀패스도 바뀌므로 바꿀 때마다 다시 이어 붙인다)."""
    out = []
    parent = paths[0].rsplit("|", 1)[0]
    for n in names:
        current = parent + "|" + paths[len(out)].split("|")[-1]
        cmds.rename(current, n)
        parent = parent + "|" + n
        out.append(parent)
    return out


def joints_under(group):
    """{짧은 이름: 풀패스} - group 아래 조인트."""
    grp = cmds.ls(group, l=True)[0] if not group.startswith("|") else group
    return {j.split("|")[-1]: j for j in cmds.listRelatives(grp, ad=True, type="joint", f=True) or []}


def duplicate_body(src="grpA", dst="grpB"):
    """같은 이름 조인트를 가진 복제본 (Root_Body / Root_Hair 와 같은 상황)."""
    new = cmds.duplicate(src, name=dst)[0]
    return joints_under(cmds.ls(new, l=True)[0])


def namespaced_chain(ns="nsA"):
    if not cmds.namespace(exists=ns):
        cmds.namespace(add=ns)
    cmds.select(clear=True)
    out = []
    for i, p in enumerate([(20, 0, 0), (20, 4, 0), (20, 8, 0)]):
        out.append(cmds.joint(p=p, name="{0}:limb_{1}".format(ns, i + 1)))
    cmds.joint(out[0], e=True, oj="xyz", secondaryAxisOrient="yup", ch=True, zso=True)
    cmds.select(clear=True)
    return [cmds.ls(o, l=True)[0] for o in out]


def origin_chain():
    """바닥 root(원점) - 위 자식 (UE 마네킹 root 와 같은 상황)."""
    cmds.select(clear=True)
    root = cmds.joint(p=(40, 0, 0), name="floorRoot")
    cmds.select(clear=True)
    r = cmds.joint(p=(0, 0, 0), name="originRoot")
    c = cmds.joint(p=(0, 8, 0), name="originChild")
    cmds.select(clear=True)
    cmds.delete(root)
    return [cmds.ls(r, l=True)[0], cmds.ls(c, l=True)[0]]


def tube_mesh(pairs, name="segBody", radius=0.6, offset=(0.0131, 0.0217, 0.0173)):
    """[(조인트 a, 조인트 b), ...] 뼈를 감싼 원기둥들을 합친 메시 하나 (풀패스). offset = plane 위 동률 피하기."""
    import numpy as np
    parts = []
    for a, b in pairs:
        pa = np.array(cmds.xform(a, q=True, ws=True, t=True))
        pb_ = np.array(cmds.xform(b, q=True, ws=True, t=True))
        length = float(np.linalg.norm(pb_ - pa))
        cyl = cmds.polyCylinder(r=radius, h=length + 0.8, sx=10, sy=max(2, int(length * 3)), ch=False)[0]
        cmds.delete(cmds.aimConstraint(b, cyl, aimVector=(0, 1, 0), upVector=(0, 0, 1), worldUpVector=(0, 0, 1)))
        cmds.xform(cyl, ws=True, t=list((pa + pb_) * 0.5))
        parts.append(cyl)
    mesh = cmds.polyUnite(parts, ch=False, name=name)[0] if len(parts) > 1 else cmds.rename(parts[0], name)
    cmds.xform(mesh, r=True, t=offset)
    cmds.makeIdentity(mesh, apply=True, t=True, r=True, s=True)
    return cmds.ls(mesh, l=True)[0]


def body_tubes(A):
    """body() 조인트를 감싼 메시 (다리 · 척추 · 팔)."""
    return [(A["hipsA"], A["headA"]), (A["legLeft_1"], A["legLeft_3"]), (A["legRight_1"], A["legRight_3"]),
            (A["armL_1"], A["armL_3"])]
