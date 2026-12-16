# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-16
# A00275_skinTool_V01 - 단일 메시 웨이트 전이 (Transfer 탭 코어, UI 비의존)
#
# Kangaroo 의 SkinCluster > Transfer 탭을 흉내낸 기능이되, **Kangaroo 없이** 동작한다.
# 여러 소스 메시로부터 "현재 선택한 하나의 타겟 메시"로 스킨 웨이트를 전이한다.
#
# 핵심 요구:
#   - 타겟 메시의 **선택한 버텍스에만** 전이되게 한다(부분 전이).
#   - 소프트 셀렉션이 켜져 있으면 그 **falloff** 를 블렌드 비율로 반영한다.
#
# 방식 (mayapy 로 검증):
#   cmds.copySkinWeights(surfaceAssociation="closestPoint") 가 최근접 점 기반 전이의 무거운
#   계산(면 barycentric 샘플링)을 정확히 해 준다. 소스 메시 여러 개를 함께 선택하면
#   **버텍스별로 가장 가까운 소스**를 알아서 고른다(검증됨).
#   부분 전이 (v01.60~) : 대상에 **버텍스 컴포넌트**를 선택해 주면 copySkinWeights 가 그 버텍스만 계산하고 쓴다
#   (mayapy 실측 - 예전 머리말의 "컴포넌트 제한을 지원하지 않는다" 는 틀렸고, 그래서 메시 전체를 전이한 뒤
#   전체 웨이트를 두 번 읽어 선택 밖을 되돌려 썼다 = 선택이 작아도 메시 전체만큼 걸렸다).
#     - 하드 선택 · Blend 1 : 선택 버텍스에 copySkinWeights 한 번. 읽고 섞는 단계 없음.
#     - 소프트 / Blend < 1  : 다룰 버텍스의 전(before) · 후(after) 행만 읽어 falloff * blend 로 lerp 해 쓴다.
#       falloff 가 0 인 버텍스는 계산에서 뺀다.
# 대상을 고르는 방식이 두 가지다 (v01.32~)
#   MODE_SELECTION : 리스트의 소스들 -> **씬에서 선택한** 메시(또는 그 버텍스) 전부.
#                    버텍스별로 가장 가까운 소스를 마야가 고른다(원래 동작, 기본).
#   MODE_PAIRS     : 소스 리스트와 타겟 리스트를 **행 순서로 1:1** 짝지어
#                    `소스[i] -> 타겟[i]` 로 전이한다. 개수가 다르면 적은 쪽만큼.
#                    짝마다 소스가 하나뿐이므로 메시 여러 벌을 한 번에 갈아 끼울 때 쓴다.
#                    전이 알고리즘(closestPoint)과 skinCluster 준비는 위와 같은 것을 쓴다.
#
# 전이 방식 (association, v01.50~) - Kangaroo Transfer 의 Mode 와 같은 이름 · 번호
#   ASSOC_CLOSEST_POINT : 위의 copySkinWeights(closestPoint) 경로 (기본, 예전 동작).
#   ASSOC_VERTEX_INDEX  : **같은 버텍스 번호**의 웨이트를 그대로 옮긴다 (토폴로지가 같은 메시끼리 -
#                         모양이 달라도 · 떨어져 있어도 된다). copySkinWeights 에는 이 방식이 없어
#                         (closestComponent = 최근접 버텍스) maya.api 로 소스 · 타겟 웨이트를 bulk 로 읽어
#                         인플루언스 **이름**으로 열을 맞춰 쓴다. 부분 전이 · 소프트 falloff 도 같은 lerp.
#                         소스가 여럿이면 **첫 번째 소스만** 쓴다(Kangaroo 와 같은 규칙). 타겟 번호가
#                         소스 버텍스 수를 넘는 버텍스는 건드리지 않고 메시지로 알린다.
#
#   버텍스 선택이 없으면(메시 전체 전이) copySkinWeights 결과를 그대로 둔다.
#   소프트 / Blend < 1 일 때만 전 · 후를 읽어 섞는다.
#
# Blend (v01.57) - 얼마나 전이할지, 0 ~ 1 (기본 1 = 예전 동작 그대로)
#   새 웨이트 = (1 - blend) * 원래 웨이트 + blend * 전이된 웨이트
#   소프트 falloff 와는 **곱**이다(버텍스 비율 = falloff * blend). 합이 1 인 두 행의 볼록결합이라 정규화가 안 깨진다.
#   blend 가 1 보다 작으면 메시 전체 전이도 마스킹 경로(전 · 후를 읽어 섞기)를 탄다. 0 이면 아무것도 하지 않는다
#   (skinCluster 도 만들지 않는다). Kangaroo 엔진은 `transferSkinCluster(fBlend=)` 로 넘긴다.
#   마스킹 경로의 쓰기는 v01.57 부터 구간 setAttr(`_write_rows_undoable`) - 예전 bulk `setWeights` 는 undo 에 안 남아
#   undo 는 됐지만(copySkinWeights 가 되돌아감) **redo 가 섞기 전(전체 전이) 상태**로 갔다.

import maya.cmds as cmds
import maya.api.OpenMaya as om
import numpy as np
import maya.api.OpenMayaAnim as oma

from Framework.core.maya_undo import undo_chunk
from Framework.core import maya_shape
from Framework.core import maya_skin


def _report(progress, done, total, message=None):
    """진행률 콜백을 안전하게 부른다 (UI 가 없으면 None 이 온다).

    콜백에서 예외가 나도 전이를 멈추지 않는다 - 게이지는 보조 정보다.
    """
    if not progress:
        return
    try:
        progress(done, total, message)
    except Exception:                                      # noqa: BLE001
        pass


