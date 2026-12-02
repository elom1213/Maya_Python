---
name: timer-selection-no-undo
description: 타이머로 선택을 계속 바꾸는 기능은 cmds.select 대신 OpenMaya MGlobal.setActiveSelectionList - undo 큐를 채우지 않음
metadata:
  node_type: memory
  type: feedback
  originSessionId: 06f32bf7-70ce-40a3-b56e-395b7d7b5bce
  modified: 2026-12-02T07:11:23.643Z
---

타이머 · 루프로 **선택을 반복해서 바꾸는** 기능은 `cmds.select` 를 쓰지 말고
`om.MGlobal.setActiveSelectionList(MSelectionList)` 로 바꾼다(해제는 빈 리스트).

**Why:** `cmds.select` 는 undo 되는 명령이라 0.5 초마다 부르면 undo 큐가 선택 바꾸기로 가득 차고,
사용자가 Ctrl+Z 로 그 전 작업에 돌아갈 수 없게 된다. MGlobal 쪽은 undo 를 남기지 않는다
(mayapy 실측: 여러 번 바꿔도 `undoInfo(q=True, undoName=True)` 불변).

**How to apply:** 사용자가 한 번 누르는 선택 버튼은 그대로 `cmds.select`(undo 되는 게 맞다).
반복 · 애니메이션 · 미리보기처럼 툴이 스스로 선택을 바꾸는 경우에만 MGlobal.
첫 사용처: A00030_quickTool_V02 v02.11 Select Loop 탭(`app/core/select_loop.py`). 관련 [[undo-chunk-by-default]].
