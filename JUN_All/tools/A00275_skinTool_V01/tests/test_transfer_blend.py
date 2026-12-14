# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.57 - Weights > Transfer > Blend (0 ~ 1) 시험 (mayapy 오프스크린)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_transfer_blend.py
#
# 새 웨이트 = (1 - blend) * 원래 + blend * 전이된 웨이트 인지, 소프트 falloff 와는 곱인지, undo · redo 가 맞는지.
# Kangaroo 엔진(fBlend)은 환경 변수 JUN_KANGAROO_DIR (예: ...\0020_maya_plugin\0010_kangaroo) 가 있을 때만 본다.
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
N = 25
VI = wt.ASSOC_VERTEX_INDEX
CP = wt.ASSOC_CLOSEST_POINT


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def sc_of(mesh):
    found = cmds.ls(cmds.listHistory(mesh), type="skinCluster")
    return found[0] if found else None


def w(mesh, v, joint):
    sc = sc_of(mesh)
    if joint not in (cmds.skinCluster(sc, q=True, inf=True) or []):
        return 0.0
    return cmds.skinPercent(sc, "{0}.vtx[{1}]".format(mesh, v), q=True, transform=joint)


def build(extra_targets=()):
    """jA · jB · jC. 소스 src (번호 v 의 웨이트 jA = v/24, jB = 1 - v/24) 와 **같은 자리**의 타겟 tgt (전부 jC).

    같은 자리 · 같은 토폴로지라 Closest Point 도 Vertex Index 도 "같은 번호의 소스 버텍스" 를 가져온다 -
    그래서 두 Mode 를 같은 기대값으로 볼 수 있다.
    """
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    for name, x in (("jA", 0), ("jB", 2), ("jC", 4)):
        cmds.select(clear=True)
        cmds.joint(name=name, p=(x, 0, 0))
    cmds.polyPlane(name="src", w=4, h=4, sx=4, sy=4)
    cmds.select(clear=True)
    sc = cmds.skinCluster(["jA", "jB"], "src", toSelectedBones=True)[0]
    for v in range(N):
        a = v / 24.0
        cmds.skinPercent(sc, "src.vtx[{0}]".format(v), transformValue=[("jA", a), ("jB", 1.0 - a)])
    for name in ("tgt",) + tuple(extra_targets):
        cmds.polyPlane(name=name, w=4, h=4, sx=4, sy=4)
        cmds.select(clear=True)
        sc_t = cmds.skinCluster(["jC", "jB", "jA"], name, toSelectedBones=True)[0]
        cmds.skinPercent(sc_t, name + ".vtx[*]", transformValue=[("jC", 1.0)])
    cmds.flushUndo()


def blended(mesh, verts, ratio):
    """verts 가 (1 - f) * [jC = 1] + f * 소스 행 인지. ratio = 숫자 또는 {v: f}."""
    for v in verts:
        f = ratio[v] if isinstance(ratio, dict) else ratio
        a = v / 24.0
        if (abs(w(mesh, v, "jA") - f * a) > TOL or abs(w(mesh, v, "jB") - f * (1 - a)) > TOL
                or abs(w(mesh, v, "jC") - (1 - f)) > TOL):
            return False
    return True


def untouched(mesh, verts):
    return blended(mesh, verts, 0.0)


def sums_to_one(mesh):
    return all(abs(sum(w(mesh, v, j) for j in ("jA", "jB", "jC")) - 1.0) < TOL for v in range(N))


