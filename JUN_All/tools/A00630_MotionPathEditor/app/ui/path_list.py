# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00630_MotionPathEditor - Paths 리스트 + 행 잠금 (v01.32)
"""
공용 TSL(JUN_mod_tsl_qt_v01) 의 하위 클래스. 행마다 작은 체크 박스가 있고, 켜면 그 행이 **잠긴다**(자물쇠 아이콘).

잠긴 행은 `Set Selected` · `Add` · `Del` · `Up` · `Down` 을 눌러도 **그 자리(행 번호)에 그대로** 있고 빠지지도 않는다
(사용자 요청 2026-12-02). 잠기지 않은 행만 바뀌고, 잠긴 행 사이의 빈 자리를 채운다.

| 버튼 | 잠기지 않은 행 | 잠긴 행 |
|------|----------------|---------|
| Set Selected | 마야 선택으로 바뀐다 (잠긴 오브젝트를 골랐으면 그 줄은 다시 넣지 않는다) | 자리 그대로 |
| Add | 맨 뒤에 붙는다 (공용 동작 그대로) | 자리 그대로 |
| Del | 고른 것만 빠지고 아래 줄이 올라와 빈 자리를 채운다 | 골라도 안 빠진다 |
| Up / Down | 잠긴 행을 **건너뛰어** 다음 잠기지 않은 자리로 | 골라도 안 움직인다 |

리스트가 잠긴 행 번호보다 짧아지면(줄이 많이 빠지면) 그 행은 가장 가까운 남은 자리로 간다 - 빈 줄은 둘 수 없다.

다중 체크: 공용 `JUN_mod_checkList_qt_v01` - 여러 행을 고르고 그중 한 박스를 누르면 고른 행 전부 (Space 도).

⚠ 공용 위젯의 비공개 메서드 `_on_select` · `_on_del` · `_on_up` · `_on_down` · `_fill_list` · `_set_records` · `_add_item` 을
덮어쓴다. 공용 위젯이 바뀌면 tests/test_path_lock.py 가 깨지게 해 두었다. super() 는 인자 없이만 (메모 reload-stale-instance-super).
"""

from Framework.qt.qt import QColor, QIcon, QPainter, QPen, QPixmap, QRectF, Qt
from Framework.qt import JUN_mod_tsl_qt
from Framework.qt import JUN_mod_checkList_qt

#: 자물쇠 아이콘 크기 (px)
ICON_SIZE = 14
LOCK_COLOR = QColor(240, 170, 60)

LOCK_TOOLTIP = ("Tick the box to lock this row - Set Selected / Add / Del / Up / Down leave a locked row\n"
                "where it is (it is not removed or moved). Untick to unlock.")


# ---------------------------------------------------------------------------- 순서 규칙 (Qt 없이 시험)
def place(locked, free):
    """잠긴 행은 제 번호에, 나머지(free)는 빈 자리를 순서대로 채운다.

    locked = [(원래 번호, 값)], free = [값]. 전체 길이 = 둘의 합. 번호가 길이를 넘거나 자리가 겹치면 가장 가까운 빈 자리.
    """
    total = len(locked) + len(free)
    out = [None] * total
    used = [False] * total
    for idx, value in sorted(locked, key=lambda x: x[0]):
        want = min(max(int(idx), 0), total - 1)
        pos = None
        for d in range(total):                                 # 가장 가까운 빈 자리 (아래쪽 먼저 - 위 줄이 빠지면 끌려 올라간다)
            for cand in (want - d, want + d):
                if 0 <= cand < total and not used[cand]:
                    pos = cand
                    break
            if pos is not None:
                break
        out[pos] = value
        used[pos] = True
    it = iter(free)
    for i in range(total):
        if not used[i]:
            out[i] = next(it)
    return out


