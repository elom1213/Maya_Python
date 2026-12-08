# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-07
# A00009_JUN_Tools_Loader - 셸프 .mel 텍스트 다루기 (순수 - Qt/maya 없음)
#
# 셸프 파일은 마야가 쓴 정형 텍스트다 (계획서 13-2):
#     global proc shelf_X () {
#         shelfButton
#             -label "..."
#             -image "C:/.../icon.png"
#             -command "..."
#         ;
#         separator ... ;
#     }
# 완전한 MEL 파서가 아니라 "줄 시작" 기준으로 읽는다. -command 문자열 안의 줄바꿈은 마야가 \n 으로 이스케이프하므로
# 플래그 하나 = 한 줄이다. 그래서 -command 안에 'shelfButton' 글자가 있어도 버튼 수가 늘지 않는다(시험 M3).
#
# 경로 토큰 (계획서 9-1): {{JUN_ALL}} {{MAYA_APP}}
#   - 비교는 대소문자 무시, 구분자는 '/' , '\' , '\\'(MEL 문자열 안 이스케이프) 셋 다.
#   - 복원할 때는 토큰 바로 뒤 구분자 표기를 보고 같은 표기로 쓴다(없으면 '/').

import re

# MEL 문자열 값: "..." 안의 \" \\ 이스케이프 포함
_STR = r'"((?:[^"\\\n]|\\.)*)"'
_IMAGE_RE = re.compile(r'^([ \t]*-image[0-3]?[ \t]+)' + _STR, re.MULTILINE)
_LABEL_RE = re.compile(r'^[ \t]*-label[ \t]+' + _STR, re.MULTILINE)
_OVERLAY_RE = re.compile(r'^[ \t]*-imageOverlayLabel[ \t]+' + _STR, re.MULTILINE)
_PROC_RE = re.compile(r'global[ \t]+proc[ \t]+(shelf_[A-Za-z0-9_]*)[ \t]*\(')
_TOKEN_RE = re.compile(r'\{\{([A-Z_]+)\}\}(\\\\(?!")|\\(?!["\\])|/)?')

SEP_PATTERN = r'(?:\\\\|\\|/)'
_PATH_CHAR = r'[A-Za-z0-9_.\-]'


# ----------------------------------------------------------------------
# MEL 문자열 이스케이프
# ----------------------------------------------------------------------

def mel_unescape(value):
    """MEL 문자열 안 표기 -> 실제 글자 (\\ -> \ , \" -> ")."""
    out = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == "\\" and i + 1 < len(value):
            nxt = value[i + 1]
            out.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def mel_escape(value):
    return value.replace("\\", "\\\\").replace('"', '\\"')


# ----------------------------------------------------------------------
# 읽기
# ----------------------------------------------------------------------

def summarize(text):
    """{"buttons", "separators", "labels", "images"} - 미리보기 · 시험용."""
    buttons = 0
    separators = 0
    for line in (text or "").splitlines():
        s = line.strip()
        if s == "shelfButton" or s.startswith("shelfButton ") or s.startswith("shelfButton\t"):
            buttons += 1
        elif s == "separator" or s.startswith("separator ") or s.startswith("separator\t"):
            separators += 1
    labels = [mel_unescape(m.group(1)) for m in _LABEL_RE.finditer(text or "")]
    if not any(labels):
        labels = [mel_unescape(m.group(1)) for m in _OVERLAY_RE.finditer(text or "")]
    images = [mel_unescape(m.group(2)) for m in _IMAGE_RE.finditer(text or "")]
    return {"buttons": buttons, "separators": separators, "labels": labels, "images": images}


def proc_name(text):
    """첫 'global proc shelf_X (' 의 shelf_X, 없으면 None."""
    m = _PROC_RE.search(text or "")
    return m.group(1) if m else None


def proc_name_matches(text, shelf_name):
    return proc_name(text) == "shelf_" + shelf_name


