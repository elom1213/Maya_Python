# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-11-30
# A00110_animTool_V02 - 선택 변경 시 그래프 에디터 자동 프레이밍 라이프사이클
#                   (maya.cmds, UI 비의존)
#
# 토글이 켜져 있는 동안 SelectionChanged 를 감시하다가, "오브젝트(컨트롤러) 선택"이
# 실제로 바뀔 때만 그래프 에디터를 현재 프레임 ± margin 구간으로 다시 프레이밍한다.
# 닫힐 때/끌 때 scriptJob 을 정리한다.
#
# 주의:
#  - 마야의 SelectionChanged 는 씬 오브젝트 선택뿐 아니라 그래프 에디터의 키프레임
#    선택/해제, undo(z) 등으로도 발생한다. 그대로 반응하면 키를 하나 찍었다 풀기만
#    해도 자동 확대가 걸린다. 그래서 직전에 프레이밍했던 오브젝트 선택 목록을 캐시해
#    두고, 씬 오브젝트 선택 목록이 실제로 달라졌을 때만 프레이밍한다. (키 선택/해제·
#    undo 는 오브젝트 선택이 그대로라 무시된다.)
#  - 마야가 (Auto Frame 등으로) 선택 시 자체 프레이밍을 하므로, evalDeferred 로
#    한 틱 미뤄 마야 처리 뒤에 우리 프레이밍이 마지막에 적용되도록 한다.
#  - v02.66 : 구간 모드(range_getter). 'playback' 이면 재생 구간으로 프레이밍하고, 재생 구간이 바뀌면
#    (playbackRangeChanged) 선택이 그대로여도 다시 프레이밍한다. 'current' 모드는 예전처럼 선택 변경만.

import maya.cmds as cmds

from .graph_view_manager import (GraphViewManager, DEFAULT_FRAME_MARGIN, RANGE_MODES, RANGE_PLAYBACK,
                                 DEFAULT_RANGE_MODE)


