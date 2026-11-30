# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00630_MotionPathEditor - 부모 공간 굽기 (계획서 §4-2 · §4-3)
"""
경로 점 :  P(f) = (c + T(f)) · PM(f)          (마야 행 벡터 규약)
  PM(f) : 대상의 `parentMatrix[0]` — 부모 · 컨스트레인트 · 드라이버 · 자기 offsetParentMatrix 가 다 들어 있다(0단계 0-8 확인).
  T(f)  : translate 세 채널 (애님 커브를 직접 평가 - anim_channels).
  c     : rotatePivot + rotatePivotTranslate — **상수**. 조인트와 피벗이 원점인 transform 은 0.
          마야 Move 툴이 보여 주는 회전 피벗 월드 위치(`xform -q -ws -rp`)가 바로 이 식이다. transform 행렬
          [-sp][S][Sh][sp][spt][-rp][Ra][R][rp][rpt][T] 에서 회전 피벗은 회전 · 스케일 뒤에 rp + rpt + T 로 남기 때문.
          (처음에 rp · worldMatrix 로 구웠다가 스케일이 1 이 아니면 0.43 어긋나는 것을 실측으로 찾아 고쳤다 -
           그 덕에 자기 worldMatrix 를 시간 문맥으로 읽을 일도 없어졌다. 마야는 getAttr -time worldMatrix 를 캐시해 두고
           자기 커브가 바뀌어도 옛 값을 주는 일이 있었다.)

굽기 = 프레임마다 `parentMatrix[0]` plug 만 **시간 문맥**으로 평가한다(`MDGContext.makeCurrent`). 그 plug 의 상류만 계산되므로
스킨 메시 · 상관없는 캐릭터는 계산하지 않고, 사용자의 현재 시간 · 선택 · 포즈도 그대로다.
0단계 실측(1,000 프레임): 계층 0.17초, 무거운 리그 0.14초 — 마야 Motion Trail 을 만드는 시간과 비슷하다.
시간만 옮기고 plug 를 읽는 방법은 **값이 틀려서** 버렸다(다시 계산하지 않은 값이 나온다, 차이 20).

여러 대상은 **프레임 바깥 루프**로 한 번에 굽는다(같은 프레임 문맥에서 대상들을 연달아 읽는다).
"""

import maya.api.OpenMaya as om
import maya.cmds as cmds

try:
    import numpy as np
except Exception:                                          # noqa: BLE001
    np = None

from .anim_channels import ui_time


def _plug(node, attr):
    sel = om.MSelectionList()
    sel.add("{0}.{1}".format(node, attr))
    return sel.getPlug(0)


def pivot_offset(node):
    """c = rotatePivot + rotatePivotTranslate (부모 공간 바로 안쪽, 내부 단위). 조인트는 (0, 0, 0)."""
    if cmds.objectType(node) == "joint":
        return (0.0, 0.0, 0.0)
    obj = om.MSelectionList()
    obj.add(node)
    fn = om.MFnDependencyNode(obj.getDependNode(0))
    out = []
    for i, axis in enumerate("XYZ"):
        rp = fn.findPlug("rotatePivot" + axis, False).asDouble()
        rpt = fn.findPlug("rotatePivotTranslate" + axis, False).asDouble()
        out.append(rp + rpt)
    return tuple(out)


def _prime(plug_names, frames, layers=()):
    """굽는 시간에 없는 시간(가장 이른 시간 - 1)에서 plug 들을 한 번 평가하고 버린다."""
    t = min(float(f) for f in frames) - 1.0
    ctx = om.MDGContext(ui_time(t))
    prev = ctx.makeCurrent()
    try:
        for name in plug_names:
            try:
                sel = om.MSelectionList()
                sel.add(name)
                sel.getPlug(0).asMObject()
            except Exception:                              # noqa: BLE001
                pass
        for L in layers or ():
            try:
                _plug(L, "foregroundWeight").asDouble()
                _plug(L, "backgroundWeight").asDouble()
            except Exception:                              # noqa: BLE001
                pass
    finally:
        prev.makeCurrent()


def _bake_getattr(plug_names, frames, progress=None, layers=(), keys=None):
    keys = list(keys) if keys is not None else list(plug_names)
    out = {k: [] for k in keys}
    weights = {L: ([], []) for L in layers}
    total = len(frames)
    for i, f in enumerate(frames):
        for k, name in zip(keys, plug_names):
            v = cmds.getAttr(name, time=f)
            if v and isinstance(v[0], (tuple, list)):     # 벡터 (translate) - [(x, y, z)], UI 단위라 내부 단위로는 쓰지 않는다
                out[k].append(list(v[0]))
            else:
                out[k].append([list(v[r * 4:r * 4 + 4]) for r in range(4)])
        for L in layers:
            weights[L][0].append(float(cmds.getAttr(L + ".backgroundWeight", time=f)))
            weights[L][1].append(float(cmds.getAttr(L + ".foregroundWeight", time=f)))
        if progress is not None and (i % 50 == 0 or i == total - 1):
            progress(i + 1, total)
    if np is not None:
        for k in keys:
            arr = np.array(out[k], dtype="float64")
            out[k] = arr if arr.ndim == 2 else arr.reshape(-1, 4, 4)     # (N,3) 벡터는 그대로, 행렬은 (N,4,4)
        weights = {L: (np.array(a, dtype="float64"), np.array(b, dtype="float64")) for L, (a, b) in weights.items()}
    return out, weights


