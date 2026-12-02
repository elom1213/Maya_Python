# -*- coding: utf-8 -*-
# A00660_MayaUITheme
#   run()     - 창을 연다
#   restore() - 창 없이 원래 마야 UI 로 (비상 복구, 스크립트 에디터 한 줄)
#               import tools.A00660_MayaUITheme as t; t.restore()
from .launch import run


def restore(force=True):
    """이 툴이 건 테마를 모두 되돌린다. 비상용이라 기본 force=True(그 사이 바뀐 시트도 덮는다)."""
    from tools.A00660_MayaUITheme.app.core import ui_theme
    results = ui_theme.restore_all(force=force)
    if not results:
        print("A00660_MayaUITheme : nothing to restore - the Maya UI is already the original.")
    for scope, _result, msg in results:
        print("A00660_MayaUITheme : {0} ({1})".format(msg, scope))
    return results


__all__ = ["run", "restore"]