def _stage(progress, index, total, label):
    """메시(짝) 하나 **안쪽** 단계를 알리는 함수를 만든다 (v01.53).

    `stage(fraction, text)` - fraction 은 그 메시 안에서의 0~1. 게이지는 `index + fraction` 으로 올라가므로
    대상이 메시 하나뿐이어도 0% 에 멈춰 있지 않는다. `copySkinWeights` 자체는 중간 진행을 주지 않는다 -
    그래서 그 앞뒤 단계(준비 -> 복사 -> 섞기 -> 쓰기)를 알리고, 복사 중에는 "copying" 글자가 떠 있다.
    """
    def stage(fraction, text=None):
        message = "{0} : {1}".format(label, text) if text else label
        _report(progress, index + max(0.0, min(1.0, float(fraction))), total, message)
    return stage


def _no_stage(fraction, text=None):
    """stage 를 안 받은 호출용 빈 함수."""


#: 대상을 씬 선택에서 고른다 (원래 동작).
MODE_SELECTION = "selection"
#: 소스 리스트와 타겟 리스트를 행 순서로 1:1 짝짓는다 (v01.32~).
MODE_PAIRS = "pairs"

MODES = (MODE_SELECTION, MODE_PAIRS)

#: 전이 방식 (v01.50~). 값은 Kangaroo `TransferMode` 번호와 같게 둔다 (Kangaroo 엔진에 그대로 넘긴다).
ASSOC_VERTEX_INDEX = 0
ASSOC_CLOSEST_POINT = 2

#: UI 콤보 순서 (표시 이름, 값). 기본 = Closest Point (예전 동작).
ASSOCIATIONS = (
    ("Closest Point", ASSOC_CLOSEST_POINT),
    ("Vertex Index", ASSOC_VERTEX_INDEX),
)

_ASSOC_NAMES = {v: name for name, v in ASSOCIATIONS}


def association_name(association):
    return _ASSOC_NAMES.get(association, str(association))


# =========================
# 조회 헬퍼
# =========================

def _is_mesh(node):
    if not node or not cmds.objExists(node):
        return False
    if cmds.objectType(node) == "mesh":
        return True
    return bool(cmds.listRelatives(node, s=True, type="mesh", f=True))


def _mesh_transform(node):
    """메시/셰이프/컴포넌트 이름에서 트랜스폼을 **풀 패스로** 돌려준다.

    풀 패스로 정규화하는 이유: 소스 제외 필터가 TSL 이름(숏네임일 수 있음)과 선택 파싱
    결과(ls -l 풀 패스)를 비교하는데, 표기가 다르면 소스를 대상에서 못 걸러내 자기 자신에
    전이하려다 실패한다.
    """
    node = node.split(".")[0]
    if cmds.objectType(node) == "mesh":
        p = cmds.listRelatives(node, p=True, f=True)
        node = p[0] if p else node
    ls = cmds.ls(node, l=True)
    return ls[0] if ls else node


def _skincluster(mesh):
    if not cmds.objExists(mesh):
        return None
    skins = cmds.ls(cmds.listHistory(mesh, pdo=True) or [], type="skinCluster")
    return skins[0] if skins else None


def _leaf(name):
    return name.split("|")[-1].split(":")[-1]


def _influences(sc):
    return cmds.skinCluster(sc, q=True, inf=True) or []


# =========================
# 선택 파싱 (타겟 메시 + 버텍스 + 소프트 가중치)
# =========================

def parse_target_selection():
    """현재 선택에서 (타겟 메시, 선택 버텍스 ids or None, {vtx: soft weight}) 를 뽑는다.

    - 버텍스/컴포넌트를 선택했으면 그 메시가 타겟, 해당 버텍스가 대상.
    - 메시(트랜스폼/셰이프)를 통째 선택했으면 타겟 전체(ids=None).
    - 소프트 셀렉션이 켜져 있으면 falloff 가중치를 함께 돌려준다.

    (단일 대상용. 여러 대상은 parse_target_selections 를 쓴다.)
    """
    targets = parse_target_selections()
    return targets[0] if targets else (None, None, None)


def parse_target_selections():
    """현재 선택을 **대상 메시별로 그룹핑**해 [(mesh, vtx_ids or None, soft), ...] 를 돌려준다.

    - 여러 메시를 통째로 선택하면 각 메시가 전이 대상(각각 ids=None).
    - 어떤 메시의 버텍스/컴포넌트를 선택하면 그 메시는 부분 전이(선택 버텍스만).
    - 소프트 셀렉션이 켜져 있으면 메시별 falloff 가중치를 함께 담는다.
    """
    sel = cmds.ls(sl=True, l=True) or []
    if not sel:
        return []

    comps = [s for s in sel if "." in s]
    wholes = [s for s in sel if "." not in s and _is_mesh(s)]

    result = []
    seen = set()

    # 컴포넌트(버텍스) 선택 → 메시별 부분 전이
    comp_by_mesh = {}
    for c in comps:
        comp_by_mesh.setdefault(_mesh_transform(c), []).append(c)

    for mesh, cs in comp_by_mesh.items():
        verts = cmds.ls(cmds.polyListComponentConversion(cs, tv=True), fl=True) or []
        hard_ids = sorted({int(v.split("[")[1].split("]")[0]) for v in verts})

        soft = _soft_weights(mesh)
        if soft:
            # 소프트 셀렉션은 하드 선택이 속한 **연결 shell** 로 제한한다. 컴바인 메시에서
            # 떨어진 근접 shell 이 Volume falloff 로 딸려 들어와 방치하고 싶은 부위까지
            # 전이되는 것을 막는다.
            island = _connected_island(mesh, hard_ids)
            soft = {v: w for v, w in soft.items() if v in island}
            ids = sorted(soft.keys()) or hard_ids
        else:
            ids = hard_ids

        result.append((mesh, ids or None, soft or None))
        seen.add(mesh)

    # 통째 선택된 메시 → 전체 전이 (이미 부분으로 잡힌 메시는 건너뜀)
    for w in wholes:
        mesh = _mesh_transform(w)
        if mesh in seen:
            continue
        result.append((mesh, None, None))
        seen.add(mesh)

    return result


