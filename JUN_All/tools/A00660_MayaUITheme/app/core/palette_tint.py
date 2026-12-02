# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00660_MayaUITheme - Tint : 마야 원래 UI 의 명도 · 채도는 그대로, 색상(hue)만 바꾼다 (Qt 만, 마야 불필요) (v01.02)
#
# qss 대신 **QPalette** 를 바꾼다.
#   - 마야의 스타일은 팔레트 색으로 그린다 -> 버튼 켜짐 / 꺼짐 같은 상태 표현이 **마야 방식 그대로** 남는다
#     (qss 는 Qt 가 배경을 직접 칠해 상태 하이라이트를 덮었다 - v01.01 문제).
#   - 되돌리기는 걸기 직전의 팔레트를 그대로 다시 넣는 것. 원본은 qss 와 같은 이유로 앱 동적 프로퍼티에 둔다(리로드 안전).
#
# ★ 마야 UI 는 대부분 **무채색(회색, 채도 0)** 이다. 채도 0 인 색은 색상을 바꿔도 그대로다 - 그래서 두 갈래 :
#   Accent : 원래 색이 있는 곳(선택 · 강조 파랑 등, 채도 >= ACCENT_MIN_SAT)은 HSL 명도 · 채도를 그대로 두고 색상만 바꾼다.
#   Tint   : 회색은 HSL 명도를 그대로 두고 작은 채도(tint, 0 ~ 0.3)를 준다 - 0 이면 회색 그대로.
# 명도는 HSL lightness 로 지킨다(같은 L 이라도 노랑이 파랑보다 밝아 보이는 건 HSL 의 성질 - 그대로 둔다).

import json
import os

from Framework.qt.qt import QColor, QPalette


ACCENT_MIN_SAT = 0.15        # 이보다 채도가 높으면 "원래 색이 있는" 색으로 본다
MAX_TINT = 0.30

PROP_PALETTE = "JUN_A00660_palette_original"
PROP_PALETTE_LABEL = "JUN_A00660_palette_label"

GROUPS = (QPalette.Active, QPalette.Inactive, QPalette.Disabled)
ROLES = (
    QPalette.Window, QPalette.WindowText, QPalette.Base, QPalette.AlternateBase,
    QPalette.ToolTipBase, QPalette.ToolTipText, QPalette.Text, QPalette.Button,
    QPalette.ButtonText, QPalette.BrightText, QPalette.Light, QPalette.Midlight,
    QPalette.Dark, QPalette.Mid, QPalette.Shadow, QPalette.Highlight,
    QPalette.HighlightedText, QPalette.Link, QPalette.LinkVisited,
)


# ------------------------------------------------------------------ 색 변환

def tint_color(color, hue, tint, accent=True):
    """한 색 - `hue` 는 0 ~ 359, `tint` 는 회색에 줄 채도 0 ~ MAX_TINT. 알파 · HSL 명도는 그대로."""
    c = QColor(color)
    h, s, l, a = c.hslHueF(), c.hslSaturationF(), c.lightnessF(), c.alphaF()
    hue_f = (float(hue) % 360.0) / 360.0
    if s >= ACCENT_MIN_SAT and h >= 0:
        if not accent:
            return c
        return QColor.fromHslF(hue_f, s, l, a)
    tint = max(0.0, min(MAX_TINT, float(tint)))
    if tint <= 0 or l <= 0.0 or l >= 1.0:
        return c                      # 순수 검정 · 흰색은 채도를 줘도 같은 색이다
    return QColor.fromHslF(hue_f, tint, l, a)


def tinted_palette(source, hue, tint, accent=True):
    """팔레트 전체(세 그룹 x 모든 역할)를 바꾼 새 QPalette. source 는 건드리지 않는다."""
    out = QPalette(source)
    for group in GROUPS:
        for role in ROLES:
            out.setColor(group, role, tint_color(source.color(group, role), hue, tint, accent))
    return out


def preview_colors(source, hue, tint, accent=True):
    """견본 네 칸 - (이름, 전 #hex, 후 #hex)."""
    picks = (("Window", QPalette.Window), ("Base", QPalette.Base),
             ("Button", QPalette.Button), ("Highlight", QPalette.Highlight))
    out = []
    for label, role in picks:
        before = source.color(QPalette.Active, role)
        out.append((label, before.name(), tint_color(before, hue, tint, accent).name()))
    return out


# ------------------------------------------------------------------ 프리셋

def presets_path():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(os.path.dirname(here)), "data", "tint_presets.json")


def load_presets(path=None):
    """[{"name", "hue", "tint", "accent"}] - 파일 순서 그대로. 읽기 실패면 빈 목록."""
    try:
        with open(path or presets_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (IOError, OSError, ValueError):
        return []
    out = []
    for item in data.get("presets", []):
        try:
            out.append({"name": str(item["name"]),
                        "hue": int(item.get("hue", 0)) % 360,
                        "tint": max(0.0, min(MAX_TINT, float(item.get("tint", 0.1)))),
                        "accent": bool(item.get("accent", True))})
        except (KeyError, TypeError, ValueError):
            continue
    return out


def make_label(hue, tint, accent, name=None):
    text = "tint hue {0} / {1}%{2}".format(int(hue), int(round(tint * 100)), "" if accent else " / no accent")
    return "{0} ({1})".format(name, text) if name else text


# ------------------------------------------------------------------ 걸기 / 되돌리기

def is_applied(app):
    return app is not None and app.property(PROP_PALETTE) is not None


def applied_label(app):
    return app.property(PROP_PALETTE_LABEL) if is_applied(app) else None


def original_palette(app):
    """원래 마야 팔레트 - 이미 걸려 있으면 보관해 둔 원본, 아니면 지금 팔레트."""
    stored = app.property(PROP_PALETTE) if app is not None else None
    return QPalette(stored) if stored is not None else QPalette(app.palette())


def apply(app, hue, tint, accent=True, label=None):
    """앱 팔레트에 건다. **처음 걸 때만** 원본을 찍는다 - 값을 바꿔 다시 걸어도 원본에서 다시 계산(누적 없음)."""
    first = not is_applied(app)
    source = original_palette(app)
    if first:
        app.setProperty(PROP_PALETTE, QPalette(source))
    app.setPalette(tinted_palette(source, hue, tint, accent))
    app.setProperty(PROP_PALETTE_LABEL, label or make_label(hue, tint, accent))
    return first


def restore(app):
    """원래 팔레트로. `(결과, 메시지)` - "restored" / "nothing"."""
    if not is_applied(app):
        return "nothing", "Nothing to restore - no tint applied by this tool."
    app.setPalette(QPalette(app.property(PROP_PALETTE)))
    app.setProperty(PROP_PALETTE, None)
    app.setProperty(PROP_PALETTE_LABEL, None)
    return "restored", "Restored the original Maya colors (palette)."
