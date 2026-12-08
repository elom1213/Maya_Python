---
name: wip-a00630-motion-path
description: "A00630_MotionPathEditor v01.00~v01.16 (v01.16 follows upstream controller edits) - Blender Editable Motion Paths (GPL) re-implemented; bake parentMatrix only, curves evaluated directly; v01.04 speed graph + smooth brush (refit onto Maya Bezier, one undo per stroke); GUI check pending"
metadata:
  node_type: memory
  type: project
  originSessionId: 31a00341-3a05-453d-ac3e-36ac732d1b96
  modified: 2026-11-20T00:14:13.367Z
---

A00630_MotionPathEditor v01.00 (2026-11-19) — viewport motion path of objects / joints, drag keys on it to edit translate.
Plan `JUN_All/docs/plans/A00630_MotionPathEditor_plan.md` (phases, §10 results), guide `docs/A00630_MotionPathEditor.md`.
**GUI check (draw override, draggerContext, Graph Editor follow) still pending.** Next: phase 1.5 (frame drag = insert key
then move — user's Q4 choice, proportional editing, numeric input), then phase 2 (tangent handles, auto re-bake, timing).

**Licence:** reference add-on is GPL-3.0-or-later → user chose independent implementation; never copy its code.

**Design that matters (measured in mayapy):**
- Path point = `(c + T(f)) · parentMatrix(f)`, c = rotatePivot + rotatePivotTranslate (constant; = `xform -ws -rp`).
  Only `parentMatrix[0]` is baked via `MDGContext(t).makeCurrent()` + `plug.asMObject()`; T from `MFnAnimCurve.evaluate`.
  `currentTime(update=False)` + plug read returned stale values — rejected.
- Speed: bake ≈ Maya motion trail creation; edit redraw 0.002 s vs 0.15 s (~70-90x); drag update 3.4 ms @ 1,000 frames.
- Undo: live `MFnAnimCurve.setValue(.., change)` during drag; on release the plugin command `junMotionPathSetKeys`
  takes the `MAnimCurveChange` (draw_bridge.stage) → one Ctrl+Z; ensure_keys cmds sit in the same undoInfo chunk.
- Draw nodes via MDagModifier (out of undo), doNotWrite, deleted before save (else file gets `requires` plugin line).
- MAnimMessage curve-edited callbacks: v01.00 believed they never come in mayapy. **2026-11-30 measured: `keyframe -e` fires it synchronously in mayapy and `evalDeferred` runs at once → the watcher refreshes by itself**; tests that count rebakes must collect every refresh_all (test_upstream_follow FOLLOW).
- v01.01: API 2.0 `M3dView.viewToWorld(x, y, MPoint, MVector)` fills OUT args (returns self) — v01.00 called it with 2 args
  and every drag failed in the GUI. `tests/test_edit_context.py` drives press/drag/release with a fake view of the same shape.
  Before trusting a GUI-only API call, print its `__doc__` in mayapy (signatures differ from API 1.0 habits).
- v01.01: Custom range = shared `JUN_mod_timeRange_qt_v01` (A00110's Get Current / Get Sel Range); Edit Path checked = `pin_style`
  light red, kept in sync with the real tool via `MEventMessage("ToolChanged")`.
- v01.02: `MEventMessage("ToolChanged")` fires while `currentCtx()` still names the OLD tool — judging at once unchecked the
  just-pressed Edit Path button. Defer the check with `evalDeferred`. In mayapy `evalDeferred` runs immediately, so tests
  replace it with a queue to get the GUI order.
- v01.03 anim layers: each layer stacks an `animBlendNodeAdditiveDL` on translate, `out = weightA*below + weightB*layer`
  (weights from layer.backgroundWeight / foregroundWeight). Final T is linear in the picked layer's value → exact solve.
  Path = combined motion, keys = picked layer. Baked layer weights with parentMatrix. Static layer axis → curve keyed at the
  layer's constant (setKeyframe -animLayer w/o value gives per-key values on override layers → bent curve).
- v01.03: undo of an edit that created a layer curve restores data but leaves stale evaluation down the blend chain →
  `junMotionPathDirty` marker command first in the chunk dgdirties node + blends on undo/redo. Tests must compare world
  motion after undo, not only curve keys (curve-only check missed it).
- Run tests with `mayapy -u` (pipe buffering + os._exit lost output before `_common.finish` flushed).
- v01.04 Speed tab (plan `docs/plans/A00630_MotionPathEditor_speed_graph_plan.md`, §9 G0 · §10 changes): speed graph + brush.
  **Maya anim curve = Bezier with handles (x·fps/3 frames, y/3 value)** from `getTangentXY` (x seconds, y internal units);
  non-weighted handle time is always segment/3 (Hermite, slope = y/x/fps). Golden < 1e-11 for 24/30/60 fps, cm/m, weighted.
  `setTangent(.., convertUnits=False)` writes raw XY; tangents stored single precision (~1e-7 after write); `addKey` new key
  tangents are (0,0); with tangent/weight lock on, writing one side changes the other → unlock, write, relock.
  Weighted key insert must be an exact de Casteljau split (time-ratio scaling broke the shape).
- v01.04 design: **one undo per stroke** (plan said one per session — Ctrl+Z goes to the viewport and would undo an
  unrelated earlier op). No drift: targets always from the session-start path, write only the difference
  (new target = current curve + L(new) − L(prev)); session invalidated by curve signature (`StrokeSession.valid`).
  Speed smooth = time warp on the original path (shape kept), arc length conserved per run between holds → holds stay put.
- Tolerance must be relative (0.1% of path size): fixed 0.01 cm needed 25 keys on a metre-unit scene.
- v01.05 (2026-11-20): user report "after a graph stroke, Ctrl+Z / Z does not bring the graph back" = graph scrub used
  `cmds.currentTime` (one undo entry per mouse move, see [[maya-time-context-traps]] 7) → `MAnimControl.setCurrentTime`.
  Stroke / curve drag / key-line drag / Smooth Range were already one undo each and the graph followed undo/redo (diagnosed
  headlessly). Regression test: stroke → scrub → one undo removes the stroke, graph = original, redo = stroke (old code fails 3).
  Same version: **graph key-line drag (move key in time) removed** — user: not needed. Left-drag on a key line scrubs; do not re-add.
- v01.06 (2026-11-20): Speed tab Frames `Custom` = shared `MOD_timeRange_qt_v01` (Start/End/Get Sel Range) → graph shows only
  [Start, End], clipped to the path; no overlap → message instead of a graph. Settings `graph_start` / `graph_end`.
- v01.07 (2026-11-20): stale plugin from an older tool version caused "no attribute 'junMotionPathDirty'" → ensure_plugin
  compares PLUGIN_VERSION (now "1.5", asked via command junMotionPathVersion) and reloads, see [[maya-loaded-plugin-stays-stale]]. **Bump PLUGIN_VERSION on any plugin edit.**
- v01.08 (2026-11-20): Acceleration graph smoothing = brush `Smooth Acceleration` (retime.AccelSmoother: pull toward a time-axis
  Gaussian average, no Taubin push-back; session MODE_ACCEL, refit tolerance x0.2 because position error's 2nd difference is accel
  noise). Auto-picked when Show = Acceleration. Lesson: Smooth Speed can *raise* acceleration at sharp corners (0.057 -> 0.197).
- Manipulator + falloff sub-plan (docs/plans/A00630_MotionPathEditor_manipulator_falloff_plan.md, 2026-11-20). User's requests:
  move/rotate gizmo for selected path points, `b`+drag falloff with weight colors, Edit Path button on Speed tab with live graph,
  graph [a,b] colors + Smooth Range = position smoothing. Decisions (user accepted): rotate = point positions around pivot (not rotate keys),
  falloff distance = frames along the path, own-drawn gizmo, preview while dragging / write on release.
  G0: deform = existing StrokeSession with target points (no new write code). GUI: `b` blocked via app event filter, mesh(kLineStrip) not x-ray
  ([[maya-vp2-xray-and-hotkey-filter]]). **v01.09 = G1** (frame-point selection, falloff UI/colors, b tap/drag; plugin 1.6). Dragging frame
  points / with falloff still only logs "next update" → **next = G2** (MODE_DEFORM + set_state, route in edit_context._press), then G3 gizmo, G4 Speed tab.
- v01.10 = G2: frame-point / falloff drag = StrokeSession MODE_DEFORM (preview while dragging, refit on release, one undo for many paths);
  keys only + falloff off = old DragSession. Anchor = press-pixel ray ∩ drag plane (else a still click wrote keys). Lines drawn in screen 2D
  (x-ray only works for points) — plugin 1.7. User GUI-confirmed (v01.09): points visible, radius text, softSelect untouched.
- v01.11 = G3 gizmo (core/gizmo.py shared by plugin draw + context pick; centre square follows "Drag in" because pressing a selected
  point always hits the centre; centre picked before axes; W/E eaten by the key filter). refit CurveSnap.evaluate vectorized
  (6,000-key curve release 986 -> 240 ms). User GUI-confirmed v01.10 ("잘 된다").
- v01.12 = G4: Speed tab Edit Path (same context, buttons synced by main_window._set_edit_buttons), graph live came for free
  (graph already reads manager.preview), falloff band in graph, Frames > Falloff, Smooth Range with a selection = weighted position
  smoothing P0 + w(S-P0). Gizmo 1.5x thicker (user). User GUI OK for v01.10, v01.11. v01.08-v01.11 pushed 2026-11-20 (f66468f8).
- v01.13: Path tab `Drag in` row hidden by user request (code kept, main_window.SHOW_DRAG_IN; plane forced to View while hidden).
- v01.14: gizmo hover = thicker part; the app event filter watches MouseMove without buttons (not eaten) and maps QCursor to the active M3dView (port/widget scale). Plugin 2.0.
- v01.15: user moved the whole Edit group (Edit Path, Refresh, Manipulator, Falloff, selection) to the bottom of the Speed tab; Speed tab's top Edit Path (v01.12) hidden. Path tab = Range / Layer / Display.
- Next: Maya GUI check of v01.12; later candidates: arc-length falloff, pivot options, numeric input, scale manipulator.

- 2026-11-30 live upstream plan `docs/plans/A00630_MotionPathEditor_live_upstream_plan.md` (**v01.16 G1 pushed; user GUI: follows edits, NOT after Ctrl+Z (Refresh fixes), keys update only on release. v01.17 undo fix (defer idle twice + dgdirty changed curves + re-bake current frame check), v01.18 G2 chain split done headless; user GUI: v01.17 undo OK for spear_xx_ctl, user CORRECTED: arm ctl (CH_r_LowerArm/UpperArm) edits DO follow in GUI, only Ctrl+Z does not restore. Pattern: undo works when the path is recomposed from curves (chain, no bake) and fails when it needs a time-context bake right after undo (v01.16 spear, arm) -> GUI time-context bake after undo returns stale values; v01.17 dgdirty/defer insufficient and its safety check used the same stale bake. Plan §10 U0 GUI probe (context vs normal vs time-move, delayed re-reads) then U1 fix (delay / dgdirty -a / time-move bake). User also proposed View-only mode -> plan §9 (V0 GUI log diagnosis, V1 view mode, V2 worldMatrix dirty callback + 3-frame probe, V3 progressive bake, V4 live during drag); view mode alone does not cut DG cost - it widens detection and lets the current-frame point follow live; v01.19 U0 = Debug > Undo probe (log) built (core/undo_probe.py: tool/ctx/time-move/normal at idle,+100,+500,+700ms dgdirty -a); U0b log CONFIRMED: right after undo (EM parallel, cached playback off) the FIRST MDGContext read returns the pre-undo value while getAttr -time at the same moment is correct; after a getAttr/time-move the context is fine again; waiting/dgdirty -a did not help. v01.21 (getAttr -time) FAILED in GUI - corrected reading: method does not matter; re-reading the time that was evaluated last returns the pre-undo value, evaluating ANY other time first fixes it (undo does not clear Maya's last-time evaluation value; edits do). v01.22: prime = evaluate the plugs once at min(times)-1 before baking after undo/redo (and before the safety check); bake back to MDGContext. **v01.22 GUI CONFIRMED 2026-11-30: Ctrl+Z restores the path (tool-move ~1e-12 right after undo)** - see [[maya-time-context-traps]] 8. v01.16-22 pushed (ae8b136b). v01.23 V1 view mode done headless: PathCache.view/t_baked/is_view/editable gates; FOUND driven-translate targets were drawn with a constant translate (pointConstraint 6.42 off) -> translate baked in the same context loop + its inputs walked; chain + driven translate needs translate rebake on chain edits (constraint compensates via parentInverseMatrix). Mode row under Paths (View/Edit/New paths: View), italic marks deferred with QTimer.singleShot(0) (TSL rowsInserted fires before UUID data). v01.23-24 pushed (5fb61837; v01.24 = new paths View by default in the window only, View/Edit pin toggles). v01.25 V2: dirty callbacks on target + ALL DAG ancestors (an ancestor's static setAttr does NOT fire the child's dirty callback), check_live = live rotatePivot(kWorld) vs path point -> 3 far frames baked via target parentMatrix directly (chain constants go stale) -> permanent rebake / pose (View current dot only); batch mode only flags (dirty callbacks run mid-propagation). user GUI OK 2026-11-30 (permanent/pose judged right, drag weight acceptable); v01.25 pushed (b9e83a41). v01.26 V3 progressive: queue (>6 rows -> 3 nearest now, rest idle 30ms slices nearest first, grey stale lines via fall_lines), full rebakes via make_shadow + swap, finish_queue before any edit, queue-pending paths skip check_live/undo check; window-only (manager.progressive). Real scene blocking 0.31 -> 0.037 s. user GUI OK. v01.27 V4: check_live(curve_pass) = refresh_all(None) first so graph-editor drags (no animCurveEdited until release) follow; skipped on time-only ticks / right after a notice; compare-all must skip chain curves (node-level walk puts a chain control's TRS curves into boundary upstream when the control has constraint-weight attrs). Real scene drag idle: spear 0.015 s, arm 0.072 s. GUI check pending. §9 V1-V4 done; remaining: L3 constraint math - resume from plan §7 progress table; commits tagged [G?-n]**): path ignores edits of ANCESTOR controllers because PM is baked once and refresh re-evaluates own curves only. Full rebake = Maya motion trail speed (Vivian knifEnd_loc 74f: both 0.80 s, cost = character wrist behind a parentConstraint). Plan L1 dirty-frame partial rebake, **L2 chain split** (keyed ancestors composed from curves x baked boundary worldMatrix: prototype 1 ms, err 0.0), L3 optional constraint math. `MItDependencyGraph` from parentMatrix finds 0 curves (DAG-implicit) - walk DAG parents manually. MFnTransform.rotationOrder() is 1-based vs MEulerRotation 0-based.
  v01.17/18 lessons: undo tests must queue evalDeferred (GUI order) - mayapy runs it during the undo itself; current-frame sanity check must use a time-context bake, not the normal context (unkeyed tweaks = false alarms); chain curves must be filtered before fingerprint compare (chain nodes are in the upstream node set for new-curve detection); joint parented under non-uniform-scaled group gets a Maya-inserted transform.
  v01.16 traps: animLayer node takes every member channel via dagSetMembers → skip message / dagSetMembers / dnSetMembers / blendNodes when walking (else other layer members become upstream); API 2.0 MFnAnimCurve has no unitlessInput (input(i) returns float for driven keys).

Related: [[maya-time-context-traps]] · [[wip-a00380-quad-patch]] · [[mayapy-headless-verify]] · [[feedback-sliders-use-shared-style]]

- **v01.28 (2026-12-01)**: path `Range` group moved out of the Path tab to the root layout (below the mode row, above the tabs) so it shows on Path and Speed tabs (user request). Speed tab keeps its own graph range. test_ui 58/58.
- **Mesh ghost plan (2026-12-01, not implemented)**: `docs/plans/A00630_MotionPathEditor_mesh_ghost_plan.md` — onion-skin ghosts
  (before/after N, step), Show: Paths+Ghosts / Paths only / Ghosts only (outside tabs), Shaded / Wireframe (template gray), face
  subset per mesh via `GhostMeshList` (TSL subclass; shared TSL flattens components = one row per face). Code name `mesh_ghost`
  because `DATA[key]["ghost"]` is already the Speed-smooth preview path. Pre-measured: MDGContext outMesh + worldMatrix = truth
  (err 0), 3.2 ms/frame @ 3,660 verts; `displayRGBColor("template")` is None in mayapy (check in GUI).
- **v01.29 (2026-12-01) mesh ghost implemented** (plan §10): user decided paths and ghosts must be **independent** (no cross
  calls, neither slows the other) → own `core/mesh_ghost.py` (MeshGhostManager, cache, idle 30 ms budget) + own
  `core/ghost_watcher.py` (curve edit, Undo/Redo + prime, `DragRelease`, timeChanged, `playingBack` condition = GUI only, save);
  path code never calls ghost. `PathManager.clear()` used `draw_nodes.delete_all()` which also killed the ghost node →
  `delete_all(keep=(GHOST_KEY,))`. Face subset: `GhostMeshList` overrides shared TSL `_maya_selection/_on_select/_on_add`
  and hands picks via `on_picked` callback (Add of an existing mesh adds no row → no model signal). mayapy tests 41 + 18 pass;
  **GUI check OK 2026-12-01** (user: all fine - transparency, template gray, depth, scrub, undo, subset).
  Test-scene trap: `skinCluster(j0, mesh, tsb=True)` binds ONLY j0.
- **v01.30 (2026-12-01)**: Paths list height changed per tab (194 / 240 / 210 px) because tabFit resizes the window per tab
  (capped by the screen) and the list had layout stretch 1 → list vertical policy Fixed + stretch 0. **Offscreen did not
  reproduce at first: the default offscreen screen is small, every tab was squeezed to its minimum** — simulate screens by
  overriding `win.tab_fit._max_height` (tests/test_tab_heights.py).
- **v01.31 (2026-12-02)**: user report (Maya 2023 · Win10 · Parallel, Vivian scene) - ghosts vanished and came back after every
  camera tumble/track, viewport slow. **`DragRelease` also fires on viewport camera moves** (inferred from symptom; GUI log not yet
  taken) → ghost cache dropped → re-bake ~200 ms/frame x 6 + payload 0.4 s (~1.6 s blocked per release). Fix: `pose_changed()`
  compares current-frame mesh points (normal context, already evaluated, 20-40 ms on that scene) with a baseline recorded after a
  full bake and after time change (idle) → camera release skips; un-keyed controller moves still re-bake. `MeshItem.stale` keeps
  dropped cache drawn until each frame is re-baked (tests count `it.cache` = baked only, stale is separate).
  Remaining cost not fixed: draw override is isAlwaysDirty and re-sends ~300k triangles from Python every refresh (GPU buffers
  via geometry/subscene override would fix it, big change). tests/test_ghost_camera_release.py 12.
- **v01.32 (2026-12-02)**: Paths list row lock (user request) = `app/ui/path_list.py` PathList (shared TSL subclass, shared widget
  untouched): checkable box + drawn padlock icon; locked rows keep their row index on Set Selected / Add / Del / Up / Down,
  unlocked rows fill the gaps (`place()`), Up/Down skip locked rows (`move_free()` on the unlocked sequence), multi-check via
  shared checkList. Overrides private TSL methods (_on_select/_on_del/_on_up/_on_down/_fill_list/_set_records/_add_item) -
  tests/test_path_lock.py 27 guards it. Offscreen grab draws no text (fonts) but shows box + lock. GUI check pending.
- **v01.33 (2026-12-07)**: Paths 리스트 눈 아이콘 (user request) - PathList icon cell = [eye | lock] (28x14 pixmap), eye click caught by a
  viewport event filter (press + dblclick eaten, selection untouched; on a selected row = all selected), title-row `Show All` (tristate shown
  only when partial). Hidden set = UUIDs in PathList._hidden → signal visibilityChanged(uuids, shown) → `PathManager.hidden_keys`
  (redraw empty payload, pickable / pickable_frames skip, selection dropped, gizmo/HUD owner = shown_caches()[0]). Caches keep baking.
  Trap: `itemDelegate().initStyleOption` leaves decorationSize (-2,-1) → SE_ItemViewItemDecoration empty; set decorationSize + position yourself.
  tests/test_path_eye.py 28 (real QMouseEvent to viewport). GUI check pending.
