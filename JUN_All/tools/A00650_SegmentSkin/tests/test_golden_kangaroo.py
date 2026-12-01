# -*- coding: utf-8 -*-
# A00650_SegmentSkin - 원본 Kangaroo Segments 와 대조 (계획서 §10-3, 메모 kangaroo-headless-golden-test)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_golden_kangaroo.py
# 원본 = JUN_KANGAROO_DIR (없으면 아래 기본 경로). 둘 다 없으면 건너뛴다(0/0). 원본 파일은 읽기만 한다.
#
# 원본 createPlanes → createSkinCluster(iSmoothIterations=0) 의 웨이트(원-핫) ↔ 이 툴 Kangaroo 모드 owner.
# plane 법선은 원본 규칙(조인트 +X, 이름에 `_r_` 면 뒤집기)과 같게 둔다 - 분할기 자체를 대조하기 위해.
# 이어서 ① Auto 법선이 그 규칙과 같은 방향임 ② 이름을 전부 바꾸고 skeleton 그룹을 없애도 결과가 같음(조건 제거의 증명).
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402  (원본 settings 모듈이 import 때 Qt 창을 찾는다)
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402

DEFAULT = r"C:\Users\USER\Desktop\JP\0020_maya_plugin\0010_kangaroo"
KDIR = os.environ.get("JUN_KANGAROO_DIR") or (DEFAULT if os.path.isdir(DEFAULT) else None)
if not KDIR or not os.path.isdir(KDIR):
    print("SKIP: Kangaroo not found (set JUN_KANGAROO_DIR)")
    _common.finish()

sys.path.insert(0, os.path.join(KDIR, "scripts"))
cmds.loadPlugin(os.path.join(KDIR, "plug-ins", "win64", cmds.about(version=True)[:4], "kt_cmdUndo.py"), quiet=True)
import kangarooTools.utilFunctionsQt as KQ   # noqa: E402
KQ.getMayaWindow = lambda *a, **k: None          # 헤드리스: 마야 메인 창이 없다 (원본 파일은 고치지 않는다 - 이 프로세스 안에서만)
import kangarooTabTools.segments as KS   # noqa: E402
import kangarooTools.report as KTR   # noqa: E402


class _Silent(object):
    def __getattr__(self, name):
        return lambda *a, **k: None


KTR.report = _Silent()

from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_classify as sc   # noqa: E402

# ---------------------------------------------------------------- 씬 (원본 조건: skeleton 그룹 + jnt_m/l/r)
cmds.file(new=True, force=True)
skel = cmds.createNode("transform", name="skeleton")


def chain(parent, specs):
    cmds.select(parent)
    out = []
    for name, p in specs:
        out.append(cmds.joint(name=name, p=p))
    cmds.joint(out[0], e=True, oj="xyz", secondaryAxisOrient="yup", ch=True, zso=True)
    cmds.select(clear=True)
    return out


cmds.select(clear=True)
hips = cmds.joint(name="jnt_m_hips", p=(0, 10, 0))
cmds.parent(hips, skel)
chain("jnt_m_hips", [("jnt_m_spine", (0, 14, 0)), ("jnt_m_chest", (0, 18, 0)), ("jnt_m_head", (0, 21, 0))])
cmds.joint("jnt_m_hips", e=True, oj="xyz", secondaryAxisOrient="yup", zso=True)
chain("jnt_m_hips", [("jnt_l_legA", (3, 9, 0)), ("jnt_l_legB", (3, 5, 0.4)), ("jnt_l_legC", (3, 1, 0))])
chain("jnt_m_chest", [("jnt_l_armA", (2, 17.5, 0)), ("jnt_l_armB", (6, 16.5, -0.3)), ("jnt_l_armC", (10, 15.5, 0))])
cmds.mirrorJoint("jnt_l_legA", mirrorYZ=True, mirrorBehavior=True, searchReplace=("_l_", "_r_"))
cmds.mirrorJoint("jnt_l_armA", mirrorYZ=True, mirrorBehavior=True, searchReplace=("_l_", "_r_"))
# 형제 priority (원본은 조인트 segmentsData 에서 읽는다) - 겹치는 형제의 순서를 정해 둔다
for j, p in (("jnt_m_spine", 30), ("jnt_l_legA", 20), ("jnt_r_legA", 10), ("jnt_l_armA", 20), ("jnt_r_armA", 10)):
    KS.updateTagAttr(j, {"iPriority": p})

# 메시 1개 (원본 B1: 메시 2개 이상이면 원본이 죽는다)
parts = []
for a, b, r in (("jnt_m_hips", "jnt_m_head", 2.2), ("jnt_l_legA", "jnt_l_legC", 1.0), ("jnt_r_legA", "jnt_r_legC", 1.0),
                ("jnt_l_armA", "jnt_l_armC", 0.7), ("jnt_r_armA", "jnt_r_armC", 0.7)):
    pa = np.array(cmds.xform(a, q=True, ws=True, t=True))
    pb_ = np.array(cmds.xform(b, q=True, ws=True, t=True))
    length = float(np.linalg.norm(pb_ - pa))
    cyl = cmds.polyCylinder(r=r, h=length + 1.0, sx=10, sy=int(length * 3), ch=False)[0]
    cmds.delete(cmds.aimConstraint(b, cyl, aimVector=(0, 1, 0), upVector=(0, 0, 1), worldUpVector=(0, 0, 1)))
    cmds.xform(cyl, ws=True, t=list((pa + pb_) * 0.5))
    parts.append(cyl)
