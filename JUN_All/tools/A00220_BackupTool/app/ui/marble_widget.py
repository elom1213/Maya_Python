# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00220_BackupTool - "Marble" 상태 애니메이션 위젯 (Qt, standalone) (v01.22)
#
# 표현: 옵저버 패턴 + 디바운스(debounce) - ReactiveX 마블 다이어그램.
#   이 툴은 파일을 지켜보다가(Observer) 저장 이벤트가 오면 반응하고, Save Delay 동안 조용해질 때까지 기다렸다가(debounce)
#   백업한다. 그 흐름을 그대로 그린다.
#
#   scene.mb ··○·····✕····●···········│◉    파일 레인 - 시간이 왼쪽으로 흐르고 오른쪽 끝이 "지금"(관찰자 눈)
#   rig.ma   ··········●···············│     · = 1초마다 찍히는 관찰 점(poll), ● = 저장, ✕ = 다시 저장돼 취소된 저장
#           ┌ debounce(10s) ═════════◔ ┐     연산자 상자 - 저장 뒤 Save Delay 동안 대기 막대 + 시계 링이 차오른다
#   backup   ─────────★─────────────────     출력 레인 - 백업되면 금색 별이 떨어지고 원인 저장과 점선으로 이어진다
#
# 상태 신호는 DinoWidget 과 같다: set_running(on) · notify_save(path) · spin(paths) - 공룡과 메뉴로 바꿔 쓸 수 있다.
#   notify_save : 그 파일 레인에 빨간 구슬이 번쩍(퍼지는 링) + 대기 시작(같은 파일 대기 중이면 앞 저장은 취소 ✕ + 링 리셋)
#   spin        : 연산자에서 금색 별이 출력 레인으로 떨어진다(빛 기둥 + 터짐), 그 파일 레인이 금빛으로 번쩍
#   set_running(False) : 흐름이 멈추고 흐려진다
# Auto Backup 을 끄면(주기 백업) 연산자가 `interval(m:ss)` 로 바뀌고 링은 다음 백업까지의 진행을 보여 준다.
#
# 파일 목록 · 모드 · 지연은 공급 함수(set_sources)로 매 프레임 읽는다 - 메인 창과 따로 동기화할 필요가 없다.
# 시간은 "가상 시각" - 달리는 동안에만 흐른다(정지하면 그림이 멈춘다). 그림은 전부 QPainter, 외부 에셋 없음.
# 바탕은 짙은 숲 녹색 - A00240 Path Search(남색) · A00210 Log Replay(자두색)과 다르게.

import math
import os

from Framework.qt.qt import (
    QWidget,
    QTimer,
    QElapsedTimer,
    QPainter,
    QPainterPath,
    QColor,
    QPen,
    QBrush,
    QFont,
    QRadialGradient,
    QLinearGradient,
    QPointF,
    QRectF,
    QSize,
    Qt,
)


# ---------------------------------------------------------------------- 색

PANEL_TOP = "#0C1A16"
PANEL_BOTTOM = "#123128"
PANEL_EDGE = (92, 255, 176, 55)
LANE = "#2F5A4E"
LABEL = "#8FC2B2"
POLL = "#3C7464"
EYE = "#5CFFB0"
SAVE = "#FF6B5E"          # 저장 - 공룡의 저장 강조(빨강)와 같은 계열
CANCEL = "#6E8A82"
GOLD = "#FFC857"
WHITE = "#F4FBF7"
OP_FILL = (18, 52, 44, 220)
OP_EDGE = "#3E8A74"

# ---------------------------------------------------------------------- 시간 (초)

POLL_SEC = 1.0            # 관찰 점 간격
SAVE_FLASH = 0.6          # 저장 구슬이 번쩍이는 시간
SCREEN_FLASH = 0.45       # v01.24 저장 순간 화면 전체가 밝게 반짝이는 시간
SCREEN_FLASH_COLOR = (225, 255, 240)     # 옅은 민트빛 흰색
SCREEN_FLASH_ALPHA = 0.28                # 처음 세기 (살짝)

