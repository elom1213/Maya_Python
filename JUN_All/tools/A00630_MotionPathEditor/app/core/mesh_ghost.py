# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00630_MotionPathEditor - 메시 고스트 (어니언 스킨) v01.29 · v01.31
"""
현재 프레임 앞 · 뒤 프레임의 메시를 고스트로 그린다. 계획서 docs/plans/A00630_MotionPathEditor_mesh_ghost_plan.md.

**경로 기능과 독립** (사용자 결정 2026-12-01): 경로(PathManager · Watcher)를 부르지 않고, 경로도 이것을 부르지 않는다.
같이 쓰는 것은 설정 dict(읽기만 - show / ghost_* / range) 와 그리기 플러그인뿐이다. 계산 · 캐시 · 콜백(ghost_watcher) ·
그리기 노드가 따로라 한쪽의 무게가 다른 쪽 갱신에 얹히지 않는다.

굽기 = 경로 부모 공간 굽기와 같은 규칙: 프레임마다 `MDGContext(t).makeCurrent()` 로 메시 `outMesh` + `worldMatrix[i]` 를 읽는다.
(mayapy 실측: 시간을 옮겨 읽은 정답과 오차 0, 3,660 정점 스킨 3.2 ms/프레임, 현재 시간 불변.)
- asMObject 의 데이터는 그 MObject 가 살아 있는 동안만 유효 → 다 읽을 때까지 붙든다 (메모 mplug-asmobject-lifetime).
- currentTime(update=False) 는 낡은 값 → 쓰지 않는다 (메모 maya-time-context-traps 2).
- undo / redo 직후에는 다른 시간을 한 번 평가(prime)한 뒤 굽는다 (메모 time-context 8).

v01.31 (사용자 보고 2026-12-02, Maya 2023 · Parallel · Vivian 씬): 카메라를 돌리고 놓을 때마다 고스트가 사라졌다 다시 생기며 느려짐.
- 원인: DragRelease(뷰포트 조작 놓기)는 **카메라 조작에도** 온다 → 캐시 전부 버림 → 다시 굽기(실측 약 200 ms/프레임 x 6
  + 그리기 데이터 0.4 s) 동안 마야가 조각조각 멈추고, 구운 프레임만 그려져 고스트가 하나씩 다시 생겼다.
- 수정 1 `pose_changed()`: 놓을 때 현재 프레임 메시 월드 점(이미 평가된 값 - 문맥 없이 읽기)을 기준과 비교, 같으면 굽지 않는다.
- 수정 2 `MeshItem.stale`: 버린 캐시를 바로 지우지 않고 낡은 그림으로 남겨 두고, 새로 구운 프레임이 하나씩 바꿔 끼운다.

이름 주의: draw_bridge.DATA[key]["ghost"] 는 Speed 그래프 Smooth 미리보기의 원래 경로(옛 기능)다. 이 기능은 `mesh_ghost`.
"""

import time

import numpy as np

import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma
import maya.cmds as cmds

from . import draw_bridge
from . import draw_nodes
from .anim_channels import ui_time

#: draw_bridge.DATA 키 = 고스트 그리기 노드의 pathKey
GHOST_KEY = "__mesh_ghost__"
NODE_LABEL = "meshGhost"

SHOW_BOTH = "both"
SHOW_PATHS = "paths"
SHOW_GHOSTS = "ghosts"

STYLE_SHADED = "shaded"
STYLE_WIRE = "wire"

#: 앞(과거) · 뒤(미래) 색 (Shaded, 또는 Wireframe 의 Tint)
BEFORE_RGB = (0.35, 0.60, 1.00)
AFTER_RGB = (1.00, 0.60, 0.25)
#: 템플릿 회색 - GUI 의 displayRGBColor("template") 가 값을 주면 그것 (mayapy 는 None, 계획서 §3-6 · G0-b)
TEMPLATE_FALLBACK = (0.47, 0.47, 0.47)
#: 가장 먼 고스트의 불투명도 = 가까운 것 x 이 값
FAR_FADE = 1.0 / 3.0

