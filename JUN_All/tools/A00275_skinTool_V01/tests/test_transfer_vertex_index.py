# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.50 - Weights > Transfer > Mode = Vertex Index 시험 (mayapy 오프스크린)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_transfer_vertex_index.py
# 같은 번호의 버텍스끼리 웨이트를 옮기는지 - 소스를 멀리 옮기고 180도 돌려 두어 최근접(Closest Point)과 결과가 달라야 한다.
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide2.QtWidgets import QApplication   # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
import maya.standalone   # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from tools.A00275_skinTool_V01.app.core import weight_transfer_manager as wt   # noqa: E402
from tools.A00275_skinTool_V01.app.ui.main_window import MainWindow   # noqa: E402

R = []
TOL = 1e-6


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def sc_of(mesh):
    return cmds.ls(cmds.listHistory(mesh), type="skinCluster")[0]


def w(mesh, v, joint):
    sc = sc_of(mesh)
    if joint not in (cmds.skinCluster(sc, q=True, inf=True) or []):
        return 0.0                                          # 그 skinCluster 의 인플루언스가 아니면 웨이트 0
    return cmds.skinPercent(sc, "{0}.vtx[{1}]".format(mesh, v), q=True, transform=joint)


def build():
    """jA · jB · jC, 소스 src (25 vtx, 번호마다 다른 웨이트, 멀리 + 180도), 타겟 tgt (전부 jC, 바인드 순서 다름)."""
    cmds.file(new=True, force=True)
    for name, x in (("jA", 0), ("jB", 2), ("jC", 4)):
        cmds.select(clear=True)
        cmds.joint(name=name, p=(x, 0, 0))
    cmds.polyPlane(name="src", w=4, h=4, sx=4, sy=4)
    # 메시 안에서도 180도 - 트랜스폼만 돌리면 copySkinWeights(closestPoint)가 같은 번호를 찾아 시험이 의미 없다(실측)
    cmds.scale(-1, 1, -1, "src.vtx[*]", p=(0, 0, 0))
    cmds.select(clear=True)
    sc = cmds.skinCluster(["jA", "jB"], "src", toSelectedBones=True)[0]
    for v in range(25):
        a = v / 24.0
        cmds.skinPercent(sc, "src.vtx[{0}]".format(v), transformValue=[("jA", a), ("jB", 1.0 - a)])
    cmds.xform("src", t=(50, 0, 0), ro=(0, 180, 0))
    cmds.polyPlane(name="tgt", w=4, h=4, sx=4, sy=4)
    cmds.select(clear=True)
    sc_t = cmds.skinCluster(["jC", "jB", "jA"], "tgt", toSelectedBones=True)[0]      # 열 순서가 소스와 다르다
    cmds.skinPercent(sc_t, "tgt.vtx[*]", transformValue=[("jC", 1.0)])


def same_as_source(mesh, verts):
    return all(abs(w(mesh, v, "jA") - v / 24.0) < TOL and abs(w(mesh, v, "jB") - (1 - v / 24.0)) < TOL
               and abs(w(mesh, v, "jC")) < TOL for v in verts)


def untouched(mesh, verts):
    return all(abs(w(mesh, v, "jC") - 1.0) < TOL for v in verts)


# ---------------------------------------------------------------- V1 메시 전체
build()
cmds.select("tgt")
ok, msg = wt.transfer_to_mesh(["src"], association=wt.ASSOC_VERTEX_INDEX)
check("V1 whole mesh: every vertex = source vertex of the same index", ok and same_as_source("tgt", range(25)), msg)
check("V1 message names the mode", "Vertex Index" in msg, msg)

# ---------------------------------------------------------------- V2 undo 한 번
cmds.undo()
check("V2 one undo restores the target", untouched("tgt", range(25)),
      [round(w("tgt", v, "jC"), 3) for v in (0, 12, 24)])

# ---------------------------------------------------------------- V3 Closest Point 는 다르다 (시험이 의미 있는지)
cmds.select("tgt")
ok, msg = wt.transfer_to_mesh(["src"], association=wt.ASSOC_CLOSEST_POINT)
check("V3 Closest Point gives a different result on this scene (sanity)", ok and not same_as_source("tgt", range(25)), msg)

# ---------------------------------------------------------------- V4 버텍스 선택 = 그 번호만
build()
cmds.select("tgt.vtx[0:4]")
ok, msg = wt.transfer_to_mesh(["src"], association=wt.ASSOC_VERTEX_INDEX)
check("V4 selected vertices only", ok and same_as_source("tgt", range(5)) and untouched("tgt", range(5, 25)), msg)

