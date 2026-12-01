# -*- coding: utf-8 -*-
# A00650_SegmentSkin - 창 · 탭 오프스크린 시험 (S0 뼈대, 단계마다 늘린다)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u test_ui_offscreen.py
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402  (QApplication 을 standalone 보다 먼저)
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

import _common   # noqa: E402
from _common import check   # noqa: E402

from Framework.themes.theme_manager import ThemeManager   # noqa: E402
import tools.A00650_SegmentSkin as tool   # noqa: E402
from tools.A00650_SegmentSkin import launch   # noqa: E402
from tools.A00650_SegmentSkin.app.config import version   # noqa: E402
from tools.A00650_SegmentSkin.app.ui import main_window as mw   # noqa: E402

cmds.file(new=True, force=True)

# ---- S0: 창 · 탭
win = launch.run(reload_module=False)
for _ in range(5):
    app.processEvents()
check("run() opens the window", win is not None and win.isVisible())
check("title has the version", win.windowTitle() == "A00650 SegmentSkin v" + version.VERSION, win.windowTitle())
check("object name (single instance key)", win.objectName() == mw.WINDOW_OBJECT_NAME)
names = [win.tabs.tabText(i) for i in range(win.tabs.count())]
check("4 tabs in work order", names == ["Planes", "Mirror", "Skin", "Proxy"], names)
check("every tab has a tooltip", all(win.tabs.tabToolTip(i) for i in range(win.tabs.count())))

win.log("hello A00650")
check("log writes to the shared log view", "hello A00650" in win.log_view.toPlainText())

heights = []
for i in range(win.tabs.count()):
    win.tabs.setCurrentIndex(i)
    for _ in range(3):
        app.processEvents()
    heights.append(win.height())
check("tabFit: switching tabs works", len(heights) == 4 and all(h > 0 for h in heights), heights)

# 다시 run() = 옛 창을 닫고 하나만
win2 = launch.run(reload_module=False)
for _ in range(5):
    app.processEvents()
alive = [w for w in QApplication.topLevelWidgets() if w.objectName() == mw.WINDOW_OBJECT_NAME and w.isVisible()]
check("run() again keeps a single window", len(alive) == 1 and alive[0] is win2, len(alive))

check("package exposes run()", callable(tool.run))

# 드롭 파일 · 아이콘
tool_dir = os.path.dirname(os.path.dirname(os.path.abspath(mw.__file__)))
tool_dir = os.path.dirname(tool_dir)
drop = os.path.join(tool_dir, "__dragDrop_A00650.py")
check("drag & drop installer exists", os.path.isfile(drop))
src = open(drop, encoding="utf-8").read() if os.path.isfile(drop) else ""
check("drop installer runs this tool", "A00650_SegmentSkin.run(True)" in src and "A00630" not in src)
for ext in ("svg", "png"):
    check("icon ." + ext, os.path.isfile(os.path.join(tool_dir, "icon", "A00650_SegmentSkin." + ext)))

win2.close()

# ---- S2: Planes 탭
import scene_builder as sb   # noqa: E402
from tools.A00650_SegmentSkin.app.core import segment_data as sd   # noqa: E402
from tools.A00650_SegmentSkin.app.ui import settings as st   # noqa: E402


def pump(n=5):
    for _ in range(n):
        app.processEvents()


st.reset_all()
cmds.file(new=True, force=True)
cmds.undoInfo(state=True, infinity=True)
A = sb.body("grpA")
B = sb.duplicate_body("grpA", "grpB")
win = launch.run(reload_module=False)
pump()
pt = win.planes_tab
logs = []
orig_log = win.log
win.log = lambda text: (logs.append(text), orig_log(text))
pt.log = win.log
pt.tsl_joints.log_callback = win.log
pt.tsl_exclude.log_callback = win.log
check("Planes tab defaults (U 4, V 4, Size 0.6, Auto, Skip origin root on)",
      pt.spn_u.value() == 4 and pt.spn_v.value() == 4 and abs(pt.spn_size.value() - 0.6) < 1e-9
      and pt.cmb_normal.currentText() == "Auto" and pt.chk_skip_root.isChecked())
check("Plane Group defaults to segPlanes_GRP", pt.group_name() == "segPlanes_GRP" and pt.group() is None)

