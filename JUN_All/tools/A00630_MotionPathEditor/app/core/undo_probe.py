# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00630_MotionPathEditor - undo 뒤 진단 (live upstream 계획서 §10-3 U0, v01.19 · U0b v01.20)
"""
사용자 GUI 보고: 위쪽 컨트롤(팔 · 손목 쪽) 편집은 경로가 따라오는데 **Ctrl+Z 뒤에는 복구되지 않는다**(Refresh 하면 맞음).
헤드리스로는 재현이 안 돼 GUI 에서 원인을 가르는 진단. 툴 창 `Debug > Undo probe (log)` 를 켜면 undo / redo 뒤 갱신이 끝날 때마다:

    대상 parentMatrix 를 프레임 f 에서 네 가지로 읽어 서로 비교해 로그에 남긴다 (행렬 원소 최대 차이)
      tool   : 툴이 들고 있는 값 (경로가 그려진 값)
      ctx    : 시간 문맥 굽기 (MDGContext - 툴이 쓰는 방법)
      move   : 시간 이동 (MAnimControl.setCurrentTime 으로 그 프레임에 갔다가 돌아옴 - 재생과 같은 평가, 정답 기준)
      normal : 현재 프레임만 - 일반 문맥(뷰포트가 그리는 값)
    프레임 f = 현재 프레임 + 이번 undo 로 다시 구운 행 중 둘 (처음 · 가운데)

단계: idle(툴 갱신 직후) → +100 ms → +500 ms → +500 ms 에 상류 노드 전부 `dgdirty -allPlugs` 뒤 ctx 한 번 더.
읽는 법 (계획서 §10-3):
    ctx≈move 가 시간이 지나며 맞아짐 → 기다리면 된다 (후보 A)
    dgdirty 단계에서만 ctx≈move → 상류 전체 dirty (후보 B)
    ctx 가 계속 move 와 다름 → undo 뒤만 시간 이동으로 굽기 (후보 C)
    tool≈ctx≈move 인데 화면이 틀림 → 그리기 쪽 문제
진단은 씬을 바꾸지 않는다(시간은 원래대로, dgdirty 는 다시 계산 표시만). undo 큐에도 들어가지 않는다.
"""

import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma
import maya.cmds as cmds

try:
    import numpy as np
except Exception:                                          # noqa: BLE001
    np = None

from . import parent_space
from .anim_channels import ui_time

MAX_PATHS = 3


def _rows(m):
    return np.array([[m.getElement(r, c) for c in range(4)] for r in range(4)], dtype="float64")


def _plug(node, attr):
    sel = om.MSelectionList()
    sel.add("{0}.{1}".format(node, attr))
    return sel.getPlug(0)


def read_normal(node):
    """현재 시간 · 일반 문맥 parentMatrix[0]."""
    return _rows(om.MFnMatrixData(_plug(node, "parentMatrix[0]").asMObject()).matrix())


def read_ctx(node, frame):
    return np.asarray(parent_space.bake([node], [frame])[0][node][0], dtype="float64")


def read_by_time_move(node, frames, away=7.0):
    """{frame: (4,4)} - **다른 프레임(f + away)에 먼저 갔다가** 그 프레임으로 옮겨 일반 문맥으로 읽고, 원래 시간으로 돌아온다 (undo 큐 밖).
    v01.19 첫 판은 현재 프레임에서 바로 읽어 move = normal 이 되어 독립된 정답이 아니었다(U0 첫 로그) → U0b 에서 먼저 떠난다."""
    keep = oma.MAnimControl.currentTime()
    plug = _plug(node, "parentMatrix[0]")
    out = {}
    try:
        for f in frames:
            oma.MAnimControl.setCurrentTime(ui_time(f + away))
            om.MFnMatrixData(plug.asMObject()).matrix()          # 떠난 프레임에서 한 번 평가
            oma.MAnimControl.setCurrentTime(ui_time(f))
            out[f] = _rows(om.MFnMatrixData(plug.asMObject()).matrix())
    finally:
        oma.MAnimControl.setCurrentTime(keep)
    return out


def read_getattr_time(node, frame):
    """cmds.getAttr -time (마야의 또 다른 시간 지정 읽기)."""
    try:
        v = cmds.getAttr("{0}.parentMatrix[0]".format(node), time=frame)
    except Exception:                                      # noqa: BLE001
        return None
    return np.array(v, dtype="float64").reshape(4, 4)


def scene_state():
    """평가 환경 한 줄 (EM 모드 · 캐시 재생 · 시간 단위)."""
    parts = []
    try:
        parts.append("EM=" + "/".join(str(x) for x in cmds.evaluationManager(q=True, mode=True)))
    except Exception:                                      # noqa: BLE001
        parts.append("EM=?")
    try:
        parts.append("cachedPlayback={0}".format(bool(cmds.evaluator(name="cache", q=True, enable=True))))
    except Exception:                                      # noqa: BLE001
        parts.append("cachedPlayback=?")
    try:
        parts.append("time unit=" + cmds.currentUnit(q=True, time=True))
    except Exception:                                      # noqa: BLE001
        pass
    return ", ".join(parts)


def _gap(a, b):
    if a is None or b is None:
        return None
    return float(np.abs(np.asarray(a) - np.asarray(b)).max())