# ---------------------------------------------------------------- V5 소프트 falloff = lerp
build()
note = wt._transfer_one_vertex_index("src", "tgt", [3, 7], {3: 1.0, 7: 0.5})
check("V5 soft 1.0 = source, 0.5 = half way, others untouched",
      same_as_source("tgt", [3]) and abs(w("tgt", 7, "jC") - 0.5) < TOL and
      abs(w("tgt", 7, "jA") - 0.5 * 7 / 24.0) < TOL and untouched("tgt", [0, 6, 8, 24]), note)

# ---------------------------------------------------------------- V6 버텍스 수가 다르면 겹치는 번호만
build()
cmds.polyPlane(name="small", w=4, h=4, sx=2, sy=2)          # 9 vtx
cmds.select(clear=True)
sc_s = cmds.skinCluster(["jA", "jB"], "small", toSelectedBones=True)[0]
cmds.skinPercent(sc_s, "small.vtx[*]", transformValue=[("jA", 1.0)])
cmds.select("tgt")
ok, msg = wt.transfer_to_mesh(["small"], association=wt.ASSOC_VERTEX_INDEX)
check("V6 9-vertex source: vertices 0-8 copied, 9-24 left as they are",
      ok and all(abs(w("tgt", v, "jA") - 1.0) < TOL for v in range(9)) and untouched("tgt", range(9, 25)), msg)
check("V6 message tells the counts and the skipped vertices", "9 -> 25" in msg and "16 vert(s)" in msg, msg)

# ---------------------------------------------------------------- V7 소스 여럿 = 첫 번째만
build()
cmds.select("tgt")
ok, msg = wt.transfer_to_mesh(["src", "small"] if cmds.objExists("small") else ["src"],
                              association=wt.ASSOC_VERTEX_INDEX)
cmds.polyPlane(name="other", w=4, h=4, sx=4, sy=4)
cmds.select(clear=True)
sc_o = cmds.skinCluster(["jA", "jB"], "other", toSelectedBones=True)[0]
cmds.skinPercent(sc_o, "other.vtx[*]", transformValue=[("jB", 1.0)])
cmds.skinPercent(sc_of("tgt"), "tgt.vtx[*]", transformValue=[("jC", 1.0)])
cmds.select("tgt")
ok, msg = wt.transfer_to_mesh(["src", "other"], association=wt.ASSOC_VERTEX_INDEX)
check("V7 two sources: the first one is used, with a warning",
      ok and same_as_source("tgt", range(25)) and "took the first one ('src')" in msg, msg)

# ---------------------------------------------------------------- V8 타겟에 skinCluster 가 없으면 만든다
build()
cmds.polyPlane(name="bare", w=4, h=4, sx=4, sy=4)
cmds.move(0, 0, 10, "bare")
cmds.select("bare")
ok, msg = wt.transfer_to_mesh(["src"], association=wt.ASSOC_VERTEX_INDEX)
check("V8 target without skinCluster gets one, weights by index", ok and same_as_source("bare", range(25)) and
      "new sc" in msg, msg)

# ---------------------------------------------------------------- V9 1:1 짝 모드
build()
cmds.polyPlane(name="tgt2", w=4, h=4, sx=4, sy=4)
cmds.select(clear=True)
ok, msg = wt.transfer_pairs(["src"], ["tgt2"], association=wt.ASSOC_VERTEX_INDEX)
check("V9 Target list (1:1) with Vertex Index", ok == 1 and same_as_source("tgt2", range(25)) and
      "Vertex Index" in msg, msg)

# ---------------------------------------------------------------- U1 창
build()
logs = []
win = MainWindow()
win.log = logs.append
win.show()
app.processEvents()
cmb = win.cmb_transfer_assoc
items = [cmb.itemText(i) for i in range(cmb.count())]
check("U1 Mode combo is enabled with Closest Point (default) + Vertex Index",
      cmb.isEnabled() and items == ["Closest Point", "Vertex Index"] and cmb.currentData() == wt.ASSOC_CLOSEST_POINT, items)
cmb.setCurrentIndex(1)
win.tsl_transfer_src.set_items(["src"])
cmds.select("tgt")
win.btn_transfer_run.click()
app.processEvents()
check("U2 TRANSFER with Vertex Index copies by index", same_as_source("tgt", range(25)), logs[-2:])
win.rb_transfer_pairs.click()
cmds.polyPlane(name="tgt3", w=4, h=4, sx=4, sy=4)
win.tsl_transfer_tgt.set_items(["tgt3"])
win.btn_transfer_run.click()
app.processEvents()
check("U3 1:1 mode uses the same Mode", same_as_source("tgt3", range(25)), logs[-2:])
win.close()

print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
