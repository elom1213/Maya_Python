---
name: wip-a00110-fix-viewport
description: "A00110 V02 Force Refresh (Fix Viewport) - GE curve edits stop updating the viewport until a frame change; v02.65 staged repair did NOT fix it and DG<->Parallel switch did not either (EM graph ruled out); v02.67 closes leaked undo chunks + re-enables undo (suspected, GUI check pending)"
metadata:
  node_type: memory
  type: project
  originSessionId: 352eb350-11c2-4c69-966b-4c999215494e
  modified: 2026-11-30T02:24:57.860Z
---

2026-11-30, A00110_animTool_V02 v02.65. User report: after a while, dragging Graph Editor curves no longer updates the
viewport live; changing frames shows the edit; the old Force Refresh (`refresh suspend=False` + `refresh`) did not help.

- Shared code `Framework/core/maya_refresh.py`: `diagnose_viewport(nodes)` / `fix_viewport(nodes)` /
  `format_viewport_report(...)`. The old `force_refresh()` is untouched (A00110 old, A00120, A00280 still use it).
- Steps (all under `undoInfo -stateWithoutFlush false`, so Ctrl+Z still undoes the user's last edit): suspend/pause off →
  DG context normal → `dgdirty` on selection + upstream animCurves + blend nodes (no selection = all scene blend nodes) →
  `evaluationManager -invalidate` if EM is on → cache flush if on → step +1 frame and back via `MAnimControl` → `refresh -f`.
  Shift+Click = diagnose only.
- User context: EM Parallel, Cached Playback off, mainly used Mirror Key + Euler (plain cmds, unlikely), **A00630 open in the
  same scene** — its plugin writes controller curves via `MAnimCurveChange` during drags → top suspect (plan §9).
- mayapy: `refresh -q -suspend` and `ogs -q -pause` return None (logged "unknown"); test `tests/test_fix_viewport.py` 35/35.
  A `cmds.select` after the edit is itself an undo entry — don't put one between edit and undo in tests.

**Why:** cause still unconfirmed; next occurrence's `[Viewport]` log + "does switching Evaluation mode to DG and back fix it"
decides it. **How to apply:** when the user reports the GUI result, record it in the plan
(`docs/plans/A00110_animTool_V02_viewport_live_update_plan.md` F2), and if A00630 is confirmed, prevention (F3) goes in A00630
(SetKeysCmd), as a separate request. Related: [[maya-time-context-traps]] · [[wip-a00630-motion-path]]

**2026-12-01 v02.67 (F2 result + next step):** user: in the symptom state the v02.65 button did not help, and switching
Evaluation mode DG <-> Parallel back and forth did not either → **C1 (stale EM graph) ruled out**. The button / a frame change
fix only that moment; the next drag is stale again → suspect a session-global state that breaks "redraw after each
interactive edit": **a leaked open undo chunk** (EM-independent). A00630 `DragSession` opens a chunk on press and closes on
release; `cancel()` skips `_close_chunk` if `change.undoIt()` raises (not in finally).
- `close_leaked_undo_chunks()` = closeChunk x64 as step R0 (before `_no_undo`), plus turn undo recording back on if off.
- mayapy facts: `undoInfo -q -chunkName` = outermost **named** open chunk, unnamed chunk reads `""`; extra closeChunk is a
  no-op (later and nested chunks still work); closing a leaked chunk makes its edits one undo step. Tests 43/43.
- **Still unverified that an open chunk causes the symptom.** If v02.67 fixes it in GUI → F3 = make A00630
  `DragSession.cancel` close the chunk in `finally` (separate request). If not → next: `ogs -reset` (VP2), GE interactive path.
