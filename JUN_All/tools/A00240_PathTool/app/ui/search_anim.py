# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00240_PathTool - Shrink "Path Search" 애니메이션 위젯 (Qt, standalone) (v01.35)
#
# 계획서: docs/plans/A00240_PathTool_shrink_search_anim_plan.md (8장은 전부 추천안)
#
# 짙은 남색 "화면" 안에 폴더 트리를 왼쪽 -> 오른쪽 그래프로 그리고, 탐색기가 목표 파일을 DFS 로 찾아 들어간다.
# 노드 24 ~ 36 개 · 깊이 5 단 + 옅은 교차선 + 배경 성좌 - 복잡해 보이게(사용자 요청).
#
# 한 바퀴 = PERIOD (5.6 초), 진행값 f (0..1):
#   0.00 - 0.12  ① 자라남   선이 부모에서 자식으로 그려지고 노드가 톡 튄다(깊이 순)
#   0.12 - 0.70  ② 탐색     빛 알갱이가 꼬리를 끌며 선을 따라간다. 지금 노드는 후광이 숨쉰다.
#                           막다른 가지는 되돌아 나오며 식은 색으로 남는다.
#   0.70 - 0.82  ③ 발견     목표가 별로 바뀌며 번쩍(퍼지는 링), 목표 -> 루트로 경로가 금색으로 켜진다
#   0.82 - 0.92  ④ 머무름   찾은 경로만 빛나고 나머지는 어둡게, 경로 위로 빛이 한 번 더 흐른다
#   0.92 - 1.00  ⑤ 사라짐   페이드아웃 -> 다음 바퀴는 다른 트리 · 다른 목표
#
# 장면은 **시각 하나로 전부 계산**한다(프레임마다 상태를 쌓지 않음) - set_elapsed(sec) 로 어느 장면이든 그대로 재현된다.
# 트리 모양은 random.Random(시드 + 바퀴 번호) - 같은 시각이면 같은 그림. 그림은 전부 QPainter, 외부 에셋 없음.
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


# ---------------------------------------------------------------------- 시간표

PERIOD = 5.6
BUILD_END = 0.12
SEARCH_END = 0.70
FOUND_END = 0.82
HOLD_END = 0.92

#: 되돌아오는 이동은 들어가는 이동보다 빠르다 (시간 가중치)
BACK_WEIGHT = 0.45

# ---------------------------------------------------------------------- 트리 크기

MAX_DEPTH = 5
NODE_RANGE = (24, 36)
LEAF_RANGE = (12, 17)
#: 목표를 고를 때 이동 수(가중치 합) 범위 - 너무 짧으면 밋밋, 너무 길면 알갱이가 너무 빠르다
MOVE_RANGE = (16.0, 32.0)
MIN_DEAD_ENDS = 2

# ---------------------------------------------------------------------- 색

PANEL_TOP = "#0F1724"
PANEL_BOTTOM = "#16233A"
IDLE = "#3E5068"
CYAN = "#4FE3FF"
DEAD = "#1F5F6E"
GOLD = "#FFC857"
WHITE = "#F4FBFF"


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def seg(f, a, b):
    """f 가 [a, b] 에서 0..1."""
    return clamp((f - a) / (b - a))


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


# ====================================================================== 장면 (Qt 없음)

