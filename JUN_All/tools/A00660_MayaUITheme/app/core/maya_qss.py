# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00660_MayaUITheme - 마야용 qss 생성기 (순수 파이썬, Qt · 마야 불필요)
#
# 왜 따로 만드나 (v01.01) :
#   Framework/styles/*.qss 는 **툴 창**용이다. 마야 전체에 걸면 `QWidget { background-color }` 가 모든 버튼의
#   배경을 한 색으로 칠하는데, 테마에는 **버튼의 :checked 규칙이 없다**(`:checked` 는 체크박스 · 라디오의 작은
#   표시에만). 그래서 마야의 토글 버튼(상태 줄 선택 마스크 · 패널 툴바 아이콘 등)이 켜짐 / 꺼짐에서 **같은 모양**이
#   된다 - 오프스크린 재현 : purple_dark 에서 checkable QPushButton 의 두 상태가 픽셀까지 같다.
#   툴 창 qss 를 고치면 모든 JUN 툴 창이 바뀌므로, 마야용은 `Framework/styles/maya_ui/` 에 따로 둔다.
#
# 생성되는 파일 = [원본 테마의 색 선언(Colors only)] + [상태 블록 - 이 테마 색에서 뽑은 checked / hover /
# pressed / disabled / selected 색]. 파일은 사람이 손으로 고쳐도 된다 - 툴은 파일을 그대로 읽는다.
# 다시 생성하면 손 고친 것은 덮이므로, 고친 파일은 `write_all(skip_edited=True)` 가 건너뛴다(머리 주석의 해시).

import hashlib
import os
import re

from tools.A00660_MayaUITheme.app.core import qss_filter as QF


MAYA_DIR_NAME = "maya_ui"
HEADER_TAG = "A00660 generated"


# ------------------------------------------------------------------ 색 계산

_HEX = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")


def parse_color(value):
    """`#rgb` / `#rrggbb` (값 안 어디든 첫 번째) -> (r, g, b). 못 찾으면 None."""
    if not value:
        return None
    m = _HEX.search(str(value))
    if not m:
        return None
    text = m.group(1)
    if len(text) == 3:
        text = "".join(c * 2 for c in text)
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb):
    return "#{0:02x}{1:02x}{2:02x}".format(*[max(0, min(255, int(round(c)))) for c in rgb])


def mix(a, b, t):
    """a 에서 b 쪽으로 t 만큼 (0 = a, 1 = b)."""
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def luminance(rgb):
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255.0


def distance(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3)) ** 0.5


WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


def derive_palette(base_text):
    """테마 qss 에서 상태 색을 뽑는다. 테마마다 규칙이 조금씩 달라(dark · red 는 짧다) 없으면 대신할 값을 계산한다."""
    def pick(selector, prop):
        return parse_color(QF.block_value(base_text, selector, prop))

    bg = pick("QWidget", "background-color") or (43, 43, 43)
    text = pick("QWidget", "color") or (230, 230, 230)
    dark = luminance(bg) < 0.5

    button = pick("QPushButton", "background-color") or mix(bg, text, 0.3)
    accent = (pick("QListWidget::item:selected", "background-color")
              or pick("QPushButton:hover", "background-color") or button)
    hover_row = pick("QTreeView::item:hover:!selected, QTreeWidget::item:hover:!selected", "background-color")
    disabled_text = pick("QPushButton:disabled", "color")
    radio_bg = pick("QRadioButton", "background-color")

    toward = WHITE if dark else BLACK          # 배경에서 "튀어나오는" 쪽
    away = BLACK if dark else WHITE

    # 켜짐(checked) = 강조색 칠. 배경과 충분히 떨어져야 한다 - 너무 가까우면 강조색을 더 밀어낸다.
    checked = accent
    if distance(checked, bg) < 80:
        checked = mix(accent, toward, 0.35)
    # 켜짐 테두리 = 글자색 쪽으로 밝힌 강조색 - 아이콘만 있는 버튼도 윤곽으로 읽힌다.
    checked_border = mix(accent, toward, 0.55)
    checked_hover = mix(checked, toward, 0.15)

    hover = hover_row or mix(bg, toward, 0.12)
    pressed = mix(bg, away, 0.25)

    # QPushButton 은 평소에도 강조색 계열로 칠해져 있다 -> 켜짐을 같은 계열로 칠하면 구분이 안 된다.
    # 그래서 "눌려 들어간" 어두운 칠 + 글자색 테두리.
    push_checked = mix(button, away, 0.40)
    push_checked_border = text

    selected_text = WHITE if luminance(checked) < 0.6 else BLACK
    disabled = disabled_text or mix(text, bg, 0.5)

    return {
        "bg": bg, "text": text, "dark": dark,
        "checked": checked, "checked_border": checked_border, "checked_hover": checked_hover,
        "hover": hover, "pressed": pressed,
        "push_checked": push_checked, "push_checked_border": push_checked_border,
        "selected_text": selected_text, "disabled": disabled,
        "radio_bg": radio_bg,
    }