# Exclude Joints: 세트를 골라 Add → 멤버 조인트 (같은 이름 grpB 는 안 들어간다)
aux = cmds.sets([A["spineA"], A["headA"]], name="auxLike")
cmds.select(aux, noExpand=True)
pt.tsl_exclude._on_add()
pump()
check("Exclude Joints: set + Add = its member joints (full paths)",
      sorted(pt.tsl_exclude.joints()) == sorted([A["spineA"], A["headA"]]), pt.tsl_exclude.joints())
cmds.polyCube(name="boxNotJoint")
cmds.select([A["armL_3"], "boxNotJoint"], replace=True)
pt.tsl_exclude._on_add()
pump()
check("Exclude Joints: joint added, mesh skipped with a log line",
      A["armL_3"] in pt.tsl_exclude.joints() and any("boxNotJoint" in l for l in logs))
row = pt.tsl_exclude.get_all_nodes().index(A["armL_3"]) if A["armL_3"] in pt.tsl_exclude.get_all_nodes() else -1
pt.tsl_exclude.list_widget.setCurrentRow(row)
pt.tsl_exclude._on_del()
pump()
check("Exclude Joints: Del removes it", A["armL_3"] not in pt.tsl_exclude.joints())

# Joints: Add Hierarchy (Exclude 반영)
cmds.select(A["hipsA"], replace=True)
pt.add_hierarchy()
pump()
joints = pt.tsl_joints.get_all_nodes()
check("Add Hierarchy: hips + descendants minus Exclude Joints (13)", len(joints) == 13
      and A["spineA"] not in joints and all(j.startswith("|grpA|") for j in joints), len(joints))

# Create
pt.create_planes()
pump()
g = pt.group()
mapping, _ = sd.joint_planes(g)
check("Create Planes makes the group and 13 planes", g is not None and len(mapping) == 13, len(mapping))
check("Exclude Joints saved on the new group", sorted(sd.get_exclude(g)) == sorted([A["spineA"], A["headA"]]))


def tree_items():
    out = []
    stack = [pt.tree.topLevelItem(i) for i in range(pt.tree.topLevelItemCount())]
    while stack:
        it = stack.pop()
        out.append(it)
        stack += [it.child(i) for i in range(it.childCount())]
    return out


items = tree_items()
check("tree lists every plane, nested by joint (top = hips)",
      len(items) == 13 and pt.tree.topLevelItemCount() == 1 and pt.tree.topLevelItem(0).text(1) == "hipsA")
chest_item = [it for it in items if it.text(1) == "chestA"][0]
check("excluded spine is passed through: chestA sits under hipsA", chest_item.parent().text(1) == "hipsA")

# 트리 클릭 = plane 선택, priority · normal 편집
leg = [it for it in items if it.text(1) == "legLeft_1"][0]
pt.tree.clearSelection()
leg.setSelected(True)
pump()
check("tree click selects the plane", cmds.ls(sl=True, l=True) == [mapping[A["legLeft_1"]]])
spin = pt.tree.itemWidget(leg, 2)
spin.setValue(77)
check("Priority spin writes segPriority", cmds.getAttr(mapping[A["legLeft_1"]] + ".segPriority") == 77)
combo = pt.tree.itemWidget(leg, 3)
combo.setCurrentIndex(3)
check("Normal combo re-aims the plane (+Y)", cmds.getAttr(mapping[A["legLeft_1"]] + ".segNormal") == 3)
pt.select_joints()
check("Select Joint", cmds.ls(sl=True, l=True) == [A["legLeft_1"]])

# Rebuild / Flip
leg = [it for it in tree_items() if it.text(1) == "legLeft_1"][0]
pt.tree.clearSelection()
leg.setSelected(True)
pt.spn_u.setValue(6)
pt.rebuild()
pump()
check("Rebuild uses U / V and the CV column updates",
      [it for it in tree_items() if it.text(1) == "legLeft_1"][0].text(4) == "6x4")

# Delete 키 → 트리 자동 갱신
cmds.delete(mapping[A["armL_2"]])
pump(10)
names = [it.text(1) for it in tree_items()]
check("Delete key: the tree drops the plane by itself", "armL_2" not in names and len(names) == 12, len(names))
arm3 = [it for it in tree_items() if it.text(1) == "armL_3"][0]
check("... and armL_3 now nests under armL_1", arm3.parent().text(1) == "armL_1")

