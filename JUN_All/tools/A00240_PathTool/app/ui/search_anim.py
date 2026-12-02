# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00240_PathTool - Shrink "Path Search" 애니메이션 위젯 (Qt, standalone) (v01.35 · v01.36)
#
# 계획서: docs/plans/A00240_PathTool_shrink_search_anim_plan.md (8장은 전부 추천안)
#
# 짙은 남색 "화면" 안에 폴더 트리를 왼쪽 -> 오른쪽 그래프로 그리고, 탐색기가 목표 파일을 DFS 로 찾아 들어간다.
# 노드 24 ~ 36 개 · 깊이 5 단 + 옅은 교차선 + 배경 성좌 - 복잡해 보이게(사용자 요청).
#
# v01.36 : **탐색 갈래(lane) 3 개가 동시에** 돈다 - 한꺼번에 시작하지 않고 0.5 ~ 1 초 간격으로 엇갈려 시작하고,
#   각 갈래는 목표를 찾으면(별 + 금색 경로) 잠깐 머문 뒤 곧바로 루트에서 다음 목표를 찾으러 간다 - 화면이 쉬지 않는다.
#   갈래마다 색이 다르다(청록 · 보라 · 민트). 그래프 모양은 여전히 바퀴(PERIOD)마다 바뀐다.
#
# 한 바퀴 = PERIOD (9 초), 시각 t (초):
#   0.0 - 0.7     ① 자라남   선이 부모에서 자식으로 그려지고 노드가 톡 튄다(깊이 순)
#   0.7 -         ② 갈래 1 출발, 0.5 ~ 1 초 뒤 갈래 2, 또 0.5 ~ 1 초 뒤 갈래 3
#                    탐색 Run 하나 = DFS(빛 알갱이 · 숨쉬는 후광 · 막다른 가지는 식음) -> 발견(별 · 링 · 목표->루트 금색)
#                    -> 머무름(경로 위로 빛 한 번) -> 흔적이 사라지는 동안 같은 갈래의 다음 Run 이 루트에서 출발
#   8.3 - 9.0     ⑤ 사라짐   전체 페이드아웃 -> 다음 바퀴는 다른 트리
#
# 장면은 **시각 하나로 전부 계산**한다(프레임마다 상태를 쌓지 않음) - set_elapsed(sec) 로 어느 장면이든 그대로 재현된다.
# 트리 · Run 은 random.Random(시드 + 바퀴 번호) - 같은 시각이면 같은 그림. 그림은 전부 QPainter, 외부 에셋 없음.
# 인터페이스는 FileTreeAnimWidget 과 같다: start() / stop() / set_elapsed() / is_running() / elapsed().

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

PERIOD = 9.0
BUILD = 0.7              # ① 자라남
FADE = 0.7               # ⑤ 마지막 사라짐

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

# ---------------------------------------------------------------------- 트리 크기

MAX_DEPTH = 5
NODE_RANGE = (24, 36)
LEAF_RANGE = (12, 17)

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
    """한 갈래의 탐색 한 번 - 루트에서 목표까지 DFS. 시각은 전부 바퀴 안의 초."""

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


# ====================================================================== 장면 (Qt 없음)

