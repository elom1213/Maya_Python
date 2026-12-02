# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00660_MayaUITheme - 마야 전체 UI 에 qss 를 걸고 되돌린다 (Qt 만, 마야 불필요)
#
# 원리 = A00510 v01.04 의 "사고" 그대로 : 마야 안의 QApplication 은 마야 자신이라
# `QApplication.setStyleSheet(qss)` 가 마야의 모든 위젯으로 번진다. 되돌리기는 걸기 직전의
# `styleSheet()` 문자열을 그대로 다시 넣는 것.
#
# ★ 원본은 모듈 전역이 아니라 **대상 QObject 의 동적 프로퍼티**에 둔다 (계획서 T1).
#   전역에 두면 `run(True)` 리로드가 그 값을 비우고, 다음 Apply 가 **이미 물든 시트를 원본으로**
#   찍어 버린다 - 그 뒤엔 Restore 해도 물든 채로 남는다. 프로퍼티는 마야 세션 동안 살아 있다.
#
# 마야를 다시 켜면 원래 UI 로 시작한다 - 앱 스타일시트는 마야 prefs 에 저장되지 않고,
# 이 툴도 시작 때 다시 거는 일을 하지 않는다(사용자 결정 2026-12-02).
#
# 대상(target)은 `styleSheet / setStyleSheet / property / setProperty` 가 있는 것이면 된다 :
# QApplication(Whole application) 또는 마야 메인창 위젯(Main window only).

import glob
import os



PROP_ORIGINAL = "JUN_A00660_original"     # 걸기 직전의 시트 (원본)
PROP_APPLIED = "JUN_A00660_applied"       # 우리가 넣은 시트 (Restore 전에 그대로인지 본다, T5)
PROP_LABEL = "JUN_A00660_label"           # 사람이 읽는 이름 - "teal_dark (colors only)"


# ------------------------------------------------------------------ 테마 파일

def styles_dir():
    """Framework/styles 폴더. dev 트리 · 릴리즈본 모두 ThemeManager 가 아는 곳을 그대로 쓴다."""
    from Framework.themes.theme_manager import ThemeManager
    return os.path.join(ThemeManager.get_root(), "styles")


def list_themes(folder=None):
    """`styles/*.qss` 의 이름(확장자 없이) - 이름순."""
    folder = folder or styles_dir()
    return sorted(os.path.splitext(os.path.basename(p))[0]
                  for p in glob.glob(os.path.join(folder, "*.qss")))


def is_light(theme_name):
    """밝은 테마인가 - 마야 아이콘은 어두운 배경용이라 묻힐 수 있다(T7). 판정은 ThemeManager 와 같다."""
    return str(theme_name).lower().endswith("_light")


def read_theme(theme_name, folder=None):
    """테마 qss 글. `@STYLES@` 는 절대 경로로 바뀐다(T8, Framework 의 `_read_qss` 재사용)."""
    from Framework.themes.theme_manager import _read_qss
    folder = folder or styles_dir()
    return _read_qss(os.path.join(folder, theme_name + ".qss"))


def maya_theme_path(theme_name, folder=None):
    """마야용 qss 경로 `styles/maya_ui/<이름>.qss` (v01.01)."""
    from tools.A00660_MayaUITheme.app.core import maya_qss
    return os.path.join(maya_qss.maya_dir(folder or styles_dir()), theme_name + ".qss")