def _shape_node(mesh):
    """mesh(트랜스폼/셰이프)의 **셰이프 MObject**. 못 구하면 None.

    셰이프 확정은 공용 헬퍼에 맡긴다(셰이프가 여럿인 트랜스폼에서 엉뚱한 셰이프를
    집으면 소프트 셀렉션 매칭이 조용히 실패한다 — maya_shape 참고).
    """
    try:
        return maya_shape.shape_dag(mesh, deformer=_skincluster(mesh)).node()
    except Exception:
        return None


def _soft_weights(mesh):
    """소프트 셀렉션이 켜져 있으면 {vtx id: falloff weight}, 아니면 None.

    리치 셀렉션 컴포넌트의 소속 메시는 **셰이프 노드(MObject)** 로 비교한다. 경로 문자열
    (트랜스폼 vs 셰이프, 인스턴스 등)로 비교하면 combine/rename 메시에서 틀어져 매칭이
    실패하고, 그러면 소프트 셀렉션이 아예 안 먹은 것처럼(하드 선택만 전이) 된다.
    """
    if not cmds.softSelect(q=True, softSelectEnabled=True):
        return None

    try:
        rich = om.MGlobal.getRichSelection()
        sel = rich.getSelection()
    except Exception:
        return None

    target_node = _shape_node(mesh)
    if target_node is None:
        return None

    out = {}
    for i in range(sel.length()):
        try:
            dag, comp = sel.getComponent(i)
        except Exception:
            continue

        # 컴포넌트가 속한 셰이프를 대상 셰이프와 **노드로** 비교한다.
        # dag 가 트랜스폼으로 오면 extendToShape 로 하나를 고르지 않고, 그 아래 메시
        # 셰이프 **전부**와 대조한다(셰이프가 여럿이면 하나만 골라선 빗나간다).
        try:
            if dag.apiType() == om.MFn.kTransform:
                nodes = [dag.child(k) for k in range(dag.childCount())]
                nodes = [n for n in nodes if n.hasFn(om.MFn.kMesh)]
            else:
                nodes = [dag.node()]
        except Exception:
            continue
        if target_node not in nodes:
            continue

        if comp.isNull() or not comp.hasFn(om.MFn.kMeshVertComponent):
            continue
        try:
            fn = om.MFnSingleIndexedComponent(comp)
            for e in range(fn.elementCount):
                out[fn.element(e)] = fn.weight(e).influence if fn.hasWeights else 1.0
        except Exception:
            continue

    return out or None


def _connected_island(mesh, seed_ids):
    """seed_ids 버텍스에서 **면(face)으로 이어진 연결 shell(island)** 버텍스 집합.

    여러 조각이 하나로 combine 된 메시에서, 소프트 셀렉션 Volume falloff 가 붙어 있지 않은
    근접 shell 까지 물어오는 것을 걸러내는 데 쓴다(연결된 shell 만 남긴다).

    성능: `MFnMesh.getVertices()` **한 번**으로 면-버텍스 목록을 받아 인접을 파이썬으로 만든다
    (버텍스마다 API 호출하는 방식은 큰 메시에서 매우 느리다).
    """
    seed = set(seed_ids)
    try:
        fn = om.MFnMesh(maya_shape.shape_dag(mesh, deformer=_skincluster(mesh)))
        counts, indices = fn.getVertices()   # 면별 버텍스 수 + 평면 인덱스 (bulk 1회)
    except Exception:
        return seed

    adj = {}
    idx = 0
    for c in counts:
        fverts = indices[idx:idx + c]
        idx += c
        for a in fverts:
            bucket = adj.setdefault(a, set())
            for b in fverts:
                if b != a:
                    bucket.add(b)

    island = set(seed)
    frontier = list(seed)
    while frontier:
        v = frontier.pop()
        for c in adj.get(v, ()):
            if c not in island:
                island.add(c)
                frontier.append(c)
    return island


# =========================
# bulk weight 읽기/쓰기 (maya.api)
# =========================

def _sc_fn(sc):
    sel = om.MSelectionList()
    sel.add(sc)
    return oma.MFnSkinCluster(sel.getDependNode(0))


def _get_rows(sc, mesh, ids):
    """`ids` 버텍스의 웨이트만 읽는다 - (len(ids), 인플루언스 수) numpy. 열 = getWeights 순서(물리).

    v01.60 : 예전엔 부분 전이에서도 메시 **전체** 웨이트를 두 번 읽었다. 이제 다룰 버텍스만 읽는다.
    dagPath 는 **그 skinCluster 가 변형하는 셰이프**여야 한다(아니면 getWeights 가 kInvalidParameter).
    ids 는 오름차순으로 넘긴다(컴포넌트가 번호순으로 값을 돌려준다).
    """
    dag = maya_shape.shape_dag(mesh, deformer=sc)
    comp_fn = om.MFnSingleIndexedComponent()
    comp = comp_fn.create(om.MFn.kMeshVertComponent)
    comp_fn.addElements([int(v) for v in ids])
    weights, n_inf = _sc_fn(sc).getWeights(dag, comp)
    return np.asarray(weights, dtype="float64").reshape(len(ids), n_inf)


