---
name: maya-time-context-traps
description: Maya traps found 2026-11-19 - getAttr -time worldMatrix can return stale values after the node's own curve changes; currentTime(update=False)+plug read is stale; doNotWrite nodes still write the plugin requires line; scripted cmds.currentTime adds an undo entry per call; after undo the last-evaluated time re-reads stale (prime another time first)
metadata:
  type: reference
---

Measured in mayapy 2024 while building [[wip-a00630-motion-path]]:

1. **`cmds.getAttr(node + ".worldMatrix[0]", time=t)` can be stale.** Once evaluated at time t, editing the node's *own*
   translate curve (or undoing it) still returns the old matrix; `cmds.dgdirty(allPlugs=True)` does not clear it.
   `getAttr -time` of the translate plug itself was fresh. → For a trustworthy reference value, step time and read
   `xform -q -ws -rp` (turn undo off while stepping so tests' undo order is untouched).
2. **`cmds.currentTime(t, update=False)` + `plug.asMObject()` returns stale upstream values** (off by 20 units in a
   constrained hierarchy) although it is ~20x faster. Use `om.MDGContext(MTime(t)).makeCurrent()` (restore the previous
   context in `finally`); API 2.0 has no `MDGContextGuard`, and `asMObject(ctx)` is deprecated.
3. **Any node of a plugin type in the scene makes the saved file `requires` that plugin**, even with
   `setDoNotWrite(True)` and `pluginInfo -edit -writeRequires false`. Delete such helper nodes in a `kBeforeSave`
   callback and recreate them in `kAfterSave`.
4. Rotate pivot world position = `(rotatePivot + rotatePivotTranslate + translate) · parentMatrix` — not
   `rotatePivot · worldMatrix` (wrong once scale ≠ 1).

5. **Anim layer blend:** each layer adds `animBlendNodeAdditiveDL`; `output = weightA*inputA + weightB*inputB`
   (additive 1 / w, override 1-w / w, mute 1 / 0). `setKeyframe -animLayer` *without* value keeps the final value per key
   (on override layers that bends a curve that should be constant).
6. **Undo of a newly created layer curve leaves stale evaluation** downstream of the blend chain (even when stepping time);
   data is correct. `cmds.dgdirty(target + blend nodes)` fixes it; a marker MPxCommand first in the undo chunk does it on undo.
7. **Scripted `cmds.currentTime(t)` puts one undo entry in the queue per call** (measured 2026-11-20: two calls = two
   nameless entries, `cmds.undo()` moves time back; the Time Slider drag does not). A scrub that calls it on every mouse
   move buries the user's last real edit — Ctrl+Z then only steps time back (A00630 v01.05 bug). For UI scrubbing use
   `oma.MAnimControl.setCurrentTime(om.MTime(f, om.MTime.uiUnit()))`: no undo entry, still fires `timeChanged` and evaluates.
   Skip the call when the frame is unchanged.
8. **After undo, re-reading the time that was evaluated last returns the PRE-UNDO value** (GUI Maya 2024, EM parallel, cached playback off;
   confirmed 2026-11-30 with A00630 Undo probe). Method does not matter — `MDGContext` and `getAttr -time` both stale; waiting 700 ms and
   `dgdirty -allPlugs` on every upstream node do not help. **Evaluating any other time once first fixes it.** Key edits clear it, undo does not.
   Bit hard when the undo changes one frame only (keys on every frame): the tool re-reads exactly the time it read during the edit.
   Fix = prime: evaluate the same plugs once at a time not being baked, then bake. **Not reproducible in mayapy** — diagnose in GUI with
   independent truth (go to another frame, then to f) and log the read ORDER (an early wrong conclusion came from probe read order).

Related: [[mayapy-headless-verify]] · [[parentmatrix-includes-offsetparentmatrix]]
