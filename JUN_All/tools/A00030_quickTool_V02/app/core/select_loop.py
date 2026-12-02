# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00030_quickTool_V02 - Select Loop 탭의 로직 (v02.11~)
"""
select_loop - 리스트의 오브젝트를 **순서대로 하나씩 선택 → 선택 해제** 를 반복한다.

    pCube1 선택 → 해제 → pCube2 선택 → 해제 → ... → 끝 → (Loop 면) 다시 pCube1

타이머(시간 간격)는 Qt 의 것이라 UI 가 들고, 여기는 두 가지만 맡는다.

  - `SelectLoop` : "다음엔 무엇을 할지" 만 정하는 커서. maya 도 Qt 도 모른다.
    리스트 길이를 **매 단계 새로 받으므로** 도는 중에 항목을 더하거나 빼도 그대로 이어진다.
  - `select_quiet` / `clear_quiet` : 선택을 바꾸되 **undo 큐에 쌓지 않는다.**
    `cmds.select` 는 undo 되는 명령이라 0.5 초마다 부르면 몇 분 만에 undo 큐가 선택
    바꾸기로 가득 차고, Ctrl+Z 로 그 전 작업까지 돌아갈 수 없게 된다. OpenMaya 의
    `MGlobal.setActiveSelectionList` 는 undo 를 남기지 않는다.
"""

import maya.cmds as cmds
import maya.api.OpenMaya as om


SELECT = "select"
CLEAR = "clear"


class SelectLoop(object):
    """선택 / 해제 단계를 차례로 내주는 커서.

    `step(count)` 를 부를 때마다 `(SELECT, row)` 와 `(CLEAR, row)` 가 번갈아 나온다.
    `with_clear=False` 면 해제 단계 없이 다음 선택으로 바로 넘어간다.
    끝 행 다음은 `repeat` 면 0 행으로, 아니면 None(끝).
    """

    def __init__(self, start=0, repeat=True, with_clear=True):
        self.repeat = bool(repeat)
        self.with_clear = bool(with_clear)
        self.row = max(0, int(start))
        self.phase = None          # 아직 아무것도 안 했다
        self.passes = 0            # 끝까지 돈 횟수

    def step(self, count):
        """다음 단계 `(phase, row)` 또는 끝이면 None. count = 지금 리스트 길이."""
        if count <= 0:
            return None

        if self.phase is None:                     # 첫 단계 - 시작 행 선택
            if self.row >= count:
                self.row = 0
            self.phase = SELECT
            return SELECT, self.row

        if self.phase == SELECT and self.with_clear:
            self.phase = CLEAR
            return CLEAR, self.row

        # 다음 행 선택
        row = self.row + 1
        if row >= count:
            self.passes += 1
            if not self.repeat:
                return None
            row = 0
        self.row = row
        self.phase = SELECT
        return SELECT, row


# ==========================================================================
# 선택 (undo 없음)
# ==========================================================================

def select_quiet(node):
    """node 하나만 선택한다(undo 를 남기지 않음). 씬에 없으면 False."""
    if not node or not cmds.objExists(node):
        return False
    sel = om.MSelectionList()
    try:
        sel.add(node)
    except RuntimeError:
        return False
    om.MGlobal.setActiveSelectionList(sel)
    return True


def clear_quiet():
    """선택을 모두 해제한다(undo 를 남기지 않음)."""
    om.MGlobal.setActiveSelectionList(om.MSelectionList())