def _vertex_components(mesh, sc, ids):
    """ids(오름차순) 를 `셰이프.vtx[a:b]` 구간 문자열 목록으로 - copySkinWeights 의 대상 선택용."""
    shape = maya_shape.shape_path(mesh, deformer=sc) or mesh
    out = []
    start = prev = None
    for v in ids:
        v = int(v)
        if start is None:
            start = prev = v
        elif v == prev + 1:
            prev = v
        else:
            out.append("{0}.vtx[{1}:{2}]".format(shape, start, prev))
            start = prev = v
    if start is not None:
        out.append("{0}.vtx[{1}:{2}]".format(shape, start, prev))
    return out


# =========================
# 타겟 skinCluster 준비
# =========================

def _prepare_target_skin(target, union_infs):
    """타겟에 skinCluster 를 보장하고, union_infs 를 모두 인플루언스로 갖게 한다."""
    sc = _skincluster(target)
    if not sc:
        sc = cmds.skinCluster(list(union_infs) + [target], tsb=True,
                              n=_leaf(target) + "_skinCluster")[0]
        return sc, True

    have = set(_leaf(n) for n in _influences(sc))
    for inf in union_infs:
        if _leaf(inf) not in have:
            cmds.skinCluster(sc, e=True, addInfluence=inf, weight=0.0)
            have.add(_leaf(inf))
    return sc, False


# =========================
# 메인 동작
# =========================

def _import_kangaroo(extra=""):
    """kangarooTabTools.weights 를 lazy import. 실패 시 RuntimeError."""
    try:
        import kangarooTabTools.weights as ktw
        return ktw
    except Exception:
        raise RuntimeError(
            "Kangaroo plugin not importable (kangarooTabTools). "
            "Load Kangaroo Builder first{0}.".format(extra))


def clamp_blend(blend):
    """Blend 를 0 ~ 1 실수로. 못 읽으면 1(전부 전이)."""
    try:
        return min(1.0, max(0.0, float(blend)))
    except (TypeError, ValueError):
        return 1.0


def _blend_note(blend):
    return "" if blend >= 1.0 else ", blend {0:.3f}".format(blend)


def transfer_to_mesh(source_meshes, respect_soft=True, engine="native", progress=None,
                     association=ASSOC_CLOSEST_POINT, blend=1.0):
    """소스 메시들 → 현재 선택한 타겟 메시(또는 그 선택 버텍스)로 웨이트를 전이한다.

    association       : ASSOC_CLOSEST_POINT (기본) / ASSOC_VERTEX_INDEX (같은 번호, 소스가 여럿이면 첫 번째만).
    blend             : 0 ~ 1, 얼마나 전이할지 (v01.57). 1 = 전부(기본), 0.5 = 원래 웨이트와 반반, 0 = 변화 없음.

    engine="native"   : cmds.copySkinWeights + maya.api (플러그인 무의존, 소프트 falloff 지원).
    engine="kangaroo" : Kangaroo transferSkinCluster (플러그인 필요).
    progress          : `progress(done, total, message=None)` - 메시 하나가 끝날 때마다, 그리고 메시
                        **안쪽 단계마다**(v01.53, `_stage` - done 이 소수로 온다) 부른다.
                        `copySkinWeights` 한 번 안의 진행은 마야가 주지 않는다.

    반환: (성공 여부 int, 메시지 str)
    """
    sources = [s for s in (source_meshes or []) if _is_mesh(s)]
    if not sources:
        return 0, "[Warning] Add one or more source meshes (with skinCluster) to the list."
    blend = clamp_blend(blend)
    if blend <= 0.0:
        return 0, "[Warning] Blend is 0.0 - nothing was transferred."

    if engine == "kangaroo":
        return _transfer_to_mesh_kangaroo(sources, progress=progress, association=association,
                                          blend=blend)

    src_scs = []
    for s in sources:
        sc = _skincluster(s)
        if not sc:
            return 0, "[Warning] Source '{0}' has no skinCluster.".format(_leaf(s))
        src_scs.append(sc)

    targets = parse_target_selections()
    if not targets:
        return 0, ("[Warning] Select the target mesh(es) (or their vertices) in the "
                   "scene before transferring.")

    # 소스로 쓰인 메시는 대상에서 제외한다.
    src_transforms = {_mesh_transform(s) for s in sources}
    targets = [t for t in targets if _mesh_transform(t[0]) not in src_transforms]
    if not targets:
        return 0, "[Warning] The selected target(s) are all in the source list."

    # 소스 인플루언스 합집합
    union = []
    seen = set()
    for sc in src_scs:
        for inf in _influences(sc):
            if inf not in seen:
                seen.add(inf)
                union.append(inf)

    by_index = association == ASSOC_VERTEX_INDEX
    notes = []
    if by_index and len(sources) > 1:
        notes.append("[Warning] Vertex Index uses one source - took the first one ('{0}'), "
                     "the other {1} source(s) were not used.".format(_leaf(sources[0]), len(sources) - 1))

    done = 0
    detail = []
    try:
        # 선택한 모든 대상 메시를 한 번의 undo 로 묶어 전이한다.
        with undo_chunk():
            total = len(targets)
            _report(progress, 0, total, "{0} target(s)".format(total))
            for mesh, vtx_ids, soft in targets:
                if not respect_soft:
                    soft = None
                stage = _stage(progress, done, total, _leaf(mesh))
                if by_index:
                    note = _transfer_one_vertex_index(sources[0], mesh, vtx_ids, soft, stage=stage,
                                                      blend=blend)
                else:
                    note = _transfer_one_native(sources, union, mesh, vtx_ids, soft, stage=stage,
                                                blend=blend)
                done += 1
                detail.append("{0}({1})".format(_leaf(mesh), note))
                _report(progress, done, total, _leaf(mesh))
    except Exception as exc:
        return 0, "[Error] {0} (after {1} mesh(es))".format(exc, done)

    message = "[Transfer/native] {0} source(s) -> {1} target(s), {2}{3}: {4}".format(
        1 if by_index else len(sources), done, association_name(association), _blend_note(blend),
        ", ".join(detail))
    if notes:
        message += " | " + " ".join(notes)
    return 1, message