def read_maya_theme(theme_name, folder=None):
    """마야용 qss 글과 출처 - `(글, "maya_ui/<이름>.qss")`.

    파일이 없으면 그 자리에서 만들어 쓴다(출처 = "generated on the fly") - 새 테마를 넣고 생성기를 아직 안 돌린 경우.
    """
    from Framework.themes.theme_manager import _read_qss
    from tools.A00660_MayaUITheme.app.core import maya_qss
    path = maya_theme_path(theme_name, folder)
    if os.path.isfile(path):
        return _read_qss(path), "{0}/{1}.qss".format(maya_qss.MAYA_DIR_NAME, theme_name)

    folder = folder or styles_dir()
    with open(os.path.join(folder, theme_name + ".qss"), "r", encoding="utf-8") as f:
        text = maya_qss.generate(theme_name, f.read())
    maya_folder = os.path.dirname(os.path.abspath(path)).replace("\\", "/")
    return text.replace("@STYLES@", maya_folder), "generated on the fly (no {0}/{1}.qss)".format(
        maya_qss.MAYA_DIR_NAME, theme_name)


def build_qss(theme_name, colors_only=True, folder=None):
    """`(qss, 출처 설명)` - 마야에 걸 글.

    v01.01 부터 **마야용 qss**(`styles/maya_ui/`)가 기준이다 - 툴 창 테마에는 버튼의 켜짐 / 꺼짐 규칙이 없어서
    마야 토글 버튼이 두 상태에서 같은 모양이 되기 때문(maya_qss.py 머리 주석).
      colors_only=True  : 마야용 파일 그대로 (색 + 상태 규칙)
      colors_only=False : 원본 테마 전체(크기 포함) + 마야용 파일 - 뒤에 온 상태 규칙이 같은 선택자를 이긴다
    """
    maya_text, source = read_maya_theme(theme_name, folder)
    if colors_only:
        return maya_text, source
    return read_theme(theme_name, folder) + "\n\n" + maya_text, "{0}.qss + {1}".format(theme_name, source)


def make_label(theme_name, colors_only):
    return "{0} ({1})".format(theme_name, "colors only" if colors_only else "full qss")


# ------------------------------------------------------------------ 상태

def _prop(target, name):
    try:
        value = target.property(name)
    except Exception:
        return None
    return value


def is_applied(target):
    """이 툴이 그 대상에 테마를 걸어 둔 상태인가 (원본 프로퍼티가 있는가)."""
    return target is not None and _prop(target, PROP_ORIGINAL) is not None


def applied_label(target):
    if not is_applied(target):
        return None
    return _prop(target, PROP_LABEL) or "?"


def is_intact(target):
    """우리가 넣은 시트가 그대로 있는가 - 아니면 누군가 그 사이 시트를 바꿨다(T5)."""
    if not is_applied(target):
        return True
    return target.styleSheet() == (_prop(target, PROP_APPLIED) or "")


# ------------------------------------------------------------------ 걸기 / 되돌리기

def apply(target, qss, label):
    """대상에 qss 를 건다. **처음 걸 때만** 원본을 찍는다 - 테마를 바꿔 끼워도 원본은 그대로.

    돌려주는 값 : 처음 건 것이면 True, 이미 걸린 테마를 바꾼 것이면 False.
    """
    first = not is_applied(target)
    if first:
        # 원본이 빈 문자열이어도 "있다" 로 쳐야 한다 - 문자열 그대로 보관(T6).
        target.setProperty(PROP_ORIGINAL, target.styleSheet() or "")
    target.setStyleSheet(qss)
    # 넣은 그대로가 아니라 **읽어 돌려받은 값**을 적는다 - Qt 가 손대도 비교가 맞게.
    target.setProperty(PROP_APPLIED, target.styleSheet())
    target.setProperty(PROP_LABEL, label)
    return first


def restore(target, force=False):
    """원본 시트로 되돌린다. `(결과, 메시지)` - 결과는 "restored" / "nothing" / "changed".

    "changed" = 우리 시트가 그 사이 바뀌어 있어서 **되돌리지 않았다**(force=True 면 그래도 되돌린다).
    """
    if not is_applied(target):
        return "nothing", "Nothing to restore - no theme applied by this tool."

    if not force and not is_intact(target):
        return "changed", ("The style sheet was changed by something else after the theme was "
                           "applied. Restoring would undo that change too.")

    original = _prop(target, PROP_ORIGINAL) or ""
    target.setStyleSheet(original)
    for name in (PROP_ORIGINAL, PROP_APPLIED, PROP_LABEL):
        target.setProperty(name, None)       # None = 프로퍼티 삭제
    return "restored", "Restored the original Maya UI."


