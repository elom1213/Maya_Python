# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00630_MotionPathEditor - 체인 분할: 키로만 움직이는 위쪽 트랜스폼을 직접 합성 (live upstream 계획서 §3-3, G2 v01.18)
"""
대상 T 의 부모 공간:

    PM(T, f) = OPM(T) · [ L_1(f) · OPM_1 ] · [ L_2(f) · OPM_2 ] · … · [ L_k(f) · OPM_k ] · W_B(f)      (마야 행 벡터)
                         └──────── 키로만 움직이는 조상들 (local) : 커브 직접 평가 + numpy ────────┘   └ 경계 : 굽는다 ┘

  L_i  : 조상 i 의 로컬 행렬 (translate · rotate · scale 커브 + 상수 피벗 · shear · rotateAxis · jointOrient …)
  W_B  : 처음 만나는 local 이 아닌 조상(경계 B)의 worldMatrix[0] - 시간 문맥으로 굽는다. 맨 위까지 local 이면 단위 행렬.
  parentMatrix(X) = OPM(X) · world(부모) 이다 (메모 parentmatrix-includes-offsetparentmatrix) → 대상 자기 OPM 이 맨 앞에.

local 조건 (하나라도 어기면 그 조상이 경계):
  - nodeType 이 transform 또는 joint, 인스턴스 아님, inheritsTransform = 1
  - translate / rotate / scale 각 축: 입력 없음, 또는 **시간 입력 애님 커브가 바로** 꽂힘 (레이어 블렌드 · 컨스트레인트 · 드리븐 키 · 표현식 = 경계)
  - 그 밖에 행렬에 들어가는 속성(피벗 · shear · rotateAxis · rotateOrder · OPM · jointOrient · SSC) 에 입력 없음
  - 조인트 segmentScaleCompensate + inverseScale 연결: 그 소스가 **바로 위 부모의 scale** 이고 부모도 local 일 때만 (부모 스케일을 우리가 계산한다)

로컬 행렬 (마야 문서 · 골든 시험 `tests/test_local_chain.py`):
  transform : [-sp][S][Sh][sp][spt][-rp][Ra][R][rp][rpt][T]
  joint     : [S][Sh][Ra][R][JO][IS][T]      (Ra = rotateAxis, JO = jointOrient 둘 다 XYZ 순서, IS = inverseScale 의 역 - SSC 일 때)
  회전 순서 enum 0..5 = xyz yzx zxy xzy yxz zyx (첫 글자 축이 먼저 - 행 벡터라 왼쪽부터 곱한다).
  shear 행렬 = [[1,0,0],[xy,1,0],[xz,yz,1]].
"""

import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma

try:
    import numpy as np
except Exception:                                          # noqa: BLE001
    np = None

from .anim_channels import ui_time

TRS = ("translateX", "translateY", "translateZ", "rotateX", "rotateY", "rotateZ", "scaleX", "scaleY", "scaleZ")
ORDERS = ("xyz", "yzx", "zxy", "xzy", "yxz", "zyx")
STATIC_COMMON = ("rotatePivot", "rotatePivotTranslate", "scalePivot", "scalePivotTranslate", "shear", "rotateAxis",
                 "rotateOrder", "offsetParentMatrix", "inheritsTransform", "rotateQuaternion")
STATIC_JOINT = ("jointOrient", "segmentScaleCompensate")
EPS = 1e-12


# ---------------------------------------------------------------- 마야 노드 읽기
def _obj(name):
    sel = om.MSelectionList()
    sel.add(name)
    return sel.getDependNode(0)


def _connected_in(fn, attr):
    """그 속성(또는 자식 · 원소)에 입력 연결이 있나."""
    try:
        plug = fn.findPlug(attr, False)
    except Exception:                                      # noqa: BLE001
        return False
    stack = [plug]
    while stack:
        p = stack.pop()
        if p.isDestination:
            return True
        if p.isCompound:
            stack.extend(p.child(i) for i in range(p.numChildren()))
        if p.isArray:
            stack.extend(p.elementByPhysicalIndex(i) for i in range(p.numElements()))
    return False


