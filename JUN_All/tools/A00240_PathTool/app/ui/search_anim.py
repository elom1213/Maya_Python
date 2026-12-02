# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00240_PathTool - Shrink "Path Search" 애니메이션 위젯 (Qt, standalone) (v01.35 ~ v01.37)
#
# 계획서: docs/plans/A00240_PathTool_shrink_search_anim_plan.md
#
# 짙은 남색 "화면" 안에 폴더 트리를 왼쪽 -> 오른쪽 그래프로 그리고, 탐색 갈래 3 개가 목표 파일을 DFS 로 찾아 들어간다.
# 노드 24 ~ 36 개 · 깊이 5 단 + 옅은 교차선 + 배경 성좌 - 복잡해 보이게(사용자 요청).
#
# v01.36 : 탐색 갈래(lane) 3 개 동시 - 0.5 ~ 1 초 간격으로 엇갈려 출발, 목표를 찾으면(별 + 금색 경로) 곧바로 다음 목표로.
# v01.37 : **그래프가 통째로 바뀌지 않고 깊이 1 가지(branch) 하나씩 갈아 끼운다** - 탐색이 끊기지 않는다.
#   진단(400 시드): "그 순간 아무도 안 지나는 깊이 1 가지" 는 23% 의 순간에만 있고, 바꾸는 1.3 초 내내 빈 경우는 11% 뿐
#   (DFS 가 막다른 가지를 돌며 여러 가지를 건드린다). 그래서 기다리지 않고 **은퇴(retire)** 시킨다:
#     1) 바꿀 가지를 정한 순간부터 새로 출발하는 탐색은 그 가지를 빼고 계획한다
#     2) 이미 그 가지를 지나는 탐색이 흔적까지 다 끝나면(가장 빨리 끝나는 가지를 고른다)
#     3) 가지가 잎부터 사라지고, 같은 자리에 새 가지가 자라며, 나머지 노드는 새 배치로 미끄러진다
#     4) 다 자란 새 가지는 그때부터 탐색 대상
#   탐색 계획이 바뀌는 가지를 처음부터 피하므로 빛나는 탐색은 구조상 끊기지 않는다. 바퀴 끝의 전체 페이드도 없앴다.
#
# 장면은 **시각 하나로 계산**한다 - World 가 시각 순으로 Run · 가지 교체를 미리 계획해 두고(앞으로 몇 초분),
# 지난 것은 버린다. 같은 seed 면 언제 물어도 같은 그림(set_elapsed 로 되감으면 처음부터 다시 계획).
# 그림은 전부 QPainter, 외부 에셋 없음. 인터페이스는 FileTreeAnimWidget 과 같다: start() / stop() / set_elapsed() / is_running() / elapsed().

import math
import random

from Framework.qt.qt import (
    QWidget,
    QTimer,
    QElapsedTimer,
    QPainter,
    QPainterPath,
    QColor,
    QPen,
    QBrush,
    QRadialGradient,
    QLinearGradient,
    QPointF,
    QRectF,
    QSize,
    Qt,
)


# ---------------------------------------------------------------------- 시간표 (초)

BUILD = 0.7              # 처음 트리가 자라나는 시간

FWD_SEC = 0.12           # 들어가는 이동 하나
BACK_SEC = 0.055         # 되돌아오는 이동 하나 (빠르게)
FOUND_SEC = 0.45         # 발견: 목표 -> 루트로 금색이 번지는 시간
HOLD_SEC = 0.55          # 머무름: 경로 위로 빛이 한 번 흐른다
TRAIL_SEC = 0.5          # Run 이 끝난 뒤 흔적이 사라지는 시간 (그동안 다음 Run 이 이미 달린다)
REST_SEC = 0.12          # 같은 갈래의 다음 Run 까지 쉬는 틈

LANES = 3
LANE_GAP = (0.5, 1.0)    # 갈래 사이 출발 간격 (요청)

#: 한 Run 의 탐색 시간 범위 - 너무 짧으면 밋밋, 너무 길면 화면에 발견이 드물다
SEARCH_RANGE = (1.4, 3.0)

# 가지 교체 (v01.37)
FIRST_SWAP = 2.5         # 처음 교체를 정하는 시각
SWAP_GAP = (0.8, 2.0)    # 새 가지가 다 자란 뒤 다음 교체를 정할 때까지
VANISH_SEC = 0.6         # 옛 가지가 잎부터 사라지는 시간
GROW_SEC = 0.7           # 새 가지가 자라는 시간
GROW_OVERLAP = 0.15      # 옛 가지가 다 사라지기 조금 전부터 새 가지가 자란다

#: 계획을 앞당겨 두는 길이 · 지난 것을 버리는 여유
PLAN_AHEAD = 6.0
PRUNE_AFTER = 1.0

# ---------------------------------------------------------------------- 트리 크기

MAX_DEPTH = 5
NODE_RANGE = (24, 36)
LEAF_RANGE = (12, 17)

#: 노드(드라이브 · 폴더 · 파일 · 별) 크기 배율 - v01.37 사용자 요청으로 2 배
NODE_SCALE = 2.0