# ------------------------------------------------------------------ 범위 (Scope)

SCOPE_APP = "app"          # Whole application - 메인창 · 떠 있는 창 · 다이얼로그 · 팝업 전부 (기본)
SCOPE_MAIN = "main"        # Main window only - 마야 메인창과 그 자식만
SCOPES = (SCOPE_APP, SCOPE_MAIN)


def get_target(scope):
    """범위에 해당하는 대상. 마야 밖이면 Main window 는 None."""
    if scope == SCOPE_MAIN:
        from Framework.qt.maya_window import maya_main_window
        return maya_main_window()
    from Framework.qt.qt import QApplication
    return QApplication.instance()


# Tint (v01.02) - qss 가 아니라 앱 팔레트. 상태 표시 · Restore 에서 범위처럼 다룬다.
SCOPE_PALETTE = "palette"


def _app():
    from Framework.qt.qt import QApplication
    return QApplication.instance()


def applied_scopes():
    """지금 걸려 있는 것들 - [(scope, label)]. Tint 는 scope = "palette"."""
    from tools.A00660_MayaUITheme.app.core import palette_tint
    out = []
    for scope in SCOPES:
        target = get_target(scope)
        if is_applied(target):
            out.append((scope, applied_label(target)))
    if palette_tint.is_applied(_app()):
        out.append((SCOPE_PALETTE, palette_tint.applied_label(_app())))
    return out


def _restore_palette(notes):
    from tools.A00660_MayaUITheme.app.core import palette_tint
    if palette_tint.is_applied(_app()):
        _result, msg = palette_tint.restore(_app())
        notes.append("{0}: {1}".format(SCOPE_PALETTE, msg))


def apply_tint(hue, tint, accent=True, label=None):
    """Tint 를 건다. **qss 테마가 걸려 있으면 먼저 되돌린다** - qss 가 팔레트 위에 칠해 Tint 를 가리기 때문.

    `(처음 건 것인가, [되돌린 메시지])`
    """
    from tools.A00660_MayaUITheme.app.core import palette_tint
    notes = []
    for scope in SCOPES:
        target = get_target(scope)
        if is_applied(target):
            _result, msg = restore(target, force=True)
            notes.append("{0}: {1}".format(scope, msg))
    return palette_tint.apply(_app(), hue, tint, accent, label), notes


def apply_scope(scope, qss, label):
    """그 범위에 건다. **다른 범위에 걸려 있던 것은 먼저 되돌린다** - 한 번에 한 범위만.

    `(처음 건 것인가, [다른 범위 되돌린 메시지])`
    """
    notes = []
    _restore_palette(notes)          # Tint 와 qss 테마는 한 번에 하나 (v01.02)
    for other in SCOPES:
        if other == scope:
            continue
        target = get_target(other)
        if is_applied(target):
            _result, msg = restore(target, force=True)
            notes.append("{0}: {1}".format(other, msg))
    target = get_target(scope)
    if target is None:
        raise RuntimeError("No target for scope '{0}' (is this running inside Maya?)".format(scope))
    return apply(target, qss, label), notes


def restore_all(force=False):
    """걸려 있는 모든 범위를 되돌린다 - [(scope, 결과, 메시지)]. 셸프 · 스크립트 비상 복구용."""
    out = []
    for scope in SCOPES:
        target = get_target(scope)
        if is_applied(target):
            result, msg = restore(target, force=force)
            out.append((scope, result, msg))
    from tools.A00660_MayaUITheme.app.core import palette_tint
    if palette_tint.is_applied(_app()):
        result, msg = palette_tint.restore(_app())
        out.append((SCOPE_PALETTE, result, msg))
    return out