# ------------------------------------------------------------------ 상태 블록

def state_block(p):
    """버튼 · 뷰 · 메뉴의 **상태가 모양으로 구분되도록** 하는 규칙. 색만 (크기 선언 없음 - 테두리는 늘 1px 로 자리 고정)."""
    h = {k: to_hex(v) for k, v in p.items() if isinstance(v, tuple)}
    h.setdefault("radio_bg", "transparent")     # dark · red 처럼 라디오 배경이 없는 테마
    return """\
/* ==================================================================
   Maya state rules (A00660) - every on/off state must LOOK different.
   Without these the theme paints a checked and an unchecked button with
   the same background (e.g. selection-mask toggles on the status line).
   ================================================================== */

/* Any button class Maya uses (custom subclasses included) */
QAbstractButton:checked {{
    background-color: {checked};
    color: {selected_text};
}}

/* Icon buttons: status line, panel toolbars, shelves */
QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
}}
QToolButton:hover {{
    background-color: {hover};
    border: 1px solid {checked};
}}
QToolButton:pressed {{
    background-color: {pressed};
}}
QToolButton:checked {{
    background-color: {checked};
    border: 1px solid {checked_border};
    color: {selected_text};
}}
QToolButton:checked:hover {{
    background-color: {checked_hover};
    border: 1px solid {checked_border};
}}
QToolButton:disabled {{
    color: {disabled};
}}

/* Push buttons are already accent-colored, so ON = pressed-in + bright outline */
QPushButton:checked {{
    background-color: {push_checked};
    border: 1px solid {push_checked_border};
    color: {text};
}}
QPushButton:checked:hover {{
    background-color: {push_checked};
    border: 1px solid {checked_border};
}}

/* Check boxes / radio buttons show their state on the indicator - not on the whole row */
QCheckBox:checked {{
    background-color: transparent;
    color: {text};
}}
QRadioButton:checked {{
    background-color: {radio_bg};
    color: {text};
}}

/* Disabled text must look disabled everywhere (the theme sets one text color for all states) */
QWidget:disabled {{
    color: {disabled};
}}
QMenu::item:disabled {{
    color: {disabled};
}}

/* Selected rows in every view type (channel box, outliner, lists) */
QTableView::item:selected, QListView::item:selected, QTreeView::item:selected {{
    background-color: {checked};
    color: {selected_text};
}}
""".format(**h)


# ------------------------------------------------------------------ 파일 생성

def maya_dir(styles_dir):
    return os.path.join(styles_dir, MAYA_DIR_NAME)


def _body_hash(body):
    return hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]


def generate(theme_name, base_text):
    """마야용 qss 글 하나. `@STYLES@` 는 원본 폴더를 가리키도록 `@STYLES@/..` 로 바꾼다(파일이 한 단계 아래라서)."""
    colors, _removed = QF.colors_only(base_text)
    colors = colors.replace("@STYLES@/", "@STYLES@/../")
    body = colors + "\n" + state_block(derive_palette(base_text))
    header = ("/* {tag} from ../{name}.qss - hash {hash}\n"
              "   Edit freely: a file whose body no longer matches this hash is not overwritten\n"
              "   when the files are generated again. */\n\n").format(
                  tag=HEADER_TAG, name=theme_name, hash=_body_hash(body))
    return header + body


def is_hand_edited(text):
    """머리의 해시와 본문이 다르면 사람이 고친 파일이다."""
    m = re.match(r"/\* " + re.escape(HEADER_TAG) + r" from \S+ - hash ([0-9a-f]+)\n.*?\*/\n\n", text, re.S)
    if not m:
        return True                       # 머리가 없다 = 손으로 만든 파일
    return _body_hash(text[m.end():]) != m.group(1)


def write_all(styles_dir, skip_edited=True):
    """styles_dir/*.qss 마다 maya_ui/<같은 이름>.qss 를 만든다. `{"written": [...], "skipped": [...]}`"""
    out_dir = maya_dir(styles_dir)
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    written, skipped = [], []
    for fname in sorted(os.listdir(styles_dir)):
        if not fname.endswith(".qss"):
            continue
        name = fname[:-4]
        with open(os.path.join(styles_dir, fname), "r", encoding="utf-8") as f:
            base = f.read()
        target = os.path.join(out_dir, fname)
        if skip_edited and os.path.isfile(target):
            with open(target, "r", encoding="utf-8") as f:
                if is_hand_edited(f.read()):
                    skipped.append(name)
                    continue
        text = generate(name, base)          # 먼저 만든다 - 실패하면 기존 파일을 비우지 않게
        with open(target, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        written.append(name)
    return {"written": written, "skipped": skipped}


if __name__ == "__main__":
    # python -m tools.A00660_MayaUITheme.app.core.maya_qss   (JUN_All 에서)
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    jun_all = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    styles = os.path.join(jun_all, "Framework", "styles")
    result = write_all(styles, skip_edited="--force" not in sys.argv)
    print("written :", len(result["written"]), "| skipped (hand-edited) :", result["skipped"])