class Scene(object):
    """한 바퀴의 트리 · 배치 · 탐색 순서. 좌표는 0..1 정규화(그릴 때 패널에 맞춘다).

    nodes[i] = {"parent", "children", "depth", "x", "y"}  (0 = 루트)
    moves    = [(kind, parent, child)]  kind 'f'(들어감) / 'b'(되돌아옴)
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
        self.target, self.moves = self._pick_target(rng)
        self.path = self.path_to(self.target)
        self._schedule()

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

    def dfs_moves(self, target):
        moves = []

        def dfs(i):
            if i == target:
                return True
            for c in self.nodes[i]["children"]:
                moves.append(("f", i, c))
                if dfs(c):
                    return True
                moves.append(("b", c, i))
            return False

        dfs(0)
        return moves

    @staticmethod
    def weight(moves):
        return sum(1.0 if k == "f" else BACK_WEIGHT for k, _a, _b in moves)

    def _pick_target(self, rng):
        """막다른 가지를 겪고(이야기), 너무 길지 않은 잎을 고른다. 깊은 잎을 우선."""
        good, fallback = [], []
        for leaf in self.leaves():
            moves = self.dfs_moves(leaf)
            w = self.weight(moves)
            dead = sum(1 for k, _a, _b in moves if k == "b")
            item = (leaf, moves)
            if MOVE_RANGE[0] <= w <= MOVE_RANGE[1] and dead >= MIN_DEAD_ENDS:
                if self.nodes[leaf]["depth"] >= 3:
                    good.append(item)
                else:
                    fallback.append(item)
            elif w <= MOVE_RANGE[1]:
                fallback.append(item)
        if good:
            return rng.choice(good)
        if fallback:
            return max(fallback, key=lambda it: self.weight(it[1]))
        leaf = self.leaves()[0]
        return leaf, self.dfs_moves(leaf)

    def _schedule(self):
        """이동마다 (시작, 끝) 진행값 - 탐색 구간을 가중치로 나눈다. 노드 도착 · 식음 시각도 적는다."""
        total = max(self.weight(self.moves), 1e-6)
        span = SEARCH_END - BUILD_END
        self.times = []
        self.arrive = {0: BUILD_END}
        self.dead = {}
        t = BUILD_END
        for kind, a, b in self.moves:
            dt = span * (1.0 if kind == "f" else BACK_WEIGHT) / total
            self.times.append((t, t + dt))
            if kind == "f":
                self.arrive[b] = t + dt
            else:
                self.dead[a] = t + dt
            t += dt

    # ------------------------------------------------------------ 시각 -> 상태

    def explorer(self, f):
        """(이동 번호, 진행값 0..1) - 탐색 구간 밖이면 None."""
        if f < BUILD_END or f >= SEARCH_END:
            return None
        for k, (a, b) in enumerate(self.times):
            if a <= f < b:
                return k, (f - a) / (b - a)
        return None

    def focus(self, f):
        """지금 탐색기가 서 있는(마지막으로 닿은) 노드."""
        node = 0
        for k, (a, b) in enumerate(self.times):
            if f >= b:
                node = self.moves[k][2]
        return node

    def build_progress(self, i, f):
        """노드 i 가 나타난 정도 0..1 (① 자라남, 깊이 순)."""
        d = self.nodes[i]["depth"]
        slot = BUILD_END / float(MAX_DEPTH + 1)
        return seg(f, d * slot, (d + 1) * slot)

    def path_lit(self, i, f):
        """찾은 경로 위의 노드 i 가 금색으로 켜진 정도 (목표에서 루트 쪽으로 번진다)."""
        if i not in self.path:
            return 0.0
        rank = len(self.path) - 1 - self.path.index(i)       # 목표 = 0
        steps = max(1, len(self.path) - 1)
        start = SEARCH_END + (FOUND_END - SEARCH_END) * 0.25 * (1 + rank / float(steps) * 2.2)
        return ease_out(seg(f, start, start + 0.025))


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
        f = self.frac()
        fade = 1.0 - seg(f, HOLD_END, 1.0)
        painter.setOpacity(fade)
        self._draw_graph(painter, scene, f)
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

    def _draw_graph(self, painter, scene, f):
        nodes = scene.nodes
        pos = [self._point(n) for n in nodes]
        curves = {}
        for i, n in enumerate(nodes):
            if n["parent"] is not None:
                curves[i] = self._curve(pos[n["parent"]], pos[i])

        idle, cyan, dead, gold = QColor(IDLE), QColor(CYAN), QColor(DEAD), QColor(GOLD)
        found = f >= SEARCH_END
        hold = seg(f, FOUND_END, FOUND_END + 0.03)          # ④ 나머지를 어둡게
        dim = 1.0 - 0.6 * hold
        move = scene.explorer(f)

        # ---- 교차선 (옅게, 탐색 안 함)
        for a, b in scene.cross:
            k = min(scene.build_progress(a, f), scene.build_progress(b, f))
            if k <= 0:
                continue
            c = QColor(idle)
            c.setAlphaF(0.32 * k * dim)
            painter.setPen(QPen(c, 0.7, Qt.DashLine))
            path = QPainterPath(pos[a])
            path.lineTo(pos[b])
            painter.drawPath(path)

        # ---- 트리 선
        painter.setBrush(Qt.NoBrush)
        for i, pts in curves.items():
            grow = scene.build_progress(i, f)
            if grow <= 0:
                continue
            base = QColor(idle)
            base.setAlphaF(0.55 * dim)
            painter.setPen(QPen(base, 1.1, Qt.SolidLine, Qt.RoundCap))
            painter.drawPath(self._partial(pts, 0.0, ease_out(grow)))

            lit = self._edge_lit(scene, i, f, move)
            if lit > 0:
                cooled = self._cool(scene, i, f)
                col = mix(cyan, dead, cooled)
                col.setAlphaF((0.95 - 0.35 * cooled) * dim)
                glow = QColor(col)
                glow.setAlphaF(0.22 * (1 - cooled) * dim)
                part = self._partial(pts, 0.0, lit)
                painter.setPen(QPen(glow, 4.0, Qt.SolidLine, Qt.RoundCap))
                painter.drawPath(part)
                painter.setPen(QPen(col, 1.6, Qt.SolidLine, Qt.RoundCap))
                painter.drawPath(part)

        # ---- 찾은 경로 (금색, 넓고 옅게 + 좁고 밝게)
        if found:
            for i in scene.path[1:]:
                k = scene.path_lit(i, f)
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

        # ---- 노드
        for i, n in enumerate(nodes):
            appear = scene.build_progress(i, f)
            if appear <= 0:
                continue
            col = QColor(idle)
            if i in scene.arrive and f >= scene.arrive[i]:
                col = mix(cyan, dead, self._cool(scene, i, f))
            plit = scene.path_lit(i, f) if found else 0.0
            if plit > 0:
                col = mix(col, gold, plit)
            elif found:
                col.setAlphaF(col.alphaF() * dim)
            size = ease_out_back(appear)
            if i == scene.target and plit > 0:
                continue                                    # 별은 아래에서 따로
            self._draw_node(painter, pos[i], n, i, col, size)

        # ---- 후광 (가산 합성 - 어두운 패널 안이라 하얗게 날지 않는다)
        painter.setCompositionMode(QPainter.CompositionMode_Plus)
        if not found:
            for i, t_arrive in scene.arrive.items():
                flash = math.exp(-max(0.0, f - t_arrive) * PERIOD / 0.35) if f >= t_arrive else 0.0
                if flash > 0.02:
                    self._halo(painter, pos[i], 9.0, cyan, 0.55 * flash)
            if BUILD_END <= f < SEARCH_END:
                breath = 0.5 + 0.5 * math.sin(self._total * 2 * math.pi * 1.6)
                self._halo(painter, pos[scene.focus(f)], 10.0 + 3.0 * breath, cyan, 0.45 + 0.25 * breath)
        else:
            for i in scene.path:
                k = scene.path_lit(i, f)
                if k > 0:
                    self._halo(painter, pos[i], 8.0, gold, 0.35 * k)
        # 빛 알갱이 + 꼬리
        if move is not None:
            k, u = move
            kind, a, b = scene.moves[k]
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
                self._halo(painter, p, 5.5 - s * 0.45, cyan, 0.8 * alpha)
            self._halo(painter, self._along(pts, head), 3.0, QColor(WHITE), 0.95)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        # ---- ③ 발견: 목표가 별 + 퍼지는 링
        if found:
            tp = pos[scene.target]
            k = seg(f, SEARCH_END, SEARCH_END + 0.03)
            ring = seg(f, SEARCH_END, SEARCH_END + 0.07)
            if 0 < ring < 1:
                c = QColor(GOLD)
                c.setAlphaF(0.9 * (1 - ring))
                painter.setPen(QPen(c, 1.6))
                painter.setBrush(Qt.NoBrush)
                r = 4 + 22 * ease_out(ring)
                painter.drawEllipse(tp, r, r)
            painter.setCompositionMode(QPainter.CompositionMode_Plus)
            self._halo(painter, tp, 12.0 + 6.0 * (1 - k), QColor(GOLD), 0.7)
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
            self._draw_star(painter, tp, 2.5 + 3.0 * ease_out_back(k), QColor(GOLD))

            # ④ 경로 위로 빛이 한 번 더 흐른다 (루트 -> 목표)
            run = seg(f, FOUND_END, HOLD_END)
            if 0 < run < 1:
                edges = scene.path[1:]
                x = run * len(edges)
                idx = min(int(x), len(edges) - 1)
                p = self._along(curves[edges[idx]], x - idx)
                painter.setCompositionMode(QPainter.CompositionMode_Plus)
                self._halo(painter, p, 6.0, QColor(WHITE), 0.7)
                painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

    @staticmethod
    def _edge_lit(scene, i, f, move):
        """노드 i 로 들어가는 선이 청록으로 그려진 길이 (0..1)."""
        if i not in scene.arrive:
            return 0.0
        if f >= scene.arrive[i]:
            return 1.0
        if move is not None:
            kind, a, b = scene.moves[move[0]]
            if kind == "f" and b == i:
                return move[1]
        return 0.0

    @staticmethod
    def _cool(scene, i, f):
        """막다른 가지로 식은 정도 0..1 (되돌아 나온 뒤 0.3 초에 걸쳐)."""
        if i not in scene.dead:
            return 0.0
        return seg(f, scene.dead[i], scene.dead[i] + 0.3 / PERIOD)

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
    def _draw_star(painter, p, r, color):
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
        painter.setPen(QPen(QColor(WHITE), 0.6))
        painter.setBrush(color)
        painter.drawPath(path)
