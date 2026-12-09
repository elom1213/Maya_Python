---
name: mayapy-headless-verify
description: Verify maya.cmds behavior headlessly with mayapy + maya.standalone before shipping a Maya tool
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 2af83ce7-788e-4c2c-83e0-9ebc68b52132
---

`C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe <script.py>` runs maya.cmds headlessly
(`import maya.standalone; maya.standalone.initialize()`). Add `JUN_All` to `sys.path` and the
tool's `app/core/*` managers import and run directly — build a tiny scene, call the manager, assert.

**Why:** it caught a real bug that looked correct on paper — `setAttr` on
`blendShape.inputTarget[g].sculptTargetIndex` sets the value but never enables sculpt capture, so
edits silently hit the base mesh. Guessing from Maya's own .mel was wrong; running it settled it in
one shot. GUI-only calls (e.g. mel `updateBlendShapeEditHUD` → `setHUDBlendShapeEdit`) error
harmlessly in standalone.

**How to apply:** for any non-obvious maya.cmds semantics (which command actually mutates state,
what a query returns), write a throwaway mayapy script in the scratchpad and run it, rather than
reasoning from docs/mel. Then say plainly whether it was verified in real Maya too.

Related: [[wip-a00290-shape-editor-tab]]

- **2026-12-09 ★ mayapy 오프스크린에서 `QMessageBox` 는 띄우면 죽는다**(`Fatal Error`, 실측 — 텍스트만 넣은 빈 QMessageBox 의 `exec_()` · `show()` 도,
  일반 `QDialog.exec_()` 는 정상). QTimer 로 버튼을 눌러 주는 시험은 못 쓴다 → 대화상자는 **만드는 함수**(box · 버튼 반환)와 **띄우는 함수**(`exec_`)로 나누고,
  시험은 만드는 함수의 버튼 · 글자 · `btn.click()` 뒤 `clickedButton()` 만 본다. 흐름 시험은 띄우는 함수를 가짜로 바꾼다(A00275 `vertex_count_box` / `ask_vertex_count`).
