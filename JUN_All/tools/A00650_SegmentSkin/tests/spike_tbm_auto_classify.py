# -*- coding: utf-8 -*-
# A00650_SegmentSkin 설계 스파이크 (2026-12-01, 계획서 §4 의 근거 - 툴 코드가 아니다. 씬을 저장하지 않는다)
# 테스트 씬 JP__TBM_Basic_1050.mb 에서: Root_Body - auxJnt = 68 조인트, 유틸 노드 없는 plane 구속(Delete 후 잔여 0),
# Auto 분할(가까운 뼈 + plane 경계) = 62/68 조인트, 좌우 교차 0, 0.12 s. (중간 시도 v2~v5 의 rec/hub 함수도 비교용으로 남아 있다)
#   (Maya2024 mayapy) -u spike_tbm_auto_classify.py
import time, collections
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds
import maya.api.OpenMaya as om
import numpy as np

F = r"D:\D__02.Art\D__Asset\D__Character\D__TBM\D__Rig\D__Revision\JP__TBM_Basic_1050.mb"
cmds.file(F, open=True, force=True, ignoreVersion=True, prompt=False)

body = cmds.ls("Root_Body", l=True)[0]
alls = cmds.listRelatives(body, ad=True, type="joint", f=True) or []
aux = set(cmds.ls(cmds.sets("auxJnt", q=True), l=True))
joints = [j for j in alls if j not in aux]
jset = set(joints)
print("listed", len(joints), "aux excluded", len(alls) - len(joints))

def pos(j):
    return np.array(cmds.xform(j, q=True, ws=True, t=True))

def listed_parent(j):
    p = cmds.listRelatives(j, p=True, f=True)
    while p:
        if p[0] in jset:
            return p[0]
        p = cmds.listRelatives(p[0], p=True, f=True)
    return None

parent = {j: listed_parent(j) for j in joints}
kids = collections.defaultdict(list)
for j, p in parent.items():
    kids[p].append(j)
P = {j: pos(j) for j in joints}

def aim(j):
    ds = [P[c] - P[j] for c in kids[j] if np.linalg.norm(P[c] - P[j]) > 1e-4]
    if ds:
        d = np.mean([x / np.linalg.norm(x) for x in ds], axis=0)
        if np.linalg.norm(d) < 1e-3:
            d = ds[0]
    elif parent[j] is not None and np.linalg.norm(P[j] - P[parent[j]]) > 1e-4:
        d = P[j] - P[parent[j]]
    else:
        m = cmds.getAttr(j + ".worldMatrix[0]")
        d = np.array(m[0:3])
    return d / np.linalg.norm(d)

N = {j: aim(j) for j in joints}
# 자동 priority: 형제 중 부모 aim 방향으로 더 멀리 있는 것 먼저
def order(children, par):
    if par is None:
        return children
    return sorted(children, key=lambda c: -float(np.dot(P[c] - P[par], N[par])))

# ---- 유틸노드 없는 구속 + Delete 키 확인
grp = cmds.createNode("transform", n="segPlanes_GRP")
j0 = [j for j in joints if j.endswith("|calf_l")][0]
before = set(cmds.ls())
pl = cmds.nurbsPlane(n="calf_l_segPlane", ax=(1, 0, 0), w=10, u=1, v=1, ch=False)[0]
pl = cmds.parent(pl, grp)[0]
cmds.connectAttr(j0 + ".worldMatrix[0]", pl + ".offsetParentMatrix")
wm = cmds.xform(pl, q=True, ws=True, m=True)
print("plane follows joint:", np.allclose(wm, cmds.xform(j0, q=True, ws=True, m=True), atol=1e-5))
sel = om.MSelectionList(); sel.add(pl)
fn = om.MFnNurbsSurface(sel.getDagPath(0))
print("world normal", [round(x, 3) for x in fn.normal(0.5, 0.5, om.MSpace.kWorld)], "joint X", [round(x, 3) for x in wm[0:3]])
cmds.delete(pl)
print("after Delete: new nodes left =", sorted(set(cmds.ls()) - before - {grp}))


# ---- 분할 v2: Branch Gate
mesh = cmds.ls("TBM_n_Body_xx_geo", l=True)[0]
sel = om.MSelectionList(); sel.add(mesh)
pts = np.array(om.MFnMesh(sel.getDagPath(0)).getPoints(om.MSpace.kWorld))[:, :3]
idx = {j: i for i, j in enumerate(joints)}

def subtree(j):
    out = [j]
    for c in kids[j]:
        out += subtree(c)
    return out

def seg_dist(p, a, b):
    ab = b - a
    L = float(ab @ ab)
    if L < 1e-12:
        return np.linalg.norm(p - a, axis=1)
    t = np.clip((p - a) @ ab / L, 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)

def branch_dist(p, c):
    st = subtree(c)
    d = np.linalg.norm(p - P[c], axis=1)
    for j in st:
        for k in kids[j]:
            d = np.minimum(d, seg_dist(p, P[j], P[k]))
    return d

def is_inline(c, par):
    if kids[c]:
        return False
    for b in kids[par]:
        if kids[b]:
            a, e = P[par], P[b]
            L = np.linalg.norm(e - a)
            if seg_dist(P[c][None], a, e)[0] < 0.1 * L:
                return True
    return False