for label, assoc in (("CP", CP), ("VI", VI)):
    # ------------------------------------------------------------ 메시 전체
    build()
    cmds.select("tgt")
    ok, msg = wt.transfer_to_mesh(["src"], association=assoc, blend=0.5)
    check(label + " whole mesh blend 0.5 = half way", ok and blended("tgt", range(N), 0.5), msg)
    check(label + " rows still sum to 1", sums_to_one("tgt"))
    check(label + " message names the blend", "blend 0.500" in msg, msg)
    cmds.undo()
    check(label + " one undo restores the target", untouched("tgt", range(N)),
          [round(w("tgt", v, "jC"), 3) for v in (0, 12, 24)])
    cmds.redo()
    check(label + " redo gives the blended weights again (not the full transfer)", blended("tgt", range(N), 0.5),
          [round(w("tgt", v, "jC"), 3) for v in (0, 12, 24)])

    # ------------------------------------------------------------ 1 = 예전 동작
    build()
    cmds.select("tgt")
    ok, msg = wt.transfer_to_mesh(["src"], association=assoc)
    check(label + " default blend = full transfer, no blend note",
          ok and blended("tgt", range(N), 1.0) and "blend" not in msg, msg)
    build()
    cmds.select("tgt")
    ok, msg = wt.transfer_to_mesh(["src"], association=assoc, blend=5)
    check(label + " blend above 1 is clamped to 1", ok and blended("tgt", range(N), 1.0), msg)

    # ------------------------------------------------------------ 0 = 아무것도 안 함
    build()
    cmds.polyPlane(name="bare", w=4, h=4, sx=4, sy=4)
    cmds.select("tgt", "bare")
    ok, msg = wt.transfer_to_mesh(["src"], association=assoc, blend=0.0)
    check(label + " blend 0: nothing transferred, warning, no skinCluster made",
          ok == 0 and "Blend is 0.0" in msg and untouched("tgt", range(N)) and sc_of("bare") is None, msg)
    ok, msg = wt.transfer_to_mesh(["src"], association=assoc, blend=-3)
    check(label + " negative blend is clamped to 0", ok == 0 and untouched("tgt", range(N)), msg)

    # ------------------------------------------------------------ 선택 버텍스만
    build()
    cmds.select("tgt.vtx[0:4]")
    ok, msg = wt.transfer_to_mesh(["src"], association=assoc, blend=0.25)
    check(label + " selected vertices blend 0.25, the rest untouched",
          ok and blended("tgt", range(5), 0.25) and untouched("tgt", range(5, N)), msg)
    cmds.undo()
    check(label + " partial: one undo restores", untouched("tgt", range(N)))
    cmds.redo()
    check(label + " partial: redo = blended selection, rest untouched",
          blended("tgt", range(5), 0.25) and untouched("tgt", range(5, N)))

    # ------------------------------------------------------------ 소프트 falloff 와는 곱
    build()
    soft = {3: 1.0, 7: 0.5, 9: 0.0}
    if assoc == VI:
        wt._transfer_one_vertex_index("src", "tgt", [3, 7, 9], soft, blend=0.5)
    else:
        wt._transfer_one_native(["src"], ["jA", "jB"], "tgt", [3, 7, 9], soft, blend=0.5)
    check(label + " soft falloff x blend (1.0 -> 0.5, 0.5 -> 0.25, 0 -> 0)",
          blended("tgt", [3, 7, 9], {3: 0.5, 7: 0.25, 9: 0.0})
          and untouched("tgt", [v for v in range(N) if v not in soft]))

    # ------------------------------------------------------------ Target list (1:1)
    build(extra_targets=("tgt2",))
    done, msg = wt.transfer_pairs(["src", "src"], ["tgt", "tgt2"], association=assoc, blend=0.75)
    check(label + " 1:1 pairs blend 0.75", done == 2 and blended("tgt", range(N), 0.75)
          and blended("tgt2", range(N), 0.75) and "blend 0.750" in msg, msg)
    cmds.undo()
    check(label + " 1:1 pairs: one undo restores both", untouched("tgt", range(N)) and untouched("tgt2", range(N)))
    done, msg = wt.transfer_pairs(["src"], ["tgt"], association=assoc, blend=0.0)
    check(label + " 1:1 pairs blend 0: nothing", done == 0 and "Blend is 0.0" in msg and untouched("tgt", range(N)), msg)

    # ------------------------------------------------------------ skinCluster 없는 타겟 (새로 만든 뒤 섞는다)
    build()
    cmds.polyPlane(name="bare", w=4, h=4, sx=4, sy=4)
    cmds.select("bare")
    ok, msg = wt.transfer_to_mesh(["src"], association=assoc, blend=0.5)
    sc_b = sc_of("bare")
    rows = [[w("bare", v, j) for j in ("jA", "jB")] for v in range(N)]
    check(label + " target without skinCluster: created, rows sum to 1",
          ok and sc_b is not None and all(abs(sum(r) - 1.0) < TOL for r in rows), msg)