# v01.25 관찰 파형 - 관찰자 눈의 빛이 위아래로 훑은 자취가 시간 흐름(왼쪽)을 따라 사인 곡선이 된다 (지진계 · 오실로스코프).
SAMPLE_DT = 1 / 30.0      # 파형을 기록하는 간격 (초)
# 빠르기는 **화면 위 파장(px)** 기준 - 판이 흐르는 속도(창 폭 · Save Delay 에 따라 다름)로 나눠 Hz 를 정한다.
# (시간 기준 0.62 Hz 로 두었더니 Shrink 크기에선 한 주기가 11 px 이라 빗살처럼 촘촘해 구슬을 가렸다)
WAVE_LAMBDA = (0.30, 36.0, 80.0)   # 한 주기 = 레인 폭의 30%, 36 ~ 80 px
WAVE_AMP = 0.92           # 진폭 - 레인을 모두 지나간다 (곡선이 레인과 만나는 곳이 관찰 점)
WAVE_WAIT = 0.9           # 디바운스 대기 중 빨라지는 정도 (남은 대기 1 = 빠르기 x 1.9)
WAVE_INTERVAL_SLOW = 0.5  # Auto Backup 끔(주기 백업) - 평소의 절반 빠르기로 천천히 숨 쉬는 파형
WAVE_JITTER = 0.28        # 저장 순간 곡선이 튀는 세기 (지진계의 흔들림)
JITTER_TAU = 0.6          # 그 흔들림이 잦아드는 시간
RED_TAU = 0.9             # 저장 순간 붉게 물든 것이 빠지는 시간
GOLD_PULSE_SEC = 0.9      # 백업 금빛 펄스가 곡선을 따라 달리는 시간
GOLD_SPAN_SEC = 3.0       # 그 펄스가 거슬러 달리는 곡선의 길이 (초 분량)
WAVE_KEEP_SEC = 90.0      # 기록을 이만큼만 둔다
BACKUP_FLASH = 0.9        # 백업 별이 떨어지고 터지는 시간
HISTORY_SEC = 120.0       # 이보다 오래된 사건은 버린다


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def seg(t, a, b):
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


