# -*- coding: utf-8 -*-
# A00650_SegmentSkin S6 (P1) - Preview · Export / Import · Skin Joint · Select Unassigned
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_p1.py
import os
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402
import numpy as np   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402
import scene_builder as sb   # noqa: E402
from Framework.core import maya_skin   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_classify as sc   # noqa: E402
from tools.A00650_SegmentSkin.app.core import skin_writer as sw   # noqa: E402
from tools.A00650_SegmentSkin.app.core import preview   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_io   # noqa: E402

TMP = tempfile.mkdtemp(prefix="a00650_")

cmds.file(new=True, force=True)
cmds.undoInfo(state=True, infinity=True)
A = sb.body("grpA")
B = sb.duplicate_body("grpA", "grpB")
body = sb.tube_mesh(sb.body_tubes(A), "segBody")
g = pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")["group"]
mapping, _ = sd.joint_planes(g)

# ---- Preview
cmds.select(clear=True)
last_undo = cmds.undoInfo(q=True, undoName=True)
nodes = set(cmds.ls())
counts, msgs = preview.show([body], g)
check("Preview: counts per joint (same as the split)", sum(counts.values()) == cmds.polyEvaluate(body, v=True)
      and counts[A["legLeft_1"]] > 0, msgs)
dups = cmds.listRelatives(preview.GROUP, c=True, f=True) or []
check("Preview: one coloured copy, original hidden", len(dups) == 1 and not cmds.getAttr(body + ".v")
      and preview.COLOR_SET in (cmds.polyColorSet(dups[0], q=True, allColorSets=True) or []))
check("Preview: original mesh untouched (no colour set, no new history)",
      not cmds.polyColorSet(body, q=True, allColorSets=True))
check("Preview adds nothing to the undo queue", cmds.undoInfo(q=True, undoName=True) == last_undo)
preview.hide()
check("Preview off: nothing left, original visible again", set(cmds.ls()) == nodes and cmds.getAttr(body + ".v"))

# ---- Skin Joint 오버라이드
plane_io.set_skin_joint([mapping[A["legLeft_2"]]], B["legLeft_2"])       # 다른 계층의 같은 이름 조인트로
out = sw.bind([(body, None)], g, smooth_iterations=0)
infl = maya_skin.influence_paths(maya_skin.skin_fn(sw.skin_clusters(body)[0]))
check("Skin Joint override: that plane's vertices bind to the override joint", B["legLeft_2"] in infl
      and A["legLeft_2"] not in infl)
cmds.undo()
plane_io.set_skin_joint([mapping[A["legLeft_2"]]], None)
check("Clear Skin Joint", sw.plane_skin_joint(mapping[A["legLeft_2"]], A["legLeft_2"]) == A["legLeft_2"])

# ---- Export / Import
shape = pb.plane_shape(mapping[A["armL_1"]])
cmds.xform(shape + ".cv[1][1]", r=True, os=True, t=(0.2, 0.4, -0.3))
cmds.setAttr(mapping[A["armL_1"]] + ".segPriority", 77)
plane_io.set_skin_joint([mapping[A["armL_2"]]], A["armL_3"])
path = os.path.join(TMP, "planes.json")
n, _ = plane_io.export_planes(g, path)
check("Export: one entry per plane", n == len(mapping))
cv_before = cmds.xform(shape + ".cv[*][*]", q=True, os=True, t=True)
cmds.delete(g)
out = plane_io.import_planes(path)
g = out["group"]
mapping, _ = sd.joint_planes(g)
shape = pb.plane_shape(mapping[A["armL_1"]])
check("Import: all planes back on the same joints (grpA, not same-named grpB)",
      len(out["made"]) == n and sorted(mapping) == sorted(A.values()), (len(out["made"]), out["skipped"][:3]))
check("Import: shape, priority and skin joint restored",
      np.allclose(cmds.xform(shape + ".cv[*][*]", q=True, os=True, t=True), cv_before, atol=1e-6)
      and cmds.getAttr(mapping[A["armL_1"]] + ".segPriority") == 77
      and sw.plane_skin_joint(mapping[A["armL_2"]], A["armL_2"]) == A["armL_3"])