#: idle 한 번에 굽는 시간 (초) - 경로 나눠 굽기와 같은 값
BUDGET = 0.03
#: 이보다 많은 점(정점 x 프레임)이면 한 번 경고
HEAVY_POINTS = 2000000
#: 캐시를 지금 보는 프레임에서 이만큼 더 바깥까지 남긴다
KEEP_MARGIN = 20

MAX_COUNT = 20
MAX_STEP = 20


# ---------------------------------------------------------------------------- 작은 도움 함수
def template_color():
    """템플릿 와이어 색 (r, g, b). GUI 마야는 displayRGBColor, 실패하면 상수."""
    try:
        rgb = cmds.displayRGBColor("template", q=True)
        if rgb and len(rgb) >= 3:
            return tuple(float(v) for v in rgb[:3])
    except Exception:                                      # noqa: BLE001
        pass
    return TEMPLATE_FALLBACK


def ghost_frames(current, before, after, step, clip=None):
    """현재 프레임 앞 · 뒤 고스트 프레임. 반환 (앞 [가까운 것부터], 뒤 [가까운 것부터]). 현재 프레임은 없다.

    current 가 소수면 반올림한 정수 프레임을 기준으로 한다. clip = (start, end) 면 그 밖은 버린다.
    """
    base = int(round(float(current)))
    step = max(1, int(step))
    pre = [base - step * k for k in range(1, max(0, int(before)) + 1)]
    post = [base + step * k for k in range(1, max(0, int(after)) + 1)]
    if clip is not None:
        lo, hi = float(clip[0]), float(clip[1])
        pre = [f for f in pre if lo <= f <= hi]
        post = [f for f in post if lo <= f <= hi]
    return pre, post


def _dag(name):
    sel = om.MSelectionList()
    sel.add(name)
    return sel.getDagPath(0)


def mesh_shapes(dag):
    """DAG 경로 → 중간이 아닌 mesh 셰이프 경로들. 셰이프면 그 자신, 트랜스폼이면 바로 아래 셰이프들."""
    out = []
    if dag.apiType() == om.MFn.kMesh:
        if not om.MFnDagNode(dag).isIntermediateObject:
            out.append(om.MDagPath(dag))
        return out
    for i in range(dag.childCount()):
        child = dag.child(i)
        if child.apiType() != om.MFn.kMesh:
            continue
        p = om.MDagPath(dag)
        p.push(child)
        if not om.MFnDagNode(p).isIntermediateObject:
            out.append(p)
    return out


def _faces_of_component(dag, comp):
    """메시 컴포넌트 → 페이스 인덱스 set. 지원 안 하는 종류면 None."""
    t = comp.apiType()
    if t == om.MFn.kMeshPolygonComponent:
        return set(om.MFnSingleIndexedComponent(comp).getElements())
    faces = set()
    if t == om.MFn.kMeshVertComponent:
        it = om.MItMeshVertex(dag, comp)
        while not it.isDone():
            faces.update(it.getConnectedFaces())
            it.next()
        return faces
    if t == om.MFn.kMeshEdgeComponent:
        it = om.MItMeshEdge(dag, comp)
        while not it.isDone():
            faces.update(it.getConnectedFaces())
            it.next()
        return faces
    return None


def faces_from_selection(selection=None):
    """현재 마야 선택 → {트랜스폼 긴 이름: {셰이프 긴 이름: set(페이스) 또는 None(전체)}} (선택 순서). 펼치지 않는다.

    같은 메시가 여러 번 나오면 합집합, 컴포넌트 없는 선택(오브젝트)은 전체가 이긴다. 버텍스 · 엣지는 닿는 페이스로.
    반환 둘째 값 = 건너뛴 것의 이름 목록 (메시 아님 · 지원 안 하는 컴포넌트).
    """
    sel = selection if selection is not None else om.MGlobal.getActiveSelectionList()
    out, skipped = {}, []
    for i in range(sel.length()):
        try:
            dag, comp = sel.getComponent(i)
        except Exception:                                  # noqa: BLE001 - DAG 가 아닌 노드
            try:
                skipped.append(sel.getSelectionStrings(i)[0])
            except Exception:                              # noqa: BLE001
                pass
            continue
        shapes = mesh_shapes(dag)
        if not shapes:
            skipped.append(dag.partialPathName())
            continue
        for shape in shapes:
            faces = None
            if not comp.isNull():
                faces = _faces_of_component(shape, comp)
                if faces is None:
                    skipped.append(dag.partialPathName() + " (component)")
                    continue
            xform = om.MDagPath(shape)
            xform.pop()
            per = out.setdefault(xform.fullPathName(), {})
            key = shape.fullPathName()
            if key in per and per[key] is None:
                continue                                   # 이미 전체
            if faces is None:
                per[key] = None
            else:
                per[key] = set(per.get(key) or ()) | faces
    return out, skipped


