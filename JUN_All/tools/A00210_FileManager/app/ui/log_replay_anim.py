# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00210_FileManager - Shrink "Log Replay" 애니메이션 위젯 (Qt, standalone) (v01.62, 바탕 자두색 v01.63)
#
# 메시지: "각 파일에 기록된 로그를 보고, 파일을 열기 전에 미리 이해한다".
# 알고리즘: 로그 재생(Event Sourcing) - 기록을 차례로 적용해 지금 상태를 다시 만든다.
#
#   ┌──────────────────────────────────────┐
#   │ ▤ log tape  │   ┌ file card ┐   │ ▫ │   왼쪽 : 로그 테이프가 끝없이 위로 흐른다
#   │ ─ ● ▬▬▬     │   │ ▦▦▦░░░    │   │ ▫ │   가운데 읽기 선(read head)을 지나는 줄마다 빛 알갱이가
#   │═● ▬▬▬▬▬ ════╪══▶│ ▦▦░░░░    │   │ ▫ │   카드로 날아가 썸네일 타일 묶음을 채운다(대각선 순서)
#   │ ─ ● ▬▬      │   │ ▬▬▬  ●●●  │   │   │   제목 줄 · 작업자 색 점도 줄마다 붙는다
#   │ ▣ ▬▬▬▬ (새 파일 머리 줄)        │   │   다 채워지면 빛이 훑고 ✓ -> 오른쪽 기둥으로 작아져 들어간다
#   └──────────────────────────────────────┘   기둥도 위로 끝없이 흐르고 맨 위에서 사라진다
#
# **바퀴(cycle)가 없다** - 시간은 start() 이후 계속 흐르고, 카드 k 는 k * CARD_PERIOD 에 들어온다.
# 앞 카드가 기둥으로 가는 동안 다음 카드가 이미 들어와 읽히므로 쉬는 순간이 없다(끝없이 재생되는 느낌 - 사용자 요청).
# 카드 · 로그 줄은 random.Random(seed, k) 로 만든다 - 같은 시각이면 같은 그림(set_elapsed 로 재현).
# 그림은 전부 QPainter, 외부 에셋 없음. 172 x 133 설계 좌표에 그리고 위젯 크기에 맞춰 비율을 유지해 키운다.
# 인터페이스는 FolderAnimWidget 과 같다: start() / stop() / set_elapsed() / is_running() / elapsed().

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


# ---------------------------------------------------------------------- 시간 (초)

CARD_PERIOD = 3.2        # 카드 하나가 들어와서 다음 카드가 들어올 때까지
ENTER_DELAY = 0.15       # 앞 카드가 비켜날 틈 - 그 뒤에 새 카드가 테이프 쪽에서 나온다(겹치지 않게)
ENTER = 0.35             # 카드가 들어오는 시간 (머리 줄이 읽힐 때)
FLY = 0.32               # 빛 알갱이가 테이프에서 카드까지 날아가는 시간
FINISH = 0.45            # 다 채워진 뒤 빛이 훑고 ✓ 가 붙는 시간
LEAVE = 0.5              # 기둥으로 작아져 들어가는 시간
LINES = (5, 7)           # 카드 하나의 로그 줄 수

# ---------------------------------------------------------------------- 배치 (172 x 133 설계 좌표)

DESIGN_W, DESIGN_H = 172.0, 133.0
TAPE_X0, TAPE_X1 = 7.0, 54.0
HEAD_Y = 66.0                        # 읽기 선
TAPE_SPEED = 24.0                    # 테이프가 위로 흐르는 속도 (px / 초)
CARD_CX, CARD_CY = 89.0, 66.0        # 되살리는 카드의 가운데
CARD_W, CARD_H = 48.0, 62.0
COLS, ROWS = 6, 5                    # 썸네일 타일
TILE, GAP = 6.0, 1.0
STACK_CX = 145.0
STACK_Y0 = 104.0                     # 기둥에 막 들어온 카드의 가운데 y
STACK_STEP = 37.0                    # 카드 하나만큼 (CARD_PERIOD 동안 이만큼 위로)
STACK_SCALE = 0.55

# ---------------------------------------------------------------------- 색