# ---------------------------------------------------------------- Kangaroo (fBlend)
KDIR = os.environ.get("JUN_KANGAROO_DIR")
if KDIR and os.path.isdir(KDIR):
    sys.path.insert(0, os.path.join(KDIR, "scripts"))
    version = cmds.about(version=True)[:4]
    for plugin in ("kt_cmdUndo.py", "kt_findClosestPoints.mll"):      # 뒤쪽은 Closest Point 가 쓴다
        cmds.loadPlugin(os.path.join(KDIR, "plug-ins", "win64", version, plugin), quiet=True)
    import kangarooTools.report as KTR   # noqa: E402

    class _Silent(object):
        def __getattr__(self, name):
            return lambda *a, **k: None
    KTR.report = _Silent()

    for label, assoc in (("CP", CP), ("VI", VI)):
        build()
        cmds.select("tgt")
        ok, msg = wt.transfer_to_mesh(["src"], engine="kangaroo", association=assoc, blend=0.5)
        check("Kangaroo " + label + " blend 0.5 = half way", ok and blended("tgt", range(N), 0.5), msg)
        build()
        done, msg = wt.transfer_pairs(["src"], ["tgt"], engine="kangaroo", association=assoc, blend=0.25)
        check("Kangaroo " + label + " 1:1 blend 0.25", done == 1 and blended("tgt", range(N), 0.25), msg)
else:
    print("SKIP Kangaroo engine (set JUN_KANGAROO_DIR to test it)")

# ---------------------------------------------------------------- 창
build()
logs = []
win = MainWindow()
win.log = logs.append
win.show()
app.processEvents()
sb = win.sb_transfer_blend
check("U1 Blend spin box: default 1.0, range 0 ~ 1",
      sb.value() == 1.0 and sb.minimum() == 0.0 and sb.maximum() == 1.0, (sb.value(), sb.minimum(), sb.maximum()))
sb.setValue(7.0)
check("U2 values above 1 are clamped by the box", sb.value() == 1.0)
win.tsl_transfer_src.set_items(["src"])
sb.setValue(0.5)
cmds.select("tgt")
win.btn_transfer_run.click()
app.processEvents()
check("U3 TRANSFER with Blend 0.5", blended("tgt", range(N), 0.5), logs[-2:])
cmds.undo()
check("U4 one undo after the button", untouched("tgt", range(N)))
sb.setValue(0.0)
before_logs = len(logs)
win.btn_transfer_run.click()
app.processEvents()
check("U5 Blend 0: warning in the log, nothing changed",
      untouched("tgt", range(N)) and any("Blend is 0.0" in str(m) for m in logs[before_logs:]), logs[before_logs:])
sb.setValue(0.25)
win.cmb_transfer_assoc.setCurrentIndex(1)
win.rb_transfer_pairs.click()
win.tsl_transfer_tgt.set_items(["tgt"])
win.btn_transfer_run.click()
app.processEvents()
check("U6 1:1 mode + Vertex Index uses the same Blend", blended("tgt", range(N), 0.25), logs[-2:])
check("U7 Blend stays enabled in 1:1 mode and with Kangaroo", sb.isEnabled() and
      (win.rb_transfer_kangaroo.click() or True) and sb.isEnabled())
win.rb_transfer_classic.click()
app.processEvents()
check("U8 Classic mode hides the Blend box with the other options", not sb.isVisible())
win.close()

print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
maya.standalone.uninitialize()
os._exit(0 if all(R) else 1)