def move_free(n_free, picked, step):
    """잠기지 않은 줄들(0..n_free-1)에서 picked 를 한 칸 위(step -1) / 아래(+1)로. 반환 = (새 순서 = 옛 번호 목록, 옮긴 뒤 번호).

    끝에 닿은 줄은 그대로, 그 줄에 막힌 고른 줄도 그대로 (끝에 붙은 묶음이 섞이지 않는다).
    """
    order = list(range(n_free))
    stuck = set()
    for old in (sorted(picked) if step < 0 else sorted(picked, reverse=True)):
        r = order.index(old)
        nr = r + step
        if nr < 0 or nr >= n_free or order[nr] in stuck:
            stuck.add(old)
            continue
        order[r], order[nr] = order[nr], order[r]
    return order, [order.index(p) for p in sorted(picked)]


def _lock_icon(locked):
    pix = QPixmap(ICON_SIZE, ICON_SIZE)
    pix.fill(Qt.transparent)
    if locked:
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(LOCK_COLOR)
        pen.setWidthF(1.6)
        p.setPen(pen)
        s = float(ICON_SIZE)
        p.drawArc(QRectF(s * 0.28, s * 0.08, s * 0.44, s * 0.5), 0, 180 * 16)        # 고리
        p.drawLine(int(s * 0.28), int(s * 0.33), int(s * 0.28), int(s * 0.48))
        p.drawLine(int(s * 0.72), int(s * 0.33), int(s * 0.72), int(s * 0.48))
        p.setBrush(LOCK_COLOR)
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.46, s * 0.68, s * 0.46), 1.5, 1.5)  # 몸통
        p.end()
    return QIcon(pix)