#: 바탕 = 짙은 자두색 (v01.62 사용자 요청 - A00240 Path Search 의 짙은 남색과 다르게, A00220 Marble 은 숲 녹색)
PANEL_TOP = "#1A1024"
PANEL_BOTTOM = "#2B1A3C"
PANEL_EDGE = (198, 150, 255, 60)
GRID_DOT = (200, 160, 230, 26)
CARD_FILL = (44, 28, 60, 235)
INK = "#5A4870"                      # 아직 안 채워진 것 · 테이프 글줄
INK_BRIGHT = "#CDB8E6"
GOLD = "#FFC857"
WHITE = "#F4FBFF"
#: 작업자 색 (로그 줄의 점 · 빛 알갱이 · 카드의 작업자 점)
WORKERS = ("#4FE3FF", "#B98CFF", "#5CFFB0", "#FF8A7A")


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def seg(t, a, b):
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


def hsv(h, s, v, a=1.0):
    c = QColor()
    c.setHsvF(h % 1.0, clamp(s), clamp(v), clamp(a))
    return c


# ====================================================================== 카드 하나 (Qt 색만 씀)

class Card(object):
    """파일 하나 = 로그 줄 n 개 + 그 줄들로 되살아나는 썸네일 모자이크."""

    def __init__(self, seed, k):
        rng = random.Random(seed * 100003 + k * 7919 + 11)
        self.k = k
        self.t0 = k * CARD_PERIOD
        self.n = rng.randint(*LINES)
        self.hue = rng.random()
        self.accent = hsv(self.hue, 0.55, 1.0)
        # 로그 줄: (읽히는 시각, 작업자 번호, 글줄 길이 둘)
        first = ENTER_DELAY + ENTER
        span = CARD_PERIOD - FINISH - FLY - first
        step = span / float(self.n - 1)
        self.lines = []
        for j in range(self.n):
            read = self.t0 + first + j * step
            self.lines.append((read, rng.randrange(len(WORKERS)),
                               rng.uniform(12, 26), rng.uniform(0, 10)))
        self.header = self.t0 + ENTER_DELAY   # 새 파일 머리 줄이 읽기 선에 닿는 시각 = 카드가 나오기 시작
        self.done = self.lines[-1][0] + FLY   # 마지막 조각이 닿은 시각
        self.leave = self.t0 + CARD_PERIOD    # 기둥으로 떠나는 시각
        # 썸네일 모자이크: 하늘 그라데이션 + 둥근 피사체(해 · 머리) + 땅 실루엣
        sky_top = hsv(self.hue, 0.45, 0.55)
        sky_bot = hsv(self.hue + 0.08, 0.35, 0.85)
        subj = hsv(self.hue + 0.5, 0.5, 1.0)
        ground = hsv(self.hue + 0.12, 0.6, 0.35)
        sx, sy, sr = rng.uniform(1.2, 4.2), rng.uniform(0.8, 2.2), rng.uniform(0.9, 1.5)
        horizon = [rng.uniform(2.8, 4.0) for _ in range(COLS)]
        self.mosaic = []
        for r in range(ROWS):
            row = []
            for c in range(COLS):
                k_ = r / float(ROWS - 1)
                col = QColor(
                    int(sky_top.red() + (sky_bot.red() - sky_top.red()) * k_),
                    int(sky_top.green() + (sky_bot.green() - sky_top.green()) * k_),
                    int(sky_top.blue() + (sky_bot.blue() - sky_top.blue()) * k_))
                if math.hypot(c - sx, r - sy) < sr:
                    col = subj
                if r >= horizon[c]:
                    col = ground
                row.append(col)
            self.mosaic.append(row)
        # 타일을 줄 수만큼 묶는다 - 대각선 순서(조금 흔들림)로 이어진 덩어리
        tiles = [(c, r) for r in range(ROWS) for c in range(COLS)]
        tiles.sort(key=lambda cr: cr[0] + 0.7 * cr[1] + rng.uniform(-0.6, 0.6))
        self.groups = []
        per = len(tiles) / float(self.n)
        for j in range(self.n):
            self.groups.append(tiles[int(round(j * per)):int(round((j + 1) * per))])
        self.group_of = {}
        for j, g in enumerate(self.groups):
            for cr in g:
                self.group_of[cr] = j

    def arrive(self, j):
        return self.lines[j][0] + FLY

    def worker_color(self, j):
        return QColor(WORKERS[self.lines[j][1]])