# Add Planes to Selected (같은 이름 grpB 조인트)
cmds.select(B["armL_2"], replace=True)
pt.add_planes()
pump()
mapping, _ = sd.joint_planes(g)
check("Add Planes to Selected: the grpB joint (same name) gets a plane", B["armL_2"] in mapping)

# 설정 저장
pt.spn_v.setValue(5)
check("settings saved to optionVar", st.get("u") == 6 and st.get("v") == 5)

# 그룹 바꾸기: 새 이름이면 비어 있다가, 돌아오면 Exclude 를 다시 읽는다
pt.cmb_group.setEditText("otherPlanes_GRP")
pump()
check("another group name: empty tree", pt.tree.topLevelItemCount() == 0)
pt.cmb_group.setEditText("segPlanes_GRP")
pump()
check("back to segPlanes_GRP: Exclude Joints read from the group (tree tops: hipsA + grpB armL_2)",
      sorted(pt.tsl_exclude.joints()) == sorted([A["spineA"], A["headA"]]) and pt.tree.topLevelItemCount() == 2,
      (pt.tsl_exclude.joints(), pt.tree.topLevelItemCount(), pt.group_name()))

# Select Empty Planes (Bind 결과 흉내)
pt.set_vert_counts({j: (0 if j == A["headA"] or j == A["chestA"] else 5) for j in mapping})
pt.select_empty()
check("Select Empty Planes selects planes with 0 verts", cmds.ls(sl=True, l=True) == [mapping[A["chestA"]]])

# 새 씬 → 그룹 다시 읽기
cmds.file(new=True, force=True)
pump(10)
check("new scene: tree is empty", pt.tree.topLevelItemCount() == 0)

# ---- S4: Skin 탭
import numpy as np   # noqa: E402
from tools.A00650_SegmentSkin.app.core import skin_writer as sw   # noqa: E402

A = sb.body("grpA")
mesh = sb.tube_mesh(sb.body_tubes(A), "segBody")
cmds.select(A["hipsA"], replace=True)
pt.cmb_group.setEditText("segPlanes_GRP")
pt.tsl_joints.set_items([])
pt.tsl_exclude.set_items([])
pt.add_hierarchy()
pt.create_planes()
pump()
sk = win.skin_tab
sk.log = win.log
sk.tsl_meshes.log_callback = win.log
check("Skin tab defaults (Auto, Smooth 2, Max 0, New, Locks off)", sk.mode_group.checkedId() == 0
      and sk.spn_smooth.value() == 2 and sk.spn_max.value() == 0 and sk.target_group.checkedId() == 0
      and not sk.cmb_locks.isEnabled() and not sk.chk_leftover.isEnabled())
check("Skin tab shows the Planes tab's group", "segPlanes_GRP" in sk.lbl_group.text())
cmds.select(mesh + ".f[0:9]", replace=True)
sk.tsl_meshes._on_select()
pump()
ent = sk.tsl_meshes.entries()
check("Meshes list: faces -> one row for the mesh with its vertex ids", len(ent) == 1 and ent[0][0] == mesh
      and isinstance(ent[0][1], set) and sk.tsl_meshes.list_widget.count() == 1)
cmds.select(mesh, replace=True)
sk.tsl_meshes._on_add()
pump()
check("Add the whole mesh -> whole mesh wins", sk.tsl_meshes.entries() == [(mesh, None)])
sk.bind()
pump()
check("Bind (New) from the tab makes a skinCluster", bool(sw.skin_clusters(mesh)))
check("Bind fills the Verts column of the plane tree",
      any(it.text(5) not in ("", None) for it in tree_items()) and pt.vert_counts)
check("bind pose label OK", sk.lbl_pose.text() == "Bind pose: OK")
cmds.setAttr(A["legLeft_1"] + ".rz", 20)
sk.check_pose()
check("Check: moved joints are reported", "moved" in sk.lbl_pose.text())
sk.go_to_bind_pose()
check("Go to Bind Pose button", sk.lbl_pose.text() == "Bind pose: OK" and abs(cmds.getAttr(A["legLeft_1"] + ".rz")) < 1e-6)
sk.target_group.button(1).setChecked(True)
sk._sync()
check("Existing enables Joint Locks / Blend", sk.cmb_locks.isEnabled() and sk.spn_blend.isEnabled())
sk.spn_smooth.setValue(0)
sk.bind()
W = sw.read_weights(sw.skin_clusters(mesh)[0], sw.mesh_shape(mesh), np.arange(cmds.polyEvaluate(mesh, v=True)))
check("Bind (Existing, smooth 0) rewrites one-hot weights", np.allclose(W.max(1), 1.0))
check("Skin settings saved", st.get("skin_target") == 1 and st.get("smooth") == 0)