class PathList(JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01):

    def __init__(self, *args, **kwargs):
        self._decorating = False
        super().__init__(*args, **kwargs)
        self._icons = {True: _lock_icon(True), False: _lock_icon(False)}
        self.list_widget.setIconSize(self.list_widget.iconSize().expandedTo(
            self._icons[True].actualSize(self.list_widget.iconSize())))
        self.check_list = JUN_mod_checkList_qt.JUN_mod_checkList_qt_v01(self.list_widget)
        self.check_list.checksChanged.connect(self._on_checks_changed)
        self.list_widget.itemChanged.connect(self._on_item_changed)

    # ---------------------------------------------------------------- 잠금 읽기 · 쓰기
    @staticmethod
    def is_locked(item):
        return item is not None and item.checkState() == Qt.Checked

    def locked_rows(self):
        lw = self.list_widget
        return [i for i in range(lw.count()) if self.is_locked(lw.item(i))]

    def locked_nodes(self):
        lw = self.list_widget
        return [n for n in (self._node_of(lw.item(i)) for i in self.locked_rows()) if n]

    def set_locked(self, rows, locked=True):
        """코드로 잠그기 / 풀기 (시험 · 메뉴)."""
        lw = self.list_widget
        for r in rows:
            item = lw.item(r)
            if item is not None:
                item.setCheckState(Qt.Checked if locked else Qt.Unchecked)
        self._decorate_all()

    def _decorate(self, item, locked=None):
        if locked is None:
            locked = self.is_locked(item)
        self._decorating = True
        try:
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if locked else Qt.Unchecked)
            item.setIcon(self._icons[bool(locked)])
        finally:
            self._decorating = False

    def _decorate_all(self):
        lw = self.list_widget
        lw.blockSignals(True)
        try:
            for i in range(lw.count()):
                self._decorate(lw.item(i))
        finally:
            lw.blockSignals(False)

    def _on_item_changed(self, item):
        if self._decorating:
            return
        want = self._icons[self.is_locked(item)]
        if item.icon().cacheKey() != want.cacheKey():
            self._decorate(item)

    def _on_checks_changed(self, items):
        self._decorate_all()

    # ---------------------------------------------------------------- 행 스냅샷 [(글자, uuid 데이터, 잠김)]
    def _rows(self):
        lw = self.list_widget
        return [(lw.item(i).text(), lw.item(i).data(JUN_mod_tsl_qt.UUID_ROLE), self.is_locked(lw.item(i)))
                for i in range(lw.count())]

    def _write_rows(self, rows, select_rows=()):
        """행을 통째로 다시 쓴다 (_set_records 와 같은 신호 모양 - clear 한 번 + addItems 한 번). uuid 없는 새 줄은 붙인다."""
        lw = self.list_widget
        lw.blockSignals(True)
        try:
            lw.clear()
            if rows:
                lw.addItems([text for text, _d, _l in rows])
                self.mark_null_rows()
                for i, (text, data, locked) in enumerate(rows):
                    item = lw.item(i)
                    if data:
                        item.setData(JUN_mod_tsl_qt.UUID_ROLE, data)
                    elif self.attach_uuids:
                        uuid, comp = JUN_mod_tsl_qt._uuid_of(text)
                        if uuid:
                            item.setData(JUN_mod_tsl_qt.UUID_ROLE, (uuid, comp))
                    self._decorate(item, locked)
        finally:
            lw.blockSignals(False)
        self._update_number()
        self._reselect_rows(select_rows)

    def _keep_locked(self, label):
        """잠긴 행을 골랐으면 그대로 둔다고 알린다."""
        lw = self.list_widget
        names = [lw.item(r).text() for r in self.selected_rows() if self.is_locked(lw.item(r))]
        if names:
            self._log("[Info] {0}: locked row(s) stay in place - {1}".format(label, ", ".join(names)))

    # ---------------------------------------------------------------- 공용 위젯이 새로 만든 줄에도 박스를
    def _add_item(self, text):
        item = super()._add_item(text)
        self._decorate(item, False)
        return item

    def _fill_list(self, texts):
        super()._fill_list(texts)
        self._decorate_all()

    def _set_records(self, records):
        super()._set_records(records)
        self._decorate_all()

    # ---------------------------------------------------------------- 버튼
    def _on_select(self):
        rows = self._rows()
        if not any(l for _t, _d, l in rows):
            super()._on_select()
            return
        locked = [(i, r) for i, r in enumerate(rows) if r[2]]
        keep = set(self.locked_nodes())
        cmds = JUN_mod_tsl_qt._cmds()
        free, seen = [], set()
        for text in self._maya_selection():
            key = text
            if cmds is not None and JUN_mod_tsl_qt._looks_like_node(text):
                found = cmds.ls(text, long=True) or []
                key = found[0] if len(found) == 1 else text
            if key in keep or key in seen:                  # 잠긴 줄의 오브젝트 · 같은 것 두 번
                continue
            seen.add(key)
            free.append((text, None, False))
        self._write_rows(place(locked, free))
        self._log("[Info] Set Selected: {0} locked row(s) kept in place.".format(len(locked)))

    def _on_del(self):
        if self._edit_blocked():
            return
        rows = self._rows()
        if not any(l for _t, _d, l in rows):
            super()._on_del()
            return
        self._keep_locked("Del")
        picked = set(self.selected_rows())
        locked = [(i, r) for i, r in enumerate(rows) if r[2]]
        free = [r for i, r in enumerate(rows) if not r[2] and i not in picked]
        if len(free) + len(locked) == len(rows):
            return                                           # 고른 것이 전부 잠긴 행
        self._write_rows(place(locked, free))

    def _on_up(self):
        self._move(-1)

    def _on_down(self):
        self._move(1)

    def _move(self, step):
        if self._edit_blocked():
            return
        rows = self._rows()
        if not any(l for _t, _d, l in rows):
            (super()._on_up if step < 0 else super()._on_down)()
            return
        picked = self.selected_rows()
        if not picked:
            return
        self._keep_locked("Up" if step < 0 else "Down")
        free_idx = [i for i, r in enumerate(rows) if not r[2]]
        locked = [(i, r) for i, r in enumerate(rows) if r[2]]
        picked_free = [free_idx.index(i) for i in picked if i in free_idx]
        picked_locked = [i for i in picked if i not in free_idx]
        order, new_pos = move_free(len(free_idx), picked_free, step)
        out = place(locked, [rows[free_idx[o]] for o in order])
        # 잠긴 행은 제 번호에 있으므로 잠기지 않은 자리 번호 = free_idx 그대로
        self._write_rows(out, [free_idx[p] for p in new_pos] + picked_locked)