# ====================================================================== 위젯

class LogReplayAnimWidget(QWidget):
    """Shrink 때 버튼 왼쪽에서 로그 재생 장면을 끝없이 그린다. start() 로 재생, stop() 으로 정지."""

    FRAME_MS = 33        # 약 30fps (A00240 Path Search 와 같음)

    def __init__(self, parent=None):
        super(LogReplayAnimWidget, self).__init__(parent)
        self._clock = QElapsedTimer()
        self._total = 0.0
        self._seed = 0
        self._cards = {}
        self._resume = False
        self._timer = QTimer(self)
        self._timer.setInterval(self.FRAME_MS)
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------ 제어

    def start(self):
        """처음부터 재생한다 (Shrink 를 켤 때마다). 켤 때마다 다른 파일들로 시작한다."""
        self._seed = random.randint(0, 99999)
        self._cards = {}
        self._total = 0.0
        self._clock.start()
        self._timer.start()
        self.update()

    def stop(self):
        self._timer.stop()
        self._resume = False
        self._total = 0.0
        self.update()

    def set_elapsed(self, seconds, seed=0):
        """그 시각의 모습으로 고정한다 (테스트 · 캡처용). 타이머는 멈춘다."""
        self._timer.stop()
        if seed != self._seed:
            self._cards = {}
        self._seed = seed
        self._total = float(seconds)
        self.update()

    def is_running(self):
        return self._timer.isActive()

    def elapsed(self):
        return self._total

    def card(self, k):
        if k not in self._cards:
            if len(self._cards) > 24:
                low = k - 8
                self._cards = dict((key, v) for key, v in self._cards.items() if key >= low)
            self._cards[k] = Card(self._seed, k)
        return self._cards[k]

    def current_index(self, t=None):
        t = self._total if t is None else t
        return int(math.floor(t / CARD_PERIOD))

    def _tick(self):
        self._total = self._clock.elapsed() / 1000.0
        self.update()

    def hideEvent(self, event):
        # Pin 토글처럼 창 플래그가 바뀌면 잠깐 숨었다 다시 보인다 - 돌던 중이면 showEvent 에서 잇는다.
        self._resume = self._timer.isActive()
        self._timer.stop()
        super(LogReplayAnimWidget, self).hideEvent(event)

    def showEvent(self, event):
        super(LogReplayAnimWidget, self).showEvent(event)
        if self._resume:
            self._resume = False
            self._timer.start()

    def sizeHint(self):
        return QSize(172, 133)

    def minimumSizeHint(self):
        return QSize(50, 60)          # FolderAnimWidget 처럼 작게 - 창 최소 폭을 늘리지 않는다

    # ------------------------------------------------------------------ 그리기

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        panel = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        clip = QPainterPath()
        clip.addRoundedRect(panel, 8, 8)
        grad = QLinearGradient(panel.topLeft(), panel.bottomLeft())
        grad.setColorAt(0.0, QColor(PANEL_TOP))
        grad.setColorAt(1.0, QColor(PANEL_BOTTOM))
        p.setPen(QPen(QColor(*PANEL_EDGE), 1))
        p.setBrush(QBrush(grad))
        p.drawPath(clip)
        p.setClipPath(clip)

        # 설계 좌표(172 x 133) -> 위젯, 비율 유지 · 가운데
        s = min(self.width() / DESIGN_W, self.height() / DESIGN_H)
        p.translate((self.width() - DESIGN_W * s) / 2.0, (self.height() - DESIGN_H * s) / 2.0)
        p.scale(s, s)

        t = self._total
        self._draw_grid(p, t)
        self._draw_tape(p, t)
        self._draw_stack(p, t)
        self._draw_current(p, t)
        self._draw_particles(p, t)
        self._draw_tape_fade(p)
        p.end()

    def _draw_grid(self, p, t):
        step = 9.0
        off = (t * TAPE_SPEED * 0.25) % step       # 테이프 쪽으로 아주 천천히 흐른다
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(*GRID_DOT))
        y = 3.0 - off
        while y < DESIGN_H:
            x = 3.0
            while x < DESIGN_W:
                p.drawRect(QRectF(x, y, 1.0, 1.0))
                x += step
            y += step

    # ---- 로그 테이프 ----------------------------------------------------

    def _tape_y(self, read, t):
        """읽히는 시각 read 인 줄의 지금 y - 앞으로 읽힐 줄은 아래, 읽힌 줄은 위로 흘러간다."""
        return HEAD_Y + (read - t) * TAPE_SPEED

    def _draw_tape(self, p, t):
        # 테이프 바탕 (옅은 판)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 10))
        p.drawRoundedRect(QRectF(TAPE_X0 - 3, -4, TAPE_X1 - TAPE_X0 + 6, DESIGN_H + 8), 3, 3)

        span_up = HEAD_Y / TAPE_SPEED + 0.5
        span_down = (DESIGN_H - HEAD_Y) / TAPE_SPEED + 0.5
        k0 = self.current_index(t - span_up) - 1
        k1 = self.current_index(t + span_down) + 1
        for k in range(max(0, k0), k1 + 1):
            card = self.card(k)
            # 새 파일 머리 줄 - 구분선 + 작은 파일 아이콘(카드 색) + 긴 글줄
            y = self._tape_y(card.header, t)
            if -6 < y < DESIGN_H + 6:
                near = math.exp(-abs(card.header - t) / 0.25)
                div = QColor(card.accent)
                div.setAlphaF(0.25 + 0.5 * near)
                p.setPen(QPen(div, 0.6))
                p.drawLine(QPointF(TAPE_X0, y - 3.5), QPointF(TAPE_X1, y - 3.5))
                p.setPen(Qt.NoPen)
                icon = QColor(card.accent)
                icon.setAlphaF(0.6 + 0.4 * near)
                p.setBrush(icon)
                p.drawRect(QRectF(TAPE_X0, y - 2.0, 3.0, 4.0))
                bar = QColor(INK_BRIGHT)
                bar.setAlphaF(0.45 + 0.5 * near)
                p.setBrush(bar)
                p.drawRoundedRect(QRectF(TAPE_X0 + 5, y - 1.0, 30, 2.0), 1, 1)
            # 로그 줄 - 날짜 막대 · 작업자 점 · 글줄 (읽기 선에 가까울수록 밝다, 읽힌 줄은 흐리게)
            for j, (read, worker, w1, w2) in enumerate(card.lines):
                y = self._tape_y(read, t)
                if y < -4 or y > DESIGN_H + 4:
                    continue
                near = math.exp(-abs(read - t) / 0.18)
                done = 0.55 if read < t else 1.0
                date = QColor(INK)
                date.setAlphaF(0.9 * done)
                p.setPen(Qt.NoPen)
                p.setBrush(date)
                p.drawRect(QRectF(TAPE_X0, y - 0.8, 5.0, 1.6))
                dot = QColor(WORKERS[worker])
                dot.setAlphaF((0.55 + 0.45 * near) * done)
                p.setBrush(dot)
                p.drawEllipse(QPointF(TAPE_X0 + 8.5, y), 1.5, 1.5)
                text = QColor(INK).lighter(int(100 + 120 * near))
                text.setAlphaF(clamp(0.85 * done + 0.3 * near))
                p.setBrush(text)
                p.drawRoundedRect(QRectF(TAPE_X0 + 12, y - 0.9, w1, 1.8), 0.9, 0.9)
                if w2 > 3:
                    p.drawRoundedRect(QRectF(TAPE_X0 + 14 + w1, y - 0.9, w2, 1.8), 0.9, 0.9)
                if near > 0.05:
                    p.setCompositionMode(QPainter.CompositionMode_Plus)
                    self._halo(p, QPointF(TAPE_X0 + 8.5, y), 6.0, QColor(WORKERS[worker]), 0.6 * near)
                    p.setCompositionMode(QPainter.CompositionMode_SourceOver)

        # 읽기 선 - 테이프를 가로지르는 빛 + 양 끝 화살촉
        breath = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.2)
        g = QLinearGradient(QPointF(TAPE_X0 - 4, HEAD_Y), QPointF(TAPE_X1 + 6, HEAD_Y))
        g.setColorAt(0.0, QColor(79, 227, 255, 0))
        g.setColorAt(0.5, QColor(79, 227, 255, int(110 + 60 * breath)))
        g.setColorAt(1.0, QColor(79, 227, 255, 40))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawRect(QRectF(TAPE_X0 - 4, HEAD_Y - 3.5, TAPE_X1 - TAPE_X0 + 10, 7.0))
        p.setBrush(QColor(170, 240, 255, 220))
        p.drawRect(QRectF(TAPE_X0 - 4, HEAD_Y - 0.35, TAPE_X1 - TAPE_X0 + 10, 0.7))
        for x, d in ((TAPE_X0 - 5, 1), (TAPE_X1 + 7, -1)):
            tri = QPainterPath(QPointF(x, HEAD_Y - 2.5))
            tri.lineTo(x + 2.5 * d, HEAD_Y)
            tri.lineTo(x, HEAD_Y + 2.5)
            tri.closeSubpath()
            p.drawPath(tri)

    def _draw_tape_fade(self, p):
        """테이프 위 · 아래 끝을 바탕색으로 흐리게 - 끝없이 이어지는 느낌."""
        for y0, y1, top in ((0, 16, True), (DESIGN_H - 16, DESIGN_H, False)):
            g = QLinearGradient(QPointF(0, y0), QPointF(0, y1))
            edge = QColor(PANEL_TOP if top else PANEL_BOTTOM)
            clear = QColor(edge)
            clear.setAlpha(0)
            g.setColorAt(0.0, edge if top else clear)
            g.setColorAt(1.0, clear if top else edge)
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(g))
            p.drawRect(QRectF(TAPE_X0 - 4, y0, TAPE_X1 - TAPE_X0 + 8, y1 - y0))

    # ---- 카드 -----------------------------------------------------------

    def _tile_rect(self, c, r):
        x0 = -CARD_W / 2.0 + 3.5
        y0 = -CARD_H / 2.0 + 5.0
        return QRectF(x0 + c * (TILE + GAP), y0 + r * (TILE + GAP), TILE, TILE)

    def _group_center(self, card, j):
        pts = [self._tile_rect(c, r).center() for c, r in card.groups[j]]
        if not pts:
            return QPointF(0, 0)
        return QPointF(sum(q.x() for q in pts) / len(pts), sum(q.y() for q in pts) / len(pts))

    def _draw_card(self, p, card, t, cx, cy, scale, alpha, live):
        """카드 하나. live = 되살리는 중(가운데) - 빛 · 타일 튐을 그린다. 기둥의 카드는 완성된 모습."""
        p.save()
        p.translate(cx, cy)
        p.scale(scale, scale)
        p.setOpacity(p.opacity() * alpha)
        w, h = CARD_W, CARD_H
        fold = 8.0
        body = QPainterPath()
        body.moveTo(-w / 2, -h / 2)
        body.lineTo(w / 2 - fold, -h / 2)
        body.lineTo(w / 2, -h / 2 + fold)
        body.lineTo(w / 2, h / 2)
        body.lineTo(-w / 2, h / 2)
        body.closeSubpath()
        done = seg(t, card.done, card.done + 0.2)
        # 테두리 빛 (되살리는 동안 카드 색, 완성되면 금색)
        if live:
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            glow = QColor(card.accent if done <= 0 else GOLD)
            glow.setAlphaF(0.18 + 0.2 * done)
            p.setPen(QPen(glow, 5.0))
            p.setBrush(Qt.NoBrush)
            p.drawPath(body)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.setBrush(QColor(*CARD_FILL))
        edge = QColor(card.accent) if done <= 0 else QColor(GOLD)
        edge.setAlphaF(0.85)
        p.setPen(QPen(edge, 1.1))
        p.drawPath(body)
        p.setBrush(QColor(card.accent).darker(170))
        p.setPen(Qt.NoPen)
        corner = QPainterPath(QPointF(w / 2 - fold, -h / 2))
        corner.lineTo(w / 2 - fold, -h / 2 + fold)
        corner.lineTo(w / 2, -h / 2 + fold)
        corner.closeSubpath()
        p.drawPath(corner)

        # 썸네일 타일 - 자기 줄의 빛이 닿으면 튀어나오며 칠해진다
        for r in range(ROWS):
            for c in range(COLS):
                rect = self._tile_rect(c, r)
                j = card.group_of[(c, r)]
                k = seg(t, card.arrive(j), card.arrive(j) + 0.18) if live else 1.0
                p.setBrush(QColor(INK).darker(130))
                p.drawRect(rect)
                if k > 0:
                    col = QColor(card.mosaic[r][c])
                    col.setAlphaF(k)
                    grow = 0.5 + 0.5 * ease_out_back(k)
                    rr = QRectF(0, 0, rect.width() * grow, rect.height() * grow)
                    rr.moveCenter(rect.center())
                    p.setBrush(col)
                    p.drawRect(rr)
        # 제목 줄 (첫 조각과 함께) · 작업자 점 (줄마다 하나씩)
        base_y = -h / 2 + 5.0 + ROWS * (TILE + GAP) + 3.0
        title = seg(t, card.arrive(0), card.arrive(0) + 0.25) if live else 1.0
        p.setBrush(QColor(INK))
        p.drawRoundedRect(QRectF(-w / 2 + 3.5, base_y, w - 7, 2.6), 1.2, 1.2)
        if title > 0:
            c = QColor(INK_BRIGHT)
            p.setBrush(c)
            p.drawRoundedRect(QRectF(-w / 2 + 3.5, base_y, (w - 7) * 0.75 * ease_out(title), 2.6), 1.2, 1.2)
        for j in range(card.n):
            x = -w / 2 + 5.0 + j * 5.2
            y = base_y + 7.5
            k = seg(t, card.arrive(j), card.arrive(j) + 0.15) if live else 1.0
            if k <= 0:
                p.setBrush(QColor(INK))
                p.drawEllipse(QPointF(x, y), 1.1, 1.1)
                continue
            p.setBrush(card.worker_color(j))
            r = 1.6 * ease_out_back(k)
            p.drawEllipse(QPointF(x, y), r, r)

        if live:
            # 조각이 닿는 순간의 번쩍임
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            for j in range(card.n):
                a = card.arrive(j)
                if a <= t < a + 0.4:
                    self._halo(p, self._group_center(card, j), 12.0, card.worker_color(j),
                               0.7 * math.exp(-(t - a) / 0.12))
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            # 완성 - 빛이 대각선으로 훑는다
            sweep = seg(t, card.done, card.done + FINISH)
            if 0 < sweep < 1:
                p.save()
                p.setClipPath(body)
                x = -w + sweep * 2.2 * w
                g = QLinearGradient(QPointF(x - 10, 0), QPointF(x + 10, 0))
                g.setColorAt(0.0, QColor(255, 255, 255, 0))
                g.setColorAt(0.5, QColor(255, 250, 225, 150))
                g.setColorAt(1.0, QColor(255, 255, 255, 0))
                p.setBrush(QBrush(g))
                path = QPainterPath(QPointF(x - 10, -h / 2 - 4))
                path.lineTo(x + 10, -h / 2 - 4)
                path.lineTo(x - 4, h / 2 + 4)
                path.lineTo(x - 24, h / 2 + 4)
                path.closeSubpath()
                p.drawPath(path)
                p.restore()
        # ✓ 뱃지 (이해됨)
        badge = seg(t, card.done + 0.15, card.done + 0.4) if live else 1.0
        if badge > 0:
            r = 4.2 * ease_out_back(badge)
            centre = QPointF(w / 2 - 3.0, h / 2 - 3.0)
            p.setBrush(QColor(GOLD))
            p.setPen(QPen(QColor(WHITE), 0.6))
            p.drawEllipse(centre, r, r)
            if badge > 0.6:
                p.setPen(QPen(QColor("#2A2310"), 1.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                tick = QPainterPath(QPointF(centre.x() - 1.8, centre.y()))
                tick.lineTo(centre.x() - 0.4, centre.y() + 1.4)
                tick.lineTo(centre.x() + 2.0, centre.y() - 1.5)
                p.setBrush(Qt.NoBrush)
                p.drawPath(tick)
        p.restore()

    @staticmethod
    def _current_pose(card, t):
        """되살리는 카드의 (가운데 x, y, 배율, 투명도) - 읽기 선 쪽에서 작게 나와 자리로 커지며 온다."""
        enter = ease_out(seg(t, card.header, card.header + ENTER))
        cx = CARD_CX - (1.0 - enter) * 26.0
        cy = CARD_CY
        return cx, cy, 0.5 + 0.5 * enter, clamp(enter * 1.6)

    def _draw_current(self, p, t):
        """가운데에서 되살아나는 카드 (들어오는 중 포함)."""
        card = self.card(self.current_index(t))
        if t < card.header:
            return
        cx, cy, scale, alpha = self._current_pose(card, t)
        self._draw_card(p, card, t, cx, cy, scale, alpha, True)

    def _draw_stack(self, p, t):
        """완성된 카드 기둥 - 가운데에서 작아져 들어오고, 계속 위로 흐르다 맨 위에서 사라진다."""
        k_now = self.current_index(t)
        for k in range(max(0, k_now - 5), k_now):
            card = self.card(k)
            age = (t - card.leave) / CARD_PERIOD             # 떠난 뒤 지난 카드 수
            move = ease_out(seg(t, card.leave, card.leave + LEAVE))   # 처음에 빨리 비켜난다
            sx = STACK_CX
            sy = STACK_Y0 - age * STACK_STEP
            cx = CARD_CX + (sx - CARD_CX) * move
            cy = CARD_CY + (sy - CARD_CY) * move
            scale = 1.0 + (STACK_SCALE - 1.0) * move
            alpha = clamp((sy + 10.0) / 30.0) if move >= 1 else 1.0   # 맨 위로 빠지며 사라짐
            if alpha <= 0:
                continue
            # 막 떠나는 카드는 완성 모습 + 금빛 꼬리
            self._draw_card(p, card, t, cx, cy, scale, alpha, False)
            if move < 1:
                p.setCompositionMode(QPainter.CompositionMode_Plus)
                self._halo(p, QPointF(cx, cy), 18.0 * scale, QColor(GOLD), 0.35 * (1 - move))
                p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        # 기둥 레일 - 옅은 세로선
        p.setPen(QPen(QColor(200, 160, 230, 34), 0.8, Qt.DashLine))
        p.drawLine(QPointF(STACK_CX + 18, 6), QPointF(STACK_CX + 18, DESIGN_H - 6))

    # ---- 빛 알갱이 ------------------------------------------------------

    def _draw_particles(self, p, t):
        """읽힌 줄에서 카드의 타일 묶음까지 날아가는 빛 + 꼬리."""
        card = self.card(self.current_index(t))
        cx, cy, scale, _alpha = self._current_pose(card, t)
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        for j, (read, worker, _w1, _w2) in enumerate(card.lines):
            if not (read <= t < read + FLY):
                continue
            u = (t - read) / FLY
            target = self._group_center(card, j)
            end = QPointF(cx + target.x() * scale, cy + target.y() * scale)
            start = QPointF(TAPE_X1 + 2, HEAD_Y)
            ctrl = QPointF((start.x() + end.x()) / 2.0, min(start.y(), end.y()) - 16.0)
            color = QColor(WORKERS[worker])

            def at(v):
                v = clamp(v)
                a = 1 - v
                return QPointF(a * a * start.x() + 2 * a * v * ctrl.x() + v * v * end.x(),
                               a * a * start.y() + 2 * a * v * ctrl.y() + v * v * end.y())

            head = ease_out(u) * 0.85 + u * 0.15
            for s in range(9):
                v = head - s * 0.06
                if v < 0:
                    break
                self._halo(p, at(v), 5.0 - s * 0.4, color, 0.75 * (1 - s / 9.0) ** 1.6)
            self._halo(p, at(head), 2.6, QColor(WHITE), 0.95)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)

    @staticmethod
    def _halo(p, centre, radius, color, strength):
        if strength <= 0 or radius <= 0:
            return
        g = QRadialGradient(centre, radius)
        c0 = QColor(color)
        c0.setAlphaF(clamp(strength))
        c1 = QColor(color)
        c1.setAlphaF(0.0)
        g.setColorAt(0.0, c0)
        g.setColorAt(1.0, c1)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(centre, radius, radius)