mesh = cmds.polyUnite(parts, ch=False, name="bodyMesh")[0]
mesh = cmds.ls(mesh, l=True)[0]
# 버텍스 링이 plane 위에 정확히 걸리면(d = 0 동률) 양쪽 부동소수 차이로 갈린다 - 대조 씬은 동률을 피한다(메모)
cmds.xform(mesh, r=True, t=(0.0131, 0.0217, 0.0173))
cmds.makeIdentity(mesh, apply=True, t=True)
pts = sc.mesh_points(mesh)
check("scene: one mesh", len(pts) > 500, len(pts))

# ---------------------------------------------------------------- 원본
KS.createPlanes(iUCount=4, iVCount=4)
# 원본은 판정마다 plane 을 duplicate → freeze 한다(_createCleanPlane). 구속된 plane 의 t/r/s 가 아직 평가되지 않았으면
# 복제본이 0 값을 받아 **원점에 놓인 plane(법선 +X)** 으로 판정한다 - 헤드리스에서만(GUI 는 뷰포트가 그리며 평가한다).
# 2026-12-01 실측: 자식 plane 이 없는 plane(팔꿈치 · 무릎)에서 8 버텍스가 그렇게 갈렸다. GUI 처럼 한 번 평가시켜 둔다.
for _p in cmds.listRelatives("_planes", ad=True, type="transform", f=True) or []:
    cmds.xform(_p, q=True, ws=True, m=True)
cmds.select(mesh)
KS.createSkinCluster(bShowProcess=False, iSmoothIterations=0)
skin = cmds.ls(cmds.listHistory(mesh), type="skinCluster")[0]
infl = cmds.skinCluster(skin, q=True, inf=True)
rows = np.zeros((len(pts), len(infl)))
for v in range(len(pts)):
    vals = cmds.skinPercent(skin, "{0}.vtx[{1}]".format(mesh, v), q=True, value=True)
    rows[v] = vals
k_owner = [cmds.ls(infl[i], l=True)[0] for i in np.argmax(rows, axis=1)]
check("original: one-hot weights (smooth 0)", np.allclose(rows.max(axis=1), 1.0))
k_planes = [p for p in cmds.listRelatives("_planes", ad=True, type="transform") or [] if p.startswith("plane_")]
print("original planes:", len(k_planes), "influences:", len(infl))

# ---------------------------------------------------------------- 이 툴 (같은 조인트 · 같은 법선 규칙 · 같은 priority)
nonleaf = [j for j in cmds.listRelatives("skeleton", ad=True, type="joint", f=True)
           if cmds.listRelatives(j, c=True, type="joint")]
res = pb.create_planes(nonleaf, "seg_GRP", skip_origin_root=False)
mapping, _ = sd.joint_planes(res["group"])
check("same planes as the original (joints with children)", len(mapping) == len(k_planes), (len(mapping), len(k_planes)))
auto_same = []
for j, plane in mapping.items():
    auto_n = np.array(list(pb.plane_normal(plane)))
    pb.reaim([plane], 2 if "_r_" in j.split("|")[-1] else 1)          # 원본 규칙: +X, `_r_` 면 -X
    rule_n = np.array(list(pb.plane_normal(plane)))
    auto_same.append((sd.short_name(j), float(auto_n @ rule_n)))
    prio = cmds.getAttr(j + ".segmentsData") if cmds.attributeQuery("segmentsData", node=j, exists=True) else ""
    cmds.setAttr(plane + ".segPriority", eval(prio).get("iPriority", 0) if prio else 0)
single = [(n, d) for n, d in auto_same if len(cmds.listRelatives(n, c=True, type="joint") or []) == 1]
check("Auto normal = original rule (+X, `_r_` flipped) for single-child joints - no names needed",
      all(d > 0.999 for _, d in single), single)

geos, _ = sc.read_planes(res["group"])
own = sc.classify(pts, geos, sc.MODE_KANGAROO, original_leftover=True)
ours = [geos[o].joint for o in own]
same = np.mean([a == b for a, b in zip(ours, k_owner)])
check("Kangaroo mode == original createSkinCluster for every vertex", same == 1.0,
      "{0:.4f} ({1} differ)".format(same, sum(a != b for a, b in zip(ours, k_owner))))

# ---------------------------------------------------------------- 조건 제거: 이름을 전부 바꾸고 skeleton 그룹을 없앤다
uuid_of = {j: cmds.ls(j, uuid=True)[0] for j in set(ours)}
for i, j in enumerate(sorted(cmds.listRelatives("skeleton", ad=True, type="joint", f=True), key=len, reverse=True)):
    cmds.rename(j, "boneX{0}".format(i))
top = cmds.listRelatives("skeleton", c=True, f=True)[0]
cmds.parent(top, world=True)
cmds.delete("skeleton")
check("renamed: no 'jnt_' joints and no skeleton group",
      not cmds.ls("jnt_*", type="joint") and not cmds.objExists("skeleton"))
geos2, msgs = sc.read_planes(res["group"])
own2 = sc.classify(pts, geos2, sc.MODE_KANGAROO, original_leftover=True)
ours2 = [cmds.ls(geos2[o].joint, uuid=True)[0] for o in own2]
same2 = np.mean([uuid_of[a] == b for a, b in zip(ours, ours2)])
check("same result after renaming everything and removing the skeleton group", same2 == 1.0 and not msgs, same2)

_common.finish()
