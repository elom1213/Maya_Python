# -*- coding: utf-8 -*-
"""
JUN_mod_checkList_qt_v01 - 체크박스가 달린 QListWidget 에 **다중 선택 + 다중 체크** 를 붙인다.

위젯이 아니라 **동작(behavior)** 이다. 이미 만들어 둔 QListWidget 에 붙이기만 하면 되고,
목록 · 필터(`JUN_mod_filter_qt`) · 개수 라벨은 그대로 둔다.

    self.chk_attrs = JUN_mod_checkList_qt.JUN_mod_checkList_qt_v01(self.lw_attrs)

붙이면 이렇게 동작한다
--------------------
- **Shift / Ctrl 클릭으로 여러 행을 고른다** (`ExtendedSelection` 으로 바꾼다).
- 고른 행 중 **하나의 체크박스를 누르면 고른 행 전부**가 같은 상태가 된다. 고른 것은 그대로 남는다.
- 고르지 않은 행의 체크박스를 누르면 **그 행 하나만** 바뀐다(선택도 바뀌지 않는다).
- **Space** 는 고른 행 전부의 체크를 뒤집는다(첫 행 기준으로 전부 같은 상태로).

왜 공용인가 - Qt 기본 처리의 함정
-------------------------------
QListWidget 에 맡기면 체크박스 위 **누르기가 선택을 그 한 행으로 풀어 버린다**(A00275 에서
오프스크린 QTest 로 실측). 첫 클릭은 여러 행에 전파돼도 그 뒤로는 한 행씩만 바뀐다.
그래서 체크박스 위 누르기/놓기/더블클릭은 viewport eventFilter 에서 **직접 먹고**, 놓을 때 한 번만 뒤집는다.
체크박스를 **누르고 있는 동안의 마우스 이동도 먹는다** - 넘기면 뷰가 지난번에 누른 행부터 지금 행까지를
드래그 선택해, 놓을 때 그 범위가 전부 체크된다(2026-12-09 수정, A00210 File Date 에서 보고).

"보이는 것이 작업 대상"
----------------------
Shift 범위 선택은 **필터에 가려진 행까지** 고른다(Qt 는 숨긴 행도 선택을 유지한다). 가려진 행의
체크까지 바꾸면 사용자가 보지 못한 것을 건드리게 되므로, 전파는 **보이는 선택 행에만** 한다.

신호
----
여러 행을 한 번에 바꿀 때는 `itemChanged` 를 행마다 쏘지 않는다(목록이 크면 호출부 갱신이
N 번 돈다). 신호를 막고 바꾼 뒤 바뀐 행 전부를 **`checksChanged(list)`** 로 먼저 알리고, 그다음
**`itemChanged` 를 누른 행 하나로 한 번** 쏜다. 행마다 할 일(라벨 다시 쓰기 등)이 있는 목록은
checksChanged 를 받는다(A00290 Mix Targets Sources). 코드에서 `setCheckState` 를 부르는 것
(Check All 등)은 전파하지 않는다. 비활성(회색) 행은 클릭으로도 전파로도 바꾸지 않는다.
"""

from Framework.qt.qt import *