def set_proc_name(text, shelf_name):
    """첫 셸프 프로시저 이름을 shelf_<shelf_name> 으로. (마야 Custom 탭은 파일이 shelf_Shelf1 일 수 있다 -
    loadNewShelf / 제자리 채우기는 shelf_<탭 이름> 을 부르므로 맞춰 둔다.) 프로시저가 없으면 None."""
    m = _PROC_RE.search(text or "")
    if not m:
        return None
    return text[:m.start(1)] + "shelf_" + shelf_name + text[m.end(1):]


def image_values(text):
    """[(start, end, value)] - -image / -image1~3 의 문자열 값(이스케이프 상태 그대로) 위치."""
    return [(m.start(2), m.end(2), m.group(2)) for m in _IMAGE_RE.finditer(text or "")]


def rewrite_images(text, mapping):
    """{원래 값(이스케이프 상태): 새 값(실제 글자)} 으로 -image* 값을 바꾼다."""
    if not mapping:
        return text
    out = []
    last = 0
    for start, end, value in image_values(text):
        if value in mapping:
            out.append(text[last:start])
            out.append(mel_escape(mapping[value]))
            last = end
    out.append(text[last:])
    return "".join(out)


# ----------------------------------------------------------------------
# 경로 토큰
# ----------------------------------------------------------------------

def _path_regex(path):
    """경로를 구분자 표기 무관 · 대소문자 무시로 찾는 정규식. 뒤에 경로 글자가 이어지면 안 된다(JUN_All2 방지)."""
    parts = [p for p in re.split(r'[\\/]+', path.strip()) if p]
    if not parts:
        return None
    body =(SEP_PATTERN + "+").join(re.escape(p) for p in parts)
    if path.strip().startswith(("/", "\\")):                   # UNC · 유닉스 루트
        body = SEP_PATTERN + "+" + body
    return re.compile(body + r'(?!' + _PATH_CHAR + r')', re.IGNORECASE)


def tokenize(text, roots):
    """roots = {"JUN_ALL": "C:/x/JUN_All", ...} -> 그 경로를 {{NAME}} 으로. 긴 경로부터.
    반환 (text, set(바뀐 토큰 이름))."""
    used = set()
    for name, path in sorted(roots.items(), key=lambda kv: -len(kv[1] or "")):
        if not path:
            continue
        rx = _path_regex(path)
        if rx is None:
            continue
        text, n = rx.subn("{{" + name + "}}", text)
        if n:
            used.add(name)
    return text, used


def _styled(value, sep):
    parts = [p for p in re.split(r'[\\/]+', value) if p]
    lead = ""
    if value.startswith(("//", "\\\\")):
        lead = sep * 2
    elif value.startswith(("/", "\\")):
        lead = sep
    return lead + sep.join(parts)


def detokenize(text, values):
    """{{NAME}} -> 이 PC 값. 토큰 뒤 구분자 표기(/ \\ \\\\)를 따라 값의 구분자를 맞춘다.
    반환 (text, set(값이 없어 남은 토큰))."""
    missing = set()

    def repl(m):
        name, sep = m.group(1), m.group(2) or ""
        value = values.get(name)
        if not value:
            missing.add(name)
            return m.group(0)
        style = sep if sep else "/"
        return _styled(value, style) + sep

    return _TOKEN_RE.sub(repl, text), missing


def tokens_in(text):
    return set(m.group(1) for m in _TOKEN_RE.finditer(text or ""))


def apply_remap(text, pairs):
    """[(from, to)] - 구분자 · 대소문자 무관으로 찾아 to 로 (to 는 찾은 자리의 구분자 표기를 따른다)."""
    for pair in pairs or []:
        if len(pair) < 2 or not pair[0] or not pair[1]:
            continue
        src, dst = pair[0], pair[1]
        rx = _path_regex(src)
        if rx is None:
            continue

        def repl(m, dst=dst):
            found = m.group(0)
            if "\\\\" in found:
                return _styled(dst, "\\\\")
            if "\\" in found:
                return _styled(dst, "\\")
            return _styled(dst, "/")

        text = rx.sub(repl, text)
    return text
