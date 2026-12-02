# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00660_MayaUITheme - State Check : "상태는 바뀌었는데 모양이 같은" 버튼 찾기 (Qt 만, 마야 불필요)
#
# 흐름 : Snapshot -> 마야에서 핫키(F1 등)를 누르거나 토글을 클릭 -> Compare.
#   Snapshot 은 보이는 checkable 버튼마다 (켜짐 여부, 그 순간 그림)을 찍는다.
#   Compare 는 켜짐 여부가 바뀐 버튼만 골라 **지금 그림과 찍어 둔 그림이 같은지** 본다.
#   같으면 = 다른 상태인데 같은 모양 = 사용자가 구분할 수 없다 -> 로그에 클래스 · 이름 · 툴팁으로 알린다.
#
# 마야가 어떤 버튼 클래스를 쓰는지 화면 없이 알 수 없어서 만든 도구다 - 마야 GUI 에서 직접 잰다.
# 버튼은 **누르지 않는다**(그림만 찍는다) - 토글을 바꾸면 마야 명령이 돌기 때문.

from Framework.qt.qt import QApplication, QAbstractButton


def _alive(widget):
    try:
        widget.objectName()
        return True
    except RuntimeError:            # C++ 쪽이 지워진 위젯
        return False


def checkable_buttons(visible_only=True):
    """앱의 checkable 버튼 전부 (마야 전용 서브클래스 포함 - QAbstractButton 이면 다 잡힌다)."""
    out = []
    for w in QApplication.allWidgets():
        if isinstance(w, QAbstractButton) and w.isCheckable():
            if visible_only and not w.isVisible():
                continue
            out.append(w)
    return out


def class_name(widget):
    try:
        return widget.metaObject().className()
    except Exception:
        return type(widget).__name__


def describe(widget):
    """로그 한 줄용 설명 - 클래스, objectName, 툴팁(첫 줄), 부모 이름 사슬(최대 3)."""
    parts = [class_name(widget)]
    name = widget.objectName()
    if name:
        parts.append("'{0}'".format(name))
    tip = (widget.toolTip() or widget.text() or "").strip().splitlines()
    if tip:
        parts.append('"{0}"'.format(tip[0][:60]))
    chain = []
    parent = widget.parentWidget()
    while parent is not None and len(chain) < 3:
        if parent.objectName():
            chain.append(parent.objectName())
        parent = parent.parentWidget()
    if chain:
        parts.append("in " + " < ".join(chain))
    return " ".join(parts)


def snapshot(buttons=None):
    """[(버튼, 켜짐, 그림)] - 그림은 QImage."""
    shots = []
    for w in buttons if buttons is not None else checkable_buttons():
        try:
            shots.append((w, w.isChecked(), w.grab().toImage()))
        except RuntimeError:
            continue
    return shots


def compare(shots):
    """Snapshot 뒤 켜짐 여부가 바뀐 버튼들 - [(버튼, 전, 후, 모양이 같은가)]."""
    QApplication.processEvents()
    changed = []
    for w, before, image in shots:
        if not _alive(w):
            continue
        after = w.isChecked()
        if after == before:
            continue
        same = w.grab().toImage() == image
        changed.append((w, before, after, same))
    return changed


def summary(buttons=None):
    """클래스별 checkable 버튼 수 - [(클래스, 개수, 켜진 수)], 많은 순."""
    counts = {}
    for w in buttons if buttons is not None else checkable_buttons():
        key = class_name(w)
        total, on = counts.get(key, (0, 0))
        counts[key] = (total + 1, on + (1 if w.isChecked() else 0))
    return sorted(((k, t, o) for k, (t, o) in counts.items()), key=lambda r: -r[1])