out = plane_io.import_planes(path)
check("Import again: planes updated, not doubled", not out["made"] and len(out["updated"]) == n)

# 다른 씬: 네임스페이스로 들어온 같은 스켈레톤 · 짧은 이름이 겹치는 조인트는 건너뛴다
cmds.file(new=True, force=True)
cmds.namespace(add="chr")
A2 = sb.body("grpA")
for node in sorted(cmds.listRelatives("|grpA", ad=True, f=True) or [], key=len, reverse=True) + ["|grpA"]:
    cmds.rename(node, "chr:" + node.split("|")[-1])          # 깊은 것부터 - 위를 먼저 바꾸면 아래 경로가 바뀐다
out = plane_io.import_planes(path)
mapping, _ = sd.joint_planes(out["group"])
check("Import onto a namespaced copy (namespace stripped match)", len(out["made"]) == n
      and all(":" in sd.short_name(j) for j in mapping), out["skipped"][:2])
cmds.file(new=True, force=True)
sb.body("grpX")
sb.duplicate_body("grpX", "grpY")
out = plane_io.import_planes(path)
check("Import: short name not unique and no path match -> skipped, nothing wrong attached",
      not out["made"] and len(out["skipped"]) == n)

# ---- Select Unassigned (Kangaroo 모드 leftover)
cmds.file(new=True, force=True)
A = sb.body("grpA")
body = sb.tube_mesh(sb.body_tubes(A), "segBody")
g = pb.create_planes(sd.expand_hierarchy([A["hipsA"]]), "segPlanes_GRP")["group"]
geos, _ = sc.read_planes(g)
pts = sc.mesh_points(body)
own, left = sc.classify(pts, geos, sc.MODE_KANGAROO, return_leftover=True)
own2, left2 = sc.classify(pts, geos, sc.MODE_AUTO, return_leftover=True)
check("leftover: Kangaroo has some below the root plane, Auto none", left.sum() > 0 and left2.sum() == 0,
      (int(left.sum()), int(left2.sum())))
check("leftover vertices are below the hips plane", np.all(pts[left][:, 1] < 10.1))

# ---- UI: Preview 버튼 · 저장 전 자동 끄기 · Export / Import 버튼
from tools.A00650_SegmentSkin import launch   # noqa: E402
from tools.A00650_SegmentSkin.app.ui import settings as st   # noqa: E402
st.reset_all()
win = launch.run(reload_module=False)
for _ in range(5):
    app.processEvents()
sk, pt = win.skin_tab, win.planes_tab
sk.log = pt.log = win.log
sk.tsl_meshes.set_items([body])
sk.btn_preview.setChecked(True)
check("UI Preview on", preview.is_active() and pt.vert_counts)
cmds.file(rename=os.path.join(TMP, "saved.ma"))
cmds.file(save=True, type="mayaAscii")
check("saving turns Preview off first (nothing saved)", not preview.is_active() and not sk.btn_preview.isChecked()
      and "segPreview" not in open(os.path.join(TMP, "saved.ma"), encoding="utf-8", errors="ignore").read())
pt.export_planes(os.path.join(TMP, "ui.json"))
check("UI Export button (path given)", os.path.isfile(os.path.join(TMP, "ui.json")))
it = pt.tree.topLevelItem(0)
pt.tree.clearSelection()
it.setSelected(True)
cmds.select(A["chestA"], replace=True)
pt.set_skin_joint()
check("UI Set Skin Joint fills the Skin Joint column", pt.tree.topLevelItem(0).text(6) == "chestA")
sk.mode_group.button(1).setChecked(True)
sk.select_unassigned()
check("UI Select Unassigned selects vertices", len(cmds.ls(sl=True, fl=True)) == int(left.sum()))
sk.btn_preview.setChecked(True)
win.close()
check("closing the window turns Preview off", not preview.is_active() and cmds.getAttr(body + ".v"))

_common.finish()