class Scene(object):
    """한 바퀴의 트리 · 배치 · 갈래별 Run 목록. 좌표는 0..1 정규화(그릴 때 패널에 맞춘다).

    nodes[i] = {"parent", "children", "depth", "x", "y"}  (0 = 루트)
    runs     = [Run, ...]  (시작 시각 순)
    """

    def __init__(self, seed):
        self.seed = seed
        rng = random.Random(seed)
        # 크기 범위에 드는 트리가 나올 때까지 다시 키운다 (보통 몇 번 안에 나온다)
        for _ in range(200):
            self.nodes = self._grow(rng)
            leaves = self.leaves()
            if (NODE_RANGE[0] <= len(self.nodes) <= NODE_RANGE[1]
                    and LEAF_RANGE[0] <= len(leaves) <= LEAF_RANGE[1]):
                break
        self._layout(rng)
        self.cross = self._cross_links(rng)
        self._candidates = self._target_candidates()
        self.runs = self._plan_runs(rng)

    # ------------------------------------------------------------ 만들기

    @staticmethod
    def _grow(rng):
        nodes = [{"parent": None, "children": [], "depth": 0}]
        frontier = [0]
        while frontier:
            i = frontier.pop(0)
            d = nodes[i]["depth"]
            if d >= MAX_DEPTH:
                continue
            if d == 0:
                count = rng.randint(3, 4)
            elif d == 1:
                count = rng.randint(2, 3)
            elif d < MAX_DEPTH - 1:
                count = rng.choice((0, 1, 2, 2, 3))
            else:
                count = rng.choice((0, 0, 1, 2))
            for _ in range(count):
                if len(nodes) >= NODE_RANGE[1]:
                    break                       # 상한 - 잎이 너무 많으면 행 간격이 좁아 뭉개진다
                nodes.append({"parent": i, "children": [], "depth": d + 1})
                nodes[i]["children"].append(len(nodes) - 1)
                frontier.append(len(nodes) - 1)
        return nodes

    def leaves(self):
        return [i for i, n in enumerate(self.nodes) if not n["children"] and i != 0]

    def _layout(self, rng):
        """x = 깊이(조금 흔들림), y = 잎 순서(DFS), 부모는 자식들의 가운데."""
        order = []

        def walk(i):
            if not self.nodes[i]["children"]:
                order.append(i)
            for c in self.nodes[i]["children"]:
                walk(c)

        walk(0)
        count = max(1, len(order) - 1)
        for k, i in enumerate(order):
            self.nodes[i]["y"] = k / float(count)

        def settle(i):
            n = self.nodes[i]
            if n["children"]:
                ys = [settle(c) for c in n["children"]]
                n["y"] = (min(ys) + max(ys)) / 2.0
            return n["y"]

        settle(0)
        for i, n in enumerate(self.nodes):
            jitter = 0.0 if i == 0 else rng.uniform(-0.025, 0.025)
            n["x"] = clamp(n["depth"] / float(MAX_DEPTH) + jitter)

    def _cross_links(self, rng):
        """부모-자식이 아닌 이웃끼리의 옅은 선 - 그래프가 촘촘해 보이게. 탐색은 이 선을 타지 않는다."""
        links = []
        by_depth = {}
        for i, n in enumerate(self.nodes):
            by_depth.setdefault(n["depth"], []).append(i)
        for d in range(1, MAX_DEPTH):
            for a in by_depth.get(d, []):
                for b in by_depth.get(d + 1, []):
                    if self.nodes[b]["parent"] == a:
                        continue
                    if abs(self.nodes[a]["y"] - self.nodes[b]["y"]) < 0.16 and rng.random() < 0.6:
                        links.append((a, b))
        return links

    def path_to(self, i):
        path = []
        while i is not None:
            path.append(i)
            i = self.nodes[i]["parent"]
        return list(reversed(path))

    def dfs_moves(self, target, order=None):
        """루트 -> target DFS 이동 목록. order = 자식 순서를 섞는 함수(갈래마다 다른 길로 들어가게)."""
        moves = []

        def dfs(i):
            if i == target:
                return True
            children = list(self.nodes[i]["children"])
            if order is not None:
                children = order(children)
            for c in children:
                moves.append(("f", i, c))
                if dfs(c):
                    return True
                moves.append(("b", c, i))
            return False

        dfs(0)
        return moves

    @staticmethod
    def search_time(moves):
        return sum(FWD_SEC if k == "f" else BACK_SEC for k, _a, _b in moves)

    def _target_candidates(self):
        """목표 후보 - 깊이 3 이상 잎 우선 (없으면 모든 잎)."""
        deep = [i for i in self.leaves() if self.nodes[i]["depth"] >= 3]
        return deep or self.leaves()

    def _make_run(self, rng, lane, start, avoid):
        """탐색 시간이 범위 안이고 막다른 가지를 겪는 목표를 고른다. 다른 갈래가 지금 노리는 목표는 피한다."""
        best = None
        pool = [i for i in self._candidates if i not in avoid] or list(self._candidates)
        for _ in range(12):
            target = rng.choice(pool)
            seed = rng.random()

            def order(children, _s=seed):
                r = random.Random(_s + len(children))
                children = list(children)
                r.shuffle(children)
                return children

            moves = self.dfs_moves(target, order)
            sec = self.search_time(moves)
            dead = sum(1 for k, _a, _b in moves if k == "b")
            score = abs(sec - sum(SEARCH_RANGE) / 2.0)
            if SEARCH_RANGE[0] <= sec <= SEARCH_RANGE[1] and dead >= 1:
                best = (target, moves)
                break
            if best is None or score < best[2]:
                best = (target, moves, score)
        target, moves = best[0], best[1]
        return Run(lane, start, target, moves, self.path_to(target))

    def _plan_runs(self, rng):
        """갈래 3 개 - 0.5 ~ 1 초 간격으로 출발, 각자 바퀴가 끝날 때까지 쉬지 않고 Run 을 잇는다."""
        runs = []
        lane_t = [BUILD]
        for _ in range(LANES - 1):
            lane_t.append(lane_t[-1] + rng.uniform(*LANE_GAP))
        stop_at = PERIOD - FADE
        # 시각 순으로 하나씩 - 지금 가장 먼저 비는 갈래에 다음 Run 을 준다(다른 갈래 목표를 피하려고)
        current = [None] * LANES
        while True:
            lane = min(range(LANES), key=lambda k: lane_t[k])
            start = lane_t[lane]
            if start >= stop_at:
                break
            avoid = set(r.target for r in current if r is not None and r.hold_end > start)
            run = self._make_run(rng, lane, start, avoid)
            runs.append(run)
            current[lane] = run
            lane_t[lane] = run.hold_end + REST_SEC
        return runs

    def active_runs(self, t):
        return [r for r in self.runs if r.active(t)]