def is_hub(j):
    # 서브트리 조인트 중 하나라도 자기 plane 뒤에 있으면 plane 으로 자르지 않는다
    for k in kids[j]:
        v = P[k] - P[j]
        if np.linalg.norm(v) > 1e-4 and (v / np.linalg.norm(v)) @ N[j] < 0.5:
            return True
    return False
HUB = {}
def claim(front, j):
    if HUB.get(j):
        return front
    d = (pts[front] - P[j]) @ N[j]
    return front[d >= 0]

def rec(region, j, gate=True):
    # region = 이 조인트가 가진 버텍스. 자식들이 일부를 가져간다
    if j is not None:
        owner[region] = idx[j]
    mine = region
    ch = order(kids[j], j)
    if gate:
        branches = [c for c in ch if not is_inline(c, j)] if j is not None else ch
        inline = [c for c in ch if c not in branches]
    else:
        branches, inline = [], ch
    if branches and len(mine):
        D = np.stack([branch_dist(pts[mine], c) for c in branches], axis=1)
        terr = np.argmin(D, axis=1)
        taken = []
        for bi, c in enumerate(branches):
            sub = mine[terr == bi]
            got = claim(sub, c) if j is not None or True else sub
            if len(got):
                rec(got, c, gate)
                taken.append(got)
        if taken:
            mine = np.setdiff1d(mine, np.concatenate(taken), assume_unique=True)
    for c in inline:
        if not len(mine):
            break
        got = claim(mine, c)
        if len(got):
            rec(got, c, gate)
            mine = np.setdiff1d(mine, got, assume_unique=True)


# ---- Auto: nearest bone + plane boundary
def run_auto(passthrough, mesh_name):
    m = cmds.ls(mesh_name, l=True)[0]
    sel = om.MSelectionList(); sel.add(m)
    pts = np.array(om.MFnMesh(sel.getDagPath(0)).getPoints(om.MSpace.kWorld))[:, :3]
    t = time.time()
    A, B, own, tag = [], [], [], []
    for j in joints:
        if j in passthrough:
            continue
        ks = [k for k in kids[j] if np.linalg.norm(P[k] - P[j]) > 1e-4]
        if ks:
            for k in ks:
                A.append(P[j]); B.append(P[k]); own.append(idx[j]); tag.append((j, k))
        else:
            pl = np.linalg.norm(P[j] - P[parent[j]]) if parent[j] else 1.0
            A.append(P[j]); B.append(P[j] + N[j] * 0.5 * pl); own.append(idx[j]); tag.append((j, None))
    A = np.array(A); B = np.array(B); own = np.array(own)
    AB = B - A; L = np.maximum((AB * AB).sum(1), 1e-12)
    nseg = np.empty(len(pts), int)
    for s0 in range(0, len(pts), 4096):
        p = pts[s0:s0 + 4096]
        tt = np.clip(np.einsum("vsk,sk->vs", p[:, None, :] - A[None], AB) / L, 0, 1)
        q = A[None] + tt[..., None] * AB[None]
        nseg[s0:s0 + 4096] = np.argmin(((p[:, None, :] - q) ** 2).sum(-1), axis=1)
    owner = own[nseg].copy()
    base = owner.copy()
    segs_of = collections.defaultdict(list)
    for si, (j, k) in enumerate(tag):
        segs_of[j].append(si)
    # top-down
    for c in [j for j in sorted(joints, key=lambda x: x.count("|"))]:
        p = parent[c]
        if p is None or p in passthrough or c in passthrough:
            continue
        d = (pts - P[c]) @ N[c]
        spc = [si for si, (j, k) in enumerate(tag) if j == p and k == c]
        if spc:
            mA = (nseg == spc[0]) & (d >= 0)
            owner[mA] = idx[c]
        mB = (owner == idx[c]) & np.isin(nseg, segs_of[c]) & (d < 0)
        owner[mB] = idx[p]
    sec = time.time() - t
    cnt = collections.Counter(joints[i].split("|")[-1] for i in owner)
    bad = int(sum(1 for i, o in enumerate(owner) if joints[o].endswith("_l") and pts[i, 0] < -2) +
              sum(1 for i, o in enumerate(owner) if joints[o].endswith("_r") and pts[i, 0] > 2))
    print("AUTO", mesh_name, "pass", [x.split("|")[-1] for x in passthrough], "sec", round(sec, 3), "verts", len(pts),
          "owning", len(cnt), "of", len(joints), "changed-by-planes", int((owner != base).sum()), "cross", bad)
    print("  zero:", sorted(j.split("|")[-1] for j in joints if j.split("|")[-1] not in cnt))
    print("  ", {k: cnt.get(k, 0) for k in ["root", "pelvis", "spine_01", "spine_03", "spine_05", "neck_01", "head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "index_01_l", "index_02_l", "thumb_01_l", "thigh_l", "calf_l", "foot_l", "ball_l", "ball_l_end"]})

root = [j for j in joints if j.endswith("|root")]
run_auto(set(), "TBM_n_Body_xx_geo")
run_auto(set(root), "TBM_n_Body_xx_geo")