def _copy_selection(sources, target, components=None):
    """copySkinWeights 에 넘길 선택 목록 — **셰이프로 확정**해서 넣는다.

    트랜스폼을 그대로 선택하면 셰이프가 여럿일 때 마야가 어느 skinCluster 로 보낼지
    못 정하고 `A skinCluster node should be specified with the -destinationSkin/-ds
    flag.` 로 실패한다(실측). 셰이프를 직접 선택하면 그대로 동작한다.

    components : 대상의 버텍스 컴포넌트 문자열들(`_vertex_components`). 주면 대상 메시 대신 그것을 넣는다 -
                 copySkinWeights 가 **그 버텍스만** 계산하고 쓴다(v01.60, mayapy 실측).
    """
    picked = []
    for node in list(sources) + ([] if components else [target]):
        picked.append(maya_shape.shape_path(node, deformer=_skincluster(node))
                      or node)
    return picked + list(components or [])


def _copy_weights(sources, target, surface_association, components=None):
    cmds.select(_copy_selection(sources, target, components), r=True)
    cmds.copySkinWeights(
        noMirror=True, surfaceAssociation=surface_association,
        influenceAssociation=["name", "closestJoint", "oneToOne"])


def _transfer_one_native(sources, union, target, vtx_ids, soft,
                         surface_association="closestPoint", stage=None, blend=1.0):
    """소스들 → 대상 메시 하나에 전이한다(부분/소프트 마스킹 포함). 짧은 설명 문자열 반환.

    surface_association : copySkinWeights 의 최근접 기준. Transfer 탭은 기본값(closestPoint),
                          Weights > Classic 의 Native 부분 전이는 Transfer Mode 에 맞춘 값을 넘긴다.
    stage               : `_stage` 가 만든 단계 보고 함수(없으면 보고 안 함).
    blend               : 0 ~ 1 (v01.57). 버텍스 비율 = (소프트 falloff 또는 1) * blend.

    v01.60 : 버텍스 선택이 있으면 **그 버텍스만** 계산한다. 예전엔 메시 전체를 copySkinWeights 로 전이하고
             전체 웨이트를 두 번 읽은 뒤 선택 밖을 되돌려 썼다.
    """
    stage = stage or _no_stage
    blend = clamp_blend(blend)
    if blend <= 0.0:
        return "blend 0 - left as is"

    stage(0.05, "preparing skinCluster")
    sc_t, created = _prepare_target_skin(target, union)
    suffix = ", new sc" if created else ""

    # ---- 전체 전이 --------------------------------------------------
    # 버텍스 선택이 없고 blend 가 1 이면 메시 전체를 copySkinWeights (undo 가능, 빠름).
    whole = not vtx_ids
    if whole and blend >= 1.0:
        stage(0.15, "copying weights")
        _copy_weights(sources, target, surface_association)
        return "whole" + suffix

    # ---- 부분 전이 / Blend ------------------------------------------
    # 선택 버텍스(소프트면 falloff 범위, island 로 제한됨)만 다룬다. copySkinWeights 는 대상에 버텍스
    # 컴포넌트를 주면 그 버텍스만 계산하고 쓴다 - 선택 밖은 읽지도 쓰지도 않는다.
    # 버텍스 선택 없이 blend < 1 이면 메시 전체가 "선택" 이다.
    n_v = maya_shape.vertex_count(target, deformer=sc_t)
    if whole:
        ids = list(range(n_v))
    else:
        ids = sorted(set(int(v) for v in vtx_ids if 0 <= int(v) < n_v))
    if not ids:
        return "no valid target vertices"
    count = len(ids)

    f = None                                       # None = 전이된 값을 그대로 (섞지 않는다)
    if soft is not None:
        ratio = np.array([float(soft.get(v, 0.0)) for v in ids]) * blend
        keep = ratio > 0.0                         # falloff 0 인 버텍스는 계산에서 뺀다
        ids = [v for v, k in zip(ids, keep) if k]
        f = ratio[keep][:, None]
        if not ids:
            return "{0}v+soft (falloff 0 - left as is)".format(count) + suffix
    elif blend < 1.0:
        f = blend
    components = None if whole else _vertex_components(target, sc_t, ids)

    where = "whole" if whole else "{0}v".format(count)
    if soft is not None:
        where += "+soft"

    if f is None:
        # 하드 선택 · blend 1 : 선택 버텍스에 그대로 전이. 읽고 섞을 것이 없다.
        stage(0.15, "copying weights to {0} selected vertices".format(len(ids)))
        _copy_weights(sources, target, surface_association, components)
        return where + suffix

    stage(0.10, "reading weights")
    old = _get_rows(sc_t, target, ids)

    stage(0.20, "copying weights")
    _copy_weights(sources, target, surface_association, components)

    stage(0.70, "blending {0} {1}vertices".format(len(ids), "" if whole else "selected "))
    copied = _get_rows(sc_t, target, ids)
    if copied.shape != old.shape:
        # copySkinWeights 가 인플루언스를 바꿔 컬럼이 어긋나면 섞기를 포기(전이된 값 유지).
        return where + " (blend skipped: influence set changed)" + suffix

    final = old + (copied - old) * f

    # v01.57 : 지금 씬 값(copied) -> final 을 구간 setAttr 로 쓴다(undo · redo 둘 다 맞다, 머리말 참고).
    _write_rows_undoable(sc_t, copied, final, stage=stage, span=(0.80, 1.0), vertex_ids=ids)
    return where + suffix


# =========================
# Vertex Index (v01.50)
# =========================

def _column_names(sc):
    """getWeights 열 순서대로 인플루언스 짧은 이름."""
    return [_leaf(p.partialPathName()) for p in _sc_fn(sc).influenceObjects()]


