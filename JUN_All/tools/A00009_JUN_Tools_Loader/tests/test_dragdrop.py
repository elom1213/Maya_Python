# -*- coding: utf-8 -*-
# A00009 드롭 설치 파일 시험 - maya.cmds / maya.mel 대역 (셸프는 GUI 전용, 메모 shelf-childarray-has-separators).
#   python test_dragdrop.py
# 구분선이 섞인 셸프에서 shelfButton 질의가 RuntimeError 를 던져도 설치가 끝나고, 옛 Loader 버튼은 지워지는지.
import importlib.util
import os
import sys
import types

from _common import check, finish

HERE = os.path.dirname(os.path.abspath(__file__))
DROP = os.path.join(os.path.dirname(HERE), "__dragDrop_A00009.py")

state = {"children": ["separator21", "oldLoader", "otherBtn"], "deleted": [], "created": []}
commands = {"oldLoader": "import tools.A00009_JUN_Tools_Loader as A\nA00009_JUN_Tools_Loader.run(True)",
            "otherBtn": "print('x')"}

cmds = types.ModuleType("maya.cmds")


def shelfButton(name=None, q=False, command=False, **kw):
    if q:
        if name not in commands:
            raise RuntimeError("Object '{0}' not found.".format(name))
        return commands[name]
    kw["command"] = command
    state["created"].append(kw)
    return "newBtn"


cmds.shelfButton = shelfButton
cmds.tabLayout = lambda *a, **k: "Custom"
cmds.shelfLayout = lambda *a, **k: list(state["children"])
cmds.deleteUI = lambda n: state["deleted"].append(n)
cmds.inViewMessage = lambda *a, **k: None
mel = types.ModuleType("maya.mel")
mel.eval = lambda s: "ShelfLayout"
maya = types.ModuleType("maya")
maya.cmds, maya.mel = cmds, mel
sys.modules.update({"maya": maya, "maya.cmds": cmds, "maya.mel": mel})

spec = importlib.util.spec_from_file_location("__dragDrop_A00009", DROP)
mod = importlib.util.module_from_spec(spec)
sys.modules["__dragDrop_A00009"] = mod
spec.loader.exec_module(mod)
mod.onMayaDroppedPythonFile()

kw = state["created"][0] if state["created"] else {}
check("D1 install survives a separator on the shelf", len(state["created"]) == 1)
check("D2 old Loader button removed, other button kept", state["deleted"] == ["oldLoader"], state["deleted"])
check("D3 new button: label Loader, tool icon, run(True) with JUN_All on sys.path",
      kw.get("label") == "Loader" and kw.get("image1", "").endswith("A00009_JUN_Tools_Loader.png") and
      "A00009_JUN_Tools_Loader.run(True)" in kw.get("command", "") and "JUN_All" in kw.get("command", ""), kw.get("image1"))
check("D4 drop module removes itself from sys.modules", "__dragDrop_A00009" not in sys.modules)
finish()
