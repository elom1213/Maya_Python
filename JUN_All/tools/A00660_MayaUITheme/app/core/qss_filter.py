# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00660_MayaUITheme - qss 필터 (순수 파이썬, Qt · 마야 불필요)
#
# Framework/styles/*.qss 는 **툴 창**용이라 `padding: 8px` · `font-size: 12px` 같은 크기 속성이 들어 있다.
# 마야 전체에 그대로 걸면 버튼이 부풀고 글자 크기가 바뀌어 셸프 · 채널박스 · AE 배치가 흔들린다.
# `colors_only()` 는 그런 선언을 걷어 내고 **색 계열만** 남긴다 (계획서 T2).
#
# QSS 는 중첩이 없는 `선택자 { 선언; 선언; }` 의 나열이라 정규식 한 번으로 블록을 나눌 수 있다.
# 주석(/* */)은 먼저 지운다 - 주석 안의 `{` `}` 가 블록 경계를 흐리지 않도록.

import re


# 지우는 속성. 이름이 정확히 같거나, 접두사로 시작하면 지운다.
SIZE_PROPS = frozenset([
    "width", "height",
    "font", "font-size", "font-family", "font-weight",
    "spacing", "border-radius",
    "left", "right", "top", "bottom",
    "subcontrol-position", "subcontrol-origin",
])
SIZE_PREFIXES = ("padding", "margin", "min-", "max-", "border-top-left-radius",
                 "border-top-right-radius", "border-bottom-left-radius",
                 "border-bottom-right-radius")

_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_BLOCK = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)


def strip_comments(text):
    return _COMMENT.sub("", text or "")


def parse_blocks(text):
    """`[(선택자, [(속성, 값), ...]), ...]` - 주석을 지운 뒤 파일 순서대로."""
    blocks = []
    for match in _BLOCK.finditer(strip_comments(text)):
        selector = " ".join(match.group(1).split())
        decls = []
        for part in match.group(2).split(";"):
            if ":" not in part:
                continue
            prop, value = part.split(":", 1)
            prop = prop.strip().lower()
            value = value.strip()
            if prop and value:
                decls.append((prop, value))
        blocks.append((selector, decls))
    return blocks


def is_size_prop(prop):
    prop = prop.strip().lower()
    return prop in SIZE_PROPS or prop.startswith(SIZE_PREFIXES)


def build_text(blocks):
    """`parse_blocks` 모양을 다시 qss 글로. 선언이 없는 블록은 쓰지 않는다."""
    out = []
    for selector, decls in blocks:
        if not decls:
            continue
        body = "\n".join("    {0}: {1};".format(p, v) for p, v in decls)
        out.append("{0} {{\n{1}\n}}".format(selector, body))
    return "\n\n".join(out) + ("\n" if out else "")


def colors_only(text):
    """크기 · 글꼴 · 여백 선언을 지운 qss 와 지운 선언 수를 돌려준다."""
    removed = 0
    kept_blocks = []
    for selector, decls in parse_blocks(text):
        kept = [(p, v) for p, v in decls if not is_size_prop(p)]
        removed += len(decls) - len(kept)
        kept_blocks.append((selector, kept))
    return build_text(kept_blocks), removed


def block_value(text, selector, prop):
    """`selector` 블록(정확히 같은 선택자)의 `prop` 값. 여러 번 나오면 마지막 것. 없으면 None."""
    selector = " ".join(selector.split())
    prop = prop.lower()
    found = None
    for sel, decls in parse_blocks(text):
        if sel != selector:
            continue
        for p, v in decls:
            if p == prop:
                found = v
    return found


def swatch_colors(text):
    """테마 견본 네 칸 - (이름, 색). 못 찾은 칸은 빠진다."""
    picks = (
        ("Background", "QWidget", "background-color"),
        ("Text", "QWidget", "color"),
        ("Button", "QPushButton", "background-color"),
        ("Highlight", "QListWidget::item:selected", "background-color"),
    )
    out = []
    for label, selector, prop in picks:
        value = block_value(text, selector, prop)
        if value:
            out.append((label, value))
    return out
