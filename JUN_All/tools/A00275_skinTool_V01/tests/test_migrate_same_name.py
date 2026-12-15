# -*- coding: utf-8 -*-
# A00275_skinTool_V01 v01.58 - Weights > Migrate A -> B : 끝 이름이 같은 본 시험 (mayapy)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" test_migrate_same_name.py
#
# v01.57 까지 Native 엔진은 본을 끝 이름(leaf)으로 구별했다. A 본과 B 본의 끝 이름이 같으면
# (다른 그룹 아래의 같은 이름 · 네임스페이스만 다른 이름) B 본이 "이미 인플루언스" 로 읽혀
# 추가되지 않고 컬럼 이동도 제자리라, mesh_b 가 A 본에 남은 채 성공 로그가 찍혔다(사용자 보고).
# v01.58 은 풀패스로 구별한다 - 세 가지 이름 배치에서 B 가 B 본에만 묶이고 웨이트가 A 와 같은지 본다.
import os
import sys

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds   # noqa: E402

JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, JUN_ALL)
from tools.A00275_skinTool_V01.app.core import SkinMigrateManager as M   # noqa: E402

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra) if extra else ""))


def chain(names, x, parent=None):
    """조인트 2개 체인. 임시 이름으로 만든 뒤 리네임(같은 끝 이름을 만들 수 있게). 풀패스 반환."""
    cmds.select(clear=True)
    j1 = cmds.joint(name="tmp_root_{0}".format(x), position=(x, 0, 0))
    j2 = cmds.joint(name="tmp_tip_{0}".format(x), position=(x, 2, 0))
    if parent:
        cmds.parent(j1, parent)
    # 임시 이름은 씬에서 하나뿐이라 짧은 이름으로 리네임할 수 있다(끝 -> 뿌리 순서).
    cmds.rename("tmp_tip_{0}".format(x), names[1])
    cmds.rename("tmp_root_{0}".format(x), names[0])
    root = ("|" + parent if parent else "") + "|" + names[0]
    return [root, root + "|" + names[1]]


def build(case):
    cmds.file(new=True, force=True)
    cmds.undoInfo(state=True, infinity=True)
    if case == "distinct":
        ja = chain(("jnt_a_01", "jnt_a_02"), 0)
        jb = chain(("jnt_b_01", "jnt_b_02"), 3)
    elif case == "groups":
        cmds.group(empty=True, name="rig_a")
        cmds.group(empty=True, name="rig_b")
        ja = chain(("jnt_01", "jnt_02"), 0, parent="rig_a")
        jb = chain(("jnt_01", "jnt_02"), 3, parent="rig_b")
    else:
        cmds.namespace(add="A")
        cmds.namespace(add="B")
        ja = chain(("A:jnt_01", "A:jnt_02"), 0)
        jb = chain(("B:jnt_01", "B:jnt_02"), 3)

    # 같은 토폴로지 · 같은 자리(Closest Point 가 같은 번호 버텍스를 찾도록).
    mesh_a = cmds.polyCylinder(name="mesh_a", height=2, subdivisionsY=4)[0]
    cmds.move(0, 1, 0, mesh_a)
    mesh_b = cmds.polyCylinder(name="mesh_b", height=2, subdivisionsY=4)[0]
    cmds.move(0, 1, 0, mesh_b)
    cmds.skinCluster(ja + [mesh_a], toSelectedBones=True)
    return mesh_a, mesh_b, ja, jb


def weights(mesh, joint):
    sc = M._find_skincluster(mesh)
    n = cmds.polyEvaluate(mesh, vertex=True)
    return [cmds.skinPercent(sc, "{0}.vtx[{1}]".format(mesh, v), q=True, transform=joint)
            for v in range(n)]


def close(a, b, tol=1e-6):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


for case in ("distinct", "groups", "namespace"):
    mesh_a, mesh_b, ja, jb = build(case)
    ok, msg = M.migrate(mesh_a, mesh_b, ja, jb, engine="native", transfer_mode=2)
    check(case + ": migrate succeeds", ok, msg)
    sc_b = M._find_skincluster(mesh_b)
    inf = sorted(cmds.ls(cmds.skinCluster(sc_b, q=True, influence=True), long=True))
    check(case + ": mesh_b is bound to Joints B only", inf == sorted(jb), inf)
    for a, b in zip(ja, jb):
        check(case + ": weights of {0} == weights A had".format(b.split("|")[-1]),
              b in inf and close(weights(mesh_b, b), weights(mesh_a, a)))
    inf_a = sorted(cmds.ls(cmds.skinCluster(M._find_skincluster(mesh_a), q=True, influence=True), long=True))
    check(case + ": mesh_a untouched", inf_a == sorted(ja), inf_a)

# Remove unused 를 꺼도 웨이트는 B 본에 있다(A 본은 0 으로 남는다).
mesh_a, mesh_b, ja, jb = build("groups")
ok, msg = M.migrate(mesh_a, mesh_b, ja, jb, engine="native", remove_unused=False)
check("keep unused: succeeds", ok, msg)
check("keep unused: B joints carry the weights",
      all(close(weights(mesh_b, b), weights(mesh_a, a)) for a, b in zip(ja, jb)))
check("keep unused: A joints are zero on mesh_b",
      all(max(weights(mesh_b, a)) == 0.0 for a in ja))

# 같은 조인트를 양쪽에 넣으면 막는다.
mesh_a, mesh_b, ja, jb = build("distinct")
ok, msg = M.migrate(mesh_a, mesh_b, ja, ja, engine="native")
check("same joint in A and B is refused", not ok and "same joint" in msg, msg)
check("same joint: mesh_b stays unbound", M._find_skincluster(mesh_b) is None)

# Classic > Joints to Joints (Native) 도 같은 함수 - 끝 이름이 같은 본으로 옮겨진다.
mesh_a, mesh_b, ja, jb = build("groups")
before = [weights(mesh_a, a) for a in ja]
cmds.select(mesh_a, replace=True)
ok, msg = M.move_joints_in_mesh(ja, jb, engine="native")
check("classic move: succeeds", ok, msg)
check("classic move: weights are on the To joints",
      all(close(weights(mesh_a, b), w) for b, w in zip(jb, before)))
check("classic move: From joints are zero", all(max(weights(mesh_a, a)) == 0.0 for a in ja))

print("\n{0} / {1} passed".format(sum(R), len(R)))
sys.stdout.flush()
os._exit(0 if all(R) else 1)