def _fmt(v):
    return "-" if v is None else "{0:.3g}".format(v)


class UndoProbe(object):
    """한 번의 undo / redo 에 대한 진단. stage(name) 를 단계마다 부른다 (UI 가 타이머로)."""

    def __init__(self, manager, watcher=None, log=None):
        self.manager = manager
        self.watcher = watcher
        self.log = log or manager.log
        self.targets = []           # [(cache, [frame])]

    def begin(self):
        """undo 뒤 툴 갱신이 끝난 직후 - 볼 경로 · 프레임을 정하고 갱신 결과를 적는다."""
        m = self.manager
        frame = cmds.currentTime(q=True)
        self.targets = []
        for c in m.cache_list()[:MAX_PATHS]:
            if c.PM is None:
                continue
            frames = []
            if c.row_of(frame) is not None:
                frames.append(c.times[c.row_of(frame)])
            rows = m.last_rows.get(c.key) or []
            picks = rows[:1] + rows[len(rows) // 2:len(rows) // 2 + 1]
            if picks:                                      # U0b - 다시 구운 행이 하나뿐이어도 이웃(±2) 을 함께 (안 바뀐 프레임의 기준)
                picks += [picks[0] - 2, picks[0] + 2]
            for r in picks:
                if 0 <= r < len(c.times) and c.times[r] not in frames:
                    frames.append(c.times[r])
            self.targets.append((c, frames))
        parts, rows, fulls = m.last_follow
        self.log("[UndoProbe] " + scene_state())
        self.log("[UndoProbe] after undo/redo the tool re-baked {0} frame(s) on {1} path(s), {2} fully; "
                 "recomposed {3} chain path(s), bake method = {4}. Comparing (max matrix difference, 'move' = truth):".format(
                     rows, parts, fulls, m.last_chain[0], getattr(m, "last_method", "?")))
        self.log("[UndoProbe]   tool = drawn path, ctx = time-context bake (what the tool uses), getAttr = getAttr -time, "
                 "move = go to another frame then to f (truth), ctx2 = ctx again after that move, normal = viewport")
        if not self.targets:
            self.log("[UndoProbe] nothing to check (no path or the current frame is outside every path).")

    def stage(self, name, dirty_all=False):
        if dirty_all:
            names = self._upstream_names()
            if names:
                try:
                    cmds.dgdirty(names, allPlugs=True)
                except Exception as exc:                   # noqa: BLE001
                    self.log("[UndoProbe] dgdirty failed : {0}".format(exc))
            self.log("[UndoProbe {0}] dgdirty -allPlugs on {1} upstream node(s)".format(name, len(names)))
        busy = self.watcher.busy if self.watcher is not None else False
        if self.watcher is not None:
            self.watcher.busy = True                       # 시간 이동이 timeChanged 로 다시 그리지 않게
        try:
            now = cmds.currentTime(q=True)
            for c, frames in self.targets:
                if c.resolve() is None or not frames:
                    continue
                rebaked = set(self.manager.last_rows.get(c.key) or [])
                normal_now = read_normal(c.node)           # 시간을 옮기기 전에 (뷰포트 값)
                ctx_first = {f: read_ctx(c.node, f) for f in frames}
                got = {f: read_getattr_time(c.node, f) for f in frames}
                moved = read_by_time_move(c.node, frames)
                for f in frames:
                    row = c.row_of(f)
                    tool = c.PM[row] if row is not None else None
                    ctx = ctx_first[f]
                    ctx2 = read_ctx(c.node, f)             # 그 프레임에 다녀온 뒤 시간 문맥 다시 (Refresh 가 맞아지는 이유 가리기)
                    mv = moved.get(f)
                    normal = normal_now if abs(f - now) < 1e-6 else None
                    tags = []
                    if abs(f - now) < 1e-6:
                        tags.append("current")
                    tags.append("re-baked" if row in rebaked else "neighbour")
                    self.log("[UndoProbe {0}] {1} f={2:g} ({3}) : tool-move={4}  ctx-move={5}  getAttr-move={6}  "
                             "ctx2-move={7}  normal-move={8}  tool-ctx={9}".format(
                                 name, c.label, f, ", ".join(tags), _fmt(_gap(tool, mv)), _fmt(_gap(ctx, mv)),
                                 _fmt(_gap(got[f], mv)), _fmt(_gap(ctx2, mv)), _fmt(_gap(normal, mv)),
                                 _fmt(_gap(tool, ctx))))
        finally:
            if self.watcher is not None:
                self.watcher.busy = busy

    def _upstream_names(self):
        out = []
        for c, _frames in self.targets:
            up = c.up
            if up is None:
                continue
            for h in getattr(up, "handles", {}).values():
                if h.isValid() and h.isAlive():
                    try:
                        o = h.object()
                        if o.hasFn(om.MFn.kDagNode):       # 같은 짧은 이름이 여럿일 수 있다 - DAG 는 전체 경로로
                            out.append(om.MFnDagNode(o).fullPathName())
                        else:
                            out.append(om.MFnDependencyNode(o).name())
                    except Exception:                      # noqa: BLE001
                        pass
        return sorted(set(out))