# ====================================================================== 위젯

class PathSearchAnimWidget(QWidget):
    """Shrink 때 버튼 왼쪽에서 경로 탐색 장면을 되풀이한다. start() 로 재생, stop() 으로 정지."""

    FRAME_MS = 33        # 약 30fps (참고 툴 JUN_Memo · DeathCalendar 와 같음)
    PERIOD = PERIOD

    def __init__(self, parent=None):
        super(PathSearchAnimWidget, self).__init__(parent)
        self._clock = QElapsedTimer()
        self._total = 0.0              # start() 이후 누적 초
        self._seed_base = 0
        self._resume = False
        self._scenes = {}
        self._dust = self._make_dust(random.Random(240))

        self._timer = QTimer(self)
        self._timer.setInterval(self.FRAME_MS)
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------ 제어

    def start(self):
        """처음부터 재생한다 (Shrink 를 켤 때마다). 켤 때마다 다른 트리로 시작한다."""
        self._seed_base = random.randint(0, 99999)
        self._total = 0.0
        self._scenes = {}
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
            self._scenes = {}
        self._seed_base = seed_base
        self._total = float(seconds)
        self.update()

    def is_running(self):
        return self._timer.isActive()

    def elapsed(self):
        """지금 바퀴 안의 시각 (0 .. PERIOD)."""
        return self._total % PERIOD

    def cycle(self):
        return int(self._total // PERIOD)

    def frac(self):
        return (self._total % PERIOD) / PERIOD

    def scene(self, cycle=None):
        cycle = self.cycle() if cycle is None else cycle
        seed = self._seed_base * 1000 + cycle
        if seed not in self._scenes:
            if len(self._scenes) > 4:
                self._scenes = {}
            self._scenes[seed] = Scene(seed)
        return self._scenes[seed]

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

    def _point(self, node):
        r = self._panel()
        mx, my = 10.0, 8.0
        return QPointF(r.left() + mx + node["x"] * (r.width() - 2 * mx),
                       r.top() + my + node["y"] * (r.height() - 2 * my))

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

        scene = self.scene()
        t = self.elapsed()
        painter.setOpacity(1.0 - seg(t, PERIOD - FADE, PERIOD))
        self._draw_graph(painter, scene, t)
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

    def build_progress(self, scene, i, t):
        """노드 i 가 나타난 정도 0..1 (① 자라남, 깊이 순)."""
        d = scene.nodes[i]["depth"]
        slot = BUILD / float(MAX_DEPTH + 1)
        return seg(t, d * slot, (d + 1) * slot)

    def _draw_graph(self, painter, scene, t):
        nodes = scene.nodes
        pos = [self._point(n) for n in nodes]
        curves = {}
        for i, n in enumerate(nodes):
            if n["parent"] is not None:
                curves[i] = self._curve(pos[n["parent"]], pos[i])
        idle, gold = QColor(IDLE), QColor(GOLD)
        runs = scene.active_runs(t)
        moves = {id(r): r.explorer(t) for r in runs}

        # ---- 교차선 (옅게, 탐색 안 함)
        for a, b in scene.cross:
            k = min(self.build_progress(scene, a, t), self.build_progress(scene, b, t))
            if k <= 0:
                continue
            c = QColor(idle)
            c.setAlphaF(0.32 * k)
            painter.setPen(QPen(c, 0.7, Qt.DashLine))
            path = QPainterPath(pos[a])
            path.lineTo(pos[b])
            painter.drawPath(path)

        # ---- 트리 선 (바탕)
        painter.setBrush(Qt.NoBrush)
        for i, pts in curves.items():
            grow = self.build_progress(scene, i, t)
            if grow <= 0:
                continue
            base = QColor(idle)
            base.setAlphaF(0.55)
            painter.setPen(QPen(base, 1.1, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(self._partial(pts, 0.0, ease_out(grow)))

        # ---- 갈래마다 지나간 선 (오래된 Run 먼저 - 새 Run 이 위에)
        for run in runs:
            bright, cold = (QColor(c) for c in LANE_COLORS[run.lane % len(LANE_COLORS)])
            life = run.life(t)
            move = moves[id(run)]
            for i in run.arrive:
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
                if k <= 0:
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
        stars = set()
        for i, n in enumerate(nodes):
            appear = self.build_progress(scene, i, t)
            if appear <= 0:
                continue
            size = ease_out_back(appear)
            self._draw_node(painter, pos[i], n, i, idle, size)
            for run in runs:
                if i in run.arrive and t >= run.arrive[i]:
                    bright, cold = (QColor(c) for c in LANE_COLORS[run.lane % len(LANE_COLORS)])
                    col = mix(bright, cold, run.cool(i, t))
                    col.setAlphaF(run.life(t))
                    plit = run.path_lit(i, t)
                    if plit > 0:
                        col = mix(col, gold, plit)
                        col.setAlphaF(run.life(t))
                    if i == run.target and t >= run.found:
                        stars.add(id(run))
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
                    if t >= t_arrive:
                        flash = math.exp(-(t - t_arrive) / 0.35)
                        if flash > 0.02:
                            self._halo(painter, pos[i], 9.0, bright, 0.55 * flash)
                self._halo(painter, pos[run.focus(t)], 10.0 + 3.0 * breath, bright, 0.45 + 0.25 * breath)
            else:
                for i in run.path:
                    k = run.path_lit(i, t) * life
                    if k > 0:
                        self._halo(painter, pos[i], 8.0, gold, 0.35 * k)
            move = moves[id(run)]
            if move is not None:
                k, u = move
                kind, a, b = run.moves[k]
                edge = b if kind == "f" else a
                pts = curves[edge]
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
            if t < run.found:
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
            if 0 < sweep < 1:
                edges = run.path[1:]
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
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        x, y = p.x(), p.y()
        if index == 0:
            # 드라이브: 둥근 사각 + 불빛 점
            w, h = 9.0 * size, 7.0 * size
            painter.drawRoundedRect(QRectF(x - w / 2, y - h / 2, w, h), 1.5, 1.5)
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
