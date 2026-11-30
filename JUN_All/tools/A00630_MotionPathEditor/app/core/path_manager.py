# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00630_MotionPathEditor - 경로들 · 키 선택 · 그리기 (툴 창 · 편집 컨텍스트 · 감시가 함께 쓴다)
"""
PathManager 하나가 툴의 상태를 다 가진다:
    caches     : {경로 키(UUID): PathCache}
    nodes      : {경로 키: 그리기 노드 트랜스폼}
    selection  : {경로 키: {시간}} - 키 시간 또는 프레임 점 시간 (v01.09 - 프레임 점도 고른다)
    settings   : 범위 · 표시 · 드래그 평면
    preview    : {경로 키: (N,3)} 그래프 Smooth 를 칠하는 동안 보여 줄 새 점 (원래 선은 회색으로 함께) - v01.04
    listeners  : redraw 끝에 부르는 함수들 (속도 그래프가 따라 그린다) - v01.04

씬을 바꾸는 것은 키 값뿐이고(편집 세션), 그리기 노드는 undo 큐 밖에서 만든다(draw_nodes).
"""

import numpy as np

import maya.cmds as cmds

from . import anim_channels as ch
from . import draw_bridge
from . import draw_nodes
from . import falloff
from . import gizmo
from . import parent_space
from . import path_cache as pc

RANGE_PLAYBACK = "playback"
RANGE_SCENE = "scene"
RANGE_CUSTOM = "custom"

DEFAULT_SETTINGS = {
    "range": RANGE_PLAYBACK,
    "custom_start": 1,
    "custom_end": 120,
    "show_dots": True,
    "show_keys": True,
    "show_numbers": False,
    "line_width": 2.0,
    "dot_size": 4.0,
    "key_size": 9.0,
    "plane": "view",
    "edit_layer": "",              # v01.03 편집할 애니메이션 레이어 ("" = Base)
    # v01.04 속도 그래프 (Speed 탭)
    "graph_mode": "speed",         # speed / position / accel
    "graph_range": "path",         # path / selected / around / custom (v01.06)
    "graph_start": 1,              # v01.06 그래프 Custom 범위 (프레임)
    "graph_end": 120,
    "graph_per_second": False,
    "brush_mode": "speed",         # speed (타이밍만) / shape (모양)
    "brush_radius": 8.0,           # 프레임
    "brush_strength": 0.5,
    "whole_pose": False,           # 속도 획이 rotate · scale 도 같은 시간 왜곡으로 (원본: 끔)
    "fit_tolerance": 0.1,          # % (경로 크기 대비) - refit 허용 오차
    # v01.09 폴오프 (매니퓰레이터 · 폴오프 계획서 §3-2)
    "falloff_on": False,
    "falloff_radius": 8.0,         # 프레임 (경로를 따라 잰 거리)
    "falloff_curve": "",           # json (falloff.curve_to_text), "" = Smooth 프리셋
    # v01.11 매니퓰레이터 (계획서 §3-4)
    "manip_mode": "move",          # move / rotate
    "manip_axes": "world",         # world / path (고른 점 자리의 접선 · 위 · 옆)
    # v01.16 위쪽 컨트롤러 편집에 경로가 따라온다 (live upstream 계획서)
    "follow_upstream": True,
    # v01.23 새로 올린 경로를 보기 전용(View)으로
    "new_paths_view": False,
}