def _time_curve(plug):
    """plug 에 바로 꽂힌 **시간 입력** 애님 커브의 MFnAnimCurve, 없으면 None. 다른 것이 꽂혀 있으면 False."""
    src = plug.source()
    if src.isNull:
        return None
    node = src.node()
    if not node.hasFn(om.MFn.kAnimCurve):
        return False
    fn = oma.MFnAnimCurve(node)
    if not fn.isTimeInput:
        return False
    inp = om.MFnDependencyNode(node).findPlug("input", False)
    s = inp.source()
    if not s.isNull and not s.node().hasFn(om.MFn.kTime):
        return False                                       # 시간 아닌 것이 커브 입력을 몬다 (리타임 등)
    return fn


def _vec(fn, attr):
    p = fn.findPlug(attr, False)
    return np.array([p.child(i).asDouble() for i in range(3)], dtype="float64")


def _matrix(fn, attr):
    m = om.MFnMatrixData(fn.findPlug(attr, False).asMObject()).matrix()
    return np.array([[m.getElement(r, c) for c in range(4)] for r in range(4)], dtype="float64")


class Local(object):
    """local 조상 하나 - 상수 부분과 TRS 채널(커브 또는 상수)."""

    def __init__(self, obj):
        self.handle = om.MObjectHandle(obj)
        fn = om.MFnDependencyNode(obj)
        self.name = fn.name()
        self.joint = obj.hasFn(om.MFn.kJoint)
        self.order = int(fn.findPlug("rotateOrder", False).asInt())
        self.opm = _matrix(fn, "offsetParentMatrix")
        self.rp = _vec(fn, "rotatePivot")
        self.rpt = _vec(fn, "rotatePivotTranslate")
        self.sp = _vec(fn, "scalePivot")
        self.spt = _vec(fn, "scalePivotTranslate")
        self.shear = _vec(fn, "shear")
        self.ra = _vec(fn, "rotateAxis")
        self.jo = _vec(fn, "jointOrient") if self.joint else np.zeros(3)
        self.ssc = bool(fn.findPlug("segmentScaleCompensate", False).asBool()) if self.joint else False
        self.inv_scale = _vec(fn, "inverseScale") if self.joint else np.ones(3)
        self.inv_scale_from_parent = False                 # True 면 IS = 부모 local 의 scale 샘플
        self.curves = []                                   # 9 채널: MFnAnimCurve 또는 None
        self.static = np.zeros(9)
        for i, attr in enumerate(TRS):
            plug = fn.findPlug(attr, False)
            cf = _time_curve(plug)
            self.curves.append(cf if cf else None)
            self.static[i] = plug.asDouble()

    def curve_hashes(self):
        out = set()
        for cf in self.curves:
            if cf is not None:
                out.add(om.MObjectHandle(cf.object()).hashCode())
        return out

    def sample(self, mtimes):
        """(N,9) TRS 값 (내부 단위 - cm · 라디안)."""
        n = len(mtimes)
        out = np.tile(self.static, (n, 1))
        for i, cf in enumerate(self.curves):
            if cf is not None:
                out[:, i] = [cf.evaluate(t) for t in mtimes]
        return out


def classify_node(obj):
    """(local 인가, 이유). 이유는 진단용 (영어 - 로그에 붙을 수 있다)."""
    fn = om.MFnDependencyNode(obj)
    kind = fn.typeName
    if kind not in ("transform", "joint"):
        return False, "node type " + kind
    if om.MFnDagNode(obj).parentCount() != 1:
        return False, "instanced"
    if not fn.findPlug("inheritsTransform", False).asBool():
        return False, "inheritsTransform off"
    for attr in TRS:
        cf = _time_curve(fn.findPlug(attr, False))
        if cf is False:
            return False, attr + " is driven"
    statics = STATIC_COMMON + (STATIC_JOINT if kind == "joint" else ())
    for attr in statics:
        if _connected_in(fn, attr):
            return False, attr + " is connected"
    return True, ""