def _write_rows_undoable(sc, old, new, stage=None, span=(0.0, 1.0), vertex_ids=None):
    """바뀐 버텍스만 `weightList[v].weights[lo:hi]` 구간 setAttr 로 쓴다 - **undo 된다**.

    `MFnSkinCluster.setWeights` 는 undo 기록에 남지 않는다(mayapy 실측, weight_layer_manager · weight_smooth_manager
    머리말과 같은 이유). old / new = (버텍스, 열) numpy, 열 = getWeights 순서(물리). 구간은 옛 값 · 새 값 중
    0 이 아닌 열의 논리 인덱스를 모두 덮는다(옛 인플루언스 웨이트가 남아 합이 1 을 넘지 않게).

    vertex_ids   : 행 r 이 가리키는 버텍스 번호(v01.60, 부분 읽기용). None 이면 행 번호 = 버텍스 번호.
    stage / span : 버텍스를 쓰는 동안의 진행 보고(v01.53). span = 이 쓰기가 차지하는 (시작, 끝) 비율,
                   약 2% 마다 한 번만 알린다(버텍스마다 알리면 그리는 쪽이 더 비싸다).
    """
    logical = maya_skin.logical_indices(_sc_fn(sc))
    template = "{0}.weightList[{{0}}].weights[{{1}}:{{2}}]".format(sc)
    changed = np.nonzero(np.any(np.abs(new - old) > 1e-12, axis=1))[0]
    every = max(1, len(changed) // 50)
    for n, v in enumerate(changed):
        if stage and n % every == 0:
            stage(span[0] + (span[1] - span[0]) * n / float(len(changed)),
                  "writing weights {0} / {1}".format(n, len(changed)))
        cols = np.nonzero((old[v] != 0.0) | (new[v] != 0.0))[0]
        values = {logical[c]: float(new[v, c]) for c in cols}
        lo, hi = min(values), max(values)
        dense = [0.0] * (hi - lo + 1)
        for index, value in values.items():
            dense[index - lo] = value
        vertex = int(v) if vertex_ids is None else int(vertex_ids[v])
        cmds.setAttr(template.format(vertex, lo, hi), *dense)
    return len(changed)


def _transfer_one_vertex_index(source, target, vtx_ids, soft, stage=None, blend=1.0):
    """소스 하나 → 대상 메시 하나, **같은 버텍스 번호**끼리 웨이트를 옮긴다. 짧은 설명 문자열 반환.

    인플루언스는 이름으로 맞춘다(copySkinWeights 의 influenceAssociation="name" 과 같은 뜻) - 소스 인플루언스는
    `_prepare_target_skin` 이 타겟에 모두 넣어 두므로 빠지는 열이 없다. 타겟에만 있는 인플루언스는 옮긴 버텍스에서 0.
    vtx_ids 가 None 이면 메시 전체. soft 가 있으면 falloff 로 before~source 를 lerp.
    blend : 0 ~ 1 (v01.57). 버텍스 비율 = (소프트 falloff 또는 1) * blend.
    """
    stage = stage or _no_stage
    blend = clamp_blend(blend)
    if blend <= 0.0:
        return "blend 0 - left as is"
    stage(0.05, "preparing skinCluster")
    sc_s = _skincluster(source)
    sc_t, created = _prepare_target_skin(target, _influences(sc_s))

    # v01.60 : 옮길 버텍스의 행만 읽는다(예전엔 소스 · 타겟 메시 전체).
    n_s = maya_shape.vertex_count(source, deformer=sc_s)
    n_t = maya_shape.vertex_count(target, deformer=sc_t)
    ids = np.arange(n_t) if not vtx_ids else np.asarray(sorted(set(v for v in vtx_ids if 0 <= v < n_t)), dtype=int)
    over = int((ids >= n_s).sum())                 # 소스에 없는 번호 - 건드리지 않는다
    ids = ids[ids < n_s]
    if not len(ids):
        return "no vertex index in range (source has {0} verts, target {1})".format(n_s, n_t)

    stage(0.15, "reading weights")
    src = _get_rows(sc_s, source, ids)
    cur = _get_rows(sc_t, target, ids)

    tgt_col = {name: j for j, name in enumerate(_column_names(sc_t))}
    mapped = np.zeros(cur.shape)
    for i, name in enumerate(_column_names(sc_s)):
        j = tgt_col.get(name)
        if j is not None:
            mapped[:, j] += src[:, i]

    if soft is not None:
        f = np.array([soft.get(int(v), 0.0) for v in ids])[:, None] * blend
    else:
        f = blend
    new = cur + (mapped - cur) * f

    _write_rows_undoable(sc_t, cur, new, stage=stage, span=(0.30, 1.0), vertex_ids=ids)

    where = "whole" if not vtx_ids else "{0}v".format(len(ids))
    if soft is not None:
        where += "+soft"
    if n_s != n_t:
        where += ", vertex count {0} -> {1}".format(n_s, n_t)
    if over:
        where += ", {0} vert(s) past the source count left as is".format(over)
    return where + (", new sc" if created else "")


def _vertex_count(mesh):
    """메시의 버텍스 수. 못 읽으면 None."""
    try:
        return int(cmds.polyEvaluate(mesh, vertex=True))
    except Exception:                                      # noqa: BLE001
        return None


def vertex_count_mismatches(source_meshes, target_meshes=None):
    """Vertex Index 전이 **전에** 버텍스 수가 다른 (소스, 타겟) 을 찾는다 (v01.54). 씬은 바꾸지 않는다.

    반환 `[(소스, 타겟, 소스 버텍스 수, 타겟 버텍스 수), ...]` - 비어 있으면 전부 같다.
    UI 가 이걸로 경고창을 띄우고 계속할지 묻는다(수가 달라도 전이는 된다 - 겹치는 번호만 옮긴다).

    target_meshes=None : Target mode = Scene selection. 실제 전이와 같은 규칙으로 짝을 본다 -
                         소스는 **첫 번째 하나**, 타겟은 씬 선택(메시 또는 그 컴포넌트)에서 소스 리스트의 메시를 뺀 것.
    target_meshes=[..] : 행 순서 1:1 (Target list · Classic). 메시가 아닌 항목 · 자기 자신과의 짝은 뺀다.
    """
    sources = [s for s in (source_meshes or []) if _is_mesh(s)]
    if target_meshes is None:
        if not sources:
            return []
        src_transforms = {_mesh_transform(s) for s in sources}
        targets = []
        for item in cmds.ls(sl=True, l=True) or []:
            if "." not in item and not _is_mesh(item):
                continue
            mesh = _mesh_transform(item)
            if mesh not in src_transforms and mesh not in targets:
                targets.append(mesh)
        pairs = [(sources[0], target) for target in targets]
    else:
        pairs, _notes = pair_meshes(source_meshes, target_meshes)
        pairs = [(s, t) for s, t in pairs if _mesh_transform(s) != _mesh_transform(t)]

    found = []
    for source, target in pairs:
        n_s, n_t = _vertex_count(source), _vertex_count(target)
        if n_s is not None and n_t is not None and n_s != n_t:
            found.append((source, target, n_s, n_t))
    return found


# =========================
# Kangaroo 엔진
# =========================

def _transfer_to_mesh_kangaroo(sources, progress=None, association=ASSOC_CLOSEST_POINT, blend=1.0):
    """Kangaroo transferSkinCluster 로 소스들 → 현재 선택(타겟)에 전이한다.

    타겟(메시 또는 버텍스)은 씬의 현재 선택을 그대로 쓴다(_pSelection=None). 소스가
    여럿이면 sFrom 에 함께 넘겨 Kangaroo 가 버텍스별 최근접 소스를 처리한다.
    버텍스 선택/컴포넌트 처리·부분 전이는 Kangaroo 쪽 로직을 따른다.
    """
    for s in sources:
        if not _skincluster(s):
            return 0, "[Warning] Source '{0}' has no skinCluster.".format(_leaf(s))

    # Kangaroo transferSkinCluster 는 _pSelection=None 이면 현재 선택 전체(여러 메시/버텍스)를
    # 대상으로 처리한다. 여기서는 검증/메시지용으로만 대상 목록을 확인한다.
    src_transforms = {_mesh_transform(s) for s in sources}
    targets = [t for t in parse_target_selections()
               if _mesh_transform(t[0]) not in src_transforms]
    if not targets:
        return 0, ("[Warning] Select the target mesh(es) (or their vertices) in the "
                   "scene before transferring.")

    try:
        ktw = _import_kangaroo(extra=" or switch the engine to 'Native'")
    except RuntimeError as exc:
        return 0, "[Error] {0}".format(exc)

    # 대상 중 하나라도 skinCluster 가 없으면 Kangaroo 가 새로 만들게 한다.
    auto_create = any(_skincluster(m) is None for m, _ids, _s in targets)

    try:
        with undo_chunk():
            # Kangaroo 는 한 번의 호출로 선택 전체를 처리하므로 그 안쪽 진행은 알 수 없다.
            _report(progress, 0, 1, "kangaroo ({0} target(s))".format(len(targets)))
            ktw.transferSkinCluster(
                _pSelection=None,        # 현재 선택 = 타겟(들)
                sFrom=list(sources),
                fBlend=float(blend),     # v01.57 - Kangaroo 의 Blend 와 같은 인자
                iMode=int(association),  # Kangaroo TransferMode (2 Closest Point / 0 Vertex Index)
                iSmoothBorderMask=1,
                bAutoCreateNewSkinCluster=auto_create,
            )
    except Exception as exc:
        return 0, "[Error] {0}".format(exc)

    _report(progress, 1, 1, "done")
    return 1, "[Transfer/kangaroo] {0} source(s) -> {1} target(s) ({2}{3}).".format(
        len(sources), len(targets), association_name(association), _blend_note(blend))


# =========================
# 1:1 짝 전이 (MODE_PAIRS, v01.32~)
# =========================

def pair_meshes(source_meshes, target_meshes):
    """두 리스트를 **행 순서로** 짝짓는다. `(짝 목록, 메모 목록)`.

    개수가 다르면 **적은 쪽만큼**만 짝이 된다(요청 규칙). 남는 쪽은 메모로 알린다.
    메시가 아닌 항목(지워졌거나 커브 등)은 짝을 맺기 **전에** 빠진다 - 그러지 않으면
    빠진 자리 뒤가 한 칸씩 밀려 엉뚱한 메시에 전이된다.
    """
    notes = []

    def clean(items, label):
        kept = []
        for item in items or []:
            if _is_mesh(item):
                kept.append(item)
            else:
                notes.append("[Warning] {0} '{1}' is not a mesh in the scene - "
                             "left out of the pairing.".format(label, _leaf(item)))
        return kept

    sources = clean(source_meshes, "Source")
    targets = clean(target_meshes, "Target")

    count = min(len(sources), len(targets))
    if len(sources) != len(targets):
        notes.append("[Warning] {0} source(s) and {1} target(s) - pairing the first "
                     "{2}.".format(len(sources), len(targets), count))

    return list(zip(sources[:count], targets[:count])), notes


def transfer_pairs(source_meshes, target_meshes, engine="native", progress=None,
                   association=ASSOC_CLOSEST_POINT, blend=1.0):
    """`소스[i] -> 타겟[i]` 로 전이한다(행 순서 1:1). `(성공한 짝 수, 메시지 str)`.

    전이 자체는 `MODE_SELECTION` 과 **같은 경로**를 쓴다(closestPoint copySkinWeights +
    인플루언스 준비). 다른 것은 대상을 리스트에서 고른다는 점과, 짝마다 소스가 하나라는 점이다.

    - 짝은 **메시 전체**가 대상이다. 타겟을 리스트로 정하는 모드라 씬의 버텍스 선택은 보지
      않는다(그러면 리스트에 담은 메시 중 하나만 부분 전이되는 일이 생긴다).
      부분 전이·소프트 falloff 가 필요하면 `MODE_SELECTION` 쪽을 쓴다.
    - 전부 **하나의 undo** 로 묶인다.
    - progress : `progress(done, total, message=None)` - 짝 하나가 끝날 때마다 부른다.
    - blend    : 0 ~ 1, 얼마나 전이할지 (v01.57, `transfer_to_mesh` 와 같은 뜻).
    """
    blend = clamp_blend(blend)
    if blend <= 0.0:
        return 0, "[Warning] Blend is 0.0 - nothing was transferred."
    pairs, notes = pair_meshes(source_meshes, target_meshes)
    if not pairs:
        return 0, " ".join(notes or []) or (
            "[Warning] Put the source meshes and the target meshes in the two lists "
            "first (they are paired by row order).")

    if engine == "kangaroo":
        return _transfer_pairs_kangaroo(pairs, notes, progress=progress, association=association,
                                        blend=blend)

    done = 0
    seen = 0
    detail = []
    try:
        with undo_chunk():
            total = len(pairs)
            _report(progress, 0, total, "{0} pair(s)".format(total))
            for source, target in pairs:
                seen += 1
                if _mesh_transform(source) == _mesh_transform(target):
                    notes.append("[Warning] {0} is paired with itself - skipped.".format(
                        _leaf(source)))
                    _report(progress, seen, total, _leaf(source) + " (skipped)")
                    continue
                sc = _skincluster(source)
                if not sc:
                    notes.append("[Warning] Source '{0}' has no skinCluster - "
                                 "skipped.".format(_leaf(source)))
                    _report(progress, seen, total, _leaf(source) + " (skipped)")
                    continue
                stage = _stage(progress, seen - 1, total,
                               "{0} -> {1}".format(_leaf(source), _leaf(target)))
                if association == ASSOC_VERTEX_INDEX:
                    note = _transfer_one_vertex_index(source, target, None, None, stage=stage,
                                                      blend=blend)
                else:
                    note = _transfer_one_native([source], _influences(sc), target, None, None,
                                                stage=stage, blend=blend)
                done += 1
                detail.append("{0} -> {1}({2})".format(
                    _leaf(source), _leaf(target), note))
                _report(progress, seen, total, "{0} -> {1}".format(
                    _leaf(source), _leaf(target)))
    except Exception as exc:                                   # noqa: BLE001
        return 0, "[Error] {0} (after {1} pair(s))".format(exc, done)

    message = "[Transfer/native] {0} pair(s) 1:1, {1}{2}: {3}".format(
        done, association_name(association), _blend_note(blend), ", ".join(detail))
    if notes:
        message += " | " + " ".join(notes)
    return done, message


def _transfer_pairs_kangaroo(pairs, notes, progress=None, association=ASSOC_CLOSEST_POINT, blend=1.0):
    """Kangaroo `transferSkinCluster` 로 짝마다 전이한다.

    `_pSelection` 에 **타겟 이름**을 넘긴다 - kangaroo 가 문자열을 patch 로 바꿔 주므로
    (`weights._translateInput` -> `patch.patchFromName`) 씬 선택을 건드리지 않아도 된다.
    """
    try:
        ktw = _import_kangaroo(extra=" or switch the engine to 'Native'")
    except RuntimeError as exc:
        return 0, "[Error] {0}".format(exc)

    done = 0
    seen = 0
    detail = []
    try:
        with undo_chunk():
            total = len(pairs)
            _report(progress, 0, total, "{0} pair(s)".format(total))
            for source, target in pairs:
                seen += 1
                if _mesh_transform(source) == _mesh_transform(target):
                    notes.append("[Warning] {0} is paired with itself - skipped.".format(
                        _leaf(source)))
                    _report(progress, seen, total, _leaf(source) + " (skipped)")
                    continue
                if not _skincluster(source):
                    notes.append("[Warning] Source '{0}' has no skinCluster - "
                                 "skipped.".format(_leaf(source)))
                    _report(progress, seen, total, _leaf(source) + " (skipped)")
                    continue
                _stage(progress, seen - 1, total, "{0} -> {1}".format(
                    _leaf(source), _leaf(target)))(0.1, "transferring (kangaroo)")
                ktw.transferSkinCluster(
                    _pSelection=target,          # 문자열을 kangaroo 가 patch 로 바꾼다
                    sFrom=[source],
                    fBlend=float(blend),         # v01.57
                    iMode=int(association),      # Kangaroo TransferMode (2 Closest Point / 0 Vertex Index)
                    iSmoothBorderMask=1,
                    bAutoCreateNewSkinCluster=_skincluster(target) is None,
                )
                done += 1
                detail.append("{0} -> {1}".format(_leaf(source), _leaf(target)))
                _report(progress, seen, total, "{0} -> {1}".format(
                    _leaf(source), _leaf(target)))
    except Exception as exc:                                   # noqa: BLE001
        return 0, "[Error] {0} (after {1} pair(s))".format(exc, done)

    message = "[Transfer/kangaroo] {0} pair(s) 1:1 ({1}{2}): {3}".format(
        done, association_name(association), _blend_note(blend), ", ".join(detail))
    if notes:
        message += " | " + " ".join(notes)
    return done, message
