# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00630_MotionPathEditor - 경로 하나 (계획서 §4-2)
"""
PathCache = 대상 하나의 위치 경로.

    times  : 경로가 지나는 시간 (범위의 정수 프레임 + 범위 안의 키 시간)
    PM     : (N,4,4) 굽힌 부모 공간,  PMinv : 그 역행렬
    c      : (3,) 피벗 보정 = rotatePivot + rotatePivotTranslate (상수, 조인트 · 피벗 0 이면 0)
    T      : (N,3) translate (애님 커브에서 매번 다시 평가 - 굽지 않는다)
    points : (N,3) 월드 점 = (c + T) · PM  = 마야 `xform -q -ws -rp` (회전 피벗)

키를 움직여도 다시 굽지 않는다: `refresh()` 는 커브만 다시 평가하고 행렬 곱 한 번(1,000 프레임 약 2 ms, 0단계).
`rebake()` 는 부모 공간이 바뀌었을 때만(1단계는 Refresh 버튼).

solve(row, W) : 월드 점 W 에 피벗이 오게 하는 **편집 레이어 값** (정확한 역산)
    T* = W · PM⁻¹ − c  (필요한 최종 translate),   최종 T = α + β·v  (v = 편집 레이어 값, anim_channels 독스트링)
    → v_new = v_now + (T* − T_now) / β     (레이어가 없으면 β = 1 → v_new = T*)
    β 가 0 인 축(뮤트 · 가중치 0 · 위 override 가 가림)은 움직일 수 없다 → NaN (편집 세션이 건너뛴다)

애니메이션 레이어 (v01.03): 경로는 **모든 레이어를 합친** 실제 움직임이고, 키 점은 **편집 레이어**의 키다.
레이어 가중치는 부모 공간과 같은 시간 문맥 루프에서 굽는다(W). 편집 레이어를 바꿔도 다시 굽지 않는다(set_layer).
"""

import numpy as np

import maya.api.OpenMaya as om
import maya.cmds as cmds

from . import anim_channels as ch
from . import local_chain
from . import parent_space
from . import upstream

TIME_ROUND = ch.KEY_ROUND
BETA_EPS = 1e-6          # 편집 레이어 값이 최종 translate 에 이보다 적게 곱해지면 그 축은 움직일 수 없다고 본다


class PathKey(object):
    """경로 위 키 하나 (세 축 키 시간의 합집합 기준)."""

    __slots__ = ("t", "row", "partial")

    def __init__(self, t, row, partial):
        self.t = t
        self.row = row          # times 의 인덱스
        self.partial = partial  # 편집 가능한 축 중 키가 없는 축이 있다


