# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - 조인트 리스트 (공용 TSL 하위 클래스, 계획서 §7-1)
"""
공용 TSL(JUN_mod_tsl_qt_v01) 은 `ls -sl -fl` 의 (최소 유일) 이름을 넣는다. 이 툴은 같은 이름 조인트가 흔하므로
**풀패스 조인트만** 넣도록 `_maya_selection` 을 바꾼다.

JointList    - Joints 리스트: 고른 것 중 조인트만 (세트는 펼치지 않는다)
ExcludeList  - Exclude Joints 리스트: **세트를 고르면 멤버 조인트로 펼친다**(auxJnt 세트 클릭 + Add 한 번).
               조인트가 아닌 것은 건너뛰고 로그.

⚠ 공용 위젯의 비공개 메서드 `_maya_selection` 을 덮어쓴다(A00630 GhostMeshList 와 같은 방식).
tests/test_ui_offscreen.py 의 Exclude / Joints 리스트 시험이 깨지면 공용 위젯이 바뀐 것이다.
super() 는 인자 없이만 쓴다 (메모 reload-stale-instance-super).
"""

import maya.cmds as cmds

from Framework.qt import JUN_mod_tsl_qt

from tools.A00650_SegmentSkin.app.core import segment_data as sd


class JointList(JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01):

    def _maya_selection(self):
        sel = cmds.ls(sl=True, l=True) or []
        joints = [s for s in sel if cmds.objectType(s, isAType="joint")]
        others = [s for s in sel if s not in joints]
        if others:
            self._log("[Info] Not joints, skipped: {0}".format(", ".join(sd.short_name(o) for o in others[:8])
                                                                + (" ..." if len(others) > 8 else "")))
        return joints


class ExcludeList(JUN_mod_tsl_qt.JUN_mod_tsl_qt_v01):

    def _maya_selection(self):
        sel = cmds.ls(sl=True, l=True) or []
        # 세트는 cmds.ls(sl) 에 세트 이름으로 온다(아웃라이너에서 세트 클릭). 멤버 조인트로 펼친다.
        joints, skipped = sd.joints_from_selection(sel)
        if skipped:
            self._log("[Info] Not joints, skipped: {0}".format(", ".join(sd.short_name(o) for o in skipped[:8])
                                                                + (" ..." if len(skipped) > 8 else "")))
        return joints

    def joints(self):
        """리스트의 조인트 풀패스 (씬에서 사라진 것은 빠진다)."""
        out = []
        for n in self.get_all_nodes():
            found = cmds.ls(n, l=True) or []
            if len(found) == 1 and cmds.objectType(found[0], isAType="joint"):
                out.append(found[0])
        return out


def list_joints(tsl):
    """TSL 의 조인트 풀패스 (UUID 로 현재 경로)."""
    out = []
    for n in tsl.get_all_nodes():
        found = cmds.ls(n, l=True) or []
        if len(found) == 1 and cmds.objectType(found[0], isAType="joint"):
            out.append(found[0])
    return out