def _dag_parent(obj):
    fn = om.MFnDagNode(obj)
    if fn.parentCount() == 0:
        return None
    par = fn.parent(0)
    if par.isNull() or par.hasFn(om.MFn.kWorld):
        return None
    return par


class Chain(object):
    """대상 하나의 체인 분할 결과.

    locals_   : [Local] 부모부터 위로 (L_1 … L_k)
    boundary  : 경계 노드 롱네임 (worldMatrix[0] 을 굽는다), 맨 위까지 local 이면 None
    own_opm   : 대상 자기 OPM (4,4)
    reasons   : 경계에서 멈춘 이유 (진단)
    """

    def __init__(self, node):
        obj = _obj(node)
        self.node = node
        self.locals_ = []
        self.boundary = None
        self.reason = ""
        self.usable = True
        fn = om.MFnDependencyNode(obj)
        if _connected_in(fn, "offsetParentMatrix"):
            self.usable = False                            # 대상 OPM 이 움직인다 - 체인 분할 안 함 (예전처럼 parentMatrix 굽기)
            self.reason = "own offsetParentMatrix is connected"
            return
        self.own_opm = _matrix(fn, "offsetParentMatrix")
        cur = _dag_parent(obj)
        objs, flags = [], []
        while cur is not None:
            ok, why = classify_node(cur)
            objs.append(cur)
            flags.append((ok, why))
            if not ok:
                break
            cur = _dag_parent(cur)
        # 조인트 SSC + inverseScale 연결: 소스 = 바로 위 부모의 scale 이고 부모가 local 이어야 한다
        for i, o in enumerate(objs):
            if not flags[i][0] or not o.hasFn(om.MFn.kJoint):
                continue
            jfn = om.MFnDependencyNode(o)
            if not jfn.findPlug("segmentScaleCompensate", False).asBool():
                continue
            if not _connected_in(jfn, "inverseScale"):
                continue
            parent_ok = i + 1 < len(objs) and flags[i + 1][0]
            src_ok = False
            src = jfn.findPlug("inverseScale", False).source()
            if not src.isNull and i + 1 < len(objs):
                src_ok = (om.MObjectHandle(src.node()).hashCode() == om.MObjectHandle(objs[i + 1]).hashCode() and
                          om.MFnAttribute(src.attribute()).name == "scale")
            if not (parent_ok and src_ok):
                flags[i] = (False, "inverseScale comes from a node that is not computed here")
        for i, o in enumerate(objs):
            if not flags[i][0]:
                self.boundary = om.MFnDagNode(o).fullPathName()
                self.reason = flags[i][1]
                break
            self.locals_.append(Local(o))
        for i, lo in enumerate(self.locals_):
            if lo.joint and lo.ssc and i + 1 < len(self.locals_):
                jfn = om.MFnDependencyNode(lo.handle.object())
                lo.inv_scale_from_parent = _connected_in(jfn, "inverseScale")

    @property
    def depth(self):
        return len(self.locals_)

    def curve_hashes(self):
        out = set()
        for lo in self.locals_:
            out |= lo.curve_hashes()
        return out

    def node_hashes(self):
        return {lo.handle.hashCode() for lo in self.locals_}

    def compose(self, times, boundary_world):
        """(N,4,4) 대상의 parentMatrix. boundary_world = (N,4,4) 경계 worldMatrix (경계 없으면 None)."""
        mtimes = [ui_time(t) for t in times]
        n = len(times)
        out = np.tile(self.own_opm, (n, 1, 1))
        samples = [lo.sample(mtimes) for lo in self.locals_]
        for i, lo in enumerate(self.locals_):
            inv = None
            if lo.joint and lo.ssc:
                if lo.inv_scale_from_parent:
                    inv = samples[i + 1][:, 6:9]
                else:
                    inv = np.tile(lo.inv_scale, (n, 1))
            L = local_matrices(lo, samples[i], inv)
            out = out @ L @ lo.opm
        if boundary_world is not None:
            out = out @ boundary_world
        return out