class PathCache(object):

    def __init__(self, node, start, end, layer=None):
        self.node = ch.long_name(node) or node
        self.layer = layer                  # 편집 레이어 (None = Base)
        self.W = {}                         # {레이어: (wA (N,), wB (N,))}
        self.beta = None                    # (N,3) 편집 레이어 값 1 이 최종 translate 를 움직이는 양
        self.uuid = (cmds.ls(self.node, uuid=True) or [""])[0]
        self.start = int(start)
        self.end = int(end)
        self.times = []
        self.PM = None
        self.PMinv = None
        self.c = None
        self.T = None
        self.points = None
        self.keys = []
        self.channels = None
        self.lock_reason = ""
        self.dirty_bake = True
        self.up = None                      # v01.16 PM 의 상류 (upstream.Upstream)
        self.fp = None                      # v01.16 상류 커브 샘플 지문 (upstream.Fingerprint)
        self.chain = None                   # v01.18 체인 분할 (local_chain.Chain) - None 이면 예전처럼 parentMatrix 를 굽는다
        self.B = None                       # v01.18 (N,4,4) 경계 worldMatrix (체인이 있고 경계가 있을 때)
        self.view = False                   # v01.23 보기 전용 (사용자가 고름) - 키 점 · 고르기 · 끌기 · 획 없음
        self.t_baked = False                # v01.23 자기 translate 가 구동된다(컨스트레인트 · 표현식 …) → translate 도 굽는다, 늘 보기 전용
        self.TB = None                      # v01.23 (N,3) 구운 translate (내부 단위)
        self._pending_T = None

    # ---------------------------------------------------------------- 이름
    @property
    def key(self):
        """그리기 데이터 키 (UUID - 리네임 · 리페어런트 뒤에도 같다)."""
        return self.uuid or self.node

    def resolve(self):
        """UUID 로 지금 롱네임을 되찾는다. 씬에 없으면 None."""
        if self.uuid:
            found = cmds.ls(self.uuid, long=True) or []
            if found:
                self.node = found[0]
                return self.node
            return None
        return self.node if cmds.objExists(self.node) else None

    @property
    def label(self):
        return ch.short_name(self.node)

    @property
    def locked(self):
        return bool(self.lock_reason)

    # ---------------------------------------------------------------- 보기 전용 (v01.23, live upstream 계획서 §9 V1)
    @property
    def is_view(self):
        """그리기만 하는 경로 - 사용자가 View 로 골랐거나, 자기 translate 가 구동돼 키로 고칠 수 없다."""
        return bool(self.view or self.t_baked)

    @property
    def editable(self):
        """키 점 · 프레임 점 고르기 · 끌기 · 매니퓰레이터 · Speed 획을 받는 경로."""
        return not self.locked and not self.is_view

    @property
    def t_plug(self):
        return "{0}.translate".format(self.node) if self.t_baked else None

    def _driven_translate(self, channels=None):
        chans = channels or self.channels
        return any(a.state == "driven" for a in chans.axes)

    # ---------------------------------------------------------------- 만들기
    def _frames(self):
        times = {round(float(f), TIME_ROUND): float(f) for f in range(self.start, self.end + 1)}
        for t in self.channels.key_times():
            if self.start - 1e-6 <= t <= self.end + 1e-6:
                times.setdefault(round(t, TIME_ROUND), t)
        return [times[k] for k in sorted(times)]

    def rebake(self, progress=None):
        """부모 공간 + 피벗 보정 굽기 (프레임마다 DG 문맥 평가)."""
        if self.resolve() is None:
            return False
        self._read_static()
        raw, weights = bake_raw([self], self.times, progress=progress, layers=self.channels.layers_used())
        self._take_bake(raw.get(self.key), weights)
        return True

    def _read_static(self):
        self.channels = ch.Channels(self.node, self.layer)
        self.lock_reason = self.channels.lock_reason()
        self.t_baked = self._driven_translate()
        self.c = np.array(parent_space.pivot_offset(self.node), dtype="float64")
        self.times = self._frames()
        self._read_chain()

    # ---------------------------------------------------------------- 체인 분할 (v01.18, live upstream 계획서 §3-3)
    def _read_chain(self):
        """키로만 움직이는 조상이 하나라도 있으면 체인 분할. 아니면 None (parentMatrix 굽기)."""
        self.chain = None
        try:
            chain = local_chain.Chain(self.node)
        except Exception:                                  # noqa: BLE001 - 분류 실패 = 예전 방식 (느릴 뿐 맞다)
            return
        if chain.usable and chain.depth > 0:
            self.chain = chain

    @property
    def bake_plug(self):
        """시간 문맥으로 구울 plug. 체인이 맨 위까지 닿으면 None (PM 은 굽지 않는다)."""
        if self.chain is None:
            return "{0}.parentMatrix[0]".format(self.node)
        if self.chain.boundary:
            return "{0}.worldMatrix[0]".format(self.chain.boundary)
        return None

    def _compose(self):
        self.PM = self.chain.compose(self.times, self.B)
        self.PMinv = np.linalg.inv(self.PM)

    def recompose(self):
        """체인 커브가 바뀌었을 때: 굽지 않고 다시 합성 (ms). 실제로 바뀐 행 수."""
        old = None if self.PM is None else self.PM.copy()
        self._compose()
        self._evaluate()
        if old is None or old.shape != self.PM.shape:
            return len(self.times)
        return int(np.count_nonzero(np.abs(self.PM - old).reshape(len(self.times), -1).max(axis=1) > 1e-12))

    def _take_bake(self, raw, weights):
        if self.chain is not None:
            self.B = raw
            self._compose()
        else:
            self.PM = raw
            self.PMinv = np.linalg.inv(self.PM)
        self.W = dict(weights)
        self.TB = self._pending_T if self.t_baked else None
        self._pending_T = None
        self.dirty_bake = False
        self._watch_upstream()
        self._evaluate()

    # ---------------------------------------------------------------- 상류 (v01.16, live upstream 계획서 §3-1 ~ §3-4)
    def _watch_upstream(self):
        """굽기 직후 상류 커브와 그 샘플을 기억한다 (실제 씬 739 노드 · 398 커브 : 걷기 4 ms + 샘플 4 ms)."""
        try:
            walker = self._walker()
            self.up = walker()
            self.fp = upstream.Fingerprint(self.up, self.times, walker=walker)
        except Exception:                                  # noqa: BLE001 - 상류를 모르면 자동 추종만 안 된다(Refresh 는 된다)
            self.up = None
            self.fp = None

    def _walker(self):
        """상류를 걷는 함수. 체인이 있으면 경계부터(경계 자신 포함) + 체인 노드는 집합에만 (거기 새 커브 = rewalk)."""
        layers = self.channels.layers_used()
        starts = []
        if self.t_baked:                                   # v01.23 자기 translate 를 구동하는 것(컨스트레인트 등)도 상류
            for a in self.channels.axes:
                src = a.plug.source()
                if not src.isNull:
                    starts.append(src.node())
        if self.chain is None:
            return lambda: upstream.walk(self.node, layers, extra_starts=starts)
        start = self.chain.boundary or ""
        extra = self.chain.node_hashes()
        return lambda: upstream.walk(self.node, layers, start=start, exclude=self.node, extra_nodes=extra,
                                     extra_starts=starts)

    def upstream_dirty(self, curves=None):
        """(상태, 행). 상태 = "none" (PM 그대로) / "rows" (그 행만 다시 굽기) / "chain" (굽지 않고 재합성) / "full" (다시 걷고 전부 굽기).
        curves = 바뀐 애님 커브 MObject 목록, None 이면 상류 전부 비교 (undo / redo).
        "rows" 도 끝에 재합성하므로 체인 커브가 함께 바뀐 경우를 덮는다."""
        if self.fp is None or self.PM is None:
            return "full", []
        chain_hit = False
        if self.chain is not None and curves is not None:
            # 체인 커브는 지문에 없다 - 그대로 넘기면 "상류(체인) 노드에 꽂힌 처음 보는 커브" 로 보여 전부 굽기가 됐다
            hashes = self.chain.curve_hashes()
            rest = [o for o in curves if upstream._hash(o) not in hashes]
            chain_hit = len(rest) != len(curves)
            curves = rest
        # v01.27 - 전부 비교(curves=None, undo · 끄는 중 커브 패스)에서도 체인 커브는 뺀다. 걷기가 노드 단위라 체인 컨트롤에 가중치 속성이
        # 있으면(spear_xx_ctl) 그 노드의 TRS 커브까지 경계 상류로 잡혀, 체인 편집이 경계 다시 굽기(28 행, 0.045 s)가 됐다 - 목록 방식과 같게
        skip = self.chain.curve_hashes() if (self.chain is not None and curves is None) else ()
        rows, rewalk = self.fp.dirty_rows(curves, node=self.node, layers=self.channels.layers_used(), skip=skip)
        if rewalk:
            return "full", []
        if self.chain is not None and self.t_baked and (chain_hit or curves is None):
            # v01.23 - 구동되는 translate(컨스트레인트 등)는 부모 역행렬로 보정하므로 체인 조상에도 의존한다 → 재합성으로
            # 부모 공간이 달라진 행은 translate 를 다시 굽는다 (안 그러면 1.58 어긋남, test_view_mode)
            new_pm = self.chain.compose(self.times, self.B)
            moved = np.abs(new_pm - self.PM).reshape(len(self.times), -1).max(axis=1) > 1e-12
            rows = sorted(set(rows) | {int(i) for i in np.nonzero(moved)[0]})
        if rows:
            return "rows", rows                            # take_rows 가 재합성까지 한다 (체인 커브가 함께 바뀌었어도)
        if self.chain is not None and (chain_hit or curves is None):
            return "chain", []                             # None = 무엇이 바뀌었는지 모른다 - 재합성은 싸다
        return "none", []

    # ---------------------------------------------------------------- 키가 아닌 수정 감지 (v01.25, 계획서 §9 V2)
    def live_point(self):
        """현재 시간 · 일반 문맥(뷰포트가 그리는 값)의 회전 피벗 월드 위치 (3,) 내부 단위. 실패하면 None."""
        try:
            sel = om.MSelectionList()
            sel.add(self.node)
            p = om.MFnTransform(sel.getDagPath(0)).rotatePivot(om.MSpace.kWorld)
        except Exception:                                  # noqa: BLE001
            return None
        return np.array([p.x, p.y, p.z], dtype="float64")

    def probe_points(self, rows):
        """rows 행의 점을 지금 씬으로 다시 계산만 한다 (캐시는 안 바꾼다). (len(rows), 3). prime 뒤 굽기.
        **체인 분할을 쓰지 않고 대상 parentMatrix 를 직접 굽는다** - 체인은 분류 때 읽은 상수(조상의 정적 값)를 쓰므로,
        그 상수가 바뀐 경우 확인값도 같이 낡아 "포즈" 로 오판했다(holder.scaleX, test_live_detect)."""
        rows = list(rows)
        times = [self.times[r] for r in rows]
        pm_plug = "{0}.parentMatrix[0]".format(self.node)
        plugs = [pm_plug] + ([self.t_plug] if self.t_baked else [])
        vals, weights = parent_space.bake_plugs(plugs, times, layers=list(self.W), prime=True)
        pm = vals[pm_plug]
        if self.t_baked:
            T = vals[self.t_plug]
        else:
            T = self.channels.values(times, {L: weights[L] for L in self.W if L in weights})
        local = np.hstack([self.c + T, np.ones((len(rows), 1))])
        return np.einsum("ni,nij->nj", local, pm)[:, :3]

    # ---------------------------------------------------------------- 나눠 굽기 (v01.26, 계획서 §9 V3)
    def make_shadow(self):
        """전부 다시 굽기를 나눠 하기 위한 새 캐시 (다시 분류까지 한 상태, 아직 안 구움). 시간 목록이 달라졌으면 None
        (그때는 바로 굽는다 - 행을 맞출 수 없다)."""
        sh = PathCache(self.node, self.start, self.end, layer=self.layer)
        sh.view = self.view
        if sh.resolve() is None:
            return None
        sh._read_static()
        if sh.times != self.times:
            return None
        n = len(sh.times)
        eye = np.tile(np.eye(4), (n, 1, 1))
        if sh.chain is not None:
            sh.B = eye.copy() if sh.chain.boundary else None
            sh._compose()
        else:
            sh.PM = eye.copy()
            sh.PMinv = eye.copy()
        sh.W = {L: (np.ones(n), np.ones(n)) for L in sh.channels.layers_used()}
        sh.TB = np.zeros((n, 3)) if sh.t_baked else None
        sh.dirty_bake = True                               # 다 굽기 전까지
        sh._evaluate()
        return sh

    def finish_shadow(self):
        """그림자 캐시를 다 구웠다 - 상류 지문을 만들고 쓸 수 있는 상태로."""
        self.dirty_bake = False
        self._watch_upstream()
        self._evaluate()

    def size(self):
        """경로 크기 (허용 오차 기준)."""
        if self.points is None or not len(self.points):
            return 1.0
        return max(1.0, float(np.abs(self.points.max(axis=0) - self.points.min(axis=0)).max()))

    def changed_curves(self):
        """마지막 upstream_dirty 에서 값이 바뀐 상류 커브 (MObject) - 굽기 전에 dgdirty 한다."""
        return list(self.fp.changed) if self.fp is not None else []

    def current_frame_mismatch(self, frame, tol=1e-6):
        """v01.17 - 현재 프레임 하나를 **지금** 시간 문맥으로 다시 구운 값과 캐시의 차이. 그 프레임이 경로에 없으면 0.
        undo / redo 뒤의 안전판 겸 진단: 상류 비교가 무언가를 놓쳤으면 여기서 어긋난다(사용자 GUI 보고 2026-11-30).
        일반 문맥(뷰포트 값)과 비교하지 않는다 - 키 없이 컨트롤을 옮겨 둔 상태(커브 ≠ 속성 값)마다 헛경고가 났다(실측)."""
        row = self.row_of(frame)
        if row is None or self.PM is None or self.resolve() is None:
            return 0.0
        # 체인과 무관하게 대상 parentMatrix 그 자체와 비교. v01.21 - getAttr -time 으로 (v01.17 은 시간 문맥으로 확인해서
        # undo 직후의 같은 낡은 값끼리 비교 → 어긋남을 못 봤다, U0 로그)
        # v01.22 - 다른 시간을 먼저 한 번 평가(prime)한 뒤 읽는다 (v01.21 의 getAttr 만으로는 같은 낡은 값이었다 - §10-9)
        pms, _w = parent_space.bake_plugs(["{0}.parentMatrix[0]".format(self.node)], [self.times[row]], keys=[self.node],
                                          prime=True)
        return float(np.abs(np.asarray(pms[self.node][0]) - self.PM[row]).max())

    def take_rows(self, rows, pm, weights):
        """부분 굽기 결과(rows 행의 PM · 레이어 가중치)를 넣고 다시 평가."""
        rows = list(rows)
        if self.chain is not None:
            if self.B is not None and pm is not None:
                self.B[rows] = pm
            self._compose()                                # 체인 커브도 지금 값으로 (ms)
        else:
            self.PM[rows] = pm
            self.PMinv[rows] = np.linalg.inv(pm)
        for L, (wa, wb) in weights.items():
            if L in self.W:
                self.W[L][0][rows] = wa
                self.W[L][1][rows] = wb
        if self.t_baked and self.TB is not None and self._pending_T is not None:
            self.TB[rows] = self._pending_T
        self._pending_T = None
        self._evaluate()

    def rebake_rows(self, rows, progress=None):
        """rows 행만 다시 굽는다 (그 시간들만 시간 문맥 평가)."""
        if not rows or self.resolve() is None:
            return False
        times = [self.times[r] for r in rows]
        raw, weights = bake_raw([self], times, progress=progress, layers=list(self.W))
        self.take_rows(rows, raw.get(self.key), weights)
        return True

    def _evaluate(self):
        """커브 → 최종 translate · β · 점 · 키 (굽기 없음)."""
        self.T = self.channels.values(self.times, self.W)
        if self.t_baked and self.TB is not None and len(self.TB) == len(self.times):
            self.T = self.TB.copy()                        # v01.23 구동되는 translate = 구운 값 (예전엔 현재 값 상수 - 경로가 틀렸다)
        self.beta = self.channels.coefficients(self.times, self.W)
        self._no_effect_lock()
        self._points()
        self._keys()

    def _no_effect_lock(self):
        """편집 레이어가 이 대상의 움직임에 전혀 영향을 주지 않으면(뮤트 · 가중치 0 · 위 override 가 다 가림) 잠근다."""
        if self.lock_reason or self.beta is None:
            return
        mask = self.channels.editable_mask()
        cols = [i for i, m in enumerate(mask) if m]
        if cols and np.all(np.abs(self.beta[:, cols]) < BETA_EPS):
            self.lock_reason = ("The animation layer {0} has no effect here (muted, weight 0, or covered by an "
                                "override layer above)".format(self.channels.layer))

    def set_layer(self, layer):
        """편집 레이어를 바꾼다. 가중치가 이미 구워져 있으면 굽지 않는다 - 다시 굽기가 필요하면 False."""
        self.layer = layer
        if self.resolve() is None:
            return False
        self.channels = ch.Channels(self.node, self.layer)
        self.lock_reason = self.channels.lock_reason()
        if self.PM is None or any(L not in self.W for L in self.channels.layers_used()) or                 self._frames() != self.times or self._driven_translate() != self.t_baked:
            self.dirty_bake = True
            return False
        self._evaluate()
        return True

    def refresh(self):
        """커브만 다시 평가 (굽기 없음). 범위 밖으로 키가 늘었거나 시간이 달라지면 False(다시 굽기 필요)."""
        if self.resolve() is None:
            return False
        self.channels = ch.Channels(self.node, self.layer)
        self.lock_reason = self.channels.lock_reason()
        self.c = np.array(parent_space.pivot_offset(self.node), dtype="float64")     # 피벗을 옮겼을 수도
        if self.dirty_bake or self.PM is None or self._frames() != self.times or                 any(L not in self.W for L in self.channels.layers_used()) or                 self._driven_translate() != self.t_baked:
            return False
        self._evaluate()
        return True

    def _points(self):
        n = len(self.times)
        local = np.hstack([self.c + self.T, np.ones((n, 1))])
        self.points = np.einsum("ni,nij->nj", local, self.PM)[:, :3]

    def _keys(self):
        row_of = {round(t, TIME_ROUND): i for i, t in enumerate(self.times)}
        mask = self.channels.editable_mask()
        keys = []
        for t in self.channels.key_times():
            row = row_of.get(round(t, TIME_ROUND))
            if row is None:
                continue
            idx = self.channels.key_indices(t)
            partial = any(m and i < 0 for m, i in zip(mask, idx))
            keys.append(PathKey(t, row, partial))
        self.keys = keys

    # ---------------------------------------------------------------- 질의
    def key_points(self):
        if not self.keys:
            return np.zeros((0, 3))
        return self.points[[k.row for k in self.keys]]

    def row_of(self, t):
        rt = round(t, TIME_ROUND)
        for i, tt in enumerate(self.times):
            if round(tt, TIME_ROUND) == rt:
                return i
        return None

    def point_at(self, t):
        row = self.row_of(t)
        return None if row is None else self.points[row].copy()

    def solve(self, row, world):
        """월드 점 world 에 피벗이 오게 하는 **편집 레이어 값** (3,). 정확한 역산. 움직일 수 없는 축은 NaN."""
        local = np.append(np.asarray(world, dtype="float64"), 1.0) @ self.PMinv[row]
        wanted = local[:3] - self.c                                  # 필요한 최종 translate
        now = self.channels.layer_values([self.times[row]])[0]       # 편집 레이어의 지금 값
        beta = self.beta[row] if self.beta is not None else np.ones(3)
        out = np.full(3, np.nan)
        ok = np.abs(beta) >= BETA_EPS
        out[ok] = now[ok] + (wanted[ok] - self.T[row][ok]) / beta[ok]
        return out