# ---- S5: Mirror 탭
from tools.A00650_SegmentSkin.app.core import plane_mirror as pm   # noqa: E402
from tools.A00650_SegmentSkin.app.core import plane_builder as pb   # noqa: E402
mt = win.mirror_tab
mt.log = win.log
win.tabs.setCurrentIndex(1)
pump()
mapping, _ = sd.joint_planes(pt.group())
check("Mirror tab: one row per plane", mt.table.rowCount() == len(mapping), mt.table.rowCount())
rows = {mt.table.item(r, 0).text(): (mt.table.item(r, 1).text(), mt.table.item(r, 2).text()) for r in range(mt.table.rowCount())}
check("Mirror tab: legLeft_1 -> legRight_1 by Name, hipsA Middle", rows["legLeft_1"] == ("legRight_1", "Name")
      and rows["hipsA"][1] == "Middle", rows.get("legLeft_1"))
src = mapping[A["legLeft_2"]]
cmds.xform(pb.plane_shape(src) + ".cv[0][0]", r=True, os=True, t=(0.3, 0.2, 0.1))
cmds.select(src, replace=True)
mt.mirror_selected()
a = pm._mirror_point(pm._world_cvs(src).reshape(-1, 3), 0)
b = pm._world_cvs(mapping[A["legRight_2"]]).reshape(-1, 3)
check("Mirror Selected from the tab", all(np.min(np.linalg.norm(b - p, axis=1)) < 1e-4 for p in a))
cmds.delete(mapping[A["legRight_2"]])
pump(10)
mt.mirror_all()
mapping, _ = sd.joint_planes(pt.group())
check("Mirror All recreates the deleted right plane (Create missing on)", A["legRight_2"] in mapping)
r = [i for i in range(mt.table.rowCount()) if mt.table.item(i, 0).text() == "tailZ_1"][0]
mt.table.selectRow(r)
cmds.select(A["armL_3"], replace=True)
mt.set_target()
r = [i for i in range(mt.table.rowCount()) if mt.table.item(i, 0).text() == "tailZ_1"][0]
check("Set Target: manual pair shown", mt.table.item(r, 1).text() == "armL_3" and mt.table.item(r, 2).text() == "Manual")
mt.clear_manual()

# ---- S7: Place Between Chains 버튼
from tools.A00650_SegmentSkin.app.core import between as bt   # noqa: E402
cmds.select([A["legLeft_1"], A["legRight_1"]], replace=True)
pt.place_between()
pump()
mapping, _ = sd.joint_planes(pt.group())
check("Place Between Chains button (A then B selected)", bt.between_joint(mapping[A["legRight_1"]]) == A["legLeft_1"])
item = [it for it in tree_items() if it.text(1) == "legRight_1"][0]
check("tree shows the Between pair", "between legLeft_1" in item.text(0), item.text(0))
pt.tree.clearSelection()
item.setSelected(True)
pt.clear_between()
check("Clear Between button", bt.between_joint(mapping[A["legRight_1"]]) is None)

# ---- S8: Proxy 탭
from tools.A00650_SegmentSkin.app.core import proxy   # noqa: E402
px = win.proxy_tab
px.log = win.log
px.tsl_meshes.log_callback = win.log
check("Proxy tab defaults (Auto, Faces)", px.mode_group.checkedId() == 0 and px.split_group.checkedId() == 0)
cmds.select(mesh, replace=True)
px.tsl_meshes._on_select()
px.make()
pump()
made = proxy.current_proxies()
check("Make Proxies button", len(made) > 3 and all(j.startswith("|grpA|") for j in made), len(made))
px.delete()
check("Delete Proxies button", not proxy.current_proxies())
check("Cut at planes is available (S9)", px.split_group.button(1).isEnabled())
px.split_group.button(1).setChecked(True)
px.save_settings()
px.make()
check("Make Proxies with Cut from the tab", len(proxy.current_proxies()) > 3 and st.get("proxy_split") == 1)
px.delete()
win.close()
_common.finish()
