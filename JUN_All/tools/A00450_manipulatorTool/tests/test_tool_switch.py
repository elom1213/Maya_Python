# -*- coding: utf-8 -*-
# A00450 v01.04 - 도구 전환 때 그 도구의 굵기가 전역 lineSize 에 들어가는가 (GUI 순서 흉내)
#
# GUI 마야: ToolChanged 알림 순간 currentCtx() = 이전 도구, evalDeferred 는 idle 에 돈다.
# mayapy  : 컨텍스트가 없고(currentCtx None) scriptJob 은 None, evalDeferred 는 바로 돈다.
# → scriptJob · evalDeferred · current_tool 을 바꿔 끼워 GUI 순서를 재현한다.
#
# 실행: mayapy -u tests/test_tool_switch.py

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JUN_ALL = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, JUN_ALL)

import maya.standalone
maya.standalone.initialize(name="python")

import maya.cmds as cmds
from tools.A00450_manipulatorTool.app.core import manip_manager as mm

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(ok)
    print("[{0}] {1}{2}".format("PASS" if ok else "FAIL", name, ("  - " + detail) if detail else ""))


# ---- GUI 흉내 ----
ctx = {"tool": "select"}
queue = []
jobs = {}

mm.current_tool = lambda: ctx["tool"] if ctx["tool"] in mm.TOOLS else None

_real_scriptJob = cmds.scriptJob
_real_evalDeferred = cmds.evalDeferred


def fake_scriptJob(*args, **kwargs):
    if "event" in kwargs:
        jobs[777] = kwargs["event"][1]
        return 777
    if "exists" in kwargs:
        return kwargs["exists"] in jobs
    if "kill" in kwargs:
        jobs.pop(kwargs["kill"], None)
        return None
    return _real_scriptJob(*args, **kwargs)


def fake_evalDeferred(fn, **kwargs):
    queue.append(fn)


cmds.scriptJob = fake_scriptJob
cmds.evalDeferred = fake_evalDeferred


def switch_to(tool):
    """GUI 순서: 알림(이전 도구 그대로) → 마야가 전환을 끝냄 → idle 큐 실행."""
    jobs[777]()                 # 알림 순간 - ctx 는 아직 이전 도구
    ctx["tool"] = tool
    while queue:
        queue.pop(0)()


try:
    cmds.manipOptions(lineSize=2.0)
    state = mm.ManipState()
    calls = []
    state.start_watch(callback=lambda: calls.append(mm.current_tool()))
    check("watch started", state._job == 777)

    # 선택 도구에서 도구별 값을 정해 둔다 → 전역은 안 바뀐다
    state.set_size(mm.MOVE, 10.0)
    state.set_size(mm.ROTATE, 3.0)
    state.set_size(mm.SCALE, 6.0)
    check("inactive slider does not touch global", mm.get_line_size() == 2.0, str(mm.get_line_size()))

    switch_to(mm.MOVE)
    check("select -> W : move thickness applied", mm.get_line_size() == 10.0, str(mm.get_line_size()))
    check("callback sees new tool", calls[-1] == mm.MOVE, str(calls))

    switch_to(mm.ROTATE)
    check("W -> E : rotate thickness", mm.get_line_size() == 3.0, str(mm.get_line_size()))

    switch_to(mm.MOVE)
    check("E -> W : move again (old code pushed rotate's 3.0)", mm.get_line_size() == 10.0, str(mm.get_line_size()))

    # 활성 도구 슬라이더는 바로 반영
    applied = state.set_size(mm.MOVE, 14.5)
    check("active Move slider is live", applied == 14.5 and mm.get_line_size() == 14.5, str(mm.get_line_size()))

    switch_to(mm.SCALE)
    check("W -> R : scale thickness", mm.get_line_size() == 6.0, str(mm.get_line_size()))

    # 알림이 몰려와도 idle 에 한 번
    jobs[777]()
    jobs[777]()
    check("burst queues once", len(queue) == 1, str(len(queue)))
    ctx["tool"] = mm.MOVE
    while queue:
        queue.pop(0)()
    check("burst applies final tool", mm.get_line_size() == 14.5, str(mm.get_line_size()))

    # 창을 닫은 뒤 늦게 도는 지연 실행은 아무것도 안 한다
    jobs[777]()
    state.stop_watch()
    before = len(calls)
    ctx["tool"] = mm.ROTATE
    while queue:
        queue.pop(0)()
    check("deferred after close does nothing", len(calls) == before and mm.get_line_size() == 14.5,
          str(mm.get_line_size()))

    state.reset()
finally:
    cmds.scriptJob = _real_scriptJob
    cmds.evalDeferred = _real_evalDeferred

print("\n{0} / {1} passed".format(sum(RESULTS), len(RESULTS)))
sys.stdout.flush()
maya.standalone.uninitialize()
os._exit(0 if all(RESULTS) else 1)
