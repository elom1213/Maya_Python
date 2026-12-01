# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00630_MotionPathEditor - 부모 공간의 상류 애님 커브 · 바뀐 프레임 찾기 (live upstream 계획서 §3-1 · §3-2, v01.16)
"""
경로 점 P = (c + T)·PM 에서 PM(parentMatrix) 은 한 번 굽고 캐시한다. 위쪽 컨트롤러의 키를 고치면 PM 이 바뀌는데,
지금까지는 자기 translate 커브만 다시 평가해서 경로가 따라오지 않았다(계획서 §1-2).

walk(node)  : PM 을 움직일 수 있는 **상류 애님 커브** 를 모은다.
    `parentMatrix` 는 연결이 아니라 DAG 부모에서 계산된다 → MItDependencyGraph 를 parentMatrix plug 에서 돌리면 0 개(실측).
    그래서 직접 걷는다:  노드 → (DAG 노드면) DAG 부모 → 모든 입력 연결의 소스 → …   (방문 집합으로 한 번씩)
    시작점 = DAG 부모 · 자기 offsetParentMatrix 의 입력(PM 에 들어 있다) · 가중치를 굽는 애니메이션 레이어.
    대상 자기 translate 커브는 넣지 않는다(그건 PathCache 가 매번 직접 평가한다).

Fingerprint(up, times) : 상류 커브마다 경로 시간 전부의 값 배열 (실제 씬 408 커브 × 74 프레임 = 4 ms).
    dirty_rows(curves)   : 바뀐 커브만 다시 샘플해 이전 값과 비교 → **값이 달라진 행** (탄젠트 규칙을 추론하지 않고 실제 값으로 본다).
    입력이 시간이 아닌 커브(드리븐 키, animCurveU*) 는 시간으로 샘플할 수 없다 → 키 데이터 지문이 바뀌면 전 행.
    모르는 커브가 상류 노드에 꽂혀 있으면(정적 채널에 처음 키를 찍음) → rewalk = True (다시 걷고 전 범위 굽기).
    curves=None (undo / redo 처럼 무엇이 바뀌었는지 모를 때) → 다시 걸어서 커브 집합이 같으면 전부 비교, 다르면 rewalk.
"""

import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma

try:
    import numpy as np
except Exception:                                          # noqa: BLE001
    np = None

from .anim_channels import ui_time

NODE_CAP = 50000            # 이보다 많이 걸리면 멈춘다 (complete = False - 그 경로는 모든 커브 편집에 전체 비교)
VALUE_EPS = 1e-10


def _obj(name):
    sel = om.MSelectionList()
    sel.add(name)
    return sel.getDependNode(0)


def _hash(obj):
    return om.MObjectHandle(obj).hashCode()


MEMBER_ATTRS = ("dagSetMembers", "dnSetMembers", "blendNodes")


def _carries_no_value(plug):
    """평가 값을 나르지 않는 연결 - 메시지 · 세트(애니메이션 레이어) 멤버.
    애니메이션 레이어 노드는 멤버 채널을 전부 dagSetMembers 로 받는다 - 따라가면 같은 레이어의 **다른 오브젝트** 커브까지
    상류로 잡혀 상관없는 편집에 다시 굽는다(실측)."""
    try:
        attr = plug.attribute()
        if attr.hasFn(om.MFn.kMessageAttribute):
            return True
        root = plug
        while root.isChild:
            root = root.parent()
        if root.isElement:
            root = root.array()
        return om.MFnAttribute(root.attribute()).name in MEMBER_ATTRS
    except Exception:                                      # noqa: BLE001
        return False


def _sources(obj):
    """노드의 입력 연결 소스 노드들."""
    out = []
    try:
        plugs = om.MFnDependencyNode(obj).getConnections()
    except Exception:                                      # noqa: BLE001
        return out
    for p in plugs:
        if not p.isDestination:
            continue
        if _carries_no_value(p):
            continue
        src = p.source()
        if not src.isNull:
            out.append(src.node())
    return out


def _dag_parents(obj):
    out = []
    if not obj.hasFn(om.MFn.kDagNode):
        return out
    fn = om.MFnDagNode(obj)
    for i in range(fn.parentCount()):
        par = fn.parent(i)
        if not par.isNull() and not par.hasFn(om.MFn.kWorld):
            out.append(par)
    return out


class Upstream(object):
    """대상 하나의 PM 상류."""

    def __init__(self):
        self.nodes = set()          # 상류 노드 hashCode
        self.curves = {}            # hashCode -> MObjectHandle (애님 커브)
        self.handles = {}           # v01.19 hashCode -> MObjectHandle (상류 노드 전부 - undo 진단의 dgdirty -allPlugs)
        self.complete = True

    def curve_keys(self):
        return set(self.curves)

    def has_node(self, obj):
        return _hash(obj) in self.nodes


