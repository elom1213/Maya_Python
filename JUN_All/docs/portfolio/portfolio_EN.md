---
title: Portfolio — Work Summary (2026-05-06 ~ 2026-10-12)
aliases: [Portfolio EN]
tags: [portfolio, technical-artist, pipeline, unreal, metahuman]
updated: 2026-12-07
---

# Technical Artist / Pipeline TD — Work Summary (EN)

> **Author**: Ji Hun Park (Junny)
> **Period**: 2026-05-06 – 2026-12-07 (~30 weeks)
> **Scope**: Autodesk Maya tool development · Unreal Engine bridging · MetaHuman facial · pipeline infrastructure
> **Volume**: 50+ in-house tools (64 tool folders) · one shared framework powering all of them · 299 commits counted through 2026-07-15
> **Stack**: Python 3, `maya.cmds` / OpenMaya, PySide2 & PySide6 (Qt), PyInstaller, Unreal Engine (Control Rig / KawaiiPhysics / RBF Pose Driver), Houdini Alembic caches

---

## 0. One-liner / Three-liner (for the top of a résumé)

**One line**
> Technical Artist building the rigging & facial pipeline that connects Maya, Unreal Engine and MetaHuman — 40+ in-house tools and the shared framework behind them, built over 14 weeks.

**Three lines**
> - I focus on **removing artist repetition with tooling**: hundreds of manual passes (per-pose corrective matching, per-bone physics setup) collapsed into a single button.
> - I automate the **Maya → Unreal bridge** by generating engine node text: rig data from Maya (joints, constraints, object arrays) becomes Control Rig / KawaiiPhysics nodes you literally **paste into the graph with Ctrl+V**. Chained together, these converters carried a **Maya splineIK rig into Unreal and drove it with runtime physics** (see 2-4).
> - I build tools as a **pipeline, not as one-offs**: shared widgets, theming, path management, undo, drag-&-drop shelf install and a release builder — so a new tool ships in half a day.
> - I **author rig behaviour as tunable math functions**: chain twist and deformation shaped by linear/sigmoid functions (beating the splineIK up-vector limit; art-directable and live-tunable vs. matrix constraints) to build **tentacle and snake** rigs that **import into Unreal and animate exactly as intended**.

---

## 1. MetaHuman rig — Facial · Body RBF · Correctives

### 1-1. Per-joint garment wrinkle correctives via Unreal's Pose Driver (PoseWrangler)
`A00280_correctiveFromCache`

- **Problem**: Authoring cloth-wrinkle correctives for each joint (shoulder, elbow, knee…) meant hand-matching the garment to a Houdini cloth-sim cache in the Shape Editor, once per RBF pose — a **(poses × joints)** grind.
- **What I built**: A tool that reads the **Alembic cloth cache** from Houdini, snapshots the cached shape at each RBF pose frame, drives the rig to that pose, and computes the **pre-skin (bind-space) delta** through PoseWrangler's `invertShape` path — producing the corrective target and **auto-wiring it to the RBF solver output**.
- **Result**: The per-pose manual match became a **one-click batch**. It ships with left/right mirroring, a "skip if max delta < threshold" no-wrinkle filter, skip/overwrite policy for existing targets, and pose→frame step mapping; the whole run is a single undo.
- **Keywords**: MetaHuman, PoseWrangler / RBF Pose Driver, corrective blendshape, `invertShape`, Alembic, Houdini cloth sim

### 1-2. MetaHuman facial RBF connection automation
`A00090_ConnectionBuilder`

- Automates the **RBF solver → driver node → blendshape** attribute wiring of a MetaHuman facial rig, driven by **JSON rule files**.
- Supports **1→n and n→n batch connection** from source/target lists, routing through intermediate nodes (`WRK_intermediate`), plus `validate` and `disconnect` passes.
- It also **batch-creates the blendshape corrective targets** named by the rule's mapping. Those names are *pose* names — identical for every garment — while Maya node names must be **unique in the scene**. So each target mesh is created as `<mesh>_<pose>` and only the blendshape's **weight alias** is renamed back to the pose name: one rule set applies to any number of garments while the address the wiring uses (`<blendShape>.<pose>`) stays the same (aliases are per-node, so every blendshape can carry the same one).
- Hundreds of hand-made attribute connections became **reproducible and verifiable** data.

### 1-3. MetaHuman facial data utilities
`A00100_jsonEditor_MH`, `A00200_CSV_tool`, `A00320_ARKitCurveTool`

- **jsonEditor_MH** — sorts/edits MetaHuman facial definition JSON; keeps RBF solver settings (interpolation, normalization) as data.
- **CSV_tool** — imports ARKit facial capture CSV into Maya as animation curves.
- **ARKitCurveTool** — reverse-engineered Unreal's `Add ARKit Curves to Skeleton` and reproduced the same result on the Maya side (code + guide).

### 1-4. Facial control authoring — blendShape targets → controller attributes
`A00145_RigConnect` (Attribute tab)

- A blendShape's targets are not plain attributes — they live as **aliases on a `weight[]` multi**, so the usual attribute listing only surfaces the first one. I read them straight from `aliasAttr`, so **selecting a blendShape lists every target by name** in both the Attribute and Connect tabs.
- Chosen targets are **copied onto a controller as named, keyable float attributes** (optional prefix/suffix, type/range/default preserved); the Connect tab then wires **controller → blendShape target**.
- Turns "expose these dozens of face shapes as rig controls" into a pick-and-copy step instead of hand-adding attributes and connections one at a time — the everyday grind of building a facial control rig.
- Every attribute the tool creates is now **guaranteed to show up in the channel box**. Maya has three display states for a user attribute (`keyable`, `keyable off + channelBox`, and **neither — invisible**), and `addAttr` defaults to the third, so an attribute could reach the animator as "I made it, but it isn't there". What settles it is that **a referenced attribute's display state cannot be changed at all** (`setAttr ... is from a referenced file`) — there is no fix on the animation side, so it has to be right the moment the attribute is created; attributes already made hidden get a repair button to run in the rig scene.

### 1-5. Generalizing the MetaHuman skeleton + Unreal RBF setup to non-MetaHuman avatars
`A00270_skinMigrate`, `A00130_ControlRig`, `A00060_jointTool_V03`, `A00145_RigConnect`, `A00090_ConnectionBuilder`