def dirty_curves(curves):
    """바뀐 커브의 출력을 dirty 로 (아래로 전파). undo 가 커브 데이터만 되돌리고 아래 노드를 다시 계산하지 않는 경우에 대비
    (v01.03 레이어 undo 에서 겪은 마야 동작 - 시간 문맥 굽기가 낡은 값을 줄 수 있다)."""
    names = []
    for obj in curves or ():
        try:
            names.append(om.MFnDependencyNode(obj).name())
        except Exception:                                  # noqa: BLE001
            pass
    if names:
        try:
            cmds.dgdirty(names)
        except Exception:                                  # noqa: BLE001
            pass


def _matrix_rows(m):
    return [[m.getElement(r, c) for c in range(4)] for r in range(4)]


def bake(nodes, frames, progress=None, layers=()):
    """({node: (N,4,4) parentMatrix}, {레이어: (wA (N,), wB (N,))}).

    nodes  : 롱네임 목록, frames : 프레임 목록(소수 가능), progress : (done, total)
    layers : 가중치를 구울 애니메이션 레이어 (v01.03) - backgroundWeight / foregroundWeight 를 같은 시간 문맥에서 읽는다
             (블렌드 노드의 weightA / weightB 가 이 둘에서 온다 - 뮤트 · 솔로 · 가중치 애니메이션 포함).
    """
    return bake_plugs(["{0}.parentMatrix[0]".format(n) for n in nodes], frames, progress=progress, layers=layers,
                      keys=list(nodes))


METHOD_CONTEXT = "context"
METHOD_GETATTR = "getattr"


def bake_plugs(plug_names, frames, progress=None, layers=(), keys=None, method=METHOD_CONTEXT, prime=False):
    """bake 와 같은데 아무 행렬 plug ("node.worldMatrix[0]" 등) 를 굽는다 (v01.18 체인 분할의 경계 worldMatrix).
    keys 를 주면 결과 사전의 키 (기본 = plug 이름). 반환은 bake 와 같이 (결과, 가중치).

    method (v01.21, live upstream 계획서 §10-8 U1):
      "context" : MDGContext (기본 - 빠르다)
      "getattr" : cmds.getAttr(plug, time=f). **undo / redo 직후에 쓴다** - GUI 마야에서 undo 직후 MDGContext 로 읽은 첫 값이
                  undo 전 값을 줬고(28.4 cm), 같은 순간 getAttr -time 은 맞았다(사용자 U0b 로그). 헤드리스에선 둘이 같다.
                  (v01.22: 틀린 판독이었다 - 아래 prime 이 진짜 원인. 방법 자체는 남겨 둔다)

    prime (v01.22, 계획서 §10-9): 굽기 전에 **굽는 시간들에 없는 다른 시간에서 한 번 평가해 버린다.**
      GUI 마야(EM parallel)에서 undo 직후, 바로 전에 평가했던 시간을 다시 읽으면 방법과 관계없이(MDGContext · getAttr -time)
      undo 전 값이 나오고, **다른 시간을 한 번 평가한 뒤에는 맞았다**(U0b · v01.21 로그). 키 편집은 그 값을 비우지만 undo 는 안 비운다.
      undo 로 바뀌는 행이 하나뿐(매 프레임 키)이면 툴은 늘 그 시간만 다시 읽어 낡은 값을 받았다.
    """
    if prime and frames:
        _prime(plug_names, frames, layers)
    if method == METHOD_GETATTR:
        return _bake_getattr(plug_names, frames, progress=progress, layers=layers, keys=keys)
    keys = list(keys) if keys is not None else list(plug_names)
    nodes = keys
    pm_plugs = {}
    for k, name in zip(keys, plug_names):
        sel = om.MSelectionList()
        sel.add(name)
        pm_plugs[k] = sel.getPlug(0)
    w_plugs = {L: (_plug(L, "backgroundWeight"), _plug(L, "foregroundWeight")) for L in layers}
    out = {n: [] for n in nodes}
    weights = {L: ([], []) for L in layers}
    total = len(frames)
    for i, f in enumerate(frames):
        ctx = om.MDGContext(ui_time(f))
        prev = ctx.makeCurrent()
        try:
            for n, plug in pm_plugs.items():
                if plug.isCompound:                        # v01.23 translate 같은 벡터 (구동되는 대상의 translate)
                    out[n].append([plug.child(i).asDouble() for i in range(plug.numChildren())])
                else:
                    out[n].append(_matrix_rows(om.MFnMatrixData(plug.asMObject()).matrix()))
            for L, (bg, fg) in w_plugs.items():
                weights[L][0].append(bg.asDouble())
                weights[L][1].append(fg.asDouble())
        finally:
            prev.makeCurrent()
        if progress is not None and (i % 50 == 0 or i == total - 1):
            progress(i + 1, total)
    if np is not None:
        for n in nodes:
            if pm_plugs[n].isCompound:
                out[n] = np.array(out[n], dtype="float64").reshape(-1, pm_plugs[n].numChildren())
            else:
                out[n] = np.array(out[n], dtype="float64").reshape(-1, 4, 4)
        weights = {L: (np.array(a, dtype="float64"), np.array(b, dtype="float64")) for L, (a, b) in weights.items()}
    return out, weights