def vertex_normals(points, tri):
    """(N,3) 점 · (T,3) 삼각형 → (N,3) 단위 정점 법선 (면 법선을 넓이 가중으로 모은다)."""
    p = np.asarray(points, dtype="float64")
    n = np.zeros_like(p)
    if len(tri):
        a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
        fn = np.cross(b - a, c - a)
        for k in range(3):
            np.add.at(n, tri[:, k], fn)
    length = np.linalg.norm(n, axis=1)
    length[length < 1e-12] = 1.0
    return n / length[:, None]


def _point_array(rows):
    return om.MPointArray(np.asarray(rows, dtype="float64").tolist())


def _vector_array(rows):
    return om.MVectorArray(np.asarray(rows, dtype="float64").tolist())


def _uint_array(values):
    return om.MUintArray(np.asarray(values, dtype="int64").ravel().tolist())


def _unique_pairs(pairs, n):
    """(k,2) 정렬된 정점 쌍 → 중복 없는 쌍. np.unique(axis=0) 는 큰 메시에서 느리다(실측 31,701 정점 ~100 ms) → 1 차원 키로."""
    if not len(pairs):
        return pairs
    key = np.unique(pairs[:, 0] * int(n) + pairs[:, 1])
    return np.stack([key // int(n), key % int(n)], axis=1)


# ---------------------------------------------------------------------------- 메시 하나
class MeshItem(object):
    """고스트 대상 메시 하나 (셰이프). 위상은 한 번 읽고, 프레임마다 점만 굽는다."""

    def __init__(self, shape_dag, faces=None):
        fn = om.MFnDependencyNode(shape_dag.node())
        self.uuid = fn.uuid().asString()
        self.instance = shape_dag.instanceNumber()
        self.faces = None if faces is None else np.array(sorted(faces), dtype="int64")
        self.cache = {}                     # {frame: {"pts": (n,3), "arr": MPointArray, "nrm": MVectorArray 또는 None}}
        self.stale = {}                     # v01.31 버린 캐시 - 다시 굽는 동안 그대로 그린다 (같은 모양의 entry)
        self.topo_sig = None
        self.read_topology(shape_dag)

    # ---- 이름 · 경로 (UUID 로 다시 찾는다 - 이름이 바뀌어도 따라간다)
    def dag(self):
        names = cmds.ls(self.uuid, long=True) or []
        if not names:
            return None
        try:
            return _dag(names[0])
        except Exception:                                  # noqa: BLE001
            return None

    def label(self):
        names = cmds.ls(self.uuid) or []
        if not names:
            return "<deleted>"
        parent = cmds.listRelatives(names[0], parent=True) or names
        return parent[0]

    def transform(self):
        names = cmds.ls(self.uuid, long=True) or []
        if not names:
            return None
        return (cmds.listRelatives(names[0], parent=True, fullPath=True) or [None])[0]

    # ---- 위상
    def read_topology(self, dag=None):
        dag = dag or self.dag()
        fn = om.MFnMesh(dag)
        counts, tv = fn.getTriangles()
        counts = np.asarray(counts, dtype="int64")
        self.tri_all = np.asarray(tv, dtype="int64").reshape(-1, 3)
        self.tri_face = np.repeat(np.arange(len(counts)), counts)
        pc, pv = fn.getVertices()
        pc = np.asarray(pc, dtype="int64")
        pv = np.asarray(pv, dtype="int64")
        starts = np.concatenate([[0], np.cumsum(pc)[:-1]]) if len(pc) else np.zeros(0, dtype="int64")
        nxt = np.arange(len(pv)) + 1
        if len(pc):
            nxt[starts + pc - 1] = starts                  # 페이스 마지막 정점 → 처음으로 닫기
        self.pairs = np.sort(np.stack([pv, pv[nxt] if len(pv) else pv], axis=1), axis=1) if len(pv) else \
            np.zeros((0, 2), dtype="int64")
        self.pair_face = np.repeat(np.arange(len(pc)), pc)
        self.num_vertices = fn.numVertices
        self.num_faces = fn.numPolygons
        self.topo_sig = (self.num_vertices, self.num_faces)
        self.cache = {}
        self.stale = {}
        return self.apply_faces()

    def apply_faces(self):
        """부분집합(또는 전체) → 그릴 삼각형 · 모서리 · 쓰는 정점. 위상이 바뀌어 맞지 않으면 전체로 돌리고 False."""
        ok = True
        if self.faces is not None and len(self.faces) and int(self.faces.max()) >= self.num_faces:
            self.faces = None
            ok = False
        if self.faces is None:
            tri = self.tri_all
            edge = _unique_pairs(self.pairs, self.num_vertices)
            self.used = None
        else:
            tri_sub = self.tri_all[np.isin(self.tri_face, self.faces)]
            ed = self.pairs[np.isin(self.pair_face, self.faces)]
            edge_sub = _unique_pairs(ed, self.num_vertices)
            used = np.unique(np.concatenate([tri_sub.ravel(), edge_sub.ravel()]))
            remap = np.full(self.num_vertices, -1, dtype="int64")
            remap[used] = np.arange(len(used))
            tri, edge = remap[tri_sub], remap[edge_sub]
            self.used = used
        self.tri = tri
        self.edge = edge
        self.tri_index = _uint_array(tri)
        self.edge_index = _uint_array(edge)
        self.cache = {}
        self.stale = {}
        return ok

    def set_faces(self, faces):
        self.faces = None if faces is None else np.array(sorted(faces), dtype="int64")
        return self.apply_faces()

    def add_faces(self, faces):
        """합집합. faces None(전체) 이면 전체가 이긴다. 이미 전체면 그대로."""
        if self.faces is None:
            return True
        if faces is None:
            return self.set_faces(None)
        return self.set_faces(set(self.faces.tolist()) | set(faces))

    def point_count(self):
        return self.num_vertices if self.used is None else len(self.used)

    def describe(self):
        if self.faces is None:
            return "whole mesh"
        return "{0:,} of {1:,} faces".format(len(self.faces), self.num_faces)

    # ---- 굽기용 plug (시간 문맥으로 읽는다)
    def plugs(self):
        dag = self.dag()
        if dag is None:
            return None
        fn = om.MFnDependencyNode(dag.node())
        out_mesh = fn.findPlug("outMesh", False)
        wm = fn.findPlug("worldMatrix", False).elementByLogicalIndex(dag.instanceNumber())
        return out_mesh, wm


def _read_points(out_plug, wm_plug):
    """지금 DG 문맥에서 (전체 정점 수, (N,3) 오브젝트 공간 점, 4x4 월드 행렬). MObject 를 다 읽을 때까지 붙든다."""
    data = out_plug.asMObject()
    fn = om.MFnMesh(data)
    count = fn.numVertices
    faces = fn.numPolygons
    pts = np.array(fn.getPoints(om.MSpace.kObject), dtype="float64")[:, :3]
    mobj = wm_plug.asMObject()
    m = np.array(list(om.MFnMatrixData(mobj).matrix()), dtype="float64").reshape(4, 4)
    del fn, data, mobj
    return (count, faces), pts, m


def bake_frames(items, frames, prime=False):
    """items 의 frames 를 굽는다 → {(uuid, frame): (n,3) 월드 점}. 실패한 메시는 {uuid: 오류 글} 로 둘째 값에.

    위상이 바뀐 메시는 위상을 다시 읽고(셋째 값에 uuid) 그 프레임을 새 위상으로 굽는다.
    """
    out, errors, retopo = {}, {}, []
    plugs = {}
    for it in items:
        try:
            p = it.plugs()
        except Exception as exc:                           # noqa: BLE001
            p, errors[it.uuid] = None, str(exc)
        if p is None:
            errors.setdefault(it.uuid, "not found")
        else:
            plugs[it.uuid] = p
    if not frames or not plugs:
        return out, errors, retopo
    if prime:
        ctx = om.MDGContext(ui_time(min(float(f) for f in frames) - 1.0))
        prev = ctx.makeCurrent()
        try:
            for o, w in plugs.values():
                try:
                    o.asMObject()
                    w.asMObject()
                except Exception:                          # noqa: BLE001
                    pass
        finally:
            prev.makeCurrent()
    by_id = {it.uuid: it for it in items}
    for f in frames:
        ctx = om.MDGContext(ui_time(float(f)))
        prev = ctx.makeCurrent()
        try:
            for uid, (o, w) in plugs.items():
                if uid in errors:
                    continue
                it = by_id[uid]
                try:
                    sig, pts, m = _read_points(o, w)
                except Exception as exc:                   # noqa: BLE001
                    errors[uid] = str(exc)
                    continue
                if sig != it.topo_sig:
                    retopo.append(uid)
                    errors[uid] = "topology changed"
                    continue
                if it.used is not None:
                    pts = pts[it.used]
                world = pts @ m[:3, :3] + m[3, :3]         # 행 벡터 규약 (점 · M)
                out[(uid, f)] = world
        finally:
            prev.makeCurrent()
    return out, errors, retopo


# ---------------------------------------------------------------------------- 매니저
class MeshGhostManager(object):
    """고스트 대상 · 캐시 · 그리기. 경로 매니저와 독립 - settings(읽기) 와 frame_range(읽기) 만 받는다."""

    def __init__(self, settings, frame_range=None, log=None):
        self.settings = settings
        self.frame_range = frame_range
        self.log = log or (lambda text: None)
        self.items = []
        self.node = None
        self.saving = False
        self.need_prime = False
        self.view_refresh = None            # GUI 에서 뷰를 다시 그린다 (헤드리스 None)
        self.listeners = []                 # 상태가 바뀌면 (창의 상태 글)
        self.is_playing = lambda: bool(oma.MAnimControl.isPlaying())
        self.bake_count = 0                 # 시험용 - 구운 (메시, 프레임) 수 누계
        self.last_bake = 0.0                # 마지막 update 에서 굽는 데 쓴 초
        self._warned = set()
        self._published = False
        self._pose = None                   # v01.31 (시간, {uuid: (점, 행렬)}) - DragRelease 비교 기준

    # ---------------------------------------------------------------- 대상
    def find(self, uuid):
        for it in self.items:
            if it.uuid == uuid:
                return it
        return None

    def set_entries(self, entries, mode="set"):
        """entries = [(셰이프 긴 이름, set 또는 None)]. mode set = 교체, add = 합치기. 반환 (메시 수, 경고 목록)."""
        warnings = []
        if mode == "set":
            self.items = []
        for shape, faces in entries:
            try:
                dag = _dag(shape)
            except Exception:                              # noqa: BLE001
                warnings.append("{0} not found".format(shape))
                continue
            uid = om.MFnDependencyNode(dag.node()).uuid().asString()
            it = self.find(uid)
            if it is None:
                try:
                    self.items.append(MeshItem(dag, faces))
                except Exception as exc:                   # noqa: BLE001
                    warnings.append("{0}: {1}".format(shape, exc))
            else:
                it.add_faces(faces)
        self._changed()
        return len(self.items), warnings

    def keep_transforms(self, transforms):
        """리스트에 남은 트랜스폼(긴 이름)의 메시만 남긴다 (Del)."""
        keep = set(cmds.ls(transforms, long=True) or [])
        before = len(self.items)
        self.items = [it for it in self.items if it.transform() in keep]
        if len(self.items) != before:
            self._changed()

    def items_of(self, transforms):
        """트랜스폼 이름들 → 그 메시 항목. 빈 목록이면 전부."""
        if not transforms:
            return list(self.items)
        keep = set(cmds.ls(transforms, long=True) or [])
        return [it for it in self.items if it.transform() in keep]

    def set_whole(self, transforms=()):
        n = 0
        for it in self.items_of(transforms):
            if it.faces is not None:
                it.set_faces(None)
                n += 1
        if n:
            self._changed()
        return n

    def face_selection(self, transforms=()):
        """마야에서 고를 이름들 (부분집합이면 페이스, 전체면 트랜스폼)."""
        out = []
        for it in self.items_of(transforms):
            xf = it.transform()
            if xf is None:
                continue
            if it.faces is None:
                out.append(xf)
            else:
                shape = (cmds.ls(it.uuid, long=True) or [None])[0]
                out.extend("{0}.f[{1}]".format(shape, int(f)) for f in it.faces)
        return out

    def clear(self):
        self.items = []
        self.hide()
        self.drop_node()
        self._changed(refresh=False)

    def _changed(self, refresh=True):
        for fn in list(self.listeners):
            try:
                fn()
            except Exception:                              # noqa: BLE001
                pass

    # ---------------------------------------------------------------- 무효화
    def invalidate(self, prime=False):
        """캐시를 전부 버린다 (키 편집 · undo · 뷰포트 조작). prime = undo / redo 직후.

        v01.31 : 버린 것은 it.stale 로 옮겨 **다시 굽는 동안 그대로 그린다**(고스트가 사라졌다 생기지 않게).
        """
        for it in self.items:
            if it.cache:
                it.stale.update(it.cache)
            it.cache = {}
        if prime:
            self.need_prime = True

    # ---------------------------------------------------------------- v01.31 지금 자세가 바뀌었나 (카메라 조작 거르기)
    def read_pose(self):
        """(현재 시간, {uuid: (오브젝트 공간 점, 월드 행렬)}). 문맥 없이 지금 평가된 값을 읽는다 - 이미 그린 프레임이라 싸다."""
        now = oma.MAnimControl.currentTime().asUnits(om.MTime.uiUnit())
        pose = {}
        for it in self.items:
            try:
                p = it.plugs()
                if p is None:
                    continue
                _sig, pts, m = _read_points(*p)
            except Exception:                              # noqa: BLE001
                continue
            pose[it.uuid] = (pts, m)
        return now, pose

    def record_pose(self):
        """지금 자세를 DragRelease 비교 기준으로 둔다 (굽기를 마친 뒤 · 시간이 바뀐 뒤 idle)."""
        if self.items:
            self._pose = self.read_pose()

    def pose_changed(self):
        """뷰포트 조작을 놓았을 때 - 고스트 메시의 현재 프레임 자세가 기준과 다르면 True (기준은 새 자세로 바뀐다).

        카메라 회전 · 이동 · 줌은 메시를 바꾸지 않으므로 False → 다시 굽지 않는다. 컨트롤러를 (키 없이) 옮겼으면 True.
        기준이 없거나 다른 시간의 것이면 비교할 수 없으므로 True (전처럼 다시 굽는다).
        """
        now, pose = self.read_pose()
        old = self._pose
        self._pose = (now, pose)
        if old is None or abs(old[0] - now) > 1e-6:
            return True
        for uid, (pts, m) in pose.items():
            prev = old[1].get(uid)
            if prev is None:                               # 새로 넣은 메시 - 넣을 때 이미 구웠다
                continue
            if prev[0].shape != pts.shape or not np.array_equal(prev[1], m) or not np.array_equal(prev[0], pts):
                return True
        return False

    # ---------------------------------------------------------------- 무엇을 그릴지
    def show(self):
        return self.settings.get("show", SHOW_BOTH)

    def active(self):
        return bool(self.items) and self.show() != SHOW_PATHS and not self.saving

    def wanted(self, current=None):
        """[(frame, side, k, n_side)] 가까운 것부터 (앞 · 뒤 번갈아). side = -1 앞 / +1 뒤."""
        s = self.settings
        if current is None:
            current = oma.MAnimControl.currentTime().asUnits(om.MTime.uiUnit())
        clip = None
        if s.get("ghost_clip", True) and self.frame_range is not None:
            try:
                clip = self.frame_range()
            except Exception:                              # noqa: BLE001
                clip = None
        pre, post = ghost_frames(current, s.get("ghost_before", 3), s.get("ghost_after", 3),
                                 s.get("ghost_step", 1), clip)
        out = []
        for k in range(max(len(pre), len(post))):
            if k < len(pre):
                out.append((pre[k], -1, k + 1, len(pre)))
            if k < len(post):
                out.append((post[k], 1, k + 1, len(post)))
        return out

    def missing(self, wanted=None):
        """[(frame, [item])] 아직 안 구운 것 (가까운 프레임부터)."""
        wanted = self.wanted() if wanted is None else wanted
        out = []
        for f, _side, _k, _n in wanted:
            need = [it for it in self.items if f not in it.cache]
            if need:
                out.append((f, need))
        return out

    # ---------------------------------------------------------------- 갱신
    def update(self, budget=None, compute=True, current=None):
        """필요한 프레임을 (예산 안에서) 굽고 그리기 데이터를 낸다. 반환 = 아직 남았나 (idle 에 계속)."""
        if not self.active():
            self.hide()
            return False
        if self.settings.get("ghost_hide_playing", True) and self.is_playing():
            self.hide()
            return False
        wanted = self.wanted(current)
        left = self.missing(wanted)
        baked = 0
        if compute and left:
            t0 = time.perf_counter()
            done = 0
            for f, need in left:
                got, errors, retopo = bake_frames(need, [f], prime=self.need_prime)
                self.need_prime = False
                for uid in retopo:
                    self._retopo(uid)
                for uid, msg in errors.items():
                    if uid in retopo:
                        continue
                    self._warn_once(uid, msg)
                    if msg == "not found":
                        self.items = [it for it in self.items if it.uuid != uid]
                for (uid, frame), pts in got.items():
                    it = self.find(uid)
                    if it is not None:
                        it.cache[frame] = {"pts": pts, "arr": None, "nrm": None}
                        it.stale.pop(frame, None)
                        baked += 1
                done += 1
                if budget is not None and time.perf_counter() - t0 > budget:
                    break
            self.last_bake = time.perf_counter() - t0
            self.bake_count += baked
            left = left[done:]
        self._trim(wanted)
        self._check_heavy(wanted)
        self.publish(wanted)
        if baked and self.view_refresh is not None:
            self.view_refresh()
        return bool(left)

    def _retopo(self, uid):
        it = self.find(uid)
        if it is None:
            return
        had_faces = it.faces is not None
        try:
            ok = it.read_topology()
        except Exception as exc:                           # noqa: BLE001
            self._warn_once(uid, str(exc))
            return
        if had_faces and not ok:
            self.log("[WARN] Ghost: {0} topology changed - face subset cleared (whole mesh).".format(it.label()))
            self._changed(refresh=False)

    def _warn_once(self, uid, msg):
        key = (uid, msg)
        if key in self._warned:
            return
        self._warned.add(key)
        it = self.find(uid)
        name = it.label() if it is not None else uid
        self.log("[WARN] Ghost: {0} skipped ({1}).".format(name, msg))

    def _trim(self, wanted):
        if not wanted:
            for it in self.items:
                it.cache = {}
                it.stale = {}
            return
        frames = [w[0] for w in wanted]
        lo, hi = min(frames) - KEEP_MARGIN, max(frames) + KEEP_MARGIN
        keep = set(frames)
        for it in self.items:
            for f in [f for f in it.cache if f < lo or f > hi]:
                del it.cache[f]
            for f in [f for f in it.stale if f not in keep]:      # 낡은 그림은 지금 그릴 프레임 것만 남긴다
                del it.stale[f]

    def _check_heavy(self, wanted):
        total = sum(it.point_count() for it in self.items) * len(wanted)
        if total > HEAVY_POINTS and "heavy" not in self._warned:
            self._warned.add("heavy")
            self.log("[WARN] Ghost: heavy ({0:,} points) - lower Before / After, raise Step or ghost only some "
                     "faces.".format(total))

    # ---------------------------------------------------------------- 그리기
    def _colors(self, side, k, n):
        s = self.settings
        style = s.get("ghost_style", STYLE_SHADED)
        if style == STYLE_WIRE and not s.get("ghost_tint_wire", False):
            return om.MColor(template_color() + (1.0,))
        rgb = BEFORE_RGB if side < 0 else AFTER_RGB
        if style == STYLE_WIRE:
            return om.MColor(rgb + (1.0,))
        opacity = float(s.get("ghost_opacity", 0.35))
        fade = 1.0 if n <= 1 else 1.0 - (k - 1) / float(n - 1) * (1.0 - FAR_FADE)
        return om.MColor(rgb + (max(0.02, min(1.0, opacity * fade)),))

    def payload(self, wanted=None):
        wanted = self.wanted() if wanted is None else wanted
        style = self.settings.get("ghost_style", STYLE_SHADED)
        shaded = style != STYLE_WIRE
        items = []
        for f, side, k, n in sorted(wanted, key=lambda w: -w[2]):     # 먼 것부터 (반투명 겹침)
            color = self._colors(side, k, n)
            for it in self.items:
                entry = it.cache.get(f)
                if entry is None:
                    entry = it.stale.get(f)                # v01.31 다시 굽는 중 - 예전 그림을 그대로
                if entry is None:
                    continue
                if entry["arr"] is None:
                    entry["arr"] = _point_array(entry["pts"])
                if shaded and entry["nrm"] is None:
                    entry["nrm"] = _vector_array(vertex_normals(entry["pts"], it.tri))
                items.append({"pts": entry["arr"], "nrm": entry["nrm"] if shaded else None,
                              "index": it.tri_index if shaded else it.edge_index,
                              "color": color, "frame": float(f)})
        return {"kind": "mesh_ghost", "style": STYLE_WIRE if not shaded else STYLE_SHADED, "items": items}

    def publish(self, wanted=None):
        if self.saving:
            return
        self.ensure_node()
        draw_bridge.put(GHOST_KEY, self.payload(wanted))
        self._published = True

    def refresh_payload(self):
        """굽지 않고 그리기 데이터만 다시 (Style · Opacity · Tint)."""
        if not self.active():
            self.hide()
        else:
            self.publish()
        if self.view_refresh is not None:
            self.view_refresh()

    def hide(self):
        if GHOST_KEY in draw_bridge.DATA:
            draw_bridge.drop(GHOST_KEY)
            if self.view_refresh is not None:
                self.view_refresh()
        self._published = False

    def ensure_node(self):
        if self.node is None or not cmds.objExists(self.node):
            self.node = draw_nodes.create_node(GHOST_KEY, NODE_LABEL)[0]
        return self.node

    def drop_node(self):
        if self.node is not None:
            draw_nodes.delete_node(self.node)
        self.node = None
        draw_bridge.drop(GHOST_KEY)

    # ---------------------------------------------------------------- 저장 (노드가 파일에 남지 않게)
    def hide_for_save(self):
        self.saving = True
        self.drop_node()

    def show_after_save(self):
        self.saving = False

    # ---------------------------------------------------------------- 상태 글
    def status(self):
        if not self.items:
            return "No ghost meshes"
        if self.show() == SHOW_PATHS:
            return "Ghosts hidden (Show: Paths only)"
        wanted = self.wanted()
        drawn = sum(1 for f, _s, _k, _n in wanted for it in self.items if f in it.cache)
        total = len(wanted) * len(self.items)
        points = sum(it.point_count() for it in self.items) * len(wanted)
        text = "{0} ghost(s) on {1} mesh(es) - {2:,} points".format(total, len(self.items), points)
        if drawn < total:
            text += " (computing {0} / {1})".format(drawn, total)
        return text