class MarbleWidget(QWidget):
    """옵저버 + 디바운스 마블 다이어그램. DinoWidget 과 같은 신호를 받는다."""

    FRAME_MS = 33

    def __init__(self, parent=None):
        super(MarbleWidget, self).__init__(parent)
        self._running = False
        self._vt = 0.0                    # 가상 시각 - 달리는 동안에만 흐른다
        self._clock = QElapsedTimer()
        self._clock.start()
        self._last_ms = 0
        self._resume = False
        # 사건: 저장 [{"file", "t", "cancel"(취소된 가상 시각 or None), "done"(백업된 가상 시각 or None)}]
        self._saves = []
        # 백업 [{"file"(None = 모르는 파일), "t", "save"(원인 저장 dict or None)}]
        self._backups = []
        self._pending = {}                # file -> 대기 중인 저장 dict
        self._flash_vt = None             # v01.24 마지막 저장의 가상 시각 - 화면 전체 반짝임
        # v01.25 관찰 파형
        self._phase = 0.0
        self._excite = 0.0                # 저장 순간 1 -> 잦아듦 (곡선이 튐)
        self._red = 0.0                   # 저장 순간 1 -> 빠짐 (곡선이 붉게)
        self._samples = []                # [(가상 시각, y 0..1, 붉은 정도, 대기 남은 비율)]
        self._wave_hz = 0.2               # 평소 빠르기 (그릴 때 판 흐름 속도 / 파장으로 갱신)
        self._gold = []                   # 백업 금빛 펄스가 시작된 가상 시각
        # 공급 함수 (set_sources)
        self._files_fn = lambda: []
        self._auto_fn = lambda: True
        self._delay_fn = lambda: 10.0
        self._interval_fn = lambda: (0.0, 300.0)   # (지난 초, 주기 초)
        self._timer = QTimer(self)
        self._timer.setInterval(self.FRAME_MS)
        self._timer.timeout.connect(self._tick)
        self.setMinimumSize(120, 96)

    # ------------------------------------------------------------------ 공급 · 신호

    def set_sources(self, files_fn=None, auto_fn=None, delay_fn=None, interval_fn=None):
        """메인 창의 상태를 읽는 함수들. 매 프레임 불러 쓴다."""
        if files_fn is not None:
            self._files_fn = files_fn
        if auto_fn is not None:
            self._auto_fn = auto_fn
        if delay_fn is not None:
            self._delay_fn = delay_fn
        if interval_fn is not None:
            self._interval_fn = interval_fn
        self.update()

    def set_running(self, on):
        on = bool(on)
        if on == self._running:
            return
        self._running = on
        self._last_ms = self._clock.elapsed()
        if on:
            if self.isVisible():
                self._timer.start()
        else:
            self._timer.stop()
            self._pending.clear()         # 메인 창도 정지 때 예약 백업을 비운다
        self.update()

    def is_running(self):
        return self._running

    def is_animating(self):
        return self._timer.isActive()

    def notify_save(self, path=None):
        """파일 저장 감지 - 레인에 저장 구슬, 디바운스 대기 시작(같은 파일 대기 중이면 앞 저장 취소)."""
        if not self._running:
            self.set_running(True)
        key = self._key(path)
        old = self._pending.get(key)
        if old is not None:
            old["cancel"] = self._vt
        save = {"file": key, "t": self._vt, "cancel": None, "done": None}
        self._saves.append(save)
        self._pending[key] = save
        self._flash_vt = self._vt         # 화면 전체가 살짝 밝게 반짝 (v01.24)
        self._excite = 1.0                # v01.25 곡선이 크게 튀고
        self._red = 1.0                   #        붉게 물든다
        self.update()

    def spin(self, paths=None):
        """실제 백업 완료 - 출력 레인에 금색 별. paths 를 모르면(None) 대기 중인 것 전부 또는 이름 없는 별 하나."""
        if not self._running:
            self.set_running(True)
        keys = [self._key(p) for p in paths] if paths else list(self._pending.keys())
        if not keys:
            keys = [None]
        for key in keys:
            save = self._pending.pop(key, None) if key is not None else None
            if save is not None:
                save["done"] = self._vt
            self._backups.append({"file": key, "t": self._vt, "save": save})
        self._gold.append(self._vt)       # v01.25 금빛 펄스가 곡선을 따라 한 번 달린다
        self.update()

    def advance(self, seconds):
        """가상 시각을 앞으로 (테스트 · 캡처용) - 실제 재생처럼 작은 단계로 나눠 파형도 기록한다."""
        self._advance_time(float(seconds))
        self._prune()
        self.update()

    def _advance_time(self, seconds):
        left = seconds
        while left > 1e-9:
            dt = min(SAMPLE_DT, left)
            self._vt += dt
            if self._running:
                self._wave_step(dt)
            left -= dt

    def _wave_step(self, dt):
        """관찰 파형 한 단계 (v01.25). 디바운스 대기 중이면 남은 대기만큼 빨라지고, 저장 뒤엔 튀며 붉고, 잦아든다."""
        rem = 0.0
        if self._auto_fn():
            delay = max(0.01, float(self._delay_fn() or 0.0))
            if self._pending:
                latest = max(s["t"] for s in self._pending.values())
                rem = 1.0 - seg(self._vt, latest, latest + delay)
            freq = self._wave_hz * (1.0 + WAVE_WAIT * rem)
        else:
            freq = self._wave_hz * WAVE_INTERVAL_SLOW
        self._phase += 2 * math.pi * freq * dt
        self._excite *= math.exp(-dt / JITTER_TAU)
        self._red *= math.exp(-dt / RED_TAU)
        y = 0.5 - 0.5 * WAVE_AMP * math.cos(self._phase)
        y += WAVE_JITTER * self._excite * math.sin(self._phase * 11.0)
        self._samples.append((self._vt, clamp(y, -0.15, 1.15), self._red, rem))

    def wave_head(self):
        """곡선의 머리 (관찰자 눈의 빛) y 0..1 - 기록이 없으면 가운데."""
        return self._samples[-1][1] if self._samples else 0.5

    def virtual_time(self):
        return self._vt

    def screen_flash(self):
        """저장 순간 화면 반짝임의 세기 0..1 (v01.24). 저장 직후 1 → SCREEN_FLASH 초 동안 0 으로."""
        if self._flash_vt is None:
            return 0.0
        age = self._vt - self._flash_vt
        if age < 0 or age >= SCREEN_FLASH:
            return 0.0
        return (1.0 - age / SCREEN_FLASH) ** 2

    @staticmethod
    def _key(path):
        return os.path.normcase(os.path.abspath(path)) if path else None

    # ------------------------------------------------------------------ 시간

    def _tick(self):
        now = self._clock.elapsed()
        if self._running:
            # 숨어 있던 시간(Pin 토글 · 공룡 선택)이 한꺼번에 와도 작은 단계로 - 단 파형은 최근 몇 초면 충분하다
            gap = (now - self._last_ms) / 1000.0
            if gap > 10.0:
                self._vt += gap - 10.0
                gap = 10.0
            self._advance_time(gap)
        self._last_ms = now
        self._prune()
        self.update()

    def _prune(self):
        cut = self._vt - HISTORY_SEC
        self._saves = [s for s in self._saves if s["t"] >= cut or s in self._pending.values()]
        self._backups = [b for b in self._backups if b["t"] >= cut]
        wcut = self._vt - WAVE_KEEP_SEC
        if self._samples and self._samples[0][0] < wcut:
            self._samples = [w for w in self._samples if w[0] >= wcut]
        self._gold = [g for g in self._gold if self._vt - g < GOLD_PULSE_SEC]

    def hideEvent(self, event):
        # 공룡과 바꿔 쓰거나 Pin 토글로 잠깐 숨으면 타이머만 세운다(상태는 그대로).
        self._resume = self._timer.isActive()
        self._timer.stop()
        super(MarbleWidget, self).hideEvent(event)

    def showEvent(self, event):
        super(MarbleWidget, self).showEvent(event)
        # 달리는 중이면 _last_ms 를 그대로 둔다 - 숨어 있던 시간도 첫 틱에 더해져 디바운스 링이 실제 대기와 맞는다.
        if not self._running:
            self._last_ms = self._clock.elapsed()
        if self._running:
            self._timer.start()

    def sizeHint(self):
        return QSize(220, 100)

    def minimumSizeHint(self):
        return QSize(120, 96)

    # ------------------------------------------------------------------ 배치

    def _layout(self):
        """(패널, 레인 x0, 지금 x, 레인 y 목록, 연산자 상자, 출력 레인 y, 속도 px/초, 보이는 파일 키 목록, 넘친 수)."""
        w, h = float(self.width()), float(self.height())
        panel = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        gutter = clamp(w * 0.22, 34.0, 70.0)
        x0 = panel.left() + gutter
        x_now = panel.right() - 12.0
        top = panel.top() + 6.0
        out_h = 13.0
        op_h = 17.0 if h >= 110 else 15.0
        bottom = panel.bottom() - 5.0
        out_y = bottom - out_h / 2.0
        op = QRectF(x0 - 4.0, out_y - out_h / 2.0 - 4.0 - op_h, x_now - x0 + 10.0, op_h)
        lanes_h = op.top() - 3.0 - top
        files = [self._key(f) for f in (self._files_fn() or [])]
        n_fit = max(1, int(lanes_h // 11.0))
        overflow = 0
        if len(files) > n_fit:
            overflow = len(files) - (n_fit - 1)
            shown = files[:n_fit - 1]
        else:
            shown = files[:]
        rows = len(shown) + (1 if overflow else 0)
        rows = max(rows, 1)
        step = lanes_h / rows
        lane_y = [top + step * (i + 0.5) for i in range(rows)]
        delay = max(1.0, float(self._delay_fn() or 0.0)) if self._auto_fn() else 6.0
        # 지연이 가로의 약 60% 가 되게 - 저장 구슬과 그 백업 별이 한 화면에 함께 보인다
        speed = clamp((x_now - x0) / (delay * 1.6), 3.0, 30.0)
        return panel, x0, x_now, lane_y, op, out_y, speed, shown, overflow

    def _lane_of(self, key, shown, overflow, lane_y):
        if key in shown:
            return lane_y[shown.index(key)]
        if overflow:
            return lane_y[-1]
        return None

    # ------------------------------------------------------------------ 그리기

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        panel, x0, x_now, lane_y, op, out_y, speed, shown, overflow = self._layout()
        frac, lo, hi = WAVE_LAMBDA
        self._wave_hz = speed / clamp((x_now - x0) * frac, lo, hi)     # v01.25 화면 위 파장이 일정하게
        clip = QPainterPath()
        clip.addRoundedRect(panel, 7, 7)
        grad = QLinearGradient(panel.topLeft(), panel.bottomLeft())
        grad.setColorAt(0.0, QColor(PANEL_TOP))
        grad.setColorAt(1.0, QColor(PANEL_BOTTOM))
        p.setPen(QPen(QColor(*PANEL_EDGE), 1))
        p.setBrush(QBrush(grad))
        p.drawPath(clip)
        p.setClipPath(clip)

        vt = self._vt
        auto = bool(self._auto_fn())
        delay = float(self._delay_fn() or 0.0)

        def x_of(t):
            return x_now - (vt - t) * speed

        font = QFont(self.font())
        font.setPixelSize(8)
        p.setFont(font)

        # ---- 파일 레인 + 이름 + 관찰 점
        names = [os.path.basename(k) for k in shown]
        if overflow:
            names.append("+{0} more".format(overflow))
        if not names:
            names = ["(no files)"]
        for i, y in enumerate(lane_y):
            p.setPen(QPen(QColor(LANE), 1.0))
            p.drawLine(QPointF(x0, y), QPointF(x_now, y))
            # 화살촉 (시간 방향)
            p.setBrush(QColor(LANE))
            p.setPen(Qt.NoPen)
            arrow = QPainterPath(QPointF(x_now + 5, y))
            arrow.lineTo(x_now + 1, y - 2.5)
            arrow.lineTo(x_now + 1, y + 2.5)
            arrow.closeSubpath()
            p.drawPath(arrow)
            p.setPen(QColor(LABEL))
            label = names[i] if i < len(names) else ""
            text = p.fontMetrics().elidedText(label, Qt.ElideMiddle, int(x0 - panel.left() - 8))
            p.drawText(QRectF(panel.left() + 4, y - 6, x0 - panel.left() - 7, 12),
                       Qt.AlignVCenter | Qt.AlignRight, text)

        # ---- 관찰 파형 (v01.25) - 눈의 빛이 훑은 자취. 구슬 뒤에 옅게. 레인과 만나는 점 = 관찰 점(poll)
        top_y, bot_y = lane_y[0] - 6, op.top() - 2
        self._draw_wave(p, x_of, x0, x_now, top_y, bot_y, lane_y if names[0] != "(no files)" else [])

        # ---- 연산자 상자
        p.setPen(QPen(QColor(OP_EDGE), 1.0))
        p.setBrush(QColor(*OP_FILL))
        p.drawRoundedRect(op, 3, 3)
        if auto:
            op_label = "debounce({0}s)".format(int(round(delay)))
        else:
            _elapsed, period = self._interval_fn()
            m, s = divmod(int(round(period)), 60)
            op_label = "interval({0}:{1:02d})".format(m, s)
        p.setPen(QColor(LABEL))
        p.drawText(QRectF(op.left() + 4, op.top(), op.width() - 8, op.height()),
                   Qt.AlignVCenter | Qt.AlignLeft, op_label)

        # ---- 출력 레인
        p.setPen(QPen(QColor(LANE), 1.0, Qt.DashLine))
        p.drawLine(QPointF(x0, out_y), QPointF(x_now, out_y))
        p.setPen(QColor(LABEL))
        p.drawText(QRectF(panel.left() + 4, out_y - 6, x0 - panel.left() - 7, 12),
                   Qt.AlignVCenter | Qt.AlignRight, "backup")

        ring_x = op.right() - 9.0
        ring_y = op.center().y()

        # ---- 대기 막대 + 시계 링 (디바운스 대기 중인 저장마다)
        pend = sorted(self._pending.values(), key=lambda s: s["t"])
        if auto:
            for j, save in enumerate(pend):
                y = self._lane_of(save["file"], shown, overflow, lane_y)
                xs = x_of(save["t"])
                prog = seg(vt, save["t"], save["t"] + max(delay, 0.01))
                by = op.top() + 4.0 + (j % 3) * 3.0
                c = QColor(SAVE)
                c.setAlphaF(0.75)
                p.setPen(QPen(c, 1.6, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(max(xs, op.left() + 2), by), QPointF(ring_x, by))
                if y is not None and xs >= x0:
                    dash = QColor(SAVE)
                    dash.setAlphaF(0.45)
                    p.setPen(QPen(dash, 0.8, Qt.DashLine))
                    p.drawLine(QPointF(xs, y + 3), QPointF(xs, by))
            if pend:
                latest = pend[-1]
                prog = seg(vt, latest["t"], latest["t"] + max(delay, 0.01))
                self._ring(p, QPointF(ring_x, ring_y), 5.5, prog, QColor(SAVE))
                if len(pend) > 1:
                    p.setPen(QColor(WHITE))
                    p.drawText(QRectF(ring_x - 22, op.top(), 12, op.height()),
                               Qt.AlignVCenter | Qt.AlignRight, "x{0}".format(len(pend)))
            else:
                self._ring(p, QPointF(ring_x, ring_y), 5.5, 0.0, QColor(SAVE))
        else:
            elapsed, period = self._interval_fn()
            prog = clamp(elapsed / period) if period > 0 else 0.0
            self._ring(p, QPointF(ring_x, ring_y), 5.5, prog if self._running else 0.0, QColor(GOLD))

        # ---- 저장 구슬 (취소된 것은 빈 구슬 ✕, 백업된 것은 금테)
        for save in self._saves:
            y = self._lane_of(save["file"], shown, overflow, lane_y)
            if y is None:
                continue
            x = x_of(save["t"])
            if x < x0 - 6:
                continue
            age = vt - save["t"]
            pop = ease_out_back(seg(age, 0.0, 0.25))
            r = 3.6 * pop
            if save["cancel"] is not None:
                c = QColor(CANCEL)
                p.setPen(QPen(c, 1.2))
                p.setBrush(QColor(PANEL_BOTTOM))
                p.drawEllipse(QPointF(x, y), r, r)
                p.drawLine(QPointF(x - 1.8, y - 1.8), QPointF(x + 1.8, y + 1.8))
                p.drawLine(QPointF(x - 1.8, y + 1.8), QPointF(x + 1.8, y - 1.8))
                continue
            p.setPen(QPen(QColor(GOLD) if save["done"] is not None else QColor(WHITE), 0.8))
            p.setBrush(QColor(SAVE))
            p.drawEllipse(QPointF(x, y), r, r)
            if age < SAVE_FLASH:
                k = age / SAVE_FLASH
                ring = QColor(SAVE)
                ring.setAlphaF(0.9 * (1 - k))
                p.setPen(QPen(ring, 1.4))
                p.setBrush(Qt.NoBrush)
                rr = 4 + 16 * ease_out(k)
                p.drawEllipse(QPointF(x, y), rr, rr)
                p.setCompositionMode(QPainter.CompositionMode_Plus)
                self._halo(p, QPointF(x, y), 12.0, QColor(SAVE), 0.8 * (1 - k))
                p.setCompositionMode(QPainter.CompositionMode_SourceOver)

        # ---- 백업 별 (출력 레인) + 원인 저장과의 점선 + 떨어지는 빛 기둥
        for b in self._backups:
            x = x_of(b["t"])
            if x < x0 - 6:
                continue
            age = vt - b["t"]
            fall = ease_out(seg(age, 0.0, 0.3))
            y = ring_y + (out_y - ring_y) * fall
            save = b["save"]
            if save is not None:
                sy = self._lane_of(save["file"], shown, overflow, lane_y)
                sx = x_of(save["t"])
                if sy is not None:
                    link = QColor(GOLD)
                    link.setAlphaF(0.35)
                    p.setPen(QPen(link, 0.8, Qt.DotLine))
                    p.drawLine(QPointF(max(sx, x0), sy + 3), QPointF(x, out_y - 3))
            if age < BACKUP_FLASH:
                k = age / BACKUP_FLASH
                p.setCompositionMode(QPainter.CompositionMode_Plus)
                beam = QLinearGradient(QPointF(x, ring_y), QPointF(x, out_y))
                beam.setColorAt(0.0, QColor(255, 200, 87, 0))
                beam.setColorAt(1.0, QColor(255, 200, 87, int(170 * (1 - k))))
                p.setPen(Qt.NoPen)
                p.setBrush(QBrush(beam))
                p.drawRect(QRectF(x - 1.5, ring_y, 3.0, out_y - ring_y))
                self._halo(p, QPointF(x, y), 14.0, QColor(GOLD), 0.9 * (1 - k))
                # 그 파일 레인이 금빛으로 번쩍
                ly = self._lane_of(b["file"], shown, overflow, lane_y)
                if ly is not None:
                    lane = QLinearGradient(QPointF(x0, ly), QPointF(x_now, ly))
                    lane.setColorAt(0.0, QColor(255, 200, 87, 0))
                    lane.setColorAt(1.0, QColor(255, 200, 87, int(150 * (1 - k))))
                    p.setBrush(QBrush(lane))
                    p.drawRect(QRectF(x0, ly - 1.5, x_now - x0, 3.0))
                p.setCompositionMode(QPainter.CompositionMode_SourceOver)
                if k < 0.6:
                    ring = QColor(GOLD)
                    ring.setAlphaF(0.9 * (1 - k / 0.6))
                    p.setPen(QPen(ring, 1.3))
                    p.setBrush(Qt.NoBrush)
                    rr = 4 + 14 * ease_out(k / 0.6)
                    p.drawEllipse(QPointF(x, out_y), rr, rr)
            self._star(p, QPointF(x, y), 4.2 * ease_out_back(seg(age, 0.0, 0.3)), QColor(GOLD))

        # ---- 관찰자 눈: "지금" 세로선 + 위아래로 훑는 점
        breath = 0.5 + 0.5 * math.sin(vt * 2 * math.pi * 0.8)
        eye = QColor(EYE)
        eye.setAlphaF(0.35 + 0.3 * breath if self._running else 0.25)
        p.setPen(QPen(eye, 1.0))
        p.drawLine(QPointF(x_now, top_y), QPointF(x_now, bot_y))
        if self._running:
            # v01.25 눈의 빛 = 파형의 머리 (저장 뒤엔 붉게)
            sy = top_y + (bot_y - top_y) * self.wave_head()
            head = self._mix(QColor(EYE), QColor(SAVE), self._red)
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            self._halo(p, QPointF(x_now, sy), 6.0 + 4.0 * self._excite, head, 0.8)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        # 눈 모양 (위쪽 끝)
        p.setPen(QPen(eye, 1.0))
        p.setBrush(Qt.NoBrush)
        lid = QPainterPath(QPointF(x_now - 5, top_y - 3))
        lid.quadTo(x_now, top_y - 7, x_now + 5, top_y - 3)
        lid.quadTo(x_now, top_y + 1, x_now - 5, top_y - 3)
        p.drawPath(lid)
        if self._running:
            p.setBrush(eye)
            p.drawEllipse(QPointF(x_now, top_y - 3), 1.4, 1.4)

        # ---- 저장 순간: 화면 전체가 살짝 밝게 반짝 (v01.24) - 처음 밝았다가 빠르게 빠진다
        flash = self.screen_flash()
        if flash > 0:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(*SCREEN_FLASH_COLOR, int(255 * SCREEN_FLASH_ALPHA * flash)))
            p.drawRect(panel)
            edge = QColor(*SCREEN_FLASH_COLOR, int(255 * 0.8 * flash))
            p.setPen(QPen(edge, 2.0))
            p.setBrush(Qt.NoBrush)
            p.drawPath(clip)

        # ---- 정지: 흐리게 + 일직선(flatline, v01.25) + 표시
        if not self._running:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(8, 16, 13, 120))
            p.drawRect(panel)
            mid = (top_y + bot_y) / 2.0
            flat = QColor(EYE)
            flat.setAlphaF(0.45)
            p.setPen(QPen(flat, 1.2))
            p.drawLine(QPointF(x0, mid), QPointF(x_now, mid))
            p.setPen(QColor(LABEL))
            p.drawText(QRectF(x0, lane_y[0] - 8, x_now - x0, 12), Qt.AlignCenter, "stopped")
        p.end()

    # ------------------------------------------------------------------ 조각

    @staticmethod
    def _mix(c1, c2, k):
        k = clamp(k)
        return QColor(int(c1.red() + (c2.red() - c1.red()) * k),
                      int(c1.green() + (c2.green() - c1.green()) * k),
                      int(c1.blue() + (c2.blue() - c1.blue()) * k))

    def _draw_wave(self, p, x_of, x0, x_now, top_y, bot_y, lanes):
        """관찰 파형 (v01.25): 옅은 넓은 빛 + 가는 선(저장 뒤 붉게 · 백업 펄스 근처 금빛), 레인과 만나는 점."""
        vt = self._vt
        span = bot_y - top_y
        pts = [(x_of(t), top_y + y * span, red, t) for t, y, red, _rem in self._samples if x_of(t) >= x0 - 2]
        if len(pts) < 2:
            return
        base, save, gold = QColor(EYE), QColor(SAVE), QColor(GOLD)
        # 넓은 빛 (한 번에)
        glow = QPainterPath(QPointF(pts[0][0], pts[0][1]))
        for x, y, _r, _t in pts[1:]:
            glow.lineTo(x, y)
        g = QColor(EYE)
        g.setAlphaF(0.10 if self._running else 0.05)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(g, 4.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(glow)
        # 가는 선: 평소 색 부분은 경로 하나로 한 번에 (왼쪽 끝은 그라데이션으로 옅게) -
        # 붉은 · 금빛 부분만 조각으로 덧그린다 (조각마다 펜을 바꾸면 큰 창에서 프레임당 15 ms 였다)
        core = QColor(EYE)
        core.setAlphaF(0.42 if self._running else 0.2)
        clear = QColor(core)
        clear.setAlphaF(0.0)
        grad = QLinearGradient(QPointF(x0, 0), QPointF(x0 + 30.0, 0))
        grad.setColorAt(0.0, clear)
        grad.setColorAt(1.0, core)
        p.setPen(QPen(QBrush(grad), 1.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(glow)
        heads = [vt - GOLD_SPAN_SEC * (vt - g0) / GOLD_PULSE_SEC for g0 in self._gold]
        for (xa, ya, ra, ta), (xb, yb, rb, tb) in zip(pts, pts[1:]):
            red = max(ra, rb)
            near_gold = any(abs(tb - th) < 0.45 for th in heads)
            if red < 0.03 and not near_gold:
                continue
            c = self._mix(base, save, red)
            k_gold = 0.0
            for g0, th in zip(self._gold, heads):
                d = abs(tb - th)
                if d < 0.45:
                    k_gold = max(k_gold, (1 - d / 0.45) * (1 - (vt - g0) / GOLD_PULSE_SEC))
            if k_gold > 0:
                c = self._mix(c, gold, k_gold)
            fade = clamp((xb - x0) / 30.0)           # 왼쪽 끝은 옅게 사라진다
            c.setAlphaF((0.42 if self._running else 0.2) * fade + 0.4 * k_gold)
            p.setPen(QPen(c, 1.2 + 1.2 * k_gold, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(xa, ya), QPointF(xb, yb))
        # 백업 금빛 펄스의 머리
        if self._gold:
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            for g0, th in zip(self._gold, heads):
                best = min(pts, key=lambda q: abs(q[3] - th))
                self._halo(p, QPointF(best[0], best[1]), 7.0, gold, 0.9 * (1 - (vt - g0) / GOLD_PULSE_SEC))
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        # 관찰 점 = 곡선이 레인과 만나는 곳 (막 만난 점은 밝게)
        p.setPen(Qt.NoPen)
        for ly in lanes:
            for (xa, ya, _ra, ta), (xb, yb, _rb, tb) in zip(pts, pts[1:]):
                if (ya - ly) * (yb - ly) > 0 or ya == yb:
                    continue
                k = (ly - ya) / (yb - ya)
                x = xa + (xb - xa) * k
                age = vt - (ta + (tb - ta) * k)
                c = QColor(POLL) if age > 0.35 else self._mix(QColor(EYE), QColor(POLL), age / 0.35)
                p.setBrush(c)
                r = 1.1 if age > 0.35 else 1.1 + 1.2 * (1 - age / 0.35)
                p.drawEllipse(QPointF(x, ly), r, r)

    @staticmethod
    def _ring(p, centre, r, prog, color):
        base = QColor(LANE)
        p.setPen(QPen(base, 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(centre, r, r)
        if prog > 0:
            p.setPen(QPen(color, 1.8, Qt.SolidLine, Qt.RoundCap))
            rect = QRectF(centre.x() - r, centre.y() - r, 2 * r, 2 * r)
            p.drawArc(rect, 90 * 16, -int(360 * 16 * clamp(prog)))

    @staticmethod
    def _halo(p, centre, radius, color, strength):
        if strength <= 0:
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

    @staticmethod
    def _star(p, centre, r, color):
        if r <= 0:
            return
        path = QPainterPath()
        for k in range(10):
            rr = r if k % 2 == 0 else r * 0.45
            a = -math.pi / 2 + k * math.pi / 5
            pt = QPointF(centre.x() + rr * math.cos(a), centre.y() + rr * math.sin(a))
            if k == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)
        path.closeSubpath()
        p.setPen(QPen(QColor(WHITE), 0.6))
        p.setBrush(color)
        p.drawPath(path)