# ---------------------------------------------------------------- 행렬 (numpy, 프레임 벡터화)
def _rot_axis(axis, a):
    """(N,3,3) 한 축 회전 (행 벡터)."""
    n = len(a)
    c, s = np.cos(a), np.sin(a)
    m = np.zeros((n, 3, 3))
    if axis == "x":
        m[:, 0, 0] = 1
        m[:, 1, 1], m[:, 1, 2], m[:, 2, 1], m[:, 2, 2] = c, s, -s, c
    elif axis == "y":
        m[:, 1, 1] = 1
        m[:, 0, 0], m[:, 0, 2], m[:, 2, 0], m[:, 2, 2] = c, -s, s, c
    else:
        m[:, 2, 2] = 1
        m[:, 0, 0], m[:, 0, 1], m[:, 1, 0], m[:, 1, 1] = c, s, -s, c
    return m


def euler(rx, ry, rz, order=0):
    """(N,3,3) 오일러 회전. order = 마야 rotateOrder enum."""
    ang = {"x": np.asarray(rx, dtype="float64"), "y": np.asarray(ry, dtype="float64"),
           "z": np.asarray(rz, dtype="float64")}
    seq = ORDERS[order]
    m = _rot_axis(seq[0], ang[seq[0]])
    for ax in seq[1:]:
        m = m @ _rot_axis(ax, ang[ax])
    return m


def _h(m3=None, t=None, n=1):
    """(N,4,4) 동차 행렬."""
    out = np.tile(np.eye(4), (n, 1, 1))
    if m3 is not None:
        out[:, :3, :3] = m3
    if t is not None:
        out[:, 3, :3] = t
    return out


def local_matrices(lo, v, inv_scale=None):
    """(N,4,4) 로컬 행렬. v = (N,9) TRS, inv_scale = (N,3) 또는 None."""
    n = len(v)
    T = _h(t=v[:, 0:3], n=n)
    R = _h(euler(v[:, 3], v[:, 4], v[:, 5], lo.order), n=n)
    S3 = np.zeros((n, 3, 3))
    S3[:, 0, 0], S3[:, 1, 1], S3[:, 2, 2] = v[:, 6], v[:, 7], v[:, 8]
    S = _h(S3, n=n)
    xy, xz, yz = lo.shear
    Sh = _h(np.array([[1.0, 0, 0], [xy, 1.0, 0], [xz, yz, 1.0]])[None].repeat(n, 0), n=n)
    Ra = _h(euler([lo.ra[0]] * n, [lo.ra[1]] * n, [lo.ra[2]] * n, 0), n=n)
    if lo.joint:
        JO = _h(euler([lo.jo[0]] * n, [lo.jo[1]] * n, [lo.jo[2]] * n, 0), n=n)
        m = S @ Sh @ Ra @ R @ JO
        if inv_scale is not None:
            IS3 = np.zeros((n, 3, 3))
            safe = np.where(np.abs(inv_scale) < EPS, 1.0, inv_scale)
            IS3[:, 0, 0], IS3[:, 1, 1], IS3[:, 2, 2] = 1.0 / safe[:, 0], 1.0 / safe[:, 1], 1.0 / safe[:, 2]
            m = m @ _h(IS3, n=n)
        return m @ T
    neg_sp = _h(t=np.tile(-lo.sp, (n, 1)), n=n)
    sp = _h(t=np.tile(lo.sp, (n, 1)), n=n)
    spt = _h(t=np.tile(lo.spt, (n, 1)), n=n)
    neg_rp = _h(t=np.tile(-lo.rp, (n, 1)), n=n)
    rp = _h(t=np.tile(lo.rp, (n, 1)), n=n)
    rpt = _h(t=np.tile(lo.rpt, (n, 1)), n=n)
    return neg_sp @ S @ Sh @ sp @ spt @ neg_rp @ Ra @ R @ rp @ rpt @ T