class PathManager(object):

    def __init__(self, log=None):
        self.caches = {}
        self.nodes = {}
        self.order = []
        self.selection = {}
        self.settings = dict(DEFAULT_SETTINGS)
        self.log = log or (lambda text: None)
        self.view_refresh = None        # GUI 에서 뷰를 다시 그리는 함수 (헤드리스는 None)
        self.saving = False
        self.preview = {}
        self.listeners = []
        self._lut_key = None
        self._lut = None
        self.gizmo_on = False           # v01.11 편집 컨텍스트가 켜져 있으면 고른 점에 매니퓰레이터를 그린다
        self.gizmo_active = None        # 끄는 중인 부분 (노랑)
        self.gizmo_hover = None         # v01.14 마우스가 올라간 부분 (굵게)
        self.gizmo_pivot = None         # 끄는 중 피벗 (이동하면 따라간다) - None 이면 고른 점의 무게중심
        self.gizmo_axes = None          # 끄는 중 축 고정 (Path 축이 끄는 동안 돌지 않게)
        self.last_follow = (0, 0, 0)    # v01.16 마지막 refresh_all : (부분 굽기 경로 수, 굽은 행 수, 전부 굽기 경로 수)
        self.last_chain = (0, 0)        # v01.18 마지막 refresh_all : (굽지 않고 재합성한 경로 수, 바뀐 행 수)
        self.last_rows = {}             # v01.19 마지막 refresh_all 에서 다시 구운 행 {경로 키: [행]} (undo 진단)
        self.last_method = "context"    # v01.21 마지막 refresh_all 의 굽기 방법 (undo / redo 뒤 = getattr)
        self.view_keys = set()          # v01.23 사용자가 View 로 고른 경로 (UUID) - 목록에서 뺐다 넣어도 기억
        self.live = {}                  # v01.25 {경로 키: (3,)} View 경로의 현재 점을 실제 위치로 (키 없는 포즈 - 시간이 바뀌면 지움)
        self.last_live = (0, 0)         # v01.25 마지막 check_live : (영구 변화로 다시 구운 경로, 키 없는 포즈 경로)

    # ---------------------------------------------------------------- 범위
    def frame_range(self):
        mode = self.settings["range"]
        if mode == RANGE_SCENE:
            return int(cmds.playbackOptions(q=True, animationStartTime=True)), \
                int(cmds.playbackOptions(q=True, animationEndTime=True))
        if mode == RANGE_CUSTOM:
            s, e = int(self.settings["custom_start"]), int(self.settings["custom_end"])
            return min(s, e), max(s, e)
        return int(cmds.playbackOptions(q=True, minTime=True)), int(cmds.playbackOptions(q=True, maxTime=True))

    # ---------------------------------------------------------------- 대상
    def cache_list(self):
        return [self.caches[k] for k in self.order if k in self.caches]

    def set_targets(self, nodes, progress=None):
        """대상 목록을 nodes 로 맞춘다 (새로 들어온 것만 굽는다). 굽힌 수를 돌려준다."""
        start, end = self.frame_range()
        wanted = []
        for node in nodes:
            uuid = (cmds.ls(node, uuid=True) or [""])[0]
            if not uuid or cmds.objectType(node) not in ("transform", "joint") and \
                    not cmds.objectType(node, isAType="transform"):
                self.log("[SKIP] {0} : not a transform or joint.".format(node))
                continue
            if uuid not in wanted:
                wanted.append(uuid)
        for key in list(self.caches):
            if key not in wanted:
                self._remove(key)
        fresh = []
        for uuid in wanted:
            if uuid not in self.caches:
                node = (cmds.ls(uuid, long=True) or [None])[0]
                cache = pc.PathCache(node, start, end, layer=self.edit_layer())
                if self.settings.get("new_paths_view") and uuid not in self.view_keys:
                    self.view_keys.add(uuid)
                cache.view = uuid in self.view_keys
                self.caches[uuid] = cache
                fresh.append(cache)
        self.order = wanted
        if fresh:
            pc.bake_many(fresh, progress=progress)
            for c in fresh:
                self._log_mode(c)
        self.redraw()
        return len(fresh)

    def _remove(self, key):
        self.preview.pop(key, None)
        draw_nodes.delete_node(self.nodes.pop(key, None))
        draw_bridge.drop(key)
        self.caches.pop(key, None)
        self.selection.pop(key, None)

    def clear(self):
        self.preview = {}
        for key in list(self.caches):
            self._remove(key)
        self.order = []
        draw_bridge.GIZMO.clear()
        draw_nodes.delete_all()

    def _log_mode(self, c):
        if c.t_baked:
            self.log("[Info] {0} : {1} - shown view only (the path follows what drives it).".format(c.label, c.lock_reason))
        elif c.locked:
            self.log("[Info] {0} : {1}.".format(c.label, c.lock_reason))

    # ---------------------------------------------------------------- 보기 전용 (v01.23)
    def set_view(self, keys, on):
        """경로들을 View(보기 전용) / Edit 로. 바뀐 경로 수. 구동되는 대상은 늘 View 라 Edit 로 바꿔도 그대로."""
        n = 0
        for k in keys:
            c = self.caches.get(k)
            if c is None:
                continue
            if on:
                self.view_keys.add(k)
            else:
                self.view_keys.discard(k)
            if c.view != bool(on):
                c.view = bool(on)
                n += 1
            if not c.editable:
                self.selection.pop(k, None)
                self.preview.pop(k, None)
        self.redraw()
        return n

    def view_count(self):
        return sum(1 for c in self.cache_list() if c.is_view)

    # ---------------------------------------------------------------- 애니메이션 레이어 (v01.03)
    def edit_layer(self):
        """편집할 레이어 이름. 비었거나 씬에 없으면 Base."""
        name = self.settings.get("edit_layer") or ""
        if not name or ch.is_base(name) or not cmds.objExists(name):
            return ch.root_layer()
        return name

    def set_edit_layer(self, layer, progress=None):
        """편집 레이어를 바꾼다 - 경로(합친 움직임)는 그대로, 키 점 · 잠금 · 끌 때 쓰는 커브만 바뀐다. 키 선택은 비운다."""
        self.settings["edit_layer"] = "" if ch.is_base(layer) else layer
        need = []
        for c in self.cache_list():
            if not c.set_layer(self.edit_layer()):
                need.append(c)
        if need:
            pc.bake_many(need, progress=progress)
        self.selection = {}
        for c in self.cache_list():
            if c.locked and not c.is_view:
                self.log("[Info] {0} : {1}.".format(c.label, c.lock_reason))
        self.redraw()

    # ---------------------------------------------------------------- 갱신
    def rebake_all(self, progress=None):
        """범위를 다시 읽고 전부 다시 굽는다 (부모 애니메이션이 바뀌었을 때 - Refresh)."""
        start, end = self.frame_range()
        caches = self.cache_list()
        for c in caches:
            c.start, c.end = start, end
            c.layer = self.edit_layer()
            c.dirty_bake = True
        pc.bake_many(caches, progress=progress)
        self._prune_selection()
        self.redraw()

    def refresh_all(self, edited=(), after_undo=False):
        """커브를 다시 읽는다 (그래프 에디터 편집 · undo 뒤). 다시 굽기가 필요한 경로는 굽는다.

        edited (v01.16) - 위쪽(부모 공간) 커브 편집을 따라갈지:
            ()    : 따라가지 않는다 - 자기 커브만 (편집 세션이 끝난 뒤처럼 상류가 안 바뀐 게 확실할 때)
            None  : 무엇이 바뀌었는지 모른다 (undo / redo) - 상류 커브 전부를 비교
            [MObject] : 바뀐 애님 커브들 - 그 커브만 비교
        상류 커브가 바뀐 경로는 **값이 달라진 프레임만** 다시 굽는다 (전부 굽기 = 마야 Motion Trail 과 같은 비용, 계획서 §1-3).
        굽기 전에 바뀐 커브를 dgdirty 한다(v01.17).
        after_undo (v01.17) : 굽고 나서 현재 프레임의 실제 부모 행렬과 비교 - 어긋난 경로는 전부 다시 굽고 로그를 남긴다.
        """
        follow = self.settings.get("follow_upstream", True) and edited != ()
        full, partial, dirty, chains = [], [], [], []
        for c in self.cache_list():
            if c.resolve() is None:
                continue
            state, rows = c.upstream_dirty(None if edited is None else list(edited)) if follow else ("none", [])
            if state == "full":
                c.dirty_bake = True
                full.append(c)
                continue
            if not c.refresh():
                full.append(c)
                continue
            if state == "chain":
                chains.append(c)
            if rows:
                partial.append((c, rows))
                dirty.extend(c.changed_curves())
        if dirty:
            parent_space.dirty_curves(dirty)
        # v01.22 - undo / redo 직후엔 굽기 전에 다른 시간을 한 번 평가(prime) 한다. GUI 에서 undo 직후 바로 전에 평가한 시간을
        # 다시 읽으면 방법과 관계없이 undo 전 값이 나왔다(v01.21 의 getAttr -time 도 같았다 - 계획서 §10-9)
        method = parent_space.METHOD_CONTEXT
        prime = bool(after_undo)
        if partial:
            pc.rebake_rows_many(partial, method=method, prime=prime)
        if full:
            pc.bake_many(full, method=method, prime=prime)
        self.last_method = method + (" + prime" if prime else "")
        moved = 0
        for c in chains:                                   # v01.18 체인 커브만 바뀜: 굽지 않고 재합성 (ms)
            moved += c.recompose()
        self.last_follow = (len(partial), sum(len(r) for _, r in partial), len(full))
        self.last_chain = (len(chains), moved)
        self.last_rows = {c.key: list(r) for c, r in partial}
        self.live = {}                                     # v01.25 커브가 바뀌었으면 현재 점 덮어쓰기는 낡았다
        for c in full:
            self.last_rows[c.key] = list(range(len(c.times)))
        if after_undo and follow:
            self._check_current_frame()
            parts, rows, fulls = self.last_follow
            if parts or fulls:                             # GUI 진단용 한 줄 (Ctrl+Z 뒤 안 따라오면 이 줄이 찍혔는지 본다)
                self.log("[Info] Undo / redo : paths followed the upstream change ({0} frame(s){1} re-baked).".format(
                    rows, ", {0} path(s) fully".format(fulls) if fulls else ""))
        self._prune_selection()
        self.redraw()

    # ---------------------------------------------------------------- 키가 아닌 수정 감지 (v01.25, 계획서 §9 V2)
    PROBES = 3

    def check_live(self):
        """대상이 dirty 가 됐을 때 (idle). 경로마다 현재 프레임의 실제 위치 vs 경로 점:
            같다            → 아무것도 안 함 (시간 이동 · 스크럽 · 이미 따라간 커브 편집)
            다르다 → 먼 프레임 3개를 prime 뒤 다시 계산만 해 비교
                다르다      → 영구 변화(키 없는 정적 값 · 가중치 · 연결 · IK/FK 전환 …) → 다시 분류 + 전부 굽기
                같다        → 키 없는 포즈(지금 프레임만) → View 경로는 현재 점을 실제 위치로, Edit 경로는 그대로
        (영구, 포즈) 수를 돌려준다."""
        if self.saving:
            return 0, 0
        frame = cmds.currentTime(q=True)
        permanent, tweaks, changed = [], [], False
        for c in self.cache_list():
            if c.points is None or c.resolve() is None:
                continue
            row = c.row_of(frame)
            if row is None:
                continue
            live = c.live_point()
            if live is None:
                continue
            tol = 1e-6 * c.size()
            if float(np.abs(live - c.points[row]).max()) <= tol:
                if self.live.pop(c.key, None) is not None:
                    changed = True
                continue
            n = len(c.times)
            rows = sorted({r for r in (0, n // 2, n - 1) if r != row} or {row})[:self.PROBES]
            try:
                again = c.probe_points(rows)
            except Exception:                              # noqa: BLE001
                again = None
            if again is None or float(np.abs(again - c.points[rows]).max()) > tol:
                permanent.append(c)
            else:
                tweaks.append(c)
                if c.is_view:
                    self.live[c.key] = live
                    changed = True
        if permanent:
            for c in permanent:
                c.dirty_bake = True
                self.live.pop(c.key, None)
            pc.bake_many(permanent, prime=True)
            for c in permanent:
                self.log("[Info] {0} : something other than keys changed what moves it - re-baked the path.".format(
                    c.label))
            self._prune_selection()
            changed = True
        self.last_live = (len(permanent), len(tweaks))
        if changed:
            self.redraw()
        return self.last_live

    def clear_live(self):
        """시간이 바뀌었다 - 키 없는 포즈는 사라졌다."""
        if self.live:
            self.live = {}
            return True
        return False

    def _check_current_frame(self):
        """undo / redo 뒤 안전판 (v01.17): 현재 프레임의 실제 부모 행렬 ≠ 캐시면 그 경로를 전부 다시 굽는다."""
        frame = cmds.currentTime(q=True)
        bad = []
        for c in self.cache_list():
            gap = c.current_frame_mismatch(frame)
            if gap > 1e-6:
                bad.append((c, gap))
        if not bad:
            return
        for c, gap in bad:
            self.log("[WARN] {0} : the path did not match the scene after undo / redo (off by {1:.4g} at frame {2:g})"
                     " - re-baked the whole path.".format(c.label, gap, frame))
            c.dirty_bake = True
        pc.bake_many([c for c, _ in bad], prime=True)
        self.last_follow = (self.last_follow[0], self.last_follow[1], self.last_follow[2] + len(bad))

    def _prune_selection(self):
        for key, times in list(self.selection.items()):
            cache = self.caches.get(key)
            if cache is None:
                self.selection.pop(key)
                continue
            have = {round(t, 3) for t in cache.times}          # v01.09 - 키든 프레임 점이든 경로 위에 있으면 남긴다
            self.selection[key] = {t for t in times if round(t, 3) in have}

    # ---------------------------------------------------------------- 그리기
    def redraw(self):
        if self.saving:
            return
        frame = cmds.currentTime(q=True)
        s = self.settings
        for i, cache in enumerate(self.cache_list()):
            if cache.points is None:
                continue
            if cache.key not in self.nodes or not cmds.objExists(self.nodes[cache.key]):
                self.nodes[cache.key] = draw_nodes.create_node(cache.key, cache.label)[0]
            color = draw_nodes.PALETTE[i % len(draw_nodes.PALETTE)]
            preview = self.preview.get(cache.key)
            draw_bridge.put(cache.key, draw_nodes.payload(
                cache, color, self.selection.get(cache.key, ()), frame, show_dots=s["show_dots"],
                show_keys=s["show_keys"] and not cache.is_view, show_numbers=s["show_numbers"], line_width=s["line_width"],
                dot_size=s["dot_size"], key_size=s["key_size"], points=preview,
                ghost=cache.points if preview is not None else None, weights=self.weights_for(cache),
                current_point=self.live.get(cache.key)))
        self._update_gizmo()
        if self.view_refresh is not None:
            self.view_refresh()
        for fn in list(self.listeners):
            try:
                fn()
            except Exception:                              # noqa: BLE001 - 그래프가 실패해도 뷰는 그린다
                pass

    def hide_for_save(self):
        """저장 직전: 그리기 노드를 지운다 - 노드가 있으면 파일에 `requires` 플러그인 줄이 써진다."""
        self.saving = True
        for key in list(self.nodes):
            draw_nodes.delete_node(self.nodes.pop(key))

    def show_after_save(self):
        self.saving = False
        self.redraw()

    # ---------------------------------------------------------------- 선택
    def pickable(self):
        """[(cache, key)] - 그려진 키 전부 (잠긴 경로 제외)."""
        out = []
        for c in self.cache_list():
            if not c.editable or c.points is None:
                continue
            for k in c.keys:
                out.append((c, k))
        return out

    def pickable_frames(self):
        """[(cache, PathKey(partial=None))] - 키가 아닌 프레임 점 (v01.09). Frame dots 를 끄면 고르지 않는다(안 보이는 것)."""
        out = []
        if not self.settings["show_dots"]:
            return out
        for c in self.cache_list():
            if not c.editable or c.points is None:
                continue
            keyed = {k.row for k in c.keys}
            for row, t in enumerate(c.times):
                if row not in keyed:
                    out.append((c, pc.PathKey(t, row, None)))
        return out

    def select(self, picks, mode="replace"):
        """picks : [(cache, key)]. mode = replace / add / toggle / remove."""
        if mode == "replace":
            self.selection = {}
        for cache, key in picks:
            cur = self.selection.setdefault(cache.key, set())
            t = key.t
            if mode == "remove" or (mode == "toggle" and t in cur):
                cur.discard(t)
            else:
                cur.add(t)
        self.redraw()

    def selected_items(self):
        """[(cache, [키 시간])] - 편집 세션에 넘길 것."""
        out = []
        for c in self.cache_list():
            times = self.selection.get(c.key)
            if times:
                out.append((c, sorted(times)))
        return out

    def selected_count(self):
        return sum(len(v) for v in self.selection.values())

    def selection_has_frames(self):
        """고른 것 중 키가 아닌 프레임 점이 있나."""
        for c in self.cache_list():
            times = self.selection.get(c.key)
            if times:
                keyed = {round(k.t, 3) for k in c.keys}
                if any(round(t, 3) not in keyed for t in times):
                    return True
        return False

    # ---------------------------------------------------------------- 매니퓰레이터 (v01.11)
    def gizmo_frame(self):
        """(피벗 (3,), 축 (3,3)) - 고른 점들의 무게중심 · World 또는 Path 축. 고른 것이 없으면 None.
        미리보기 중이면 미리보기 점으로 (끄는 동안 기즈모가 점을 따라간다)."""
        pts, first = [], None
        for c in self.cache_list():
            times = self.selection.get(c.key)
            if not times or c.points is None or not c.editable:
                continue
            P = self.preview.get(c.key)
            P = c.points if P is None else P
            rows = [r for r in (c.row_of(t) for t in sorted(times)) if r is not None]
            if not rows:
                continue
            pts.append(P[rows])
            if first is None:
                first = (P, rows[len(rows) // 2])
        if not pts:
            return None
        pivot = np.vstack(pts).mean(axis=0)
        if self.settings.get("manip_axes") == gizmo.AXES_PATH and first is not None:
            axes = gizmo.path_frame(first[0], first[1])
        else:
            axes = np.eye(3)
        return pivot, axes

    def _update_gizmo(self):
        draw_bridge.GIZMO.clear()
        if not self.gizmo_on:
            return
        frame = self.gizmo_frame()
        caches = self.cache_list()
        if frame is None or not caches:
            return
        pivot, axes = frame
        if self.gizmo_pivot is not None:
            pivot = self.gizmo_pivot
        if self.gizmo_axes is not None:
            axes = self.gizmo_axes
        draw_bridge.GIZMO.update({"owner": caches[0].key, "pivot": np.asarray(pivot, dtype="float64"),
                                  "axes": np.asarray(axes, dtype="float64"),
                                  "mode": self.settings.get("manip_mode", gizmo.MODE_MOVE), "active": self.gizmo_active,
                                  "hover": self.gizmo_hover})

    # ---------------------------------------------------------------- 폴오프 (v01.09)
    def falloff_radius(self):
        """지금 쓰는 반경 (프레임). 꺼져 있으면 0."""
        return float(self.settings["falloff_radius"]) if self.settings["falloff_on"] else 0.0

    def falloff_table(self):
        text = self.settings.get("falloff_curve") or ""
        if self._lut is None or self._lut_key != text:
            self._lut = falloff.lut(falloff.curve_from_text(text))
            self._lut_key = text
        return self._lut

    def weights_for(self, cache):
        """(N,) 그 경로의 폴오프 가중치 - 고른 것이 없거나 폴오프가 꺼져 있으면 None."""
        times = self.selection.get(cache.key)
        if not times or cache.points is None or self.falloff_radius() <= 0:
            return None
        return falloff.weights(cache.times, times, self.falloff_radius(), self.falloff_table())

    def falloff_spans(self):
        """[(cache, [(a, b)])] - 폴오프 범위 (폴오프가 꺼져 있으면 고른 점 자체의 구간)."""
        out = []
        for c in self.cache_list():
            times = self.selection.get(c.key)
            if not times or c.points is None:
                continue
            w = falloff.weights(c.times, times, self.falloff_radius(), self.falloff_table())
            out.append((c, falloff.spans(c.times, w)))
        return out