def rebake_rows_many(items, progress=None, method=parent_space.METHOD_CONTEXT, prime=False):
    """[(cache, rows)] 의 부분 굽기를 한 번에 (같은 경로 시간끼리 프레임 바깥 루프 - 행은 합집합).
    합집합이라 어떤 경로는 바뀌지 않은 행도 다시 굽는다 - 값이 같으니 상관없다."""
    groups = {}
    for c, rows in items:
        if c.resolve() is None or not rows:
            continue
        g = groups.setdefault(tuple(c.times), ([], set(), []))
        g[0].append(c)
        g[1].update(rows)
        for L in c.W:
            if L not in g[2]:
                g[2].append(L)
    for times, (members, rows, layers) in groups.items():
        rows = sorted(rows)
        raw, weights = bake_raw(members, [times[r] for r in rows], progress=progress, layers=layers, method=method,
                                prime=prime)
        for c in members:
            c.take_rows(rows, raw.get(c.key), {L: weights[L] for L in c.W if L in weights})


def bake_raw(caches, times, progress=None, layers=(), method=parent_space.METHOD_CONTEXT, prime=False):
    """({경로 키: (N,4,4)}, 레이어 가중치) - 경로마다 bake_plug (parentMatrix 또는 경계 worldMatrix) 를 한 루프로.
    같은 plug(같은 경계)를 쓰는 경로는 한 번만 평가한다. 구울 것이 없으면(체인이 맨 위까지) 평가하지 않는다."""
    plugs = []
    for c in caches:
        for p in (c.bake_plug, c.t_plug):                  # v01.23 구동되는 translate 도 같은 루프에서 (평가를 한 번 더 하지 않는다)
            if p and p not in plugs:
                plugs.append(p)
    if not plugs and not layers:
        return {}, {}
    vals, weights = parent_space.bake_plugs(plugs, times, progress=progress, layers=layers, method=method, prime=prime)
    out = {}
    for c in caches:
        p = c.bake_plug
        if p:
            out[c.key] = vals[p] if len({cc.key for cc in caches if cc.bake_plug == p}) == 1 else vals[p].copy()
        if c.t_plug:
            c._pending_T = vals[c.t_plug].copy()
    return out, weights


def bake_many(caches, progress=None, method=parent_space.METHOD_CONTEXT, prime=False):
    """여러 경로를 한 번에 굽는다 (프레임 바깥 루프 - 같은 범위끼리 묶는다)."""
    groups = {}
    for c in caches:
        if c.resolve() is None:
            continue
        c._read_static()
        groups.setdefault(tuple(c.times), []).append(c)
    for times, members in groups.items():
        layers = []
        for c in members:
            for L in c.channels.layers_used():
                if L not in layers:
                    layers.append(L)
        raw, weights = bake_raw(members, list(times), progress=progress, layers=layers, method=method, prime=prime)
        for c in members:
            c._take_bake(raw.get(c.key), weights)