class GraphFocusManager:
    """SelectionChanged scriptJob 으로 선택 시 그래프 에디터 자동 프레이밍을 관리."""

    def __init__(self):
        self._job = None
        self._range_job = None          # v02.66 playbackRangeChanged
        self._range_getter = None
        self._margin_getter = None
        self._fit_getter = None
        self._pad_getter = None
        self._layer_getter = None
        # 마지막으로 프레이밍을 적용한 시점의 씬 오브젝트 선택 목록(long name).
        # SelectionChanged 가 와도 이 목록과 같으면(키 선택/해제·undo 등) 무시한다.
        self._last_selection = None

    def is_active(self):
        return self._job is not None

    @staticmethod
    def _current_selection():
        """현재 씬 오브젝트 선택 목록(long name). 키프레임 선택은 포함되지 않는다."""
        return cmds.ls(selection=True, long=True) or []

    # --------------------------------------------------
    # install / uninstall
    # --------------------------------------------------

    def install(self, margin_getter, fit_getter=None, pad_getter=None, layer_getter=None, range_getter=None):
        """SelectionChanged 감시를 시작한다.

        margin_getter : 호출 시 현재 margin(정수) 를 반환하는 콜러블.
        fit_getter    : 호출 시 세로 값 맞춤 여부(bool) 를 반환하는 콜러블(선택).
        pad_getter    : 호출 시 세로 여백 퍼센트(float) 를 반환하는 콜러블(선택).
        layer_getter  : 호출 시 레이어 필터 모드(LAYER_FILTER_MODES 문자열)를 반환하는 콜러블(선택).
        range_getter  : 호출 시 구간 모드(RANGE_MODES 문자열)를 반환하는 콜러블(선택, 기본 DEFAULT_RANGE_MODE).
        반환: (성공여부, 메시지)
        """
        self._margin_getter = margin_getter
        self._fit_getter = fit_getter
        self._pad_getter = pad_getter
        self._layer_getter = layer_getter
        self._range_getter = range_getter

        if self._job is not None and cmds.scriptJob(exists=self._job):
            return (True, "Graph focus already active.")

        self._job = cmds.scriptJob(
            event=["SelectionChanged", self._on_selection_changed],
            killWithScene=False,
        )
        self._range_job = cmds.scriptJob(
            event=["playbackRangeChanged", self._on_range_changed],
            killWithScene=False,
        )

        # 토글을 켠 순간의 현재 선택에도 즉시 적용.
        return self.apply_now()

    def uninstall(self):
        """scriptJob 을 제거한다(멱등)."""
        if self._job is not None:
            try:
                if cmds.scriptJob(exists=self._job):
                    cmds.scriptJob(kill=self._job, force=True)
            except RuntimeError:
                pass
            self._job = None
        if self._range_job is not None:
            try:
                if cmds.scriptJob(exists=self._range_job):
                    cmds.scriptJob(kill=self._range_job, force=True)
            except RuntimeError:
                pass
            self._range_job = None

    # --------------------------------------------------
    # 적용
    # --------------------------------------------------

    def _margin(self):
        try:
            return int(self._margin_getter()) if self._margin_getter else DEFAULT_FRAME_MARGIN
        except (TypeError, ValueError):
            return DEFAULT_FRAME_MARGIN

    def _fit_value(self):
        return bool(self._fit_getter()) if self._fit_getter else True

    def _pad_pct(self):
        try:
            return float(self._pad_getter()) if self._pad_getter else 10.0
        except (TypeError, ValueError):
            return 10.0

    def _layer_filter(self):
        try:
            return str(self._layer_getter()) if self._layer_getter else "selected"
        except (TypeError, ValueError):
            return "selected"

    def _range_mode(self):
        try:
            mode = str(self._range_getter()) if self._range_getter else DEFAULT_RANGE_MODE
        except (TypeError, ValueError):
            mode = DEFAULT_RANGE_MODE
        return mode if mode in RANGE_MODES else DEFAULT_RANGE_MODE

    def _frame(self):
        return GraphViewManager.frame_around_current(
            self._margin(), fit_value=self._fit_value(), value_pad_pct=self._pad_pct(),
            layer_filter=self._layer_filter(), range_mode=self._range_mode())

    def _on_range_changed(self):
        cmds.evalDeferred(self._apply_range_changed, lowestPriority=True)

    def _apply_range_changed(self):
        """재생 구간이 바뀜(v02.66): playback 모드이고 오브젝트가 선택돼 있으면 선택이 그대로여도 다시 프레이밍.
        그래프 에디터에서 키를 고른 중이면 건너뛴다(선택 변경 경로와 같은 규칙)."""
        try:
            if self._range_mode() != RANGE_PLAYBACK:
                return
            if not self._current_selection():
                return
            if cmds.keyframe(q=True, selected=True, name=True):
                return
            self._frame()
        except RuntimeError:
            pass

    def _on_selection_changed(self):
        # 마야 자체 프레이밍(Auto Frame 등) 뒤에 우리가 마지막으로 덮어쓰도록 defer.
        cmds.evalDeferred(self._apply_silent, lowestPriority=True)

    def _apply_silent(self):
        """scriptJob 경로: 로그 없이 조용히 프레이밍(그래프 에디터가 닫혀 있으면 무시).

        엄격히 '오브젝트(컨트롤러) 선택이 실제로 바뀌었을 때'만 프레이밍한다:
         - 씬 오브젝트 선택 목록이 직전과 같으면(그래프 에디터 키 선택/해제, undo(z)
           등으로 온 SelectionChanged) 무시한다.
         - 선택이 완전히 비워진 경우(전체 선택 해제)도 프레이밍하지 않는다.
         - 그 밖에도, 그래프 에디터에서 키가 선택돼 있으면 사용자가 f(Frame Selection)
           로 그 범위만 보려는 상황이므로 건너뛴다."""
        try:
            current = self._current_selection()
            # 오브젝트 선택 자체가 바뀌지 않았으면 무시(키 선택/해제·undo 등).
            if current == self._last_selection:
                return
            self._last_selection = current
            # 아무 오브젝트도 선택돼 있지 않으면 프레이밍하지 않는다.
            if not current:
                return
            if cmds.keyframe(q=True, selected=True, name=True):
                return
            self._frame()
        except RuntimeError:
            pass

    def apply_now(self):
        """토글 ON / 값 변경 / 수동 버튼에서 즉시 한 번 프레이밍하고 결과 메시지를 반환."""
        # 캐시를 현재 선택으로 맞춰, 방금 수동 적용한 선택에 대해 곧바로 재트리거되지
        # 않게 한다.
        self._last_selection = self._current_selection()
        count, msg = self._frame()
        return (count > 0, msg)