def walk(node, layers=(), start=None, exclude=None, extra_nodes=(), extra_starts=()):
    """Upstream - node 의 parentMatrix 를 움직일 수 있는 상류 (노드 · 애님 커브).

    v01.18 체인 분할: start = 경계 노드 이름이면 **그 노드 자신부터**(worldMatrix 상류) 걷는다. 경계가 없으면 start = "" (레이어만).
    exclude = 걷지 않을 노드(대상 자신), extra_nodes = 상류 노드 집합에 더할 hashCode (체인 노드 - 거기 새 커브가 생기면 rewalk).
    """
    up = Upstream()
    obj = _obj(node)
    if start is None:
        stack = list(_dag_parents(obj))
        opm = om.MFnDependencyNode(obj).findPlug("offsetParentMatrix", False)
        src = opm.source()
        if not src.isNull:
            stack.append(src.node())
    else:
        stack = [_obj(start)] if start else []
    for L in layers or ():
        try:
            stack.append(_obj(L))
        except Exception:                                  # noqa: BLE001
            pass
    stack.extend(extra_starts or ())                       # v01.23 구동되는 대상: 자기 translate 의 입력(컨스트레인트 등)
    self_hash = _hash(_obj(exclude)) if exclude else _hash(obj)
    while stack:
        cur = stack.pop()
        h = _hash(cur)
        if h in up.nodes or h == self_hash:
            continue
        up.nodes.add(h)
        up.handles[h] = om.MObjectHandle(cur)
        if len(up.nodes) > NODE_CAP:
            up.complete = False
            break
        if cur.hasFn(om.MFn.kAnimCurve):
            up.curves[h] = om.MObjectHandle(cur)
        stack.extend(_dag_parents(cur))
        stack.extend(_sources(cur))
    up.nodes |= set(extra_nodes or ())
    return up


def _key_signature(fn):
    """키 데이터 지문 (드리븐 키처럼 시간으로 샘플할 수 없는 커브)."""
    out = [fn.numKeys]
    for i in range(fn.numKeys):
        x = fn.input(i)              # API 2.0 : 시간 입력이면 MTime, 드리븐 키(unitless)면 float (unitlessInput 은 없다 - 실측)
        x = x.value if isinstance(x, om.MTime) else float(x)
        out.append((round(x, 9), round(fn.value(i), 9), tuple(round(v, 7) for v in fn.getTangentXY(i, True)),
                    tuple(round(v, 7) for v in fn.getTangentXY(i, False))))
    return tuple(out)


class Fingerprint(object):
    """상류 커브들의 경로 시간 샘플."""

    UNITLESS = "unitless"
    UNKNOWN = "unknown"

    def __init__(self, up, times, walker=None):
        self.up = up
        self.walker = walker        # v01.18 다시 걷는 함수 (curves=None 비교 때 상류 집합이 그대로인지) - 없으면 walk(node, layers)
        self.times = [float(t) for t in times]
        self._mt = [ui_time(t) for t in self.times]
        self.samples = {}           # hash -> (N,) 또는 ("unitless", 지문) 또는 None(사라짐)
        self.changed = []           # v01.17 마지막 dirty_rows 에서 값이 바뀐 커브 (MObject) - 굽기 전에 dgdirty
        for h, handle in up.curves.items():
            self.samples[h] = self._sample(handle)

    def _sample(self, handle):
        if not handle.isValid() or not handle.isAlive():
            return None
        try:
            fn = oma.MFnAnimCurve(handle.object())
            if fn.isUnitlessInput:
                return (self.UNITLESS, _key_signature(fn))
            return np.array([fn.evaluate(t) for t in self._mt], dtype="float64")
        except Exception:                                  # noqa: BLE001 - 못 읽는 커브는 "늘 바뀜" (그 커브 편집 = 전 행)
            return (self.UNKNOWN, object())

    def _diff(self, old, new):
        """바뀐 행 마스크 (N,) bool."""
        n = len(self.times)
        old_arr = isinstance(old, np.ndarray)
        new_arr = isinstance(new, np.ndarray)
        if not (old_arr and new_arr):
            same = (not old_arr and not new_arr and old is not None and old == new)
            return np.zeros(n, dtype=bool) if same else np.ones(n, dtype=bool)
        if old.shape != new.shape:
            return np.ones(n, dtype=bool)
        scale = max(1.0, float(np.abs(old).max()) if len(old) else 1.0)
        return np.abs(new - old) > VALUE_EPS * scale

    def dirty_rows(self, curves=None, node=None, layers=(), skip=()):
        """(바뀐 행 목록, rewalk). curves = 바뀐 애님 커브 MObject 목록, None 이면 전부 (node 로 다시 걷는다)."""
        n = len(self.times)
        mask = np.zeros(n, dtype=bool)
        self.changed = []
        if curves is None:
            if self.walker is not None or node is not None:
                fresh = self.walker() if self.walker is not None else walk(node, layers)
                if fresh.curve_keys() != self.up.curve_keys():
                    return list(range(n)), True
            items = [(h, hd) for h, hd in self.up.curves.items() if h not in skip]   # v01.27 skip = 체인 커브 (재합성이 맡는다)
        else:
            items = []
            for obj in curves:
                h = _hash(obj)
                if h in self.up.curves:
                    items.append((h, self.up.curves[h]))
                elif self._feeds_upstream(obj):
                    return list(range(n)), True
                elif not self.up.complete:
                    return list(range(n)), True
        for h, handle in items:
            new = self._sample(handle)
            old = self.samples.get(h)
            if new is None:                        # 커브가 지워졌다 - 상류가 바뀌었다
                return list(range(n)), True
            diff = self._diff(old, new)
            if diff.any():
                self.changed.append(handle.object())
            mask |= diff
            self.samples[h] = new
        return [int(i) for i in np.nonzero(mask)[0]], False

    def _feeds_upstream(self, obj):
        """처음 보는 커브가 상류 노드(또는 그 블렌드)에 꽂혀 있나."""
        try:
            fn = om.MFnDependencyNode(obj)
            out = fn.findPlug("output", False)
        except Exception:                                  # noqa: BLE001
            return False
        for dst in out.destinations():
            if _hash(dst.node()) in self.up.nodes:
                return True
        return False