- **Goal**: take the rig approach proven on MetaHuman — its **bone structure** and the **Unreal RBF (PoseWrangler) pose-driver** setup — and stand it up on **other avatars, both realistic and cartoon-style**, all the way into Unreal.
- Because these scripts are **selection- and JSON-rule-driven rather than hardcoded to MetaHuman**, the same pipeline retargets to an arbitrary character:
  - **Skeleton onto the custom mesh** — build and orient the joint structure (`A00060_jointTool_V03`, region-matched with `A00130_ControlRig`) and transfer skin across differing topology with **bone remapping** (`A00270_skinMigrate`).
  - **Rig plumbing** — match / constrain / attribute-copy / connect-closest / connection-transfer (re-wire a node's connections onto another node with the same attributes) to align the new rig to the reference (`A00145_RigConnect`).
  - **Body / joint RBF** — wire the **RBF solver → driver → corrective** attributes from source/target lists through JSON rules (`A00090_ConnectionBuilder`); its shipped rules are **body-limb** correctives (`WRK_thigh / calf / lowerarm_l/r`), i.e. the same RBF wiring **reused well beyond MetaHuman faces**. Rule sets live in **versioned folders** (`rules/v001`, `v002`, …) picked from the UI, so a changed pose set never overwrites the old rules — versions run side by side per project. A version folder now also takes the **file Maya's Pose Wrangler exports, unchanged**: editing poses used to mean hand-rewriting one rule file per solver, and a folder holding that single export is split into one rule per solver instead — recognized by its **contents, not its filename**, so both shapes can sit in one folder. Exactly one name cannot be taken at face value: Pose Wrangler always calls the neutral pose plain `default`, which would funnel **every solver into the same attribute** on the shared intermediate node, so that entry alone is restored to `<driver>_default` — the handwritten rules' convention, and verified line by line to reproduce them for all eight solvers.
  - **Into Unreal** — author the RBF pose-driver in engine with **PoseWrangler**, so the pose-driven deformation runs live on the target skeleton in-engine.
- **Result**: MetaHuman-grade **pose-driven deformation (RBF)** became **repeatable on non-MetaHuman realistic and cartoon avatars**, without writing an engine plugin or hand-rebuilding each RBF setup per character.
- **Keywords**: RBF Pose Driver, PoseWrangler, skeleton retarget, cross-topology skin transfer, Control Rig, avatar-agnostic rig pipeline, Maya → Unreal

### 1-6. Patching Epic's PoseWrangler (PoseDriverConnect) plugin source — importing RBF presets onto partial skeletons
`PoseDriverConnect / epic_pose_wrangler` (fork of Epic Games' official Maya plugin)

> This is the **prerequisite that actually made 1-5 possible**. I read the Python source of Unreal's
> official plugin and patched its serializer so RBF presets can be reused on non-MetaHuman avatars.

- **Problem**: Importing an RBF Pose Driver preset (JSON) authored on MetaHuman into **another character's scene
  failed outright**. The cause sat in the delta-mode (`serializer_params.delta = true`) deserialization path:
  `serializer_v1_2_0.Serializer.deserialize` **assumes every `driven_transforms` entry in the JSON exists in the
  scene** (knee-back, thigh/calf twist correctives — i.e. **helper joints**), collects their current local
  matrices, and then dereferences `current_driven_transforms[name]` unconditionally while un-deltaing each pose.
  So a **custom skeleton missing even one helper joint** aborted the whole import — the preset could not be
  applied even partially. It only worked on scenes carrying the full stock MetaHuman skeleton.
- **What I did** — a **minimally invasive, three-part patch** that leaves the original behaviour intact:
  1. **Filter non-existent driven transforms** — `driven_transforms` is filtered through `cmds.objExists` as the
     solver data is read, keeping **only joints actually present in the scene**. This removes the exception raised
     while gathering rest-pose matrices (`utils.get_local_matrix_without_joint_orient`).
  2. **Guard the delta-restore loop** — the per-pose loop that rebuilds absolute matrices as `delta × rest` now
     skips driven transforms absent from the scene, preventing the `KeyError`.
  3. **Skip empty solvers** — solvers whose driven list filters down to **zero** are flagged and skipped at the
     `RBFNode.create_from_data` step, logging which solver was ignored — so **hollow RBF solver nodes with nothing
     to drive never pollute the scene**.
- **Housekeeping**: tagged the window title with `[JUN]` so the custom build is obvious at a glance, added a
  two-line launch snippet for the shelf, and committed a real lower-body preset (`calf_l_UERBFSolver` — five
  knee/twist corrective driven joints) as a **regression-check sample JSON**. The vendor drop is the first commit
  and my edits are tracked in git, so **my patch can be re-applied selectively when the engine plugin updates**.
- **Result**: RBF setups proven on MetaHuman now **import directly onto non-MetaHuman avatars with a different
  helper-joint layout**, rebuilding solvers **only for the joints that exist**. No more hand-trimming presets or
  re-authoring RBF per character.
- **Why it matters**: even a third-party (engine vendor) plugin can be adapted to the pipeline once you read the
  source and understand the **matrix math behind its delta-serialized pose data** (rest-pose local matrix × pose
  delta). Instead of treating it as a black box and working around it, I **located the exact failure point and
  changed the minimum**.
- **Keywords**: PoseWrangler / PoseDriverConnect, RBF Pose Driver, delta serializer, `cmds.objExists` guard,
  MMatrix delta restore, third-party plugin fork & patch management, MetaHuman → custom avatar

### 1-7. Speech → JALI lip-sync pipeline — multilingual dialogue from audio to a Maya rig (VisemeNet fork · MFA transcript correction · local STT · Maya tools)

- **Problem**: live-service games dub the same lines into many languages; keying faces per line and per language does
  not scale (Cyberpunk 2077 used JALI's procedural approach for 10 languages). The research model **VisemeNet**
  (SIGGRAPH 2018, audio → JALI visemes) is public, but it is 2018 TF1 code, and its rig script hard-codes paths and
  assumes 25 fps.
- **Stage 1 — audio only (`JUN_JALI` fork, three pieces)**: ① a double-click installer (`setup_env.bat`: Python discovery,
  virtual env, self test; on a PC that only has Python 3.14 it downloads a folder-private 3.11 — added after a Windows 10
  report) ② a standalone **converter** (WAV list → preflight with 13 rules such as 44.1 kHz / 16-bit → if any file fails,
  nothing is converted and the reason is logged; progress popup) ③ a Maya shelf tool **`A00540_JaliLipSync`** (pick TXT +
  WAV, key the JALI rig sampled at the scene fps, json mappings, one undo). On the JALI rig (the paper's public
  `angela_JALI.ma`) I **measured the jaw / muscle-channel / tongue change of every viseme** and built an ARKit 52 mapping
  (JALI Jaw axis = `jawOpen`, Lip axis = `mouth*`, MBP = `mouthClose` + `jawOpen`).
- **Found (two hidden properties of the original model)**: ① the graph hard-codes dropout 0.5 as a **constant** in seven
  `net2` LSTMs, so **inference was random** (same audio twice → max difference 0.64; the author's reference output is one
  such sample) → a **deterministic mode** that only rewrites that constant to 1.0 when loading the frozen graph (original
  code untouched) is the default. ② the output is **0.32 s shorter** than the audio — I traced `net2`'s 64-row window and
  32-row padding to a row-count formula (matches both test files) and confirmed the start is aligned, so sound and mouth
  stay in sync in Maya.
- **★ Stage 2 — lips that audio alone leaves open, corrected from the transcript (converter `Correct` mode, v01.01–01.05)**:
  with audio only, the lips **did not close on p · b · m**. The same line's transcript is aligned to the audio with the
  **Montreal Forced Aligner (MFA)** to get a start / end time per phoneme (MFA's 10 ms grid meshes directly with the
  model's 100 fps rows), and only those spans are corrected — a **guaranteed minimum** for the phoneme's viseme (0.6, lip
  visemes MBP · FV 0.8), other visemes in the span ×0.5, silence ×0.2, a 30 ms ramp at boundaries; words that fail both the
  dictionary and G2P, and neutral phonemes, keep the model's values; the Jaw / Lip axes are left alone. Phoneme → viseme is
  **one IPA-based mapping json** shared by English, Korean and Japanese (it covers all 92 / 104 / 84 phonemes of the three
  dictionaries). Install is a double-click `setup_mfa.bat` plus a **lock file** (a reinstall in a second folder reproduced
  all 230 packages identically). Measured: of 21 lip phonemes in the English sample, the rig control reaching 8+ (0–10)
  went **10 → 21** (mean 5.4 → 8.4). To see how a commercial tool solves it I **read AdvancedSkeleton's MEL source**: its Auto
  lipsync is MFA 1.1 and Audio2Face is a retarget of NVIDIA output, so I kept the same structure.
  - **The converter flags files whose transcript is wrong**: if the default beam finds no alignment path
    (`NoAlignmentsError`) it **re-runs only that file with a wide beam** and still warns when it passes — beam is a pruning
    width, so widening never makes an alignment worse; **needing it at all is the signal of a transcript mismatch**. It also
    reports any **phoneme longer than 0.5 s** with its timestamp (spoken phonemes stay under 0.3 s; a long one is a
    neighbour forced to cover speech the transcript lacks — measured: 33 s of English with 6 s not in the transcript → one
    vowel 2.3 s). Japanese transcripts fail MFA if they contain spaces or line breaks, so the converter strips them.
- **★ Stage 3 — no hand-typed transcripts either: a local speech → transcript converter (STT Converter v01.00)**: the
  transcript that Correct mode needs, until now typed by hand, comes from **faster-whisper `large-v3-turbo`** (CTranslate2,
  fully offline). Korean / Japanese / English, `Device` Auto / CUDA / CPU fallback, a separate `.venv_stt` (both
  installers share the Python 3.11 bootstrap), and the user's constraints — Windows 10, a **Ryzen 9 3900X + RTX A2000
  12 GB** reference PC, and **PCs that only have Python 3.14** — were design inputs. The hard part is not the STT but
  **normalization**: the MFA dictionary only knows words spelled as pronounced, so numbers become numerals — Korean picks
  **native vs Sino-Korean by the following counter** (`1등` → `일등`, `3개` → `세개`, `10시` → `열시`), Japanese uses kanji
  numerals, English handles years, ordinals, %, $ and clock times. Tokens it cannot decide (Latin acronyms, romanized
  words) are **left as warnings = candidates for the user dictionary** (which also fixes proper nouns the model hears
  differently). A headless `cli.py` (exit codes 0 / 1 / 2) is the form the batch pipeline of the next stage calls.
  - **Measured**: GPU (RTX 5070) 35.9 s of Korean → 0.9 s, CPU int8 → 6.8 s, and **the text is identical character for
    character** (CPU is only slower). Character error rate against hand transcripts: English **0.33 %**, Korean **6.59 %**
    (all from one proper noun → 0 with the dictionary), Japanese 11.05 % (orthographic variants such as `わたし`/`私`, same
    pronunciation). On clips under 10 s the VAD cut the first word (72 % CER) → **VAD auto-off for short clips**. The dev PC
    hard-reset three times while CUDA was starting, so I worked behind a **force-CPU switch**; one reset hit mid-install
    and left 285 venv files **with their size but zero bytes**, which I documented with cause and recovery. 120 automated
    checks (normalization 65 · core 24 · UI 23 · real model 8). The reference-PC measurement is still pending.
- **Rig side — the place that receives the keys, built as a rig (`mayapy` build + verify scripts)**:
  ① **JALI slider controller rig**: 22 viewport sliders mapped 1:1 to angela's attributes + a 2D JaLi box, per-slider
  `output_min/max` (`remapValue`; I measured that it clamps its input, so no clamp node), `global_scale` (visemes only —
  Jaw / Lip are a ratio, not an intensity), and **three pairs of dummy I/O nodes** (external keys land on `DUMMY_IN_*` in
  one go; blendShapes pull from `DUMMY_OUT_*` in one go). At the user's request a **direct version** whose keys land on
  the controllers themselves plus a **bake** function that leaves them there, and a version where the same file also
  **outputs ARKit 52**, all as flags of one script (301 → 495 checks, run on the saved `.ma` reopened).
  ② **MetaHuman facial dummy asset**: measured Epic's ARKit mapping asset to build an ARKit 52 dummy → 68-controller
  network, then put **three JALI phoneme dummies** on top — a composed via-ARKit table, plus what ARKit cannot carry
  (**tongue, lip bite, jaw-proportional coarticulation**) mapped directly through four new axes. 25 cases × 252 channels
  verified, no cycles, hand control still free. Dummy names and 0–1 units match A00540's rule json, so **the same tool keys
  angela, the slider rig and the MetaHuman unchanged.**
  ③ **`A00540` v01.01–01.02**: a `nodes` **role table** in the mapping json frees the tool from the `CNT_PHONEMES` name and
  angela's units (Target Auto / Manual); **multiple clips** in table order in one scene — clip length comes from the **WAV**,
  not the txt (the model output is 0.32 s short), and since Maya's time slider shows only one sound node, a **merged WAV**
  bakes the playback order into a file (132 checks).
  ④ Around it: a `JALI 22 Viseme` connection rule (one json) in `A00145_RigConnect`, and a JaLi axis / strength in
  `A00550_PoseMapper` (the original JALI network has no intensity control).
- **Result**: **audio file → (auto transcript) → transcript-corrected visemes → Maya rig keys** is reachable with three
  install bats, two windows and one shelf tool (14.9 s of speech: ~4 s inference, 0.2 s keying). Everything is verified
  by headless automated checks (converter 42 · Maya tool 132 · STT 120 · rig 495 · MetaHuman dummy 25 × 252). **Visual
  confirmation** (do the lips really close naturally, tongue sign) and the reference-PC run remain, and the docs say so
  as "unverified". Comparing **Korean / Japanese** viseme quality on an English-trained model is also still open.
- **★ Batch pipeline — `A00560_JaliBatch` (standalone) · `A00570_JaliReview` (in-Maya)**: a converter output folder (N lines) →
  **one mayapy worker process** builds a **clip `.mb`** per line (controller referenced, keys baked, failed clips skipped and the
  rest continues, cancel at clip boundaries, stamp + manifest), and Validate checks all N at once (a renamed controller shows up
  as `failedEdits`). The review scene is avatar + clip references; the next line is just a **reference swap**. Before writing code
  I **measured Maya's reference edits in mayapy** and changed the design: key edits on referenced curves only reach the file via
  `saveReference`, and **swapping with unsaved edits makes Maya re-apply them with times rescaled to 24 fps** (frame 10 → 12.5
  in a 30 fps scene, a Maya bug) → swap only with zero pending edits (Save / Discard / Cancel). Pending edits are separated from
  the clip's own nested edits with `-onReferenceNode`, and connection edits between two references were confirmed to live on the
  destination (avatar) side, so they survive swaps. The start frame is never read from the file name. A00540's core and A00210's
  mayapy runner were promoted to the shared `Framework/jali` · `Framework/core` used by all three tools (95 + 57 automated checks).
- **Follow-up — `A00550_PoseMapper`**: tune phoneme → ARKit blendShape poses with sliders (solo preview, capture the result
  of any existing network), save them as json and **reconnect them to another avatar by name**. While tuning I measured why a
  `blendWeighted` input connected in the Node Editor misbehaves (its weight element does not exist, so it is hidden yet
  computed as 1.0, and a plain `getAttr` of it silently creates it) and added a tab that finds and fixes those.
- **Keywords**: VisemeNet, JALI (Jaw/Lip viseme field), audio-driven lip sync, TensorFlow frozen-graph patching, dropout at
  inference, Montreal Forced Aligner (forced alignment), IPA phoneme mapping, faster-whisper / CTranslate2 local STT, text
  normalization (numerals · kanji numerals), multilingual dubbing (EN · KO · JA), PySide standalone + QThread, ARKit 52
  mapping, MetaHuman facial, dummy hub-node rig, `remapValue`, Maya reference edits, fork · lock file · installer bats

### 1-8. MetaHuman `SwingTwistEvaluatorNode` without Epic's plugin — an exact rebuild from Maya's own quaternion nodes
`A00590_SwingTwistNative` · shared `Framework/core/maya_swing_twist.py`

- **Problem**: MetaHuman for Maya's body twist/swing rig depends on Epic's C++ plugin node (`SwingTwistEvaluatorNode`); without the plugin the scene will not evaluate the rig.
- **What I did**: Inspected the plugin's attributes through the API and matched them against UE RigLogic's `TwistSwingJointsEvaluator` source to pin down the math
  (X-axis twist extraction, shortest-path slerp, the asymmetric `fromEnd` rule), then built a tool that recreates the same network from Maya's bundled `quatNodes` only
  (eulerToQuat · quatNormalize · quatInvert · quatProd · quatSlerp · quatToEuler). It takes the same arguments as MetaHuman's `create_swing_twist_evaluator()`, so it drops into that slot, and the blends are edited from one holder node in the Channel Box.
- **Result**: In a golden test that runs the original plugin side by side (9,000 random poses plus singular inputs such as 180° about Y/Z) the outputs match **down to the Euler values, max 2e-13°** — not just the same rotation but the same Euler branch.
  The test also caught that my first assumption, "blend 1 = no effect", is wrong for the swing output (at 1 it cancels the twist only), and the docs were corrected.
- **Convert · Restore · Container (v01.01)**: existing plugin nodes in a scene are converted in place — the network is first built unconnected and compared with the original's outputs over random poses, and only then does the original get deleted (blend keys and driver connections are moved over *before* the delete, because an animCurve connected only to the deleted node dies with it).
  A Restore button rebuilds the original node for MetaHuman's DNA export, and each network can be wrapped in a black-boxed Maya container that publishes the original attribute names, so it again behaves like a single node.
- **Keywords**: MetaHuman, swing-twist decomposition, quaternion slerp, RigLogic, quatNodes, removing a plugin dependency, golden test (mayapy)

---

## 2. Unreal Engine node generators (Maya → UE bridge)

> Shared idea: Unreal graph nodes can be **copied and pasted as text**.
> So I read the rig data out of the Maya scene, **generate the Unreal node text, copy it to the clipboard, and Ctrl+V it into the UE graph** — dozens or hundreds of nodes appear at once, with correct values and layout. Three converters were built on this principle.

### 2-1. Maya joints → Unreal KawaiiPhysics converter
`A00080_KWI_creator` (V01 → V02 standalone → **V03 in-Maya**)

- Takes a list of **target root bones** selected in Maya and generates one **KawaiiPhysics AnimGraph node set** (base / settings / LOD) per bone via template substitution, including automatic node placement in the graph.
- **Constraints tab**: generates the contents of a KawaiiPhysics **Bone Constraints Data Asset** — filtering to bone pairs that actually exist in the scene, with zero-padded indices so it drops straight into the asset.
- **Evolution**: the generation core stayed untouched while the UI moved from a standalone Qt app to an in-Maya PySide tool, and the bone list moved from a source file to **live Maya selection**. A concrete payoff of the core/ui separation.
- **Result**: per-bone secondary-motion setup for hair, cloth and accessories became "hand it the bone list".

### 2-2. Maya constraints → Unreal Control Rig constraints converter
`A00260_ConstraintConverter`

- Reads the **constraints in the Maya scene** (type, targets, weights) and emits **Control Rig Parent / Position / Rotation Constraint node** text.
- Supports per-axis filtering (translate/rotate channels), collapsed node output, **automatic horizontal layout** (wrapping every 4 nodes) and **ExecutePin wiring between nodes (RigVMLink)** — so the pasted graph is runnable immediately.
- **Result**: constraint relationships validated in Maya no longer have to be rebuilt by hand in Unreal.

### 2-3. Maya objects → Unreal Control Rig Item Array converter
`A00350_ArrayCreator`

- Turns a list of Maya objects, in order, into an Unreal Control Rig **Item Array node (`TArray<FRigElementKey>`)** and copies it to the clipboard.
- Element type is selectable (Bone / Control / Null / Curve / Socket …) and the order is editable (Up / Down / **Reverse**). The Reverse action — for when you picked a chain tip-to-root — was implemented **in the shared list widget**, so every other tool inherits it.

### 2-4. 【Case study】 Porting a Maya splineIK setup into Unreal, driven by runtime physics
`A00350_ArrayCreator` + `A00260_ConstraintConverter` + `A00145_RigConnect`

> A real production case where the converters above were **chained into one pipeline** rather than used individually.
> The goal: take a splineIK rig authored in Maya and make it **come alive under physics in Unreal**.

- **Problem**: a joint chain **whose two end points must stay pinned at all times** had to swing in Unreal. Putting physics (KawaiiPhysics / Physics Asset) directly on the chain bones **releases those end points**, so the motion is wrong. On top of that, rebuilding the Maya splineIK behaviour by hand in-engine is expensive.
- **Approach — move what physics simulates from the chain onto the curve's control points**
  1. **In Maya**: built the joint chain and the **splineIK curve** that drives it, then created **one joint at each of the curve's control vertex positions** (**CV joints**). Physics then acts on **a handful of CV joints instead of the whole chain**, so **pinning the two end CVs structurally guarantees the pinned end points**.
  2. **Attaching the CV joints**: rather than eyeballing what each CV should follow, I constrained them using **`A00145_RigConnect`'s Skin Weight to Constraint** — **deriving the attachment targets and weights straight from the skin weights**, so each CV rides the bones the mesh actually follows.
  3. **Into Unreal — data transfer**: **`A00350_ArrayCreator`** emitted the joint chain and the CV joint list as **Control Rig Item Array node text** (the ordered bone arrays the splineIK node needs), and **`A00260_ConstraintConverter`** converted the **constraints on the CV joints into Control Rig constraint nodes**. Nothing validated in Maya had to be re-wired by hand in-engine.
  4. **In Unreal — driving it**: **KawaiiPhysics / a Physics Asset** makes the CV joints swing, and a **splineIK setup in Control Rig** makes the **joint chain bend to follow those CV joints**.
- **Result**: the splineIK behaviour authored in Maya **runs as live physics in Unreal while both ends stay pinned**. It is **in-engine simulation, not baked animation**, so it reacts to any motion.
- **Why it matters**: three self-built tools (**item array generation · constraint conversion · skin-weight-to-constraint**) combined to complete the path from **Maya rig data → Unreal Control Rig + physics** with **no manual rebuild**.

```
[Maya]                                       [Unreal]
 joint chain ─┐                               joint chain (same skeleton)
              │ splineIK                          ▲  splineIK (Control Rig)
 splineIK crv ┘                                   │
      │ control vertex positions                 CV joints
      ▼                                           ▲  KawaiiPhysics / Physics Asset
  CV joints ── A00145 Skin Weight to Constraint ──┤   (end CVs pinned → ends stay fixed)
      │                                           │
      └── A00350 Item Array ──────────────────────┤  ← chain / CV bone array text
      └── A00260 Constraint Converter ────────────┘  ← constraint-relationship node text
```

- **Keywords**: splineIK, Control Rig, KawaiiPhysics, Physics Asset, runtime secondary motion, both-ends-pinned chain, skin-weight-driven attachment, Maya → Unreal rig data conversion

---

## 3. Rigging automation (character rig · skinning · shapes)

### 3-1. Function-driven twist & deform rig asset — built with `A00170_driverTool`

Not just the tool — I stood up real rig assets with it, such as **tentacle and snake** rigs.

- **Idea — shaping a driver like signal processing**: a hierarchy of **driver nulls whose Translate / Rotate / Scale attributes are shaped by a chosen math function, as if processing a signal**. The drivers feed a joint chain, so the chain's deformation is expressed **per-function and additively (layered)**. The Stretch tab builds the linear/sigmoid function as a driven network and lays its output **additively on top of the original value**, so several functions can be **stacked on one chain** to compose complex behaviour.
- **Chain twist — beating the splineIK limit**: the function specifies **how much twist is distributed from the root to the tip** of the chain. This overcomes the classic **splineIK limitation** — a single up-vector can't cleanly deliver progressive/large twist along the whole span — by distributing twist through the function instead. Especially effective for **long, coiling, twisting** rigs like tentacles and snakes.
- **Edge over matrix constraints**: unlike a matrix (offsetParentMatrix) setup that rigidly copies/constrains a transform, here the **shape of how the value propagates along the chain is authored as a function**. The sigmoid carries convergence thresholds (upper/lower plateaus, never dropping below 0) and a sharpness, and those parameters are **exposed as scene attributes on the driver object**, so the falloff can be **tuned and animated live in the scene without rebuilding the rig**. The result is deformation that is **art-directable, layerable and live-tunable** rather than a rigid constraint.
- **Unreal-import ready — plays as intended**: the setup drives a **real joint chain**, not Maya-only constructs, so the resulting skeletal animation **imports into Unreal and plays exactly as intended**. (It isn't ported to a live Control Rig, but the driver function network **bakes down to joint/skeleton animation**, so it stays alive in-engine.) An **engine-ready** rig from a game-pipeline standpoint.

```
Default Distance attribute (driver signal x)
        │  A00170 Stretch:  f(x) = linear / sigmoid (threshold & sharpness = scene attrs)
        ▼
  driver null hierarchy  (T / R / S,  additive over the original value)
   null_0 -> null_1 -> null_2 -> ... -> null_n   <- functions stack (layered)
        │  drives
        ▼
  joint chain  jnt_0 -> jnt_1 -> ... -> jnt_n     -> progressive root->tip twist (beats splineIK up-vector)
        │  bake to FBX skeletal animation
        ▼
  Unreal:  import -> animates as intended (engine-ready)
```

- **Keywords**: driven-function rig, additive function layering, chain twist distribution, beating the splineIK up-vector limit, sigmoid falloff, live attribute control, vs. matrix constraints, tentacle/snake rig, Unreal-import ready

### 3-2. Rigging tool list

| Tool | What it does |
|------|--------------|
| `A00145_RigConnect` | **Unified rig-connection tool**: absorbed two legacy MEL tools (ConnectionTool, Match Tool) into Qt. Match (T/R/S/Parent options), matrix constraints, connect-to-closest, **skin weight → constraint conversion** (Parent / Scale / Point / Orient), batch offset/zero-out group creation, **Constraint Transfer** (move an existing constraint onto another object, preserving world pose), **Target Edit** (replace / add / remove the targets (drivers) of many constraints at once — replace rewires only the `target[i]` input connections instead of rebuilding the constraint, so weight values, IK/FK switch connections wired into those weights and the node name all survive; add and remove apply only to the constraints picked in the list; all three recompute the offsets so the driven objects stay put), an **Attribute tab** that copies chosen attributes onto other objects with a prefix/suffix (type/range/default/keyable preserved) — including a blendShape's targets (see 1-4). The Attribute tab splits into **Copy / Create / Delete**: **Create** needs no source in the scene at all — it builds attributes from **definitions saved in a profile (JSON)** (name / type / range / default), and because `addAttr` treats an out-of-range default as a **warning it silently ignores** rather than an error (while `setAttr` raises on the same thing), the default is clamped into the range on save. **Delete** lists only what Maya can actually remove (top-level user defined attributes — `deleteAttr` itself refuses built-ins and compound children) and flags locked ones in orange, reporting the reason instead of **quietly unlocking them** — and **Match from Source**, which pairs up two objects' attributes **by name similarity** so hundreds of facial controls can be wired in one pass; comparing every name against every name is quadratic, so it scores through a **token inverted index weighted by IDF** (rare tokens such as `browRaiseInner` count for more than `L`/`R`), matching **1000 × 1000 attributes in 0.15 s**. Next to it, **Match Same Name** pairs only attributes whose names are exactly equal, for the case where a loose match wiring in the wrong control is worse than no match at all. Either way the destination list is lined up **1:1 with the source**, and a source with no counterpart holds a **`(Null)`** row rather than being skipped: connections are paired **by position**, so dropping a row would shift every later pair by one and silently wire the wrong attributes together — no error, just a wrong rig. Those placeholder pairs are removed from **both sides at once** the moment you connect. The Match tab also stays responsive on huge selections: past 500 items the list is **summarized instead of filled** (the per-item UUID lookup that dominated the cost is skipped; a **List All** button expands it on demand), and matching itself reuses a single temp transform and caches the mesh function sets — **1000 vertices in 0.06 s instead of 0.33 s**. It can also **remember where objects were without creating anything**: instead of spawning a locator per object to park a pose, Cache stores the world T/R/S as plain values that sit in the list like objects (prefixed `@cache`, a character Maya cannot put in a node name) and can be swapped and matched exactly like real targets — components included. It restores scale, which a locator never carried, and it uses `xform` rather than the 6x faster OpenMaya call so that a single Ctrl+Z still takes the restore back. The **followers may be components too** — a mesh vertex is moved onto a locator (or onto another mesh's vertex). `cmds.matchTransform` cannot take a component as an argument, so that pairing used to fail with `Found 1`; now a component follower takes a separate path that reads **a single world position** from the target and moves the point. A point has no rotation, scale or parent, so those options are **not silently dropped** but reported in the log, and a component that spans several points (an edge, a face) is moved by the offset from its centre — feeding it an absolute position would **collapse every point it spans into one spot**. A follower drags its whole hierarchy with it, which is sometimes exactly wrong, so **Keep Children in Place** (off by default) holds everything under a follower at the world place it had. Only the **direct** children are read and put back - hold those and the grandchildren are already right, because their local values never changed - and every matrix is read **before anything moves**, since an earlier row moving its follower has already dragged the later ones. With it on, followers are matched **parent first**: a follower that sits under another follower would otherwise be placed on its target and then dragged off it. A child whose channels are locked or driven cannot be held, and rather than half-placing it (`xform` skips a locked channel silently and writes the rest) it is left following its parent and named in the log. The same code backs the Mirror tab's checkbox of the same name - two tabs with one name and two behaviours is worse than no feature. An **Update** tab runs the Attribute Editor's constraint **Update** button (`<type>Constraint -e -maintainOffset`) over a whole list at once, re-baking the maintain offset of many constraints from their current pose. It calls Maya's own command rather than reimplementing the offset maths — the result must not differ from the button — but the argument list is the trap: hand it only some of a constraint's targets and **just those slots are re-baked** while the rest keep stale offsets (the driven object jumps the moment the weights blend), and hand it an object that is *not* a target and **it gets added as one, in edit mode**. So the targets are read back from the live `target[i]` input connections as full DAG paths — the `-q -targetList` query returns short names and silently picks the wrong node when two share one. Types without the flag at all (`geometry`, `normal`, `tangent`, `poleVector`) are skipped with a warning instead of an error, and the log separates what actually changed from what was already in place, so a constraint nobody moved can safely ride along in the list. The same name matching that pairs attributes also pairs **objects**: the **Pair** tab (formerly Connect Closest) lines a Driven list up against a Driver list by name similarity or by exact name, in driver order, with **`(Null)`** holding the rows that found no counterpart. Object names are not attribute names - they carry a DAG path and a namespace, and tokenizing `|grp|rig:jnt_L_arm` whole lets `grp` and `rig` into the score, so a list that happens to hold full paths **fails to match the very same object**; comparison therefore runs on the leaf name (namespace optional) while **what comes back is always the full path**, since a leaf name alone would grab the wrong node in a scene with duplicates. Pairing them up exposed an older trap: Connect had always re-derived the pairs by distance, ignoring the row order entirely, so a pairing built by name would be **silently reshuffled at connect time** - the pairing rule is now an explicit choice (closest distance / list order), and matching by name switches to list order for you. And a **Mirror tab** - it mirrors the listed objects and everything under them while rebuilding **skin weights, constraints, clusters and arbitrary node graphs** on the other side (see 3-5) |
| `A00270_skinMigrate` | One-click **skin weight transfer between meshes of different topology, with bone remapping**; the legacy two-button UI is preserved as a Classic tab |
| `A00275_skinTool_V01` | The above plus **Update Bind Pose** (a capability Maya lacks, see 3-3), a **Transfer tab** (weights from many source meshes → the selected mesh, **restricted to selected vertices with soft-selection falloff**, no third-party plugin), and an **Expand Bind tab** (binding a ring of joints around lips/eyes spreads the weights by **geodesic edge-length distance** — the equivalent feature in a commercial plugin steps evenly in topology, so uneven spacing skews the weights; **taking the edge loop as input separates the split along the loop from the falloff away from it**, so every row of a multi-row band keeps the loop's ratio. **`Even distribution` removes the problems that came from the radii being distances**: they are absolute scene units, so with the same curve a narrow part of the band only uses the front of the curve while a wide part uses all of it, and uneven joint spacing lets a neighbour push into another joint's place for the same reason. "different widths give different spreads" and "the vertex a joint sits on is not weight 1" are **one cause, not two symptoms**, so a single checkbox that measures by *position* rather than distance fixes both (along the loop, the gap between two neighbouring joints is the whole curve; across it, that spot's own band width is). Weight 1 is pinned rather than left to the curve -- normalisation only yields 1 if the curve ends at 0, and the `Solid` preset ends at 1. Measuring the width means the outward search in this mode must run without a radius cap. The inputs it replaces are greyed out, after measuring that five radius combinations give byte-identical weights -- a value that is visibly live must actually be used; includes a hand-built falloff-curve editor widget), and an **Edit Mesh tab** (reshape or reposition a bound mesh **without changing a single per-vertex weight** -- moving vertices/edges/faces as well as the mesh itself. While editing, the skinCluster envelope is held at 0 so the mesh shows the **rest shape that actually has to be fixed**, and the transform channels the skin locked are released. The commit is where the real work is: a vertex moved in the viewport lands in `<shape>.pnts`, which is added **after** the skin, so left alone it is a constant offset that never follows the joints (measured at two poses: identical world offset). The tab transfers that delta **onto the input shape of the deformer chain** so it becomes a true rest edit, and when the mesh itself moved it advances `skinCluster.geomMatrix` by the same amount, which makes the result **identical to a rig bound at the new place from the start** (measured error 0). The edit state lives on the scene node rather than in the UI, so it can be committed or cancelled after the tool is closed and reopened). A **Copy Weights tab** copies weights vertex-to-vertex **within one mesh** -- each target takes the whole weight row of its nearest source vertex, verbatim. Nearest is measured as Surface / Topology / Volume, and the three genuinely disagree. **Volume must not brute-force it**: on a 22,500-vertex mesh, 5,000 sources x 15,000 targets is about 20 seconds in pure Python, so the sources go into a uniform grid and each target expands one shell at a time, stopping once what it has already found is closer than the next shell can be -- not an approximation but **the same answer as brute force**, at 1.00 second (20x). A **`Blend` (0-1)** decides how much of the copied row lands: `new = (1 - Blend) * old + Blend * source`. Because a **convex combination** of two rows that each sum to 1 sums to 1 again, blending **cannot break normalization**. The Transfer tab also takes a **Target mode**: besides the original "sources -> whatever is selected in the scene", a second list can be paired **1:1 by row order** with the sources, so a whole set of meshes is re-skinned in one press (different list lengths run the shorter count). The pairing filters out entries that are no longer meshes **before** it pairs - otherwise one dead row shifts everything after it onto the wrong mesh. The paired mode reuses the very same transfer call per pair rather than a second code path, so its result is identical to transferring one mesh at a time, and a shared **progress popup** reports mesh by mesh (the closest-point copy gives no progress inside a mesh, so that is the finest honest granularity); the popup closes in `finally` and a leaked exception becomes a log line, because a modal dialog left open with only a traceback behind it reads as a freeze. A **Smooth tab** ports a commercial plugin's weight smoothing without the plugin: each selected vertex averages with its edge neighbours, and **neighbours outside the selection are read but never written**, so the rim of the selection does not step. Every option of the original is carried over 1:1 (iterations, blend, a `Rigid` power that cuts back the weak shares, keep-value-one, four joint-lock modes, three border-edge modes with a diffused border mask, a loop curve) and the three masks collapse into **one product instead of three sequential lerps**, which is the same number because each lerp goes back to the original row. The write has to be ranged `setAttr`, not the weight API: **`MFnSkinCluster.setWeights` leaves no undo record**, and a smoothing tool that cannot be undone is unusable. Reading the original source also corrected a wrong assumption of mine - its `Loop Curve` smooths **across** the loop, not along it (every vertex the curve claims gets its own label, so the along-loop neighbours are excluded), which is exactly what keeps a lip line's corner-to-centre gradient. numpy when present, the same formula in plain Python when not, with the two paths pinned to each other by tests (14,641 verts x 3 influences x 4 iterations = 0.4 s). A **Flood tab** ports the same plugin's flood (closest joint by bone, soft selection, several joints at once) and **fixes the case where it crashes**: the original handles influences by their short name, so a scene with two joints of the same name dies with `More than one object matches name`. Here every joint, influence column, closest-bone lookup and influence add runs on **full DAG paths resolved from the list's UUIDs**, so it also survives renames. Running the original side by side in `mayapy` (19 cases, difference 0 to 1e-16) also exposed two of its own bugs - Blend was never passed through, and Scale All multiplied by `Value / joint count` - which are fixed and documented. The tabs are organised as **category (Weights / Bind / Edit) -> function**, which folded seven flat tabs that had only been growing sideways into a two-level structure without changing a single feature or name |
| `A00430_DemBone` | **Solves skinning weights backwards out of an animated mesh.** A **numpy reimplementation** of EA's Dem Bones (*Smooth Skinning Decomposition with Rigid Bones*, SIGGRAPH Asia 2012): give it an alembic cache plus an animated skeleton and it answers "what would the weights have to be for these joints to reproduce that cache", then **paints them**. It also runs the other way — fixed weights, solve the **bone animation** — or alternates the two. Maya ships no scipy, so the **constrained least-squares solver** (non-negative + sums-to-one, active set with a null-space projection) and the **laplacian weight smoothing** (a Jacobi iteration that always converges, in place of the reference's direct sparse solve) are hand-built, and the reference's Eigen column-vector convention was carried over to **Maya's row-vector convention** — the relative bone transform turns out to be exactly Maya's `bindPreMatrix × matrix`. It also builds **the skeleton itself** when no joints exist at all, clustering the mesh into bones (turning a Houdini sim or blendshape result into a game-engine LBS rig). Porting the paper's clustering verbatim collapsed back to two clusters every round; fixing it meant enlarging the **split seed** and changing the label-flood priority from absolute error to **how much worse a bone is than the best one for that vertex** — 20 bones out of 20,100 vertices in 32.6 s. **20,100 vertices / 40 joints / 100 frames in 17 s**, 0.19% error relative to model size. It **always reports the reconstruction error (RMSE)** so the result can be judged: deformation that linear blend skinning cannot express — cloth, muscle, volume preservation — is unmatchable in principle, and the tool says so rather than quietly returning a bad fit |
| `A00060_jointTool_V03` | Legacy MEL JointTool folded into Qt: curve-based / divided joint creation in **world space** (a **By Count** option puts N joints per curve at the places a `pointOnCurveInfo` returns for parameter 0~1 in equal steps, as a chain or as separate roots - I verified that the POCI node, `cmds.pointOnCurve` and `MFnNurbsCurve.getPointAtParam` agree in world space before picking one, and the docs say plainly that parameter steps are **not** arc-length steps, because on an uneven curve the spacing differs and the tool that spaces by length is a different one), twist-only Aim redesign, unused-joint selector. Also builds **straight from the live selection** without listing first — vertices chain in the **order you picked them** (`ls(sl)` returns components in index order; handled by the shared list widget's selection-order tracking). **IK Edit tab** — edit a bone chain that already carries an ikHandle **without deleting the IK or the pole vector constraint**. Maya has no such thing: its 2024 constraints do have an `Update Offset` button (`parentConstraint -e -maintainOffset`), but I checked first that **no equivalent exists for ikHandle**, in the AE template or the command. The hard part is not the handle position but the **pole vector** — snapping the handle to the effector alone leaves the pole vector pointing at the old plane, so **the chain twists about its axis (measured deviation 1.615)**. So the pole vector is derived back out of the edited chain: I established the `poleVectorConstraint` formula by measurement (`pv = (target − ikRoot) × handle.parentInverse(3x3) + offset`) and, since the offset adds linearly in the output space, **only the offset is updated — the constraint and its target are never touched**, exactly the idea behind Maya's `Update Offset`. When `twist` is non-zero the solver stacks that angle on top of the plane (deviation 1.06), so the wanted vector is pre-rotated by −twist about the chain axis while **the twist channel itself, being animatable, is left alone**. The result is **0.00000000** deviation in both position and rotation, verified not just statically but **after dragging the handle away and back, and after a save and reload**. Two traps would have failed silently without measurement: **`getAttr(settable=True)` returns True even for a constraint-driven transform**, so the tool reported the handle as moved while a deviation of 1.0 quietly remained (the tests caught it); and **`snapEnable` parks the handle on the effector while IK is off**, which made the delta compute to zero. Edit state lives on the ikHandle node rather than in the UI, so a session survives closing the tool, and the cases it cannot handle — a rig whose `ikBlend` is wired to an FK/IK switch, `ikSplineSolver`, a perfectly straight chain — **are reported rather than silently mangled**. **V03 re-sorts the tabs**: the old `Curve` tab was not a curve tab at all — of its four sections only two touched a curve, `Clusters` built no joint, and the two orient sections had nothing to do with curves. The giveaway was the list: **one list served five functions while what belonged in it — curves, objects, joints — changed per section**, and one of those functions does no type check and simply throws. So the tool now reads **top tab = category, sub tab = function**, split by *what changes* rather than what goes in (Create / Orient / Chain / Curve / Select), with **a list per sub tab whose title names the type it holds**. Not one function was added, removed or renamed, and `app/core` was not touched — proven by **diffing the widget-attribute set of the old and new windows in one headless process: exactly the two shared lists disappeared**, so no handler lost its reference. **v03.01 restores the IK-handle path** the MEL original had: one handle per start/end pair, and a pole vector constraint only for the chains that were given a target. Three things here only measurement would tell you — **an `ikSCsolver` handle still reports a `poleVector` attribute** (`attributeQuery` says True) yet rejects the constraint, so the gate has to be the solver name; **loading the `ikSpringSolver` plug-in is not enough** because the solver *node* is missing until the MEL proc of the same name runs; and **Maya will stack a second handle on a chain that already has one without a word**, so the tool warns where Maya does not. **The `Pole Target` tab is a case of expanding the maths before building nodes** - a pole vector target that stays out on the bend of three objects reads as `A' = A + n·v` and looks like it needs a vector network, but expanded it is **a weighted average of the three points whose weights always sum to 1**, so it reduces to a single `pointConstraint` (built directly, `translate` is local and breaks inside a chain, and going through world space costs about eight nodes). The fixed-distance mode keeps that same construction and only changes **the value fed into it** (`n = 1 + d/|v|`), and `Slide`, which moves the target between the two ends, also keeps the weights summing to 1. Two things here would have been wrong without measuring: **a constraint weight refuses a negative `setAttr` but accepts the same value through a connection** (with `n > 1` the end weights are negative, so not knowing this blocks the whole feature), and folding the slide into the base point makes the weight `(1-n)·s/2`, which **flips sign once `n > 1`** - the usual case for a pole target |
| `A00120_FKIK`, `A00190_FKIK_General_Tool` | FK/IK switching and baking. Moved to native `bakeResults` for speed, then fixed to a constraint-free per-frame match bake so that **keys outside the range and anim-layer poses are no longer corrupted** |
| `A00130_ControlRig` | Control rig generation |
| `A00180_abSymMesh` | Legacy abSymMesh **re-implemented on OpenMaya** for speed: snap-to-symmetry, mirror deform, selected-vertices-only mode |
| `A00290_BSTool` | blendShape editing suite — a tab that **replaces Maya's native Shape Editor** (all targets listed, per-target edit toggle, live weight sync, **range/multi-select to drive many weights at once**, **editing animated targets** — keyframed or on an animation layer, with the value applied instantly and recorded as the key at the current frame when Auto Keyframe is on, gesture-level undo), Base Shape editing, **mixing several targets at chosen amounts into other targets and into the final (rigged) mesh in one pass**, **baking a leftover `deleteComponent` back into the whole rig (neutral shape, every target mesh, deltas, skin weights, deformer membership) so the history collapses back to blendShape -> skinCluster**, **reordering a blendShape's targets (the weight indices)** — something Maya has no command for, moving each target's name, deltas, in-betweens, paint weights, connections and Shape Editor group along with it, **batch-renaming targets (the weight aliases Unreal imports morph targets under) by pattern, search/replace or prefix/suffix, with a live preview that refuses invalid or clashing names before anything is applied**, per-frame shape copy · **`A00290_BSTool_V02`** — the same features regrouped from six overflowing top-level tabs into **three categories (Shape / Target / Node) x seven functions**, planned in writing with a move map and a risk list before any code moved, plus **deleting checked targets from a node** through Maya's own undo-safe removal (in-betweens and deltas come back on one Ctrl+Z) |
| `A00170_driverTool`, `A00150_remapVal`, `A00160_sphericalEye` | **Function-driven stretch** (linear/sigmoid functions as a driven network, laid additively over the original value; sigmoid thresholds & sharpness exposed as **live scene attributes on the driver object** — see 3-1), driven keys / remapValue (master node driving child remaps, sine-wave and slerp-ramp build modes), closest-point curve / surface attach with even distribution and **live closest-point followers** (a driver that slides to the surface point nearest to its object as the object moves — `closestPointOnSurface` U/V driving `pointOnSurfaceInfo`), **one-click edge-loop driver setup** (a curve per stored loop, a null at each stored vertex attached to its nearest curve, joints created to follow them - lip / eyelid rigs), **lip zip / seal** (two independent attributes close each lip from a corner toward the centre; the pose captured at build time is the closed shape, stored in head space, so a sealed driver keeps its own orientation and the two lips keep their thickness instead of collapsing onto one point), spherical eye rig (pupil dilation, converge-to-center) |

### 3-3. Update Bind Pose — implementing a missing Maya capability by working the deformer graph directly
`A00275_skinTool_V01`

- **Problem**: once a mesh is bound, moving or rotating joints deforms it — but **Maya has no way to
  freeze that state as the new bind pose**. `Go to Bind Pose` always returns to the original one.
- **Confirmed there is no native route**, by measurement: `skinCluster -e -recacheBindMatrices` does not
  touch `bindPreMatrix` at all, and `dagPose -reset` does not update the bind pose.
  `Move Skinned Joints Tool` solves a different problem ("move joints without deforming the mesh").
- **What I built**: a three-step operation on the skin deformer graph — ① set each influence's
  `bindPreMatrix` to its current `worldInverseMatrix`, ② bake the `skinCluster output − input` delta into
  the **input shape at the head of the deformer chain**, and ③ rebuild the `bindPose` (dagPose) node and
  reconnect it. Because a blendShape adds static deltas — a **linear** operation where
  `f(orig+d) = f(orig)+d` — this works **with the blendShape either before or after the skin, preserving
  the existing history**.
- **Made failures diagnosable on real rigs**: on a 22,644-vertex facial mesh the input-shape search stopped
  at a **chain of 13 `groupParts` nodes**; deformers expose `input[i].inputGeometry` while `groupParts`
  exposes a scalar `inputGeometry`. Alongside the fix I added a **read-only Diagnose report** that prints
  the deformer chain exactly as connected, so a user can see where it stops.
- **Where correctness had to be exact**: `bindPreMatrix` indices must be read from the `matrix[]`
  connections, **not** from the order of `skinCluster -q -inf` — on a rig whose influences were removed and
  re-added the indices are sparse, so enumerating them **writes matrices into the wrong joint slots and
  looks like a double transform**. And baking with `MFnMesh.setPoints` leaves the scene inconsistent after
  Ctrl+Z because it never enters the undo queue, so the bake goes through a ranged `setAttr` on `pnts`.
  I also measured that a still-live blendShape target **cancels the baked offset in proportion to its
  weight**, and surfaced that as a warning with the actual values.
- **Keywords**: skinCluster, `bindPreMatrix`, dagPose, deformer graph traversal, OpenMaya, undo safety

### 3-4. Lip zip (seal) — closing the lips from the corners, on a curve-driven facial rig
`A00170_driverTool` (Seal tab)

- **Problem**: on a lip rig whose drivers ride on curves, "close the mouth" is not one control — an
  animator hand-poses every null on both lips, and a *zip* (corners closing first, meeting last in the
  middle) has to be timed by hand for each pair.
- **What I built**: two independent attributes, `sealR` / `sealL`, each closing one lip from its corner
  toward the centre; raised together they zip in from both corners at once. Each driver's timing comes
  from its **curve parameter `u`**, not from creation order — measured on a real rig, the nulls named
  `01..09` ran **backwards** along the curve. A `pairBlend` is inserted between the existing curve network
  and the null, so **Remove restores the original connections exactly**. One curve per lip or a single
  closed curve wrapping both behaves the same: each lip's **arc is found and re-normalised** to 0-1.
- **The bug worth reporting**: the first version blended the two lips' curve matrices into **one target
  matrix** and drove both nulls with it. Two consequences — the lips **collapsed onto the same point**,
  and where the upper and lower curve frames **oppose** (routine on a closed lip curve) the averaged
  rotation is **90° off**: a null whose x-axis pointed down world X ended up pointing down world
  **Z**, and the mesh twisted. Measured: `x=(1,0,0)` blended with `x=(-1,0,0)` gives `x≈(0,0,1)`.
- **Fix**: the seal target is now the **pose captured at build time (rest)**, stored in a **head-space
  reference**, with the *pair* translated together to the live meeting point. The rotation after closing
  is therefore **exactly** the rotation before it, the two lips keep their closed-pose gap (lip thickness),
  and the contact point follows the head when it turns or the character moves. The old "one point"
  behaviour was kept as a live `sealMerge` attribute rather than deleted.
- **Extended to rigs without a curve** (Free mode): the attach network only feeds the zip three things —
  progress along the lip, the un-sealed position, and a connection to splice into — so those three were
  replaced by axis position, the node's existing input connection, and a base attribute stored on the node.
  The same network now goes onto hand-placed nulls or constraint-driven joints. Measured along the way:
  constraints and keys connect per axis, and forcing a compound connection over them leaves both sources
  fighting; the original mode was checked against the previous version to identical world matrices.
- **The optional input tells you when it is needed**: the tool finds what actually moves the attach curve
  (skin influences, constraint targets) and warns — naming the joint — when the drivers do not live under
  it, because that is exactly when leaving Reference empty goes silently wrong.
- Behaviour covered by **81 headless (mayapy) checks**, including a rebuilt reproduction of the 90° case.
- **Keywords**: curve attach, `pointOnCurveInfo`, `pairBlend`, rest pose in head space, quaternion rotation
  blend, lip / eyelid zip

### 3-5. Rig mirroring — hierarchy, skin weights, constraints and arbitrary node graphs in one pass
`A00145_RigConnect` (Mirror tab)

- **Problem**: all Maya gives you for a symmetric rig is `mirrorJoint` — **joints only**. Skin weights,
  constraints, clusters and any **node graph** the rigger wired by hand have to be rebuilt on the other
  side by hand, and that manual work grows with the rig.
- **What I did**: duplicate the listed objects **and everything under them**, swap the names with the
  left/right token rules, then rebuild every relationship that has to survive — **skin weights**
  (influences swapped to the opposite joints, values untouched), **constraints** (drivers and driven
  remapped to their mirrored partners, target weights and the channels actually driven reproduced),
  **clusters** (handle and weights), and **arbitrary utility node graphs that are not constraints**.
- **The mirror math was pinned against Maya, not guessed**: knowing the **normal axis** of the plane is
  enough — Orientation (axes unchanged, position reflected) and Behavior (in each axis keep the normal
  component, negate the other two). I verified in `mayapy` that this matches
  `mirrorJoint -mirrorYZ -mirrorBehavior` **component by component** before writing the tool. I also
  measured that Behavior mirrors rotation but sends **translation the opposite way**, and pinned that in
  the docs and tooltips (it matters for translate-driven objects such as cluster handles).
- **A `Reflect` mode for controllers**: it produces exactly the state you get by parenting the object
  under a group and setting world `scaleX` to -1. Applied across a whole hierarchy,
  `local = (M_child·S)(M_parent·S)⁻¹ = M_child·M_parent⁻¹`, so **every descendant keeps its original
  local transform** and only the top node carries the flip.
- **★ Mirroring node graphs, not just constraints**: rigs are full of connections like
  `curve → pointOnCurveInfo → fourByFourMatrix → multMatrix → decomposeMatrix → joint` that belong to
  no single node type. The tool walks upstream from the driving plugs but **stops at DAG nodes** (a DAG
  node is either in the list, and therefore already mirrored, or an outside driver to be shared),
  duplicates what it collected and **rewires both ends** of every connection. An outgoing connection
  whose destination is outside the mirror is **not** rebuilt — doing so would drive that node from both
  sides. `expression` nodes are deliberately excluded: their node names live inside a **string**, so a
  duplicate would drive the original as well (animation curves and blend nodes are excluded for the same
  kind of reason).
- **★ Why half the graph was missing — Maya's rigging utilities inherit from the shading node**: to keep
  materials and textures out of the graph the tool asked whether `nodeType(inherited=True)` contained
  `shadingDependNode` — and `multiplyDivide`, `vectorProduct` and `plusMinusAverage` genuinely inherit
  from it (`['shadingDependNode', ...]`). **The three most common rigging utilities were dropped
  wholesale**, which surfaces only as "the mirror did not work": a half-built graph keeps looking at the
  original nodes. The test now uses the node **classification** (`getClassification`) instead of type
  inheritance — `multiplyDivide` is `math/operation`, `file` is `texture/2d`, `lambert` is
  `shader/surface`. The leading `drawdb/shader/...` is the Hypershade **drawing** classification and
  carries `shader` even on utility nodes, so it is discarded and only the functional half is read.
- **★ Mirroring an offset means the same relation in the mirrored frame, not the same constant**: a rig
  that attaches an object to a curve **without moving it** (`A00170`'s AttachCrv **Maintain offset**)
  bakes `OPM₀·frame₀⁻¹` into `multMatrix.matrixIn[0]` **as a value**. Being a value rather than a
  connection, it survives duplication untouched — but that constant is expressed in the **original**
  frame, so the moment it meets the mirrored curve's frame it drags the object back toward the original
  side (measured on a YZ mirror: a joint that should land at `x = -4` went to `x = -10.1`). So after the
  graph is rebuilt the constant is **re-solved** to return the object to the world matrix `T` the mirror
  placed it at — `OPM_need = OPM_now·P·W_now⁻¹·T·P⁻¹`,
  `matrixIn[k] = (product before)⁻¹·OPM_need·(product after)⁻¹`. It is derived **from the current state**
  rather than by reading the local transform, so it holds with pivots, `jointOrient` and `rotateAxis` in
  play, and it applies to **any** rig driving `offsetParentMatrix` through a `multMatrix`. A joint
  attached with Maintain offset **off** has its rotation driven by the graph itself, so moving the
  mirrored rotation into `jointOrient` would stack two rotations — there the original `jointOrient` is
  kept as is and the fact is reported in the log.
- **The list defines the scope**: nothing outside it is copied. A mesh skinned to a mirrored joint is
  left alone unless the mesh itself is listed, and drivers or influences outside the scope are
  **referenced as they are** — which makes centre joints and centre controls fall out for free.
- **Two silent-failure traps, caught by measuring**:
  ① **a duplicate of a skinned mesh comes out with its transform channels locked** (deleting history
  does not clear them) and `cmds.xform` **does nothing, with no error, on a locked channel**. Worse, the
  mesh geometry is reflected separately, so the world shape still looks right while only the transform
  sits in the wrong place. The tool unlocks only for the moment of placing, restores the locks, and then
  **reads the world matrix back to verify**.
  ② **renaming a transform makes Maya rename its shapes for you** — mirroring the shape names on top of
  that flips an already-correct name back to the other side.
- **A mesh is not mirrored by its transform alone** (both modes are rigid rotations, so a left shoe stays
  a left shoe on the right side) → after placing the transform, the vertices are reflected once more in
  object space by `C = (M·S)·M_new⁻¹` and the normals are flipped. Vertex order is preserved, so skin and
  cluster weights carry over by index.
- **The naming rules live in one shared file** (section 6): if any object has no left/right token the
  tool builds **nothing** — a half-mirrored rig is the hardest thing to repair — logs those names and
  collects them into **a single set**, then selects it. A checkbox turns the check off.
- **Verification** (headless `mayapy` 2024): positions and matrices, Behavior producing mirrored motion
  from identical rotation values, Orientation keeping the original rotation, symmetric skin deformation
  across every vertex, all three planes (YZ/XY/XZ), node graphs rebuilt symmetrically without touching
  the original side, the no-token abort and its override, and a UI smoke test — plus seven curve and
  surface attachments (aim axis ±X, with and without a normal curve, with and without orient, joint vs.
  group, with and without maintain offset, NURBS surface) checked for **landing on the mirrored place,
  being independent of the original curve, and following the mirrored curve symmetrically**.
- **Keywords**: mirror matrices (reflection, determinant), verified against `mirrorJoint`, DG graph
  traversal & rewiring, skinCluster influence remapping, constraint reconstruction, locked-channel
  verification, OpenMaya

---

### 3-6. Splitting a mesh by planes to bind it — a commercial rigging feature re-built without its constraints, checked vertex by vertex
`A00650_SegmentSkin`

- **Problem**: the Segments feature of a commercial rig builder (a plane on each joint, the mesh split into per-joint regions by those
  planes, then bound) only works when the joints sit in a fixed group and are named `jnt_m_/l_/r_`. A real production skeleton
  (UE-mannequin names, a helper-joint set, and **the same joint names in two hierarchies — body and hair — in one scene**) could not use it.
- **Analysis first**: reading the source showed the naming rule did exactly four jobs (plane↔joint pairing, plane hierarchy, normal
  direction, left/right pairing). Each was replaced by a name-free method — a message link, a hierarchy recomputed from the joint DAG,
  **a normal aimed at the child joints** (same result when mirror-behaviour flips the right side's axes), and per-path-token side
  matching falling back to position matching inside the same root joint.
- **Locked to the original**: the original was run headless in `mayapy` and its weights compared with this tool's equivalent mode —
  **every vertex identical** — then all joints were renamed and the group removed, with the same result. Along the way it surfaced a
  bug in the original: headless, it duplicates a not-yet-evaluated plane and **classifies against a plane at the origin**.
- **Fixed a design limit the real scene exposed**: with untouched planes the original approach weighted only 17 of 68 joints and mixed
  left and right (the left thigh plane takes both legs; A-pose arms fall behind the spine planes). Five spikes narrowed it down to a
  default of **"nearest bone, planes only for the joint boundaries"** — 62/67 joints, zero left/right mixing, 0.13 s on the same scene.
- **Constraint without utility nodes**: planes and proxies are driven by `joint.worldMatrix → offsetParentMatrix` directly, so deleting
  one with the Delete key leaves nothing behind (measured), and since the hierarchy is never stored, adding or deleting planes is
  picked up by the next bind automatically.
- **Writes that keep undo**: per-vertex `setAttr` took 5.6 s on the real body (19,709 vertices) → an undoable command wrapping
  `setWeights` takes 1.0 s. For proxies, Maya was measured to **fail to redo** several "duplicate + delete faces" steps inside one undo
  chunk, so the result nodes are registered by a small `MDagModifier` command and both undo and redo work.
- **On top**: mirroring (creating the missing opposite planes), a skin-free colour Preview, curved planes between fingers, and per-joint
  proxy meshes (whole faces or cut at the planes — the cut pieces end exactly on the plane and keep the surface area). 279 tests across
  synthetic scenes, the production scene and the original-tool comparison.

## 4. Animation tooling

### 4-1. The animator's repetitive work in one window
`A00110_animTool`

- One window for the animator's repetitive work: key copy/paste (with axis reversal, **fanning one source out to every target**, and **per-channel selection across T/R/S × XYZ plus custom channels**), **L/R controller key mirroring**, 6-axis pose keys, Offset & Hold, baking (including Smart bake), **Follow (target-match bake)**, and automatic Graph Editor framing (frames to current ± margin on selection).
  - **Key copy reaching custom channels** — the channel picker only covered the nine T/R/S axes, so unchecking a single axis **silently dropped keys on user attributes** such as `ikBlend` or facial sliders (it looked correct in the default all-nine-on state, which is what kept the problem hidden). The tool now lists the Base objects' **keyable channel-box attributes** so they can be picked alongside the nine axes.
  - Node-level `pasteKey(attribute=[...])` turned out to match clipboard curves **by order, not by name** (confirmed headless), so a channel with no keys in the list makes a curve land **on the wrong channel** — I drive the copy one plug at a time to remove that corruption, skipping missing or locked channels while reporting why in the log.
- I analysed and documented the bake algorithms of the legacy MEL / SmartLayer tools, then **ported them onto native Maya APIs**, verifying result parity while gaining speed.
- **Stagger Offset — authoring follow-through / wave motion with a slider**: shifts the listed controllers' keys inside a chosen frame range by **list order × N frames**, producing the delayed, trailing motion of tails, hair and cloth. The value is **adjusted live with a slider** and is **never cumulative** (always recomputed from the original positions).
  - **Live editing and Undo made to coexist**: nothing is written to the undo queue while dragging (so it doesn't fill with hundreds of entries); the moment the input **settles**, the result is committed as **a single entry**. Because undo *applies a command's inverse to the current state*, the tool always rewinds to the last committed state before recording — so **one Ctrl+Z lands exactly where the user started**.
  - Keys are moved with **relative moves only**, never by rebuilding the curve, so **tangents, infinity and anim-layer membership survive**. It even detects the case where the user hits Undo in the scene and the session's assumptions go stale, via a **probe key**, rather than corrupting the timing.
  - The behaviour is covered by **59 headless (mayapy) scenarios** — non-cumulative edits, keys outside the range, tangent preservation, undo restoration.
- **Euler Filter — running the euler filter on *part* of a shot**: Maya's `Curves > Euler Filter` always processes a controller's **entire keyed range**, so there was no way to unwind one flipped section and leave the rest alone. This tab takes a target list plus a Start/End range and filters **only the rotation keys inside it**.
  - **Aiming Maya's own filter rather than reimplementing it**: headless (mayapy) testing showed `filterCurve -f euler` **does honour `startTime` / `endTime`** — the menu item processes everything only because the MEL never passes a range. Reusing Maya's euler math and tangent handling means results match the native filter exactly, including rigs whose `rotateOrder` is not `xyz` (e.g. `zxy`).
  - **An Anchor option that removes the seam at the front**: Maya's filter uses the *first key inside the range* as its reference, so a flip that starts just before Start gets **nothing fixed at all**. Extending the filter range back to the key before Start makes that key the reference — and since a reference key is never modified, the promise that **keys outside the range stay untouched** still holds while the range joins seamlessly onto the animation in front of it.
  - Value snapshots taken before and after the filter give an exact count of **keys that actually changed**, and surface the **step at the End boundary** — the unavoidable consequence of a range-limited filter — as an up-front warning.
  - **One button that matches how animators actually work**: the real gesture is "select a few controllers, drag a box over the bad section in the Graph Editor" — re-entering that as a list plus Start/End was busywork. A single button now derives both at once: **scene selection = targets**, **first / last selected key = range**. What it detected is written back into the list and the range fields, so the operation stays visible, and it **refuses to run when no keys are selected** — silently filtering the whole shot would break the tab's range-limited promise.
- **Fill Keys** puts a key on **every frame of a range** — on a chosen animation layer — while leaving the existing keys where they are, so a hand-animated pass can be locked down frame by frame before it is edited further.
- **Curve filters an animator actually reaches for** — smooth (gaussian), intensity (scale the motion around its own average, so it never drifts) and interpolate (pull the in-between keys onto the easing curve that joins the range's end keys). Rotation is filtered **as a quaternion** and converted back to the euler values nearest the originals, so no ±360 jump appears near gimbal lock. Values are written with `keyframe -e -valueChange`, never by rebuilding the curve, so **tangents, infinity and anim-layer membership survive**; the bipolar sliders reuse the same settle-commit model as Stagger Offset, so a drag is **one** undo step and the slider returns to centre, ready to apply another pass. There is no list to fill in: it works on **the keys selected in the Graph Editor**, and refuses to run when nothing is selected rather than quietly filtering the whole shot.
- **Procedural noise, baked into curves (Create > Noise)** - instead of hand-keying irregular motion such as hand tremor or flicker, the tool creates a deterministic, **seamlessly looping** noise node and connects its output to any rig attribute. Type (Value/Perlin/Simplex/Worley/Ridged), smoothness, offset and min/max all live on **one node** and update live, and you can make as many nodes as you need, each with its own settings.
  - **One requirement decided the whole design**: Maya's Graph Editor only draws **animation curves**. The design that comes to mind first - a custom plugin node computing a value each frame - produces the right numbers but **no visible curve**, throwing away half of what was asked for. So the noise is baked into a **real animation curve** and re-baked the moment a setting changes. I measured the deciding factor first (rewriting 1000 keys takes 3.4 ms, about 295 fps) and only then committed to the approach. The result costs **nothing** to evaluate during playback, needs no plugin to deploy, and leaves the animator free to hand-edit the resulting curve.
  - **Smoothness is defined as a spectral exponent.** Weighting each octave by `1/f^beta` makes beta exactly "how much the value moves from one frame to the next" - the same definition behind white, pink and brown noise. Because of that, **noise type and smoothness are independent**: adding a new type needs no change to the smoothness code.
  - **Not shipping a lookup table was also a measurement, not a guess.** A pre-baked table on disk sounded faster, but building it turned out to be a one-off 5 ms job - as fast as reading and parsing 86 KB from disk, or faster. Determinism instead comes from a **hand-written integer hash** (the standard random module can differ between implementations), so the same settings give the same noise on any machine.
  - **Live editing and undo needed reconciling.** The fast API call that overwrites curve values **records no undo information**, which would have broken "one drag = one Ctrl+Z". Previewing therefore uses that fast path while committing goes through an undoable one, so each does the job it is actually good at.
- **Counter Layer - keeping the feet planted when a global layer moves the parent**: keying an animation layer that holds only the global control shifts the **world** transform of every child control (IK feet and the like). The tool leaves that layer alone and creates a new layer keyed so the feet's world position / rotation are **exactly what they were without it**. Maya's `-resolveWithoutLayer` works per attribute and cannot solve this - the children's own values never changed, their **parent** did - so the tool mutes the layer, samples the world matrices, and hands the per-layer back-solve to `setKeyframe -animLayer`; accumulation mode, weights, override layers, `jointOrient` and rotate order all come out right without computing any of them (92 headless scenarios, integer-frame error 1e-14). The **Stationary spans only** mode keeps the global move but removes foot sliding: it finds the frames where a foot stood still with the layer muted, pins each span to its anchor pose, and lets the moving frames absorb the offset in proportion to the foot's own travel, so the End frame matches the layered result exactly (production scene: span error 1.7e-6, zero change outside the range, 1000 frames x two feet in 10.5 s / 0.4 MB).
  - **Memory was designed for 1000+ frame ranges**: instead of holding the whole snapshot, it loops "mute - sample - key - discard" in 200-frame chunks, so the memory ceiling is independent of range length. The test suite caught that from the second chunk on, the **new layer itself must be muted too**, or the extrapolated keys of the previous chunk contaminate the reference.
  - Keying only where the driver has keys measured 0.95 units off, so that "sparse" mode is not the default; and since all three commands involved **silently succeed on a locked channel**, locked channels are caught up front and reported.
- **Merge Layers, but only for a frame range**: Maya's Merge Layers bakes the whole timeline and deletes the sources, so there was no way to merge layers `a + b` on frames 50-300 and leave 0-49 and 301-1000 exactly as they were. Reading `performAnimLayerMerge.mel` showed the merge is really one command - `bakeResults -resolveWithoutLayer` - which Maya's C++ solves for layer modes, accumulation modes, weights and masking. The tool runs that same command with a time range and `preserveOutsideKeys`, then does the two things Maya never needed: it **neutralises the sources inside the range** (additive layers get identity keys stepped flat, override layers get their weight stepped to 0, because an override cannot express "absent" with a value) and it **pins the boundary** with shape-preserving inserted keys whose tangents are fixed, since auto tangents move when a neighbour is baked. Merging into BaseAnimation goes through a temporary additive layer folded into the base curves, because baking straight into Base silently deletes the source curves.
  - **The accuracy contract is measured, not assumed**: every integer frame matches the original world matrix to 1e-15, outside the range even half frames match, and inside the range the sub-frame interpolation differs - exactly as Maya's own merge does (7.9e-4 on the same scene). Eleven assumptions broke on the way (target weight other than 1 cannot be undone by the baker, a channel new to the target leaks its end value outside the range, scale identity depends on the accumulation enum, keyless override members still override, by-layer rotation needs all three channels) and each became a rule or a refusal with its reason in the log; 111 headless scenarios keep them honest.
- **Follow accepts mesh vertices as targets**, not just transforms: a component has no `worldMatrix`, so the tool builds a frame from the vertex **position plus its normal**. Reading a component's position at an arbitrary time is not possible either (`getAttr(time=)` does not apply), so the evaluation walks the frames instead.

### 4-2. Baking inertia instead of simulating it
`A00410_SecondaryMotion`

- **Problem**: tails, hair and cloth need follow-through, but Maya's simulation solvers
  (`nucleus` / nHair / nCloth) must be **played from the start frame** to produce a result — you cannot
  scrub, every parameter tweak means replaying the shot, and a game asset still needs a separate bake.
- **What I built**: the inertia model of Unreal's **KawaiiPhysics** (children further from the moving
  parent lag more, nearer children follow more), computed per frame across the range and written as
  **keys**. Live Preview computes the whole range into a preview layer so it can be scrubbed immediately;
  Apply promotes that same layer to the final **override animation layer**, leaving the original animation
  intact and letting the **layer weight dial the strength** (0 = original, 1 = full) — or be deleted outright.
- **A second solver — Unreal's Physics Asset**: KawaiiPhysics wobbles on top of the original rotations; a Physics
  Asset does not keep them — only the root follows the animation and the rest moves by gravity, inertia and joint
  limits (Swing 1/2 elliptical cones). The pure-Python solver carries each node's world rotation as **its parent's
  rotation times the reference-pose relative rotation times a minimal swing**, so animated rotations have no way in,
  and a test pins that down: with or without keys on the child nodes the result differs by 7e-14° (KawaiiPhysics: 43°).
- **Where the maths had to be exact**: a joint's local rotation is `R × jointOrient` while a plain
  transform's is `rotateAxis × R` — composing them the same way breaks one of the two. Assuming a chain
  node's parent is the previous chain node also breaks on rigs with offset groups in between, so the real
  parent is resolved per node.
- **Parameters shaped along the chain (`Graph`)** — Stiffness, Damping and World Damp can be a
  **curve** instead of a single slider value: X runs from chain root to tip, Y multiplies the value
  there, so "stiff at the base, loose towards the tip" is drawn rather than approximated. The curve
  UI was not written again — the skin tool's Falloff curve was **promoted to a shared framework
  widget** so both tools use one implementation, and the skin tool actually lost code in the process
  (the combo-sync it did by hand, because presets also change the interpolation, now lives in the
  widget). Leaving existing results untouched was a requirement, so the **multiplication order** is
  preserved: the frame-rate correction is applied to the base value *before* the curve, or a flat
  curve would still shift results in non-24 fps scenes. Verification was algebraic rather than by
  eye: a constant 0.5 curve produces **exactly** the same result as halving the parameter, checked
  for all three. Curve points are set by dragging **or by typing exact X / Y values** — "exactly
  0.1" cannot be dragged, and in a tool where the value multiplies the result that precision is the
  point. The numeric path shares its range rules with dragging (ends pinned in x, middle points held
  between their neighbours) and clamped values are written back into the field, so it is visible on
  screen why a value did not take.
  Segments between points can also be **curved via tangents (Bezier)** — handles are dragged or
  given exact angle/length, and `Break` frees the two sides. Because the angle is defined along the
  direction each handle points, **an unbroken tangent always reads the same angle on both sides**, so
  the straight line on screen and the numbers agree. Control-point x is held inside its segment, so
  however far a handle is pulled the curve stays a function.
- **Riding on a looping animation (`Loop`)** — adding secondary motion to a cycling range (a walk,
  an idle) **breaks at the seam**: the solver starts at rest on the first frame, so even with a
  perfectly cyclic source the first frame has zero swing while the last is still swinging. The range
  is therefore pre-rolled — concatenated with itself several times — and only the **last pass** is
  kept, which is the steady state (limit cycle) where first and last frame swing identically. How the
  passes are concatenated is the crux: the **final pass's target sequence must equal the original
  range exactly**, or the sliced result lines up with frames one step off. The number of passes is not
  fixed but **measured** — the seam error decides, doubling 2→4→8→16 — and a setting with zero
  damping, which has no steady state at all, is honestly reported as unresolved rather than shipped
  quietly. Choosing the tolerance exposed a trap: **positional error looks more forgiving than
  rotational error** — a seam within positional tolerance still left rotation keys 0.05° apart,
  because each node inherits its parent's swing down the chain. Final result: **0.000000°** rotation
  seam, **0.000002°** measured in the scene after baking, and preview stays real-time with looping on
  (0.043 s → 0.054 s for 20 bones × 300 frames).
- **Work measured in seconds needs a progress readout.** Apply can take several seconds depending on the
  range and chain length, and it said nothing while it ran — so it now shows a **0-100% progress popup**,
  written as a **shared framework widget** rather than something local to this tool, so other heavy tools
  get the same popup. The core knows nothing about the widget: it takes a `progress(done, total)`
  **callback**, so the 13 ms preview path, which passes none, is byte-for-byte the old path. Only the
  phases that actually run are listed and their weights renormalise (a live cache drops the sampling phase
  entirely), so the bar never stalls halfway or jumps. Updates always set the value but throttle only the
  repaint — throttling both leaves the percentage at the moment updates stop **permanently unpainted**
  (a test caught that). Re-reading the Apply path to place the phases also surfaced two silent bugs:
  with preview **off**, moving a slider and pressing Apply **baked the previous solve**, and pressing Apply
  before the debounce fired **promoted the preview from one edit ago**.
- **The rotation axes the result is written to are selectable (`Rotate Axis`)** — for a tail that should
  only swing sideways, or when another axis already carries hand-made keys that must survive. **The solve
  stays three-dimensional and the axis filter lives in the writing step**, so with all three on the result
  is bit-for-bit what it was before. An unchecked axis is not written as zero, it is **not written at all**:
  it is never registered on the animation layer, and the bake path does not even `cutKey` it, so the
  original keys stay. The trap was the preview — a live preview layer still holds curves for the old axes,
  so after turning an axis off those curves keep overriding the original and **nothing appears to change**.
  The layer is rebuilt only when the axes actually change, and the sample cache, which does not depend on
  them, is kept so nothing is re-sampled.

### 4-3. Wind sway from a periodic function
`A00390_WindTool`

- The same sine waveform is applied to every joint in a chain with the **phase delayed by chain index**, so
  the chain sways in sequence. Two outputs: **Curve** bakes keys, **Node** builds a driver null plus a node
  network that plays live, exposing `windPeriod / windAmplitude / windOffset / windSpeed` as attributes —
  so the look is tuned in the scene instead of re-baked.
- Every driver also carries a deformer-style **`windEnvelope` [0, 1]** — 0 = no effect, 0.5 = half,
  1 = full — which can be keyed to **fade the wind in and out**. Because the waveform is exactly
  proportional to the amplitude, this is **one multiply node per driver**, not one per joint or CV.

- **`A00390_WindTool_V02` — Chain Wave Lite** produces the same kind of motion **with no curve, no ikHandle
  and no proxy joints**, from angles alone (for scenes with hundreds of chain roots). The rotation axis can be
  chosen two ways: a **world `Sway Axis`** (derived from chain direction × world axis, independent of joint
  orientation) or an **object-space `Rotate Axis`** that drives **exactly one `rotate` channel** per node.
  Turning the latter on removes the former **from the computation itself**, not just from the UI — I did not
  want a control that looks disabled while still feeding the result, and I verified that switching
  `Sway Axis` through X/Y/Z leaves the resulting rotations **bit-for-bit identical**. As a side effect it is
  **cheaper** (a skew axis costs three quaternion nodes per node; one signed multiply here — 102→84 nodes on a
  9-joint skew chain) and it **leaves the other two axes free for the animator**. The trade-off is that the
  angle differencing only accumulates into a world angle when the chain nodes **share an orientation**, so that
  limit is spelled out in the tooltip and the guide.
- The driver locator **follows the root bone / controller's world position without a constraint**. Using
  `worldInverseMatrix` would read the locator's own `translate` back and close a cycle, so
  **`parentInverseMatrix`** cancels the parent space instead — `multMatrix → decomposeMatrix → translate`,
  **two nodes**. Exactly one arrangement can still cycle (the driver being an ancestor of the root), and that
  case alone is **refused with the reason logged**. Build output is split into per-kind groups (locators /
  debug curves) so the outliner no longer alternates between them.
- **The wavelength comes from the chain, not from a number** (`Auto Period`, on by default). Previously one
  hand-typed wavelength was shared by every chain, so short chains got half a wave and long ones got several.
  Now each chain gets `windWavelength = its own length`, which puts **exactly one cycle between root and tip**
  (one maximum, one minimum). "Length" here is the **path walked along the chain, not the straight line** from
  root to tip — the wave's phase is already measured with that same cumulative distance, so matching the two
  scales makes a **bent chain get one cycle over its bent length**. The node network did not grow by a single
  node (only the `lambda` constant changes), and `windWavelength` stays a live attribute afterwards — Auto only
  sets where it starts. Verified headless in mayapy: a bent chain receives **11.0 (path)** rather than 8.544
  (straight line), and the sampled waveform ends on the value it started at with one max and one min.

- **Chasing a playback slowdown to its real cause, then making it 144-202x faster**
  (`A00390_WindTool_V03`). Past ~30 chains, playback fell below 30fps. The obvious guess was
  "too many nodes", but **isolating each part in headless mayapy showed the node network was
  not the problem at all** - the single `expression` attached to every driver was calling
  `getAttr -time` once per frame from the start frame up to the current one, and that was
  **99.8% of the playback cost** (30 chains: 58.7ms, 0.10ms with the expressions deleted).
  It explained every symptom at once: the slowdown growing as playback advanced, the cost
  tracking chain COUNT rather than joint count, and Evaluation mode making no difference.
- The fix uses the fact that **integrating a constant speed is a single multiply**, so the
  expression became three nodes - which means **existing scenes keep their exact rotation
  values** (measured `0.000e+00`). Where the speed IS keyed, live behaviour is preserved by
  reading the curve's **key data directly** and integrating per interval. Measuring that path
  turned up something worth knowing: **an expression costs by count, not by content**
  (one per driver = 5.84ms; the same maths merged into one = 1.38ms), so the scene now holds
  exactly one. Result: **144-202x** across 20-200 chains, and the frame-dependent slowdown is gone.
- The **chain mute** built alongside it makes a distinction explicit: *zeroing a value is not
  the same as stopping evaluation*. The existing `windEnvelope = 0` only multiplies the swing
  by zero and changed nothing (62.97 -> 63.18ms); real muting needs `nodeState = Blocking`
  after posing the chain at rest. Measurement also settled `Blocking` vs `HasNoEffect` - the
  latter passes input through and cannot produce a rest pose. Notably, once the root cause was
  fixed this feature only bought 1.3x, so it is **positioned as a workflow convenience -
  "let only the chain I am looking at move" - rather than as a performance fix**.

- **Porting a Blender wind add-on into Maya nodes, verified against Blender itself** (`A00390_WindTool_V03` Flow tab).
  The free Blender add-on Waves Gen (GPL) gives chains a lean, a travelling wave, sideways loops and gusts, plus "Tip Follow"
  (every bone turns toward a tip control) and three presets with a live Option 1 -> 2 Mix. Copying the preset numbers alone
  would not reproduce it - its amplitude accumulates bone by bone and a tracking constraint then pulls most of it back - so the
  motion was rewritten from its maths (no code copied) as a pure Python model, then **checked against data captured by running
  the add-on headless in Blender**: 12/12 cases, worst error 0.013% of the chain length. The Maya version is a live node network
  (exact sines via `eulerToQuat`, quaternion wind on two axes, Damped-Track-style minimal rotation with `angleBetween` +
  `quatSlerp`) that matches Blender to the same 12/12, and it goes beyond the original: **Mix, speed and time scale are
  keyable** because one scene expression integrates the keyed curves exactly (Simpson per key interval), so the wind can
  ramp from calm to gusty during playback without ever running backward. 30 chains of 12 bones play at 4.8 ms per frame.

- **`A00640_AttrSlider` — tuning those wind drivers (or any node) with sliders.** The driver attributes mostly have only a
  minimum or no range at all, so a plain slider has no ends. The tool lists the Channel Box attributes of the selection
  (a blendShape shows its target weights) and picks each slider's range by a fixed order — a range the user saved **by
  attribute name**, then soft, hard, min-only, automatic. Measuring first decided that order: a blendShape weight has a hard
  -10..10 *and* a soft 0..1, and only soft-before-hard gives the expected 0..1 slider. Keyed / driven / locked rows take
  the Channel Box colours (a driven key accepts `setAttr` silently and is overwritten - so it is disabled), one drag is one
  undo, and FBX-imported Japanese names (`FBXASC…`) are shown decoded through the shared decoder. 75 headless checks.

### 4-4. Video reference frame by frame — an image plane from one mp4
`A00670_MoviePlane`

- **Problem**: to step through filmed reference in Maya, an animator had to convert the video to an image sequence outside
  Maya, load the first image on an image plane, tick `Use Image Sequence`, work out the frame offset, convert again when the
  fps differed, and import the sound separately (eight steps).
- **What I built**: drop the mp4 on the window and press `Create` — ffmpeg writes a **jpg sequence retimed to the scene fps**
  into `movie_cache/` next to the video (reused for the same video and options), the plane is attached to the current
  viewport camera, and the sound wav and playback range follow. The start frame is a single number - no re-extraction.
- **A trap found by measuring**: ticking `useFrameExtension` connects time automatically, but that conversion node keeps
  **the fps at creation time** - switch the scene from 24 to 30 fps and frame 37 shows picture 30. The tool replaces the
  connection with an expression that reads `frame`, so any fps works; outside the video it holds the first / last picture or
  hides. Extraction runs as a subprocess with progress and Cancel (a cancelled cache is removed, never half-reused).
- **Verified** by 29 pure-logic, 22 mayapy and 16 offscreen-UI checks (frame match after an fps change, sub-frames, one
  undo removes everything, cache reuse and damage detection, relink).

---

## 5. Modeling / asset QC · export

- **`A00300_meshDoctor`** — **read-only mesh diagnosis with safe one-click repair**. Detects non-manifold geometry, lamina faces, zero-area faces (judged by shape quality, not just area), n-gons, etc.; **batch-diagnoses many meshes into a colour-coded summary table**, and logs results to JSON/TXT.
- **`A00380_MeshTool`** — **inflates / shrinks a mesh along its vertex normals** (the equivalent of Houdini's `peak` node), with a live slider preview, Range/Step controls for fine adjustment, and **soft-selection falloff** support. Maya's native route (Move tool with `axis = normal`) issues one command per vertex and is slow; writing **`shape.pnts` in one ranged `setAttr`** instead cut **19,462 vertices from ~7.2 s to 0.10 s (~70x)**. The real behaviour of Maya's tweak and undo stack was verified headlessly with `mayapy`, so the **slider adjustment is itself the committed result** (no separate Apply button) and each stroke **reverts precisely with a single Ctrl+Z**. The **LOD tab** builds **low-poly playback proxies (LOD1-5)** so motion-capture cleanup does not stutter on a high-poly avatar. Instead of Maya's `polyReduce` (sequential edge collapses) it computes **grid clustering with a quadric-error-minimising point per cell** in one vectorised numpy pass: a real avatar (5 meshes, 276k triangles) gets 3 LODs in **1.6 s instead of 18.9 s**. Skinned meshes are reduced from their orig (bind-pose) shape so they rebind straight away, and a normal-direction bucket keeps the inside and outside of clothing from fusing. The **Quad Patch tab** **fills a hole with a grid of quads** (like Blender's Grid Fill). The external script that inspired it could not be copied under its licence, so it is an **independent implementation**: the border loop is split into four sides, a **Coons patch** places the grid and a Laplacian relax evens it out; the face-rebuild mode **projects the new points back onto the old surface and reads their UVs from it**, so textures carry on. Where the original merged its result with `polyUnite` (**losing the transform, UUID and skin history**), this version **appends the faces to the original mesh** with `polyAppendVertex`, keeps the preview out of the undo queue and **undoes the whole patch with a single Ctrl+Z** (40 headless mayapy checks).
  A **MeshDoctor tab** absorbed `A00300_meshDoctor` whole - the diagnosis files were moved **without changing a line**, and the old and new scanners were run on the same scene and their results dumped to JSON to confirm they are **identical**. The **Match tab** fits many meshes at once from a Source / Targets list pair, and **By Weight** moves meshes toward a target **using skin weights as the mask** (`weight x delta`, the same result as a blendShape mask). On a mesh whose **blendShape target is in Edit mode**, writing `pnts` leaks into the target delta and errors, so the offset is added straight into that target item's `inputPointsTarget` - **0.03 s for 10k vertices, one undo** (Maya's own `move` takes 11 s).
- **`A00630_MotionPathEditor`** — **draws where an object or joint is on every frame as a path in the viewport and lets the animator drag the keys on that path to change the animation**, without opening the Graph Editor. It is an **independent implementation** of the ideas of a GPL-licensed Blender add-on (no code taken). The point that makes it fast: only the **parent space** (`parentMatrix`, which already holds parents, constraints and the offset parent matrix) is baked once per frame, by evaluating that single plug in a time context - skinned meshes and unrelated characters are never computed - while the node's own translate is evaluated **straight from its anim curves**. A drag therefore never re-evaluates the scene: measured in mayapy on 1,000 frames, redrawing after a key change takes **0.002 s against 0.15 s for Maya's Editable Motion Trail** (~70-90x), and one mouse move during a drag 3.4 ms. A dropped key lands **exactly** where it was dropped (`T = W * parentMatrix^-1 - c`, error 1e-16), partial keys are filled shape-preservingly first, and the whole drag - filled keys included - is **one Ctrl+Z** through a small undo command that hands Maya the accumulated `MAnimCurveChange`. Drawing is a VP2 draw override on a locator that is never saved and never enters the undo queue; it is even removed just before a save, because measuring showed Maya writes the plugin's `requires` line whenever such a node exists. Two of my own assumptions were corrected by measurement on the way: the pivot term is the constant `rotatePivot + rotatePivotTranslate` (not the pivot pushed through the world matrix, which is 0.43 off once scale is not 1), and a faster "move the time and read the plug" bake was dropped because it returned stale values (106 headless checks).
  The **Speed tab (v01.04)** draws the path's **speed graph** (distance per frame, position, acceleration) and lets the animator right-drag over it to **even out the timing** - the **path keeps its shape and the keys keep their frames**, the poses slide along the path and a hold stays a hold at the same spot (a time warp τ(t) = s₀⁻¹(∫v′), arc length conserved piece by piece between holds). The hard part was the refit: turning "this value on every frame" back into Maya curves **while keeping the animator's keys**. I confirmed with a mayapy golden test that a Maya anim curve is a Bezier with handles (x·fps/3, y/3) (24/30/60 fps, cm/m, weighted and not: error 1e-11); with the handle lengths fixed the value is **linear in the slopes**, so the slopes come from one least-squares solve and keys are added only where the tolerance is exceeded (weighted tangents are split exactly with de Casteljau). Measurement reshaped the design several times - a hold that drifted by 0.02 went to 1e-14 once the tangents on the unchanged side are left alone, and retiming a rotation with only two keys went from 0.7° to 0.04° with a boundary-key retry. Because Ctrl+Z in Maya goes to the viewport, the planned "one undo per session" became **one undo per stroke**; targets are always computed from the original path and only the difference is added to the curves, so repeated strokes never drift (128 new checks).
- **`A00420_Wrapper`** — **wraps a mesh onto another mesh of different topology, guided by curves** (the equivalent
  of Wrap3D's `SelectPointPairs` + `Wrapping`). The source keeps its own topology; only its vertices move until its
  shape matches the target. Wrap3D builds that correspondence by picking **points** one at a time, but on a face the
  features that actually matter — lips, eye rims, the nose line — are **lines**, so the guides here are **curve pairs**:
  one curve becomes dozens of correspondence points, which is far less hand-work.
  - **A two-stage pipeline**: ① the curve correspondences drive a **thin plate spline** that warps the whole source
    and **lines the features up**, then ② the warped mesh is iteratively projected onto the closest points of the
    target surface (non-rigid ICP) to **pick up the detail**. Projection alone drags upper-lip vertices onto the lower
    lip; warping alone leaves the unguided cheeks and forehead off the surface — the two stages are a pair.
  - **The two mistakes curve pairs always produce are fixed automatically**: curves running in opposite **directions**,
    and closed curves (eye/mouth loops) whose **start point (seam)** differs so the whole loop comes out rotated.
    Both curves are normalised by their own centre and scale (so meshes of different size and position still compare)
    and the best of the forward/reversed × start-point candidates is chosen. Whether the correspondence is right is
    **shown as lines drawn between matching samples** before anything is wrapped.
  - Headless benchmarking picked `MMeshIntersector` for the closest-point queries — **8x faster** than
    `MFnMesh.getClosestPoint` over 20,000 queries — and moving the coordinate transforms out of the Python loop into
    numpy gets **32,222 source vertices against 39,802 target vertices, 8 projection passes, done in 0.98 s**.
- **`A00400_CurveTool`** — **curve work across three categories of tabs** (Create / Edit / Display). Builds a
  curve along the **selected mesh edges** (one curve per connected run of edges, direction unified across them)
  and adjusts curve **line width** live (one undo step per drag). Several tabs were added on top.
  - **From Hair** — **replaced a Houdini step in the hair-rigging pipeline.** Strand curves used to come from a
    Houdini graph (SideFX Labs `straight_skeleton_3d`, which shrinks each strand through a VDB) and travel to Maya
    as Alembic. I analysed the .hip (unpacked the cpio, opened the locked HDA in hython, cooked it: **71.5 s** for
    149 strands, 3 strands with no curve, 2 split into noise fragments) and measured the input instead: every
    strand is a quad tube open at the root and fan-closed at the tip. So the centerline is just the centroid of
    each **edge ring counted from the open border** — the root is known, so `cv[0] = root` for free. A
    surface-distance (Dijkstra) slicing fallback covers irregular or closed meshes. Result on the same 149 strands:
    **~1 s, 148 curves + 1 degenerate piece filtered, mean distance to the Houdini curves 0.11 cm**, size / length
    filters, and a hand-off that puts each joint exactly on a CV. Two measured traps: a two-vertex tip read as a
    false branch (fixed with a minimum branch length), and edge-only distances on a quad grid over-estimate the
    path around the tube, so the far "end" of a closed strand landed on a ring vertex instead of the pole (fixed
    by measuring across face diagonals). 66 mayapy checks including a golden comparison against the Houdini output.
  - **Ribbon** — builds the flat NURBS surface riggers call a ribbon along each listed curve: the curve's own
    CVs, degree and knots become U, and rows offset by ±width/2 become V, so the result is **CV-for-CV identical
    to lofting two offset copies** (checked against a hand-made sample). `Auto` direction takes the normal of
    the curve's best-fit plane (a pure-Python 3x3 Jacobi, since Maya 2023's mayapy has no numpy), with a
    documented fallback for straight lines. One measured trap shaped the implementation: `cmds.surface` is
    **not undoable**, so the ribbon is built from two temporary curves and a history-free `loft` — all undoable,
    one Ctrl+Z removes just the ribbon. 75 headless checks against Maya's own loft on open, periodic and
    degree-1/2 curves.
  - **Wrap** — makes one curve take the shape of another **even when the two have different CV counts**. Maya's
    stock `wrap` deformer is too unstable between curves to be usable in production, so instead of a deformer
    this wires up **`rebuildCurve` + `blendShape`**: rebuilding the driver at the driven curve's span/degree
    yields exactly the driven curve's CV count, which makes it a valid blendShape target — and it stays a node
    graph, so it is **live** (max deviation **0.0013** for a 12-CV curve following a 4-CV one). The driven curve
    gets a **0–1 envelope attribute** that blends between its own shape and the wrapped one. A trap found by
    measurement: the `rebuildCurve` node **does not follow the source transform** (only its CV edits), so the
    geometry is fed in local space and the space change is applied separately as
    `driver.worldMatrix × driven.worldInverseMatrix`. Mismatched forms (open vs periodic) build a blendShape
    **without any error** yet produce a broken shape, so they are refused up front, and the achieved accuracy
    (max/avg deviation) is always reported.
  - **Points to Curve** — draws one curve through the **world positions of listed objects, joints or
    components**, in list order. It can pass **exactly through** every position (edit-point curve) or **relax**
    them with a Laplacian. The relaxation is built as "compute the fully relaxed result once, then interpolate
    linearly" so the deviation tracks the slider **proportionally** — scaling the strength directly makes the
    iterations compound so that most of the change happens in the first 25 % of travel, and reducing
    `rebuildCurve` spans turned out not to be monotonic at all (both measured).
  - **Smooth** — smooths or roughens the selected CVs with a **live slider**. It reuses the result of Maya's own
    `Curves > Smooth` (at multiplier 1 the result is **identical** to it) and adds what that command cannot do:
    **Rough** (the command silently ignores a negative smoothness) and **soft-selection falloff**. A field report
    of "the curve stops responding while I drag" led to the real cause: **`cmds.smoothCurve` clears the active
    selection** — even when run on a throwaway curve — so after the first tick there was nothing left to apply
    to. The selection is now saved and restored around the command. Related: Maya never moves the **end CVs** of
    a curve, so the tool counts and reports **how many CVs actually moved** and explains why when that is zero
    (no silent no-ops). **Closed (periodic) curves** were refused outright by Maya
    (`Cannot smooth CVs on periodic curves`) and used to be skipped; rather than bolting on a separate laplacian
    smoother — which would make open and closed curves *feel* different — the CV list is **wrapped around into a
    padded open temporary curve**, Maya's own `smoothCurve` runs on that, and only the middle window is read back.
    Maya's end-pinning then happens entirely inside the padding, so the seam smooths like any other stretch of the
    curve. The result matches Maya's interior stencil (`[-1/18, 2/9, 2/3, 2/9, -1/18]` at degree 3, recovered by
    probing the command with impulse inputs) applied **cyclically**, to `8.9e-16`.
  - **Shape Transform** — scales, moves and rotates the **curve shape itself** around **each curve's own
    pivot**, which is what resizing a control actually means: the same result as picking every CV and using the
    Scale / Move / Rotate tool, while the transform's `translate` / `rotate` / `scale` channels **stay at their
    defaults** (a control with baked-in channel values is a broken control). Each of the three is ticked on or
    off separately, per axis. The maths runs in **object space about the transform's rotate pivot**, so the same
    numbers typed for a left and a right control change each of them along its **own** axes. Verified headless
    against Maya itself — CV-by-CV identical to `cmds.scale` / `move` / `rotate` on the whole CV set across
    moved pivots, rotated transforms, negative (mirroring) scales and degree-1 curves — which is also how I
    found that **`-pivot` is read in world space even when `-objectSpace` is passed**. Writing goes through one
    `cmds.curve(replace=True)` call per shape, because the API's `setCVPositions` leaves nothing on the undo
    queue and `setAttr .controlPoints` turns into a **tweak** rather than an absolute position as soon as the
    curve has history.
- **`A00040_file_exporter_V02`** — export automation: type filters (applied through group hierarchies), referenced-mesh handling, and a choice of flattening to scene root or preserving hierarchy.
- **`A00480_FileTool`** — **merged file import / export / path features that lived in two tools into one tabbed window**
  (Export / Import / Path / Reference). The Reference tab lists the open scene's references as a tree, **nested references
  included**, and opens the chosen files in File Explorer or copies their paths. When moving the exporter I **checked the result against the original** rather than assuming it:
  the same scene exported with four option combinations through both tools gave **identical file lists, identical hierarchies
  when the FBX files were re-imported, and identical logs** (verified in mayapy). Pasted-path cleanup moved from the UI into
  the core so it can be tested without Maya, and a missing FBX plugin is now reported in the log instead of raising.
- **`A00440_SetTool`** — **set algebra between Maya object sets whose elements are components**: union `∪`,
  intersection `∩` and difference `∖`, folded over any number of sets in list order. On top of those it can
  **split a set in two** using the current scene selection — in set-theoretic terms `{A∖S, A∩S}` is the
  **partition of A induced by S**, with `A = (A∖S) ⊔ (A∩S)`. The whole thing hinges on **name
  canonicalisation**: Maya calls the same component `pCube1.vtx[0:2]`, `pCube1Shape.vtx[1]` or
  `|grp1|pCube1.vtx[1]` depending on where it comes from, so every read is normalised to one form before any
  string-set operation (verified headless that picking through the shape still normalises to the transform's
  long name). The algebra itself is kept **free of Maya** so it can be tested on its own, and mixed component
  types are allowed rather than blocked — a vertex set `∩` an edge set is simply empty — with a warning instead.
  It also answers the reverse question: **which sets do these objects belong to**. The sets found are listed, and
  picking a row selects **the set node itself** in the scene. That needed a fix in the shared list widget, because
  `cmds.select` **expands a set into its members**; I added a `noExpand` option (off by default, so none of the 133
  existing call sites change) and verified headless that `listRelatives` has the same trap — hand it a set and it
  returns the shapes of its members — so the lookup checks for a DAG node first. Component sets live on the
  **shape**, not on the transform, which the lookup queries as well (every non-intermediate shape, not just the
  first one).
- **`A00450_manipulatorTool`** — **live control over the axis thickness of the Move / Rotate / Scale
  manipulators** (three per-tool sliders plus a master that drives all three, and a `Reset`). I measured what
  Maya actually exposes before designing it: everything lives on a single `manipOptions` command, and
  **`lineSize` clamps anything below 1.0 up to 1.0** (0 and −1 both land on 1.0), so every write is **read
  back** before it reaches the UI — the value you set is not always the value you get. The more important
  finding is that **per-tool thickness does not exist in Maya**: `manipMoveContext` and friends carry no size
  flags and `manipOptions` is global, so all three tools share one value. The tool therefore keeps three
  values and **pushes the right one into the global setting the moment the tool changes**
  (`scriptJob(ToolChanged)`), with the currently applied row marked in the UI so the workaround is visible
  rather than magic. Finally, since the point of the request was "easier to grab", I verified that **thickness
  and hit-testing are separate** — `lineSize` is what is drawn, `linePick` is what is hit — and exposed
  `Pick Radius` alongside it with that distinction written into the UI, because thickness alone does not
  actually achieve what was asked for.
- **`A00460_ControllerTool`** — **a tool for building keyframe-animation controllers**, in two hierarchy
  flavours: **FK and IK**. For every listed joint it builds a `zro > con > ctl > tgt` stack and links the stacks along the joint
  hierarchy, so rotating a control carries every joint below it the way FK should. Only the **top of each stack
  is `matchTransform`ed onto the joint while the rest stay at local zero**, so all four nodes overlap exactly —
  that is what makes "how far you moved the control" equal "the offset against the joint". The null types
  (`zro`/`con`/`tgt`) can each be turned off, and because the constraint driver is defined as **"the last node in
  the stack"**, switching `tgt` off hands that job to `_ctl` automatically (the descent is recursive, so a joint
  with several children branches into one stack per child). **Child stacks hang from `_ctl`, not `_tgt`** — the
  world result is identical, but `_tgt` has to stay a leaf for it to be movable or deletable on its own. And
  **"which nodes get a control" (Bone Root / Bone Chain) is split from "how the stacks are linked" (FK / IK)**
  as two independent axes, so all four combinations hold: IK puts every `_zro` at the top of the scene even when
  the listed objects have children, so the controls never carry each other. Walking the descendants and linking
  the stacks are **separate things** — Bone Root + IK still builds a control for every descendant, it just does
  not parent them. Constraints can be parent/point/orient/scale, but I
  verified headlessly that **parent together with point/orient makes two constraints fight over the same
  channels** — Maya rejects the second with `Object is already connected` — so the tool warns instead of
  blocking; the combination that is actually useful is `parent + scale`.
- **`A00470_MaterialTool`** — **checks material names against a naming convention kept as data rather than code**:
  one JSON profile per rule set (the first one being `MT_MANU_CH_<character>_<set>_<part>_<extra...>`), so a new
  convention is a new file, not a new branch in the tool — when the team added a fixed `CH` token to that rule, the
  change was one entry in the JSON and no code at all. When a **second rule** with a different part list (`MT_MANU_CH_<character>_<part>_<extra...>`) was needed later, that too was **one more file** - the combo box, the pattern display, the diagnosis and the typo suggestions all followed on their own. What the tool really had to get right is **how a name is
  matched against the rule**. Pairing token 1 with slot 1 collapses the moment a token is left out —
  `MT_SYN_Sett002_Pantss` is missing `MANU`, and read left to right every later token lands in the wrong slot, so
  the report claims everything is wrong and helps nobody. I aligned them with a **Needleman-Wunsch style DP** over
  three moves instead (pair a token with a slot / leave a slot empty / drop a token), scoring a repairable typo
  above an outright mismatch, so the tool reports what a person would actually say: three bad tokens **and one
  omitted `MANU`**. Every rule type also knows **how to repair itself** — nearest enum value by edit distance
  (`SYN -> SIN`, `Pantss -> Pants`), alpha/digit split and re-pad for `Sett002 -> Set002` — and the repaired tokens
  are assembled into a suggested name, with a headless test asserting that **every suggestion itself passes the
  rule** (a fix that is not itself valid is worse than no fix). Since the report exists to be handed to someone
  else, it goes to the clipboard by default.
- **`A00010_humanIKTool_V02`** — drives **HumanIK characterization** (declaring which joint fills which slot)
  one bone chain at a time, and the point of it is that **defining one side is enough — the other side is a
  single button**. The work of assigning the left arm and leg and then repeating the whole thing on the right
  disappears. Its input is not a list you prepare but **the slots already assigned in the scene**, read back
  from the character node. The one real design decision was *what evidence identifies the opposite node*, and I
  put **the side token in the name first**: it is **pose independent** (correct on a rigged, animated character,
  not just in T-pose), it holds on asymmetric rigs, and a human can audit the result from the names alone.
  **World-position mirroring** is the fallback for rigs with no naming convention, but that is **only correct in
  a symmetric pose**, so outside the tolerance the tool refuses to guess and **reports the actual distance as a
  failure** — quietly picking the wrong joint is the single risk of that method. Name matching inspects token
  boundaries rather than substituting text, so it catches `L_arm`, `arm_L`, `arm01L`, `LeftArm`, `myLeftArm`
  and leaves `elbow`, `clavicle`, `Larm` alone. The same resolver drives **controller mirroring (Custom Rig
  mappings)**, generating the opposite rig-control-to-effector mapping — where I found that HumanIK **pops a
  `confirmDialog` on a locked controller, stalling a batch in a modal**, so the tool checks the locks itself and
  skips just that row. A **Preview** shows *what → where → on what evidence* as a table before anything is
  touched, and selecting a row selects the target in the scene. It also fixed an existing bug:
  **`setCharacterObject` does nothing but print a warning when the character has a Control Rig, and raises no
  exception**, so the tool had been reporting those as assigned — it now blocks up front and **reads the
  connection back** to judge every assignment.
- **`A00050_uvTool`**, **`A00030_quickTool_V02`** (PySide rewrite of the legacy `maya.cmds` quick tool - same buttons and behaviour, but results go to a log panel inside the window instead of the script editor, and the logic moved into `core`), **`A00330_NamingTool`** (legacy naming tool port + Quick Rename. **Insert** puts text at the **n-th position** of every listed name (negative counts from the end); a **preview table** that never touches the scene shows the inserted text in green, and nothing is renamed until Apply. Names Maya would silently alter (leading digit, spaces) and clashes under the same parent are flagged up front, and parents and children can be listed together - the **deepest node is renamed first**, so no stored path goes stale), **`A00310_SearchTool`** (select by **type, name or state in the scene** - the state rules live in a registry as data, so a new rule is **one function plus one line of registration** and the UI is untouched), **`A00360_SortTool`** (sort by world X/Y/Z, name, type or **selection order** and reorder the Outliner).
- **`A00610_PmxImporter`** — imports MMD models (**PMX**) **straight into Maya**, with no Blender / CATS / FBX round trip — skinned mesh, 436 joints, 52 blendShape targets, materials and textures in 1.4 s.
  The PMX binary is parsed directly (2.0/2.1, physics sections included), and the coordinate, UV and winding conversions were **not guessed but matched numerically against the existing pipeline's output (CATS → FBX)**
  (positions within 2.8e-5 cm, UVs and all 33,528 faces identical, morph deltas within 1e-4, and a posed elbow matches deformation computed directly from the PMX weights to 7.6e-6).
  Measuring also exposed two Maya traps that the tool works around: **textures whose path has characters outside the system code page (cp949) do not load** (copied under reversible FBXASC names), and
  **`.ma` files turn those characters into `?`** (original names and data are stored as ASCII). Node names are the PMX's own names, encoded with the same rule as FBX so they decode back to the original text,
  and the whole import is undone with **one Ctrl+Z**.
  It then rebuilds **MMD append (fuyo) bones** (leg D bones, twist bones, waist cancel - 30 bones; this model carries all its leg weights on them, so without them the legs do not deform) as a quatNodes network.
  The "append first, own rotation second" order was confirmed in the three.js MMD source, and the append goes into the joint's `rotateAxis`, so **the `rotate` channels stay free for animators**.
  As ground truth, **Blender + mmd_tools runs headless and the same MMD pose is compared vertex by vertex** (legs and waist cancel match to 6.7e-4 cm);
  this also showed that mmd_tools itself approximates append with Euler channels (0.3 cm off when axes mix), so those cases are checked against the MMD rule directly. IK (approximate), MMD local-axis joint orientation and display-frame sets come with it.
- **`A00620_NameDecoder`** — Japanese and Chinese names that come in through FBX become `FBXASC227FBXASC129…` in Maya and cannot be read in the Outliner or Shape Editor.
  Measuring showed that Maya cannot hold Unicode node names (OpenMaya `setName` **silently ignores them**) while the FBX exporter turns FBXASC back into the original text,
  so the tool is read-only by design: **names stay as they are and are decoded in the tool window**.
  After a decoded name table and blendShape target weight sliders (`まばたき`), it gained a **"readable Outliner" tab with node-type icons and the DAG hierarchy** —
  Maya's built-in icon resources were measured and missing types fall back to an inherited type, and the shared filter widget gained a **hierarchy mode** (hits + their parents) that works on 25-deep joint chains.
  Maya queries are batched for large scenes: a synthetic 10k-node scene fills in 0.4 s. 110 tests (mayapy offscreen).

---

## 6. Pipeline infrastructure & shared framework (the tool that makes tools)

I designed the common foundation alongside the tools, not as an afterthought.

- **Shared Framework**
  - Reusable widgets (lists, buttons, combos) and **14 colour themes (qss)** unified across 21 Qt tools.
  - **UUID-backed object lists** — list↔scene selection survives duplicate names, renames and reparenting; rolled into the shared widget and inherited by 18 tools at once.
  - A shared `undo_chunk` convention so repeated scene edits collapse into **a single Ctrl+Z**.
  - `PathManager` (read/write path separation), Maya main-window parenting, module reloader.
  - **Rules that several tools share live in one file.** The left/right mirror tokens (`_l`<->`_r` ...) used to sit inside each tool, so the lists drifted apart silently; they now live in `Framework/rules/mirror_tokens.json`, read and written by both the animation tool's key mirror and the rigging tool's rig mirror. Name matching is decided on **token boundaries** rather than plain substring replacement - otherwise `arm_lower` becomes `arm_rower` and `_l` swallows `jnt_lf_01`.
  - **Build it once, then swap it into every tool - the shared log panel.** Every tool used to park its own read-only text box and pin its height; that is now one shared widget carrying **Expand (move the log into its own resizable window), Clear and Copy (the whole log)**, rolled into **all 47 PySide tools**. The swap came down to **two or three lines per tool** by design, not by luck: I first counted **every method the codebase actually calls on a log widget** (ten of them; zero type checks, zero `setStyleSheet` calls) and built the widget to answer to all of those names - so the **60-odd `append` / `appendPlainText` call sites were left untouched**. Height requests are forwarded to the **inner text**, not the container, so the button row cannot eat into the height the tool asked for and shrink the visible log (a trap the shared list widget had already taught me), and Expand **moves** the text rather than cloning it, so there are never two copies to keep in sync. The expanded window's `objectName` is derived from the tool's folder name, which keeps the four tools that ship side-by-side versions (V01/V02/V03 running at once) from closing each other's windows. Verified headlessly (`mayapy` + offscreen Qt) by **constructing all 47 tool windows for real** and checking widget type, name uniqueness, HTML-coloured logs, where the height constraints landed, and an expand/collapse round trip.
  - **Same approach for menus - the shared menu bar.** The `Help` menu on top of every tool window is now a shared widget, and every tool got **`Copy Tool Name`** (copies the tool folder name to the clipboard) at once. Each tool changed **only the `QMenuBar()` line** - `addMenu("Help")` now returns the existing menu instead of making a second one, so existing items like `About` attach unchanged, and shared items are always sorted to **the bottom** when the menu opens. Shared items live in one registry file, so **one added line reaches all 42 PySide tools and 7 maya.cmds tools**.
  - **One rule for log colours too.** Log lines in the repo already followed a `[WARN]` / `[OK]` tag convention (55 files, `[WARN]` 233 times), yet only three tools coloured them - **with three different yellows**. The tag-to-colour map now lives in one file, `Framework/core/log_levels.py`, and the shared log panel paints with it, so **47 tools get the same colours with no tool code changed**. A yellow that reads on a dark background vanishes on the light themes, so each tag carries a **(dark, light) pair** - and since qss does not change `QPalette` (the background brightness cannot be read), the theme manager remembers the last theme it loaded. `QTextEdit` carrying the previous line's character format (**every line after the first `[WARN]` turned yellow**) is pinned down by a test.
  - **The framework sizes the window too - fit to the current tab.** Tab pages differ wildly in height, yet `QTabWidget` sizes itself to the **maximum over all pages, hidden ones included**, so every tool opened at a fixed height and scrolled its long pages. One shared object (`JUN_mod_tabFit_qt_v01`) now fixes that by **giving hidden pages a vertical size policy of `Ignored`, so the tab widget follows the current page only**, and resizes the window to that page on every tab change (width untouched; a page taller than the monitor's work area stops there and scrolls on its own). Because it attaches without replacing a single page widget, it went into **all 31 tabbed PySide tools at one line per tool**; the five tools that compute their opening width themselves simply switch it on after that computation. Two traps only measurement would have shown: **`QScrollArea.sizeHint()` is capped at 24 font heights** (regardless of `sizeAdjustPolicy`), so scrolled pages have to be re-added at content size, and the log panel takes a share of the spare height up to its maximum, so the **last few pixels are corrected by measuring the real viewport**. Verified headlessly by **opening all 31 windows for real and walking every one of their 131 pages, nested tabs included**, checking window height = content height, no scrolling needed and unchanged width.
  - Recurring Maya traps are fixed **once, in the framework, for every tool**: a shared shape-resolution helper replaced the `extendToShape` pattern across **6 tools** in one pass, removing the `kInvalidParameter: Object is incompatible` failures it caused on meshes carrying more than one shape node.
- **Deployment / install system**
  - **Drag-&-drop shelf install** — drop a `.py` onto the Maya viewport and an icon shelf button appears. Solved the `sys.modules` cache collision between tools with a per-tool unique install-file convention.
  - **A release that opens on someone else's PC.** On a PC that cloned the release repo, tools failed with `No module named 'config'`. It was not one tool's bug - entry files had been copied around, so **8 of the 11 released tools** shared the trap. All **61 entry files** now stop assuming a layout and **detect it themselves** (is a bundled `Framework` next to the tool?). With the dev tree removed from `sys.path`, every tool was released to a temp folder and imported cleanly (**62/62**). The same hunt found an install that **silently did nothing**: to avoid overwriting, the setup script numbered its file `userSetup_001.py`, but Maya only runs `userSetup.py` (now it swaps a marked block instead). Also fixed: 55 drop installers dying on shelf **separators** (never reproducible on a shelf without one), and git output (UTF-8) vs console (cp949) encoding.
  - **Taking a Maya shelf setup to another PC - `A00009_JUN_Tools_Loader`.** Pick shelves with checkboxes, save them into named profiles (plus a read-only `Default` = the running Maya's factory shelves), load a profile on another PC with an **Overwrite / Create** prompt per shelf, and sync profiles through a dedicated git repo with **Pull / Push** buttons that stage only the profiles folder. Shelves are kept as Maya's own `.mel` files so nothing is lost (separators, popup menus, double-click commands). Reading Maya's MEL sources first showed the traps: tabs never opened in a session have **zero buttons** (lazy loading), so saving them naively writes an empty shelf - the tool forces Maya's own `loadShelf` first; `deleteShelfTab` raises its own confirm dialog, so overwriting **empties the tab and re-runs the shelf procedure in place**, keeping its position. A real shelf on this PC already pointed at **another PC's icon paths**, so icons are bundled into the profile and the tools root is stored as a `{{JUN_ALL}}` token that keeps each path's separator style. Logic sits behind a backend interface, so save/load order, git (two clones of a bare remote = two PCs, conflicts, a Korean profile name) and the window were tested headlessly (25 + 13 + 17 checks); runs on Maya 2023+.
  - **PyInstaller `.exe` builds**, a release builder (tool + framework + docs packaged automatically), and Windows taskbar icon handling.
- **Standalone pipeline utilities**
  - `A00210_FileManager` — file/version manager that **visualises file reference relationships as a node graph (Lineage)**, switches between Remote (Git) and Local (NAS) source modes, **captures and recreates folder structures** (files included, restored as **0-byte placeholders** with a marker appended to the name so they can never be mistaken for the real scene — the tool never shares actual scene files; since v01.60 saved structures live in a **shared library independent of profiles**, grouped into user categories and shared with a dedicated Push / Pull that commits only that folder - each category is its own file referenced by id, so several PCs can add categories at the same time without git conflicts), and records thumbnails and logs. (`A00211_RefLineage` exports a Maya scene's reference graph straight into it.) Its **Maya > Reference** tab (v01.35) batch-processes scene files on disk: pick Maya files in a folder tree, list the references they use (nested references fold under their parent), check the ones to bake in and the tool **opens each file, imports those references (nested ones too), merges namespaces, backs the original up and saves it in place**. The app runs outside Maya, so that work is handed to a small worker started with **`mayapy`** in the background and followed through a line protocol on its stdout (log / progress / result, cancel through a flag file at a file boundary). Two Maya facts shaped it and were measured in mayapy rather than assumed: an unloaded reference cannot be imported (load first), and a scene opened with `loadReferenceDepth none` saves its untouched references **as unloaded** - so scanning opens files that way for speed, but importing opens them normally to keep the saved load state. The **Maya > Export** tab (v01.41) takes the same file list through a **set rule** (one json per rule - e.g. the set `Bake` that holds the avatar's root bone, matched by leaf name so it is found at the top level or inside another set, even in a reference), shows each file's playback range / fps / Maya version, and then **bakes translate · rotate · scale of the set's members and all descendants with one `bakeResults` call and exports one FBX per file** (or exports without baking). Before baking it imports loaded references and removes namespaces (measured: FBX keeps `CHN:root` otherwise), and a top bone that sits under a group is **moved to the scene root with its world motion baked through a temporary locator** - exact even when the group is animated. Output names come from a Find / Replace + Insert rule with a live preview, existing FBX files are confirmed with Overwrite / Cancel, and the Maya files themselves are never saved. The **Maya > File Date** tab (v01.54) reuses the same folder tree to check `.ma` / `.mb` / `.fbx` files and **changes only their modified date** (today by default, each file keeps its own time of day unless one is set) without opening the files - contents and size stay byte-identical, with a preview of the new date per file and an undo of the last change. The **Sync** tab (v01.47) tracks which PC holds the latest copy of each work file when several PCs share one project path through a junction (files move by hand, e.g. via Google Drive): every PC writes only its own **manifest** (path · size · time · SHA-256 · a short hash history) to the data repo, so git never conflicts, and the tab marks each file **Missing / Outdated / Ahead / Only here / Conflict** per PC. The verdict comes from hashes and history rather than timestamps (a Drive download resets the modified time); unchanged files are not re-hashed (320 files / 13.9 GB rescanned in 0.03 s), and multiple roots with per-PC paths, shared or per-PC excluded folders and shared friendly PC names (the manifest keeps the computer name, so renaming never breaks history) are supported.
  - `A00220_BackupTool` — periodic and on-save **automatic backup** of watched files (crash insurance); targets are picked with a dialog or dragged in from File Explorer.
  - `A00240_PathTool` · `A00370_ToolLauncher` · `A00230_StartupTool` — launch frequently used folders/tools from buttons and profiles, auto-start them on Windows login, and **re-map paths automatically when the workstation changes**. PathTool also carries a **path tree** (filter by name or path, `Shift` to expand/collapse a whole branch, copy the absolute path, **Omit** to fold the first N fixed levels into one `...` row, junctions drawn in light red) that **reads a folder only when it is opened** and reads one level ahead on background threads, so huge or deep trees show and open instantly. A **Junction** tab wraps `mklink /J`: list source folders and target folders (n -> 1 or n -> n, drag & drop), preview every row with the reason it cannot be made, and remove junctions **without touching the original folders**.
- **Documentation** — every tool carries a usage guide, a CHANGELOG and a version file, backed by a daily WORKLOG.

---

## 7. What I want this work to say

1. **Cross-DCC problem solving.** Maya, Unreal and Houdini caches are stitched into one flow. Generating Unreal node text in particular proved to be a pragmatic way to automate large graph setups **without writing an engine plugin**.
2. **Modernising legacy assets.** Scattered MEL and single-file scripts were analysed, consolidated into Qt tools, verified for behavioural parity, and documented.
3. **Artist-first design.** A tool lives or dies at its UI: always-on-top pins, collapsible sections, sorting/search, colour customisation and undo safety were iterated on repeatedly because that is where artists' hands actually land.
   When features kept piling up and the tab bar only grew sideways, I **regrouped the tabs into category -> function, sorted by what each one changes** (`A00110` · `A00275` · `A00060_V03` · `A00290_V02`). Each regroup started as a written plan listing the **move map and the risks**, so nothing was lost on the way - and in `A00290_V02` that plan caught a timer that keyed off the **top-level tab index** and would have broken silently once the tabs nested.
4. **Reusable structure.** Because logic (core) and UI are kept apart, moving the KWI Creator from a standalone app into Maya reused the generation core untouched.

---

## 8. Docs · repository

- Per-tool guides: `JUN_All/docs/`
- Work journal: `JUN_All/docs/WORKLOG.md`
- Repository map and architecture overview: root `README.md`