# ---------------------------------------------------------------------- 색

PANEL_TOP = "#0F1724"
PANEL_BOTTOM = "#16233A"
IDLE = "#3E5068"
GOLD = "#FFC857"
WHITE = "#F4FBFF"
#: 갈래 색 (밝은 색, 막다른 가지가 식은 색)
LANE_COLORS = (
    ("#4FE3FF", "#1F5F6E"),     # 청록
    ("#B98CFF", "#4A3A78"),     # 보라
    ("#5CFFB0", "#1E6A4E"),     # 민트
)


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def seg(t, a, b):
    """t 가 [a, b] 에서 0..1."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return clamp((t - a) / (b - a))


def ease_out(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def mix(c1, c2, k):
    """두 QColor 사이 보간 (k = 0 -> c1)."""
    k = clamp(k)
    return QColor(
        int(c1.red() + (c2.red() - c1.red()) * k),
        int(c1.green() + (c2.green() - c1.green()) * k),
        int(c1.blue() + (c2.blue() - c1.blue()) * k),
        int(c1.alpha() + (c2.alpha() - c1.alpha()) * k))


# ====================================================================== 탐색 한 번 (Qt 없음)

class Run(object):
    """한 갈래의 탐색 한 번 - 루트에서 목표까지 DFS. 시각은 전부 start() 이후의 초."""

    def __init__(self, lane, start, target, moves, path):
        self.lane = lane
        self.start = start
        self.target = target
        self.moves = moves
        self.path = path
        self.times = []
        self.arrive = {0: start}
        self.dead = {}
        t = start
        for kind, a, b in moves:
            dt = FWD_SEC if kind == "f" else BACK_SEC
            self.times.append((t, t + dt))
            if kind == "f":
                self.arrive[b] = t + dt
            else:
                self.dead[a] = t + dt
            t += dt
        self.found = t                                   # 목표에 닿은 시각
        self.hold_end = t + FOUND_SEC + HOLD_SEC
        self.end = self.hold_end + TRAIL_SEC             # 흔적까지 다 사라진 시각
        self.touched = set(self.arrive)                  # 이 Run 이 지나는 노드 전부

    def active(self, t):
        return self.start <= t < self.end

    def life(self, t):
        """흔적의 세기 1 -> 0 (머무름이 끝난 뒤 TRAIL_SEC 동안)."""
        return 1.0 - seg(t, self.hold_end, self.end)

    def explorer(self, t):
        """(이동 번호, 진행값 0..1) - 탐색 중이 아니면 None."""
        if t < self.start or t >= self.found:
            return None
        for k, (a, b) in enumerate(self.times):
            if a <= t < b:
                return k, (t - a) / (b - a)
        return None

    def focus(self, t):
        """지금 탐색기가 서 있는(마지막으로 닿은) 노드."""
        node = 0
        for k, (a, b) in enumerate(self.times):
            if t >= b:
                node = self.moves[k][2]
            else:
                break
        return node

    def cool(self, i, t):
        """막다른 가지로 식은 정도 0..1 (되돌아 나온 뒤 0.3 초에 걸쳐)."""
        if i not in self.dead:
            return 0.0
        return seg(t, self.dead[i], self.dead[i] + 0.3)

    def edge_lit(self, i, t, move):
        """노드 i 로 들어가는 선이 갈래 색으로 그려진 길이 (0..1)."""
        if i not in self.arrive or i == 0:
            return 0.0
        if t >= self.arrive[i]:
            return 1.0
        if move is not None:
            kind, _a, b = self.moves[move[0]]
            if kind == "f" and b == i:
                return move[1]
        return 0.0

    def path_lit(self, i, t):
        """찾은 경로 위 노드 i 가 금색으로 켜진 정도 (목표에서 루트 쪽으로 번진다)."""
        if t < self.found or i not in self.path:
            return 0.0
        rank = len(self.path) - 1 - self.path.index(i)      # 목표 = 0
        steps = max(1, len(self.path) - 1)
        begin = self.found + FOUND_SEC * 0.85 * rank / float(steps)
        return ease_out(seg(t, begin, begin + 0.08))


# ====================================================================== 살아 있는 트리 (Qt 없음)

class World(object):
    """시각에 따라 깊이 1 가지가 하나씩 바뀌는 트리 + 갈래별 Run 계획.

    nodes[id] = {"parent", "children", "depth", "jx"(x 흔들림), "born", "grow", "vanish", "gone", "branch"}
        born/grow : 자라기 시작 · 다 자란 시각, vanish/gone : 사라지기 시작 · 다 사라진 시각 (없으면 None)
    branches[id] = {"usable_from", "retire"}  - 깊이 1 노드. retire 이후 출발하는 Run 은 이 가지를 안 탄다.
    layouts  = [(t0, t1, y_from, y_to)]       - t0..t1 동안 노드 y 가 y_from -> y_to 로 미끄러진다
    """

    def __init__(self, seed):
        self.seed = seed
        self.rng = random.Random(seed)
        self.nodes = {}
        self.branches = {}
        self.cross = []                  # (a, b)
        self.runs = []
        self.swaps = []                  # 기록 (테스트 · 진단용)
        self._next_id = 1
        self._build_initial()
        y = self._layout()
        self.layouts = [(0.0, 0.0, y, y)]
        self.cross = self._cross_links(set(self.nodes), y)
        # 갈래 출발 시각
        self.lane_t = [BUILD]
        for _ in range(LANES - 1):
            self.lane_t.append(self.lane_t[-1] + self.rng.uniform(*LANE_GAP))
        self.next_swap = FIRST_SWAP
        self.swap_busy_until = 0.0
        self.planned_to = 0.0

    # ------------------------------------------------------------ 트리 만들기

    def _new_node(self, parent, depth, born, grow):
        i = self._next_id if parent is not None else 0
        if parent is not None:
            self._next_id += 1
        self.nodes[i] = {"parent": parent, "children": [], "depth": depth,
                         "jx": 0.0 if parent is None else self.rng.uniform(-0.025, 0.025),
                         "born": born, "grow": grow, "vanish": None, "gone": None, "branch": None}
        if parent is not None:
            self.nodes[parent]["children"].append(i)
        return i

    def _branch_shape(self):
        """깊이 1 가지 하나의 모양 - [(부모 칸 번호, 깊이)] (0 칸 = 가지 머리, 부모 -1 = 루트)."""
        shape = [(-1, 1)]
        frontier = [0]
        while frontier:
            k = frontier.pop(0)
            d = shape[k][1]
            if d >= MAX_DEPTH:
                continue
            if d == 1:
                count = self.rng.randint(2, 3)
            elif d < MAX_DEPTH - 1:
                count = self.rng.choice((0, 1, 2, 2, 3))
            else:
                count = self.rng.choice((0, 0, 1, 2))
            for _ in range(count):
                if len(shape) >= 14:
                    break
                shape.append((k, d + 1))
                frontier.append(len(shape) - 1)
        return shape

    @staticmethod
    def _shape_stats(shape):
        parents = set(p for p, _d in shape)
        leaves = sum(1 for k in range(len(shape)) if k not in parents)
        return len(shape), leaves

    def _place_branch(self, shape, born, grow):
        ids = []
        for p, d in shape:
            parent = 0 if p < 0 else ids[p]
            ids.append(self._new_node(parent, d, born, grow))
        head = ids[0]
        for i in ids:
            self.nodes[i]["branch"] = head
        self.branches[head] = {"usable_from": grow, "retire": None}
        return head

    def _build_initial(self):
        best = None
        for _ in range(200):
            shapes = [self._branch_shape() for _ in range(self.rng.randint(3, 4))]
            n = 1 + sum(self._shape_stats(s)[0] for s in shapes)
            leaves = sum(self._shape_stats(s)[1] for s in shapes)
            best = shapes
            if NODE_RANGE[0] <= n <= NODE_RANGE[1] and LEAF_RANGE[0] <= leaves <= LEAF_RANGE[1]:
                break
        self._new_node(None, 0, 0.0, 0.0)
        for s in best:
            self._place_branch(s, 0.0, BUILD)

    def live_branches(self):
        """루트의 지금 가지들 (교체 중이면 새 가지가 옛 가지 자리에 들어가 있다)."""
        return list(self.nodes[0]["children"])

    def _layout(self):
        """지금 구조의 y (0..1) - 잎 순서(DFS), 부모는 자식들의 가운데."""
        order = []

        def walk(i):
            if not self.nodes[i]["children"]:
                order.append(i)
            for c in self.nodes[i]["children"]:
                walk(c)

        walk(0)
        y = {}
        count = max(1, len(order) - 1)
        for k, i in enumerate(order):
            y[i] = k / float(count)

        def settle(i):
            kids = self.nodes[i]["children"]
            if kids:
                ys = [settle(c) for c in kids]
                y[i] = (min(ys) + max(ys)) / 2.0
            return y[i]

        settle(0)
        return y

    def _cross_links(self, ids, y):
        """ids 쪽 노드와 이웃 깊이 노드 사이의 옅은 선 (부모-자식 아님, y 가 가까운 것)."""
        links = []
        live = [i for i in y if i != 0]
        for a in live:
            for b in live:
                if a == b or (a not in ids and b not in ids):
                    continue
                na, nb = self.nodes[a], self.nodes[b]
                if nb["depth"] != na["depth"] + 1 or nb["parent"] == a:
                    continue
                if abs(y[a] - y[b]) < 0.16 and self.rng.random() < 0.6:
                    links.append((a, b))
        return links

    # ------------------------------------------------------------ 탐색 계획

    def _usable(self, branch, s):
        b = self.branches.get(branch)
        return (b is not None and b["usable_from"] <= s
                and (b["retire"] is None or s < b["retire"]))

    def _dfs_moves(self, target, s, order):
        moves = []

        def dfs(i):
            if i == target:
                return True
            kids = self.nodes[i]["children"]
            if i == 0:
                kids = [c for c in kids if self._usable(c, s)]
            for c in order(list(kids)):
                moves.append(("f", i, c))
                if dfs(c):
                    return True
                moves.append(("b", c, i))
            return False

        dfs(0)
        return moves

    def _path_to(self, i):
        path = []
        while i is not None:
            path.append(i)
            i = self.nodes[i]["parent"]
        return list(reversed(path))

    def _make_run(self, lane, start):
        usable = [b for b in self.live_branches() if self._usable(b, start)]
        leaves = [i for i, n in self.nodes.items()
                  if i != 0 and not n["children"] and n["branch"] in usable]
        deep = [i for i in leaves if self.nodes[i]["depth"] >= 3] or leaves
        avoid = set(r.target for r in self.runs if r.hold_end > start)
        pool = [i for i in deep if i not in avoid] or deep
        best = None
        for _ in range(12):
            target = self.rng.choice(pool)
            seed = self.rng.random()

            def order(children, _s=seed):
                r = random.Random(_s + len(children))
                r.shuffle(children)
                return children

            moves = self._dfs_moves(target, start, order)
            sec = sum(FWD_SEC if k == "f" else BACK_SEC for k, _a, _b in moves)
            dead = sum(1 for k, _a, _b in moves if k == "b")
            score = abs(sec - sum(SEARCH_RANGE) / 2.0)
            if SEARCH_RANGE[0] <= sec <= SEARCH_RANGE[1] and dead >= 1:
                best = (target, moves, score)
                break
            if best is None or score < best[2]:
                best = (target, moves, score)
        return Run(lane, start, best[0], best[1], self._path_to(best[0]))

    # ------------------------------------------------------------ 가지 교체

    def _schedule_swap(self, t0):
        """t0 에 가지 하나를 은퇴시키고 새 가지로 갈아 끼우는 일정을 잡는다."""
        live = self.live_branches()
        candidates = [b for b in live if self._usable(b, t0)]
        if len(candidates) < 2:
            return False

        def last_use(b):
            return max([r.end for r in self.runs
                        if any(self.nodes.get(i, {}).get("branch") == b for i in r.touched)] or [t0])

        old = min(candidates, key=last_use)
        vanish = max(t0, last_use(old))
        gone = vanish + VANISH_SEC
        born = gone - GROW_OVERLAP
        grow = born + GROW_SEC
        self.branches[old]["retire"] = t0

        # 새 가지 모양 - 바꾼 뒤에도 전체 크기가 범위 안에 들게
        rest = [i for i in self.nodes if i != 0 and self.nodes[i]["branch"] not in (old,)
                and self.nodes[i]["gone"] is None]
        rest_leaves = sum(1 for i in rest if not self.nodes[i]["children"])
        shape = None
        for _ in range(200):
            shape = self._branch_shape()
            n, leaves = self._shape_stats(shape)
            if (NODE_RANGE[0] <= 1 + len(rest) + n <= NODE_RANGE[1]
                    and LEAF_RANGE[0] <= rest_leaves + leaves <= LEAF_RANGE[1]):
                break

        y_from = self._layout()
        slot = self.nodes[0]["children"].index(old)
        for i, n in self.nodes.items():
            if n["branch"] == old:
                n["vanish"], n["gone"] = vanish, gone
        self.nodes[0]["children"].remove(old)
        head = self._place_branch(shape, born, grow)
        # 새 가지를 옛 가지 자리에 (append 된 것을 옮긴다)
        self.nodes[0]["children"].remove(head)
        self.nodes[0]["children"].insert(slot, head)
        y_to = self._layout()
        self.layouts.append((vanish, grow, y_from, y_to))
        new_ids = set(i for i, n in self.nodes.items() if n["branch"] == head)
        self.cross += self._cross_links(new_ids, y_to)
        self.swaps.append({"old": old, "new": head, "retire": t0, "vanish": vanish,
                           "gone": gone, "born": born, "grow": grow})
        self.swap_busy_until = grow
        self.next_swap = grow + self.rng.uniform(*SWAP_GAP)
        return True

    # ------------------------------------------------------------ 시간 진행

    def advance(self, t):
        """t + PLAN_AHEAD 까지 계획하고, t 보다 한참 지난 것은 버린다."""
        while True:
            lane = min(range(LANES), key=lambda k: self.lane_t[k])
            start = self.lane_t[lane]
            if start > t + PLAN_AHEAD:
                break
            if start >= self.next_swap and start >= self.swap_busy_until:
                if not self._schedule_swap(start):
                    self.next_swap = start + 0.5
            run = self._make_run(lane, start)
            self.runs.append(run)
            self.lane_t[lane] = run.hold_end + REST_SEC
            if len(self.runs) > 40:
                # 긴 점프(되감기 뒤 다시 계획 등)에서도 목록이 커지지 않게 - 계획에 쓰이는 건 start 근처뿐이다
                self._prune(start - PLAN_AHEAD)
        self.planned_to = t + PLAN_AHEAD
        self._prune(t)

    def _prune(self, t):
        cut = t - PRUNE_AFTER
        self.runs = [r for r in self.runs if r.end >= cut]
        gone = set(i for i, n in self.nodes.items() if n["gone"] is not None and n["gone"] < cut)
        if gone:
            for i in gone:
                del self.nodes[i]
                self.branches.pop(i, None)
            self.cross = [(a, b) for a, b in self.cross if a not in gone and b not in gone]
        del self.swaps[:-12]
        # 지난 배치는 하나만 남긴다
        while len(self.layouts) > 1 and self.layouts[1][1] < cut:
            self.layouts.pop(0)

    # ------------------------------------------------------------ 시각 -> 상태

    def active_runs(self, t):
        return [r for r in self.runs if r.active(t)]

    def y(self, i, t):
        seg_ = self.layouts[0]
        for item in self.layouts:
            if item[0] <= t:
                seg_ = item
        t0, t1, y_from, y_to = seg_
        if t >= t1:
            return y_to.get(i, y_from.get(i, 0.5))
        if t < t0:
            return y_from.get(i, y_to.get(i, 0.5))
        k = smooth(seg(t, t0, t1))
        if i in y_from and i in y_to:
            return y_from[i] + (y_to[i] - y_from[i]) * k
        return y_from.get(i, y_to.get(i, 0.5))

    def x(self, i):
        n = self.nodes[i]
        return clamp(n["depth"] / float(MAX_DEPTH) + n["jx"])

    def appear(self, i, t):
        """노드 i 가 보이는 정도 0..1 - 깊이 순으로 자라고, 잎(깊은 것)부터 사라진다."""
        n = self.nodes[i]
        span = n["grow"] - n["born"]
        if span <= 0:
            grow = 1.0 if t >= n["grow"] else 0.0
        else:
            first = 0 if n["born"] == 0.0 else 1                 # 처음 트리는 루트부터, 새 가지는 깊이 1 부터
            levels = MAX_DEPTH + 1 - first
            slot = span / float(levels)
            k = n["depth"] - first
            grow = seg(t, n["born"] + k * slot, n["born"] + (k + 1) * slot)
        if n["vanish"] is None:
            return grow
        slot = (n["gone"] - n["vanish"]) / float(MAX_DEPTH)
        k = MAX_DEPTH - n["depth"]                                # 깊은 것부터
        return grow * (1.0 - seg(t, n["vanish"] + k * slot, n["vanish"] + (k + 1) * slot))


# ====================================================================== 위젯

class PathSearchAnimWidget(QWidget):
    """Shrink 때 버튼 왼쪽에서 경로 탐색 장면을 되풀이한다. start() 로 재생, stop() 으로 정지."""

    FRAME_MS = 33        # 약 30fps (참고 툴 JUN_Memo · DeathCalendar 와 같음)

    def __init__(self, parent=None):
        super(PathSearchAnimWidget, self).__init__(parent)
        self._clock = QElapsedTimer()
        self._total = 0.0              # start() 이후 누적 초
        self._seed_base = 0
        self._resume = False
        self._world = None
        self._dust = self._make_dust(random.Random(240))

        self._timer = QTimer(self)
        self._timer.setInterval(self.FRAME_MS)
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------ 제어

    def start(self):
        """처음부터 재생한다 (Shrink 를 켤 때마다). 켤 때마다 다른 트리로 시작한다."""
        self._seed_base = random.randint(0, 99999)
        self._total = 0.0
        self._world = None
        self._clock.start()
        self._timer.start()
        self.update()

    def stop(self):
        self._timer.stop()
        self._resume = False
        self._total = 0.0
        self.update()

    def set_elapsed(self, seconds, seed_base=0):
        """그 시각의 모습으로 고정한다 (테스트 · 캡처용). 타이머는 멈춘다."""
        self._timer.stop()
        if seed_base != self._seed_base:
            self._world = None
        self._seed_base = seed_base
        self._total = float(seconds)
        self.update()

    def is_running(self):
        return self._timer.isActive()

    def elapsed(self):
        """start() 이후의 초."""
        return self._total

    def world(self):
        """지금 시각까지 계획된 World. 되감겼으면(지난 것을 이미 버렸으면) 처음부터 다시 계획한다."""
        t = self._total
        w = self._world
        if w is None or w.seed != self._seed_base or t < w.planned_to - PLAN_AHEAD - 1e-9:
            w = self._world = World(self._seed_base)
        if t + PLAN_AHEAD > w.planned_to or not w.runs:
            w.advance(t)
        return w

    def _tick(self):
        self._total = self._clock.elapsed() / 1000.0
        self.update()

    def hideEvent(self, event):
        # Pin 토글처럼 창 플래그가 바뀌면 잠깐 숨었다 다시 보인다 - 돌던 중이면 showEvent 에서 잇는다.
        self._resume = self._timer.isActive()
        self._timer.stop()
        super(PathSearchAnimWidget, self).hideEvent(event)

    def showEvent(self, event):
        super(PathSearchAnimWidget, self).showEvent(event)
        if self._resume:
            self._resume = False
            self._timer.start()

    def sizeHint(self):
        return QSize(172, 133)

    def minimumSizeHint(self):
        return QSize(50, 60)          # 기존 FileTreeAnimWidget 과 같게 - 창 최소 폭을 늘리지 않는다

    # ------------------------------------------------------------------ 배경 성좌

    @staticmethod
    def _make_dust(rng):
        return [(rng.random(), rng.random(), rng.uniform(0.4, 1.0), rng.uniform(0, 6.28))
                for _ in range(30)]

    # ------------------------------------------------------------------ 좌표

    def _panel(self):
        return QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)

    def _point(self, x, y):
        r = self._panel()
        # 여백 - 노드가 커진 만큼(v01.37) 가장자리에서 잘리지 않게
        mx, my = 6.0 + 5.0 * NODE_SCALE, 4.0 + 3.0 * NODE_SCALE
        return QPointF(r.left() + mx + x * (r.width() - 2 * mx),
                       r.top() + my + y * (r.height() - 2 * my))

    @staticmethod
    def _curve(p, c, steps=14):
        """부모 p -> 자식 c 베지어(가로로 나가 휘어 들어감)의 점들."""
        dx = (c.x() - p.x()) * 0.55
        c1 = QPointF(p.x() + dx, p.y())
        c2 = QPointF(c.x() - dx, c.y())
        pts = []
        for s in range(steps + 1):
            u = s / float(steps)
            v = 1 - u
            pts.append(QPointF(
                v ** 3 * p.x() + 3 * v * v * u * c1.x() + 3 * v * u * u * c2.x() + u ** 3 * c.x(),
                v ** 3 * p.y() + 3 * v * v * u * c1.y() + 3 * v * u * u * c2.y() + u ** 3 * c.y()))
        return pts

    @staticmethod
    def _along(pts, u):
        """점 목록 위 u(0..1) 위치."""
        u = clamp(u)
        x = u * (len(pts) - 1)
        k = min(int(x), len(pts) - 2)
        t = x - k
        a, b = pts[k], pts[k + 1]
        return QPointF(a.x() + (b.x() - a.x()) * t, a.y() + (b.y() - a.y()) * t)

    @classmethod
    def _partial(cls, pts, u0, u1):
        """u0..u1 구간의 QPainterPath."""
        path = QPainterPath()
        if u1 <= u0:
            return path
        path.moveTo(cls._along(pts, u0))
        n = len(pts) - 1
        for k in range(1, n):
            if u0 < k / float(n) < u1:
                path.lineTo(pts[k])
        path.lineTo(cls._along(pts, u1))
        return path

    # ------------------------------------------------------------------ 그리기

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        panel = self._panel()
        clip = QPainterPath()
        clip.addRoundedRect(panel, 8, 8)

        grad = QLinearGradient(panel.topLeft(), panel.bottomLeft())
        grad.setColorAt(0.0, QColor(PANEL_TOP))
        grad.setColorAt(1.0, QColor(PANEL_BOTTOM))
        painter.setPen(QPen(QColor(79, 227, 255, 50), 1))
        painter.setBrush(QBrush(grad))
        painter.drawPath(clip)
        painter.setClipPath(clip)

        self._draw_grid(painter, panel)
        self._draw_dust(painter, panel)
        self._draw_graph(painter, self.world(), self._total)
        painter.end()

    def _draw_grid(self, painter, panel):
        """옅은 점 격자 - 아주 천천히 흐른다 (쉬는 동안에도 살아 있게)."""
        step = 9.0
        off = (self._total * 2.0) % step
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(120, 160, 210, 26))
        y = panel.top() + 3
        while y < panel.bottom():
            x = panel.left() + 3 - off
            while x < panel.right():
                painter.drawRect(QRectF(x, y, 1.0, 1.0))
                x += step
            y += step

    def _draw_dust(self, painter, panel):
        """배경 성좌 - 떠다니는 작은 점들과 가까운 점끼리의 아주 옅은 선."""
        pts = []
        for (x, y, z, ph) in self._dust:
            px = panel.left() + ((x + self._total * 0.006 * z) % 1.0) * panel.width()
            py = panel.top() + (y + 0.02 * math.sin(self._total * 0.5 + ph)) * panel.height()
            pts.append((QPointF(px, py), z))
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                a, b = pts[i][0], pts[j][0]
                d = math.hypot(a.x() - b.x(), a.y() - b.y())
                if d < 26:
                    painter.setPen(QPen(QColor(110, 150, 200, int(34 * (1 - d / 26.0))), 0.7))
                    painter.drawLine(a, b)
        painter.setPen(Qt.NoPen)
        for p, z in pts:
            painter.setBrush(QColor(150, 190, 235, int(40 + 50 * z)))
            painter.drawEllipse(p, 0.6 + 0.6 * z, 0.6 + 0.6 * z)

    # ------------------------------------------------------------------ 그래프

    def _draw_graph(self, painter, world, t):
        nodes = world.nodes
        appear = {i: world.appear(i, t) for i in nodes}
        pos = {i: self._point(world.x(i), world.y(i, t)) for i in nodes if appear[i] > 0}
        curves = {}
        for i in pos:
            p = nodes[i]["parent"]
            if p is not None and p in pos:
                curves[i] = self._curve(pos[p], pos[i])
        idle, gold = QColor(IDLE), QColor(GOLD)
        runs = world.active_runs(t)
        moves = {id(r): r.explorer(t) for r in runs}

        # ---- 교차선 (옅게, 탐색 안 함)
        for a, b in world.cross:
            if a not in pos or b not in pos:
                continue
            k = min(appear[a], appear[b])
            c = QColor(idle)
            c.setAlphaF(0.32 * k)
            painter.setPen(QPen(c, 0.7, Qt.DashLine))
            path = QPainterPath(pos[a])
            path.lineTo(pos[b])
            painter.drawPath(path)

        # ---- 트리 선 (바탕) - 자라는 중엔 부모에서 자식 쪽으로 그려지고, 사라질 땐 옅어진다
        painter.setBrush(Qt.NoBrush)
        for i, pts in curves.items():
            n = nodes[i]
            base = QColor(idle)
            if n["vanish"] is not None and t >= n["vanish"]:
                base.setAlphaF(0.55 * appear[i])
                length = 1.0
            else:
                base.setAlphaF(0.55)
                length = ease_out(appear[i])
            painter.setPen(QPen(base, 1.1, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(self._partial(pts, 0.0, length))

        # ---- 갈래마다 지나간 선 (오래된 Run 먼저 - 새 Run 이 위에)
        for run in runs:
            bright, cold = (QColor(c) for c in LANE_COLORS[run.lane % len(LANE_COLORS)])
            life = run.life(t)
            move = moves[id(run)]
            for i in run.arrive:
                if i not in curves:
                    continue
                lit = run.edge_lit(i, t, move)
                if lit <= 0:
                    continue
                cooled = run.cool(i, t)
                col = mix(bright, cold, cooled)
                col.setAlphaF((0.95 - 0.35 * cooled) * life)
                glow = QColor(col)
                glow.setAlphaF(0.22 * (1 - cooled) * life)
                part = self._partial(curves[i], 0.0, lit)
                painter.setPen(QPen(glow, 4.0, Qt.SolidLine, Qt.RoundCap))
                painter.drawPath(part)
                painter.setPen(QPen(col, 1.6, Qt.SolidLine, Qt.RoundCap))
                painter.drawPath(part)

        # ---- 찾은 경로 (금색, 넓고 옅게 + 좁고 밝게)
        for run in runs:
            life = run.life(t)
            for i in run.path[1:]:
                k = run.path_lit(i, t) * life
                if k <= 0 or i not in curves:
                    continue
                pts = curves[i]
                wide = QColor(gold)
                wide.setAlphaF(0.28 * k)
                painter.setPen(QPen(wide, 6.0, Qt.SolidLine, Qt.RoundCap))
                painter.drawPath(self._partial(pts, 0.0, 1.0))
                core = QColor(gold)
                core.setAlphaF(k)
                painter.setPen(QPen(core, 2.2, Qt.SolidLine, Qt.RoundCap))
                painter.drawPath(self._partial(pts, 0.0, 1.0))

        # ---- 노드: 바탕 -> 갈래 색 -> 금색 순으로 덧그린다
        for i in pos:
            n = nodes[i]
            vanishing = n["vanish"] is not None and t >= n["vanish"]
            size = 1.0 if vanishing else ease_out_back(appear[i])
            base = QColor(idle)
            if vanishing:
                base.setAlphaF(appear[i])
            self._draw_node(painter, pos[i], n, i, base, size)
            for run in runs:
                if i in run.arrive and t >= run.arrive[i]:
                    bright, cold = (QColor(c) for c in LANE_COLORS[run.lane % len(LANE_COLORS)])
                    col = mix(bright, cold, run.cool(i, t))
                    plit = run.path_lit(i, t)
                    if plit > 0:
                        col = mix(col, gold, plit)
                    col.setAlphaF(run.life(t))
                    if i == run.target and t >= run.found:
                        continue                            # 별은 아래에서 따로
                    self._draw_node(painter, pos[i], n, i, col, size)

        # ---- 후광 · 빛 알갱이 (가산 합성 - 어두운 패널 안이라 하얗게 날지 않는다)
        painter.setCompositionMode(QPainter.CompositionMode_Plus)
        breath = 0.5 + 0.5 * math.sin(self._total * 2 * math.pi * 1.6)
        for run in runs:
            bright = QColor(LANE_COLORS[run.lane % len(LANE_COLORS)][0])
            life = run.life(t)
            if t < run.found:
                for i, t_arrive in run.arrive.items():
                    if t >= t_arrive and i in pos:
                        flash = math.exp(-(t - t_arrive) / 0.35)
                        if flash > 0.02:
                            self._halo(painter, pos[i], 9.0, bright, 0.55 * flash)
                focus = run.focus(t)
                if focus in pos:
                    self._halo(painter, pos[focus], 10.0 + 3.0 * breath, bright, 0.45 + 0.25 * breath)
            else:
                for i in run.path:
                    k = run.path_lit(i, t) * life
                    if k > 0 and i in pos:
                        self._halo(painter, pos[i], 8.0, gold, 0.35 * k)
            move = moves[id(run)]
            if move is not None:
                k, u = move
                kind, a, b = run.moves[k]
                edge = b if kind == "f" else a
                pts = curves.get(edge)
                if pts is None:
                    continue
                head = u if kind == "f" else 1.0 - u
                for s in range(8):
                    back = s * 0.07
                    uu = head - back if kind == "f" else head + back
                    if uu < 0 or uu > 1:
                        break
                    p = self._along(pts, uu)
                    alpha = (1.0 - s / 8.0) ** 1.6
                    self._halo(painter, p, 5.5 - s * 0.45, bright, 0.8 * alpha)
                self._halo(painter, self._along(pts, head), 3.0, QColor(WHITE), 0.95)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        # ---- 발견: 목표가 별 + 퍼지는 링, 머무는 동안 경로 위로 빛 (루트 -> 목표)
        for run in runs:
            if t < run.found or run.target not in pos:
                continue
            life = run.life(t)
            tp = pos[run.target]
            k = seg(t, run.found, run.found + 0.18)
            ring = seg(t, run.found, run.found + 0.4)
            if 0 < ring < 1:
                c = QColor(GOLD)
                c.setAlphaF(0.9 * (1 - ring))
                painter.setPen(QPen(c, 1.6))
                painter.setBrush(Qt.NoBrush)
                r = 4 + 20 * ease_out(ring)
                painter.drawEllipse(tp, r, r)
            painter.setCompositionMode(QPainter.CompositionMode_Plus)
            self._halo(painter, tp, 12.0 + 6.0 * (1 - k), QColor(GOLD), 0.7 * life)
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
            star = QColor(GOLD)
            star.setAlphaF(life)
            self._draw_star(painter, tp, 2.5 + 3.0 * ease_out_back(k), star, life)

            hold_start = run.found + FOUND_SEC
            sweep = seg(t, hold_start, run.hold_end)
            edges = [i for i in run.path[1:] if i in curves]
            if 0 < sweep < 1 and edges:
                x = sweep * len(edges)
                idx = min(int(x), len(edges) - 1)
                p = self._along(curves[edges[idx]], x - idx)
                painter.setCompositionMode(QPainter.CompositionMode_Plus)
                self._halo(painter, p, 6.0, QColor(WHITE), 0.7)
                painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

    @staticmethod
    def _halo(painter, p, radius, color, strength):
        if strength <= 0:
            return
        g = QRadialGradient(p, radius)
        c0 = QColor(color)
        c0.setAlphaF(clamp(strength))
        c1 = QColor(color)
        c1.setAlphaF(0.0)
        g.setColorAt(0.0, c0)
        g.setColorAt(1.0, c1)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(g))
        painter.drawEllipse(p, radius, radius)

    @staticmethod
    def _draw_node(painter, p, node, index, color, size):
        size *= NODE_SCALE
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        x, y = p.x(), p.y()
        if index == 0:
            # 드라이브: 둥근 사각 + 불빛 점
            w, h = 9.0 * size, 7.0 * size
            painter.drawRoundedRect(QRectF(x - w / 2, y - h / 2, w, h), 1.5 * size, 1.5 * size)
            painter.setBrush(QColor(PANEL_TOP))
            painter.drawEllipse(QPointF(x + w * 0.22, y + h * 0.12), 1.0 * size, 1.0 * size)
        elif node["children"]:
            # 폴더: 탭 달린 사각
            w, h = 7.0 * size, 5.0 * size
            body = QPainterPath()
            body.moveTo(x - w / 2, y - h / 2)
            body.lineTo(x - w / 2 + w * 0.4, y - h / 2)
            body.lineTo(x - w / 2 + w * 0.5, y - h / 2 + 1.0 * size)
            body.lineTo(x + w / 2, y - h / 2 + 1.0 * size)
            body.lineTo(x + w / 2, y + h / 2)
            body.lineTo(x - w / 2, y + h / 2)
            body.closeSubpath()
            painter.drawPath(body)
        else:
            # 파일: 작은 원
            r = 2.1 * size
            painter.drawEllipse(p, r, r)

    @staticmethod
    def _draw_star(painter, p, r, color, alpha=1.0):
        r *= NODE_SCALE
        path = QPainterPath()
        for k in range(10):
            rr = r if k % 2 == 0 else r * 0.45
            a = -math.pi / 2 + k * math.pi / 5
            pt = QPointF(p.x() + rr * math.cos(a), p.y() + rr * math.sin(a))
            if k == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)
        path.closeSubpath()
        edge = QColor(WHITE)
        edge.setAlphaF(clamp(alpha))
        painter.setPen(QPen(edge, 0.6))
        painter.setBrush(color)
        painter.drawPath(path)