class JUN_mod_checkList_qt_v01(QObject):
    """QListWidget 에 다중 선택 + 다중 체크 동작을 붙인다."""

    #: 사용자가 체크를 바꾼 행들 (QListWidgetItem 리스트)
    checksChanged = Signal(list)

    def __init__(self, list_widget, parent=None):
        super().__init__(parent or list_widget)

        self.list_widget = list_widget
        self._pressed = None

        list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)
        list_widget.viewport().installEventFilter(self)
        list_widget.installEventFilter(self)

    # ------------------------------------------------------------------ 조회

    def check_hit(self, pos):
        """viewport 좌표 pos 가 어느 항목의 체크박스 위면 그 항목, 아니면 None."""
        lw = self.list_widget
        item = lw.itemAt(pos)
        if item is None or not self._checkable(item):
            return None
        opt = QStyleOptionViewItem()
        opt.initFrom(lw)
        opt.rect = lw.visualItemRect(item)
        opt.features = (QStyleOptionViewItem.HasCheckIndicator |
                        QStyleOptionViewItem.HasDisplay)
        rect = lw.style().subElementRect(QStyle.SE_ItemViewItemCheckIndicator, opt, lw)
        return item if rect.contains(pos) else None

    @staticmethod
    def _checkable(item):
        """사용자가 체크를 바꿀 수 있는 행인가. 비활성(회색) 행은 Qt 기본 처리도 안 바꾼다
        - 예: A00290 Mix Targets 는 소스로 쓰인 행을 대상 목록에서 비활성으로 잠근다."""
        flags = item.flags()
        return bool(flags & Qt.ItemIsUserCheckable) and bool(flags & Qt.ItemIsEnabled)

    def visible_selected(self):
        """보이는(필터에 안 가려진) · 바꿀 수 있는 선택 행, 목록 순서대로."""
        lw = self.list_widget
        items = [lw.item(i) for i in range(lw.count())]
        return [it for it in items
                if it.isSelected() and not it.isHidden() and self._checkable(it)]

    # ------------------------------------------------------------------ 변경

    def set_checked(self, items, state, anchor=None):
        """items 를 state 로. 신호는 막고 바꾼 뒤 checksChanged(바뀐 전부) -> itemChanged(anchor) 한 번.

        순서가 중요하다 - 행마다 할 일(라벨 다시 쓰기 등)은 checksChanged 에서 먼저 끝내고,
        목록 전체를 보는 일(개수 · 다른 목록 동기화)은 마지막 itemChanged 한 번에서 하게 된다.
        """
        lw = self.list_widget
        changed = [it for it in items if it.checkState() != state]
        if not changed:
            return []
        lw.blockSignals(True)
        try:
            for it in changed:
                it.setCheckState(state)
        finally:
            lw.blockSignals(False)
        self.checksChanged.emit(changed)
        lw.itemChanged.emit(anchor if anchor in changed else changed[0])
        return changed

    def _toggle_from(self, item):
        """item 의 체크를 뒤집는다. item 이 고른 행이면 보이는 고른 행 전부를 같은 상태로."""
        state = Qt.Unchecked if item.checkState() == Qt.Checked else Qt.Checked
        targets = [item]
        if item.isSelected():
            targets = self.visible_selected() or [item]
        self.set_checked(targets, state, anchor=item)

    # ------------------------------------------------------------------ 이벤트

    def eventFilter(self, obj, event):
        try:
            return self._filter(obj, event)
        except RuntimeError:
            # 창을 닫을 때 리스트가 먼저 지워진 뒤에도 이벤트가 한 번 더 온다
            # (mayapy 실측: "Internal C++ object already deleted") - 그냥 넘긴다.
            return False

    def _filter(self, obj, event):
        lw = self.list_widget
        etype = event.type()

        # Space : 고른 행 전부 (기본 처리는 current 한 행만 뒤집는다)
        if obj is lw and etype in (QEvent.KeyPress, QEvent.KeyRelease):
            if event.key() != Qt.Key_Space or event.modifiers() & ~Qt.KeypadModifier:
                return False
            if etype == QEvent.KeyPress and not event.isAutoRepeat():
                targets = self.visible_selected()
                if targets:
                    state = (Qt.Unchecked if targets[0].checkState() == Qt.Checked
                             else Qt.Checked)
                    self.set_checked(targets, state, anchor=targets[0])
            return True

        if obj is not lw.viewport():
            return False

        # 체크박스를 누르고 있는 동안의 마우스 이동은 먹는다 (2026-12-09).
        # 누르기를 먹었으므로 뷰는 **이번 누르기를 모른다** - 이동이 뷰로 넘어가면 뷰는 **지난번에 누른 자리**
        # (예: 아까 고른 a 행)부터 지금 자리까지를 드래그 선택으로 보고 그 범위를 전부 고른다. 그러면 놓을 때
        # "고른 행 전부" 규칙이 a ~ 지금 행을 한꺼번에 체크한다. 클릭하다 손이 1px 만 움직여도 생긴다.
        if etype == QEvent.MouseMove:
            if self._pressed is None:
                return False
            if event.buttons() & Qt.LeftButton:
                return True
            self._pressed = None        # 놓기를 못 받았다(창 밖에서 놓음 등) - 다음 이동부터는 뷰에 맡긴다
            return False

        if etype not in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease,
                         QEvent.MouseButtonDblClick):
            return False
        if event.button() != Qt.LeftButton:
            return False

        pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
        item = self.check_hit(pos)

        # 체크박스 위 누르기는 먹는다 - 기본 처리가 선택을 그 한 행으로 풀어 버린다.
        if etype == QEvent.MouseButtonPress:
            self._pressed = item
            return item is not None
        if etype == QEvent.MouseButtonDblClick:
            return item is not None

        pressed, self._pressed = self._pressed, None
        if item is None or item is not pressed:
            # 체크박스에서 누르고 밖에서 놓았으면 아무 일도 없던 것으로 한다.
            return pressed is not None
        self._toggle_from(item)
        return True
