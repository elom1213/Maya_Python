# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-15
# A00275_skinTool_V01 - 스킨 마이그레이션 핵심 로직 (maya.cmds / maya.api, UI 비의존)
#
# 토폴로지가 다른 두 리깅 메시 A, B 사이에서 다음 2단계를 버튼 한 번으로 처리한다.
#   1) Transfer : mesh A 의 웨이트(+본)를 mesh B 로 전이 → B 가 A 의 joints 에 바인드
#   2) Move     : B 의 웨이트를 joints_a[i] → joints_b[i] 로 정확히 이동
# 결과적으로 B 는 자신의 본 joints_b 에 올바르게 바인드된다.
#
# 엔진 2종:
#   "kangaroo" : kangarooTabTools.weights 의 transferSkinCluster / moveSkinClusterWeights
#                를 체이닝 (사용자가 수동으로 누르던 Transfer/Move 버튼과 동일 결과).
#                Kangaroo Builder 플러그인이 import 가능해야 한다.
#   "native"   : cmds.copySkinWeights + maya.api setWeights 로 자체 구현 (플러그인 무의존).
#                Move 는 본 1:1 컬럼 이동(per-vertex 최근접 본/스무딩 없음)이라 단순하다.

import maya.cmds as cmds

from Framework.core.maya_undo import undo_chunk
from Framework.core import maya_shape
from Framework.core import maya_skin

from . import weight_transfer_manager as wt


class SkinMigrateManager:

    # UI 콤보와 인덱스 일치 (Kangaroo TransferMode 와 동일 순서)
    TRANSFER_MODES = [
        "Vertex Index",      # 0
        "Closest Vertex",    # 1
        "Closest Point",     # 2
        "Closest UV",        # 3
        "Closest UV Point",  # 4
        "Spikes",            # 5
    ]
    DEFAULT_TRANSFER_MODE = 2  # Closest Point

    # native 엔진에서 copySkinWeights 의 surfaceAssociation 으로 매핑.
    # (네이티브는 UV/Spikes 전용 모드가 없어 근사치로 대체한다.)
    _NATIVE_SURFACE_ASSOC = {
        0: "closestComponent",  # Vertex Index (근사)
        1: "closestComponent",  # Closest Vertex
        2: "closestPoint",      # Closest Point
        3: "closestPoint",      # Closest UV (근사)
        4: "closestPoint",      # Closest UV Point (근사)
        5: "closestPoint",      # Spikes (근사)
    }

    # ==================================================
    # Public
    # ==================================================

    @staticmethod
    def migrate(mesh_a, mesh_b, joints_a, joints_b, *,
                engine="kangaroo", transfer_mode=2,
                remove_unused=True, select_result=False, strict_joints=True,
                progress=None):
        """A → B 스킨 마이그레이션을 한 번에 수행.

        progress : `progress(done, total, message=None)` (v01.59) - 단계마다, Native 는 본마다.
        반환: (옮긴 본 쌍 수 int, 메시지 str). 메시지는 **줄마다 표식이 다를 수 있다**(줄바꿈으로 나뉜다) -
              `[OK]` 옮긴 쌍 수 / 표식 없는 세부 줄 / `[Warning]` 건너뛴 쌍. 하나도 못 옮기면 0 과 `[Error]`.
        """

        ok, msg = SkinMigrateManager._validate(
            mesh_a, mesh_b, joints_a, joints_b, strict_joints)
        if not ok:
            return (0, msg)

        logs = []
        skipped = []
        total = len(joints_a)
        moved = total
        label = "{0} -> {1}".format(SkinMigrateManager._leaf(mesh_a), SkinMigrateManager._leaf(mesh_b))
        # 게이지는 0 ~ 1 (엔진이 0 ~ 0.9, 정리가 나머지).
        stage = wt._stage(progress, 0, 1, label)

        try:
            with undo_chunk():
                if engine == "kangaroo":
                    SkinMigrateManager._run_kangaroo(
                        mesh_a, mesh_b, joints_a, joints_b, transfer_mode, logs, stage=stage)
                else:
                    moved = SkinMigrateManager._run_native(
                        mesh_a, mesh_b, joints_a, joints_b, transfer_mode, logs,
                        skipped=skipped, stage=stage)

                # 이동 후 weight 0 이 된 A 본을 정리 → B 는 B 본만 남는다.
                if remove_unused:
                    stage(0.92, "removing unused influences")
                    sc_b = SkinMigrateManager._find_skincluster(mesh_b)
                    if sc_b:
                        cmds.skinCluster(sc_b, edit=True, removeUnusedInfluence=True)
                        logs.append("Removed unused influences.")

                if select_result:
                    cmds.select(mesh_b, replace=True)
                else:
                    cmds.select(clear=True)
                stage(1.0, "done")
        except Exception as exc:
            return (0, "[Error] {0}".format(exc))

        lines = []
        if moved:
            lines.append("[OK] [{0}] {1} -> {2} : weights of {3} / {4} joint pair(s) moved to Joints B.".format(
                engine, mesh_a, mesh_b, moved, total))
        else:
            lines.append("[Error] [{0}] {1} -> {2} : no joint pair could be moved - {2} is bound "
                         "to the joints of {1}.".format(engine, mesh_a, mesh_b))
        if logs:
            lines.append("  ".join(logs))
        if skipped:
            # Strict 를 끄면 A 에 바인드되지 않은 From 본이 여기로 온다 - 옮길 웨이트가 없어 건너뛴다.
            names = [SkinMigrateManager._leaf(ja) for ja, _jb in skipped]
            shown = ", ".join(names[:10]) + (" (+{0} more)".format(len(names) - 10) if len(names) > 10 else "")
            lines.append("[Warning] {0} joint pair(s) skipped - the From joint is not an influence "
                         "of {1} (no weights to move): {2}".format(len(names), mesh_a, shown))
        return (moved, "\n".join(lines))

    # ==================================================
    # Classic ops (legacy JUN_PY_move_skinWeightTool_v01_04 의 원본 2버튼 이식)
    # ==================================================

    @staticmethod
    def move_joints_in_mesh(joints_from, joints_to, engine="kangaroo"):
        """Classic 'joints to joints in single mesh'.

        현재 Maya 선택의 메시 위에서 joints_from[i] → joints_to[i] 로 스킨
        웨이트를 이동한다(레거시 JUN_move_each_skin_weight 충실 이식). 메시는
        호출 전 사용자가 선택해 둔 것을 그대로 쓴다.

        engine="kangaroo" : Kangaroo moveSkinClusterWeights (플러그인 필요).
        engine="native"   : maya.api 로 본 컬럼 1:1 이동 (플러그인 무의존).
        """
        if not joints_from or not joints_to:
            return (0, "[Warning] Fill both From and To joint lists.")
        if len(joints_from) != len(joints_to):
            return (0, "[Warning] From ({0}) / To ({1}) joint count mismatch.".format(
                len(joints_from), len(joints_to)))

        if engine == "native":
            return SkinMigrateManager._move_joints_native(joints_from, joints_to)

        try:
            ktw = SkinMigrateManager._import_kangaroo(
                extra=" or switch the engine to 'Native'")
        except RuntimeError as exc:
            return (0, "[Error] {0}".format(exc))

        # A00020 검증 포맷: 키/값을 list-literal 문자열로 주면 Kangaroo 가
        # evalValueFromString 으로 풀어 본 이름으로 해석한다.
        x_joints = {
            "['{0}']".format(jf): "['{0}']".format(jt)
            for jf, jt in zip(joints_from, joints_to)
        }
        try:
            with undo_chunk():
                ktw.moveSkinClusterWeights(
                    xJoints=x_joints,
                    bDisableIslandCheck=True,
                    sChooseSkinCluster=None,
                    iSmoothBorderMask=1,
                )
        except Exception as exc:
            return (0, "[Error] {0}".format(exc))

        return (1, "[classic/kangaroo] Moved weights for {0} joint pair(s) on the "
                   "selected mesh.".format(len(joints_from)))

    @staticmethod
    def _move_joints_native(joints_from, joints_to):
        """Native: 현재 선택 메시의 skinCluster 에서 From 본 컬럼을 To 본 컬럼으로 이동.

        메시를 통째로 선택하면 전체 버텍스, **버텍스(컴포넌트)를 선택하면 그 버텍스만**
        옮긴다(v01.36~). 소프트 셀렉션이 켜져 있으면 falloff 비율만큼만 옮긴다
        (Transfer 탭과 같은 선택 파싱 - weight_transfer_manager.parse_target_selections).
        """
        targets = [t for t in wt.parse_target_selections() if wt._is_mesh(t[0])]
        if not targets:
            return (0, "[Warning] Select the skinned mesh (or its vertices) in the scene first.")
        mesh, vtx_ids, soft = targets[0]

        sc = SkinMigrateManager._find_skincluster(mesh)
        if not sc:
            return (0, "[Warning] '{0}' has no skinCluster.".format(mesh))

        missing = [j for j in (joints_from + joints_to)
                   if not cmds.objExists(j) or "joint" not in cmds.nodeType(j)]
        if missing:
            return (0, "[Warning] Not existing joint(s): {0}".format(", ".join(missing)))

        try:
            with undo_chunk():
                existing = SkinMigrateManager._influence_paths(sc)
                for jt in joints_to:
                    if SkinMigrateManager._long(jt) not in existing:
                        cmds.skinCluster(sc, edit=True, addInfluence=jt, weight=0.0)
                        existing.add(SkinMigrateManager._long(jt))
                moved, n_done = SkinMigrateManager._native_move_columns(
                    sc, mesh, list(zip(joints_from, joints_to)),
                    vtx_ids=vtx_ids, soft=soft)
        except Exception as exc:
            return (0, "[Error] {0}".format(exc))

        where = "all {0} vertices".format(n_done)
        if vtx_ids:
            where = "{0} selected vertices".format(n_done) + (" (soft)" if soft else "")
        return (1, "[classic/native] Moved {0} joint pair(s) on '{1}', {2}. "
                   "(uses maya.api setWeights; undo is one step)".format(
                       moved, SkinMigrateManager._leaf(mesh), where))

    @staticmethod
    def transfer_meshes(meshes_from, meshes_to, transfer_mode=2, engine="kangaroo", progress=None):
        """Classic 'meshes to meshes'.

        각 쌍에 대해 meshes_from[i] 의 skinCluster 를 meshes_to[i] 로 전이한다
        (레거시 JUN_transfer_meshes_to_meshes 충실 이식). 인덱스 순서로 짝짓는다.

        engine="kangaroo" : Kangaroo transferSkinCluster (플러그인 필요).
        engine="native"   : rebind + cmds.copySkinWeights (플러그인 무의존).
        progress          : `progress(done, total, message=None)` (v01.53) - 쌍마다, 그리고 쌍 안쪽 단계마다.
        """
        if not meshes_from or not meshes_to:
            return (0, "[Warning] Fill both From and To mesh lists.")
        if len(meshes_from) != len(meshes_to):
            return (0, "[Warning] From ({0}) / To ({1}) mesh count mismatch.".format(
                len(meshes_from), len(meshes_to)))

        if engine == "native":
            return SkinMigrateManager._transfer_meshes_native(
                meshes_from, meshes_to, transfer_mode, progress=progress)

        try:
            ktw = SkinMigrateManager._import_kangaroo(
                extra=" or switch the engine to 'Native'")
        except RuntimeError as exc:
            return (0, "[Error] {0}".format(exc))

        done = 0
        total = len(meshes_from)
        leaf = SkinMigrateManager._leaf
        try:
            with undo_chunk():
                for mesh_from, mesh_to in zip(meshes_from, meshes_to):
                    label = "{0} -> {1}".format(leaf(mesh_from), leaf(mesh_to))
                    # Kangaroo 는 쌍 하나를 한 번의 호출로 처리한다 - 그 안쪽 진행은 알 수 없다.
                    wt._stage(progress, done, total, label)(0.1, "transferring (kangaroo)")
                    cmds.select(clear=True)
                    cmds.select(mesh_to)
                    ktw.transferSkinCluster(
                        iMode=transfer_mode,
                        sChooseSkinCluster=None,
                        iSmoothBorderMask=1,
                        sFrom=[mesh_from],
                    )
                    done += 1
                    wt._report(progress, done, total, label)
        except Exception as exc:
            return (0, "[Error] {0} (after {1} mesh(es))".format(exc, done))

        return (1, "[classic/kangaroo] Transferred {0} mesh pair(s) (mode={1}).".format(
            done, SkinMigrateManager.TRANSFER_MODES[transfer_mode]))

    @staticmethod
    def _transfer_meshes_native(meshes_from, meshes_to, transfer_mode, progress=None):
        """Native: 각 쌍을 rebind + copySkinWeights 로 전이.

        To 메시의 **버텍스를 선택**해 두면 부분 전이가 된다(v01.36~).
          - 버텍스를 고른 To 메시 : 기존 skinCluster 를 두고 **선택 버텍스만** 바꾼다
                                    (소프트 셀렉션이면 falloff 로 블렌드). 나머지 버텍스는 그대로.
          - 통째로 선택한 To 메시 : 예전처럼 전체 전이.
          - 선택하지 않은 To 메시 : 건너뛴다.
        어느 To 메시에도 컴포넌트 선택이 없으면 선택과 무관하게 모든 쌍을 전체 전이(예전 동작).
        """
        partial = SkinMigrateManager._classic_partial_targets(meshes_to)
        prev_sel = cmds.ls(sl=True, l=True) or []
        surface_assoc = SkinMigrateManager._NATIVE_SURFACE_ASSOC.get(
            transfer_mode, "closestPoint")

        done = 0
        detail = []
        skipped = []
        total = len(meshes_from)
        try:
            with undo_chunk():
                wt._report(progress, 0, total, "{0} pair(s)".format(total))
                for seen, (mesh_from, mesh_to) in enumerate(zip(meshes_from, meshes_to)):
                    if not SkinMigrateManager._is_mesh(mesh_from):
                        return (0, "[Warning] '{0}' is not a mesh.".format(mesh_from))
                    if not SkinMigrateManager._is_mesh(mesh_to):
                        return (0, "[Warning] '{0}' is not a mesh.".format(mesh_to))
                    sc_from = SkinMigrateManager._find_skincluster(mesh_from)
                    if not sc_from:
                        return (0, "[Warning] '{0}' has no skinCluster.".format(mesh_from))

                    to_leaf = SkinMigrateManager._leaf(mesh_to)
                    label = "{0} -> {1}".format(SkinMigrateManager._leaf(mesh_from), to_leaf)
                    vtx_ids, soft = None, None
                    if partial is not None:
                        key = wt._mesh_transform(mesh_to)
                        if key not in partial:
                            skipped.append(to_leaf)
                            wt._report(progress, seen + 1, total, label + " (skipped)")
                            continue
                        vtx_ids, soft = partial[key]

                    stage = wt._stage(progress, seen, total, label)
                    # 버텍스 선택이 있어도 지킬 skinCluster 가 없으면 전체 전이로 바인드한다.
                    if vtx_ids and SkinMigrateManager._find_skincluster(mesh_to):
                        inf_from = cmds.skinCluster(sc_from, q=True, influence=True) or []
                        note = wt._transfer_one_native(
                            [mesh_from], inf_from, mesh_to, vtx_ids, soft,
                            surface_association=surface_assoc, stage=stage)
                    else:
                        SkinMigrateManager._native_transfer_mesh(
                            mesh_from, mesh_to, transfer_mode, stage=stage)
                        note = "whole"
                        if vtx_ids:
                            note += " (no skinCluster to keep)"
                    detail.append("{0}({1})".format(to_leaf, note))
                    done += 1
                    wt._report(progress, seen + 1, total, label)

                # copySkinWeights 를 위해 바꾼 선택을 되돌린다(같은 버텍스로 다시 누를 수 있게).
                existing = [s for s in prev_sel if cmds.objExists(s)]
                if existing:
                    cmds.select(existing, r=True)
        except Exception as exc:
            return (0, "[Error] {0} (after {1} mesh(es))".format(exc, done))

        msg = "[classic/native] Transferred {0} mesh pair(s) (mode={1}): {2}".format(
            done, SkinMigrateManager.TRANSFER_MODES[transfer_mode], ", ".join(detail))
        if skipped:
            msg += "  Skipped (not selected): {0}".format(", ".join(skipped))
        return (1 if done else 0, msg)

    @staticmethod
    def _classic_partial_targets(meshes_to):
        """To 메시 기준 선택 파싱. {To 트랜스폼 풀패스: (vtx_ids or None, soft or None)}.

        To 메시 중 어느 것에도 컴포넌트(버텍스) 선택이 없으면 None(= 전체 전이 모드).
        """
        to_keys = set()
        for m in meshes_to:
            if SkinMigrateManager._is_mesh(m):
                to_keys.add(wt._mesh_transform(m))

        picked = {}
        for mesh, ids, soft in wt.parse_target_selections():
            if mesh in to_keys:
                picked[mesh] = (ids, soft)
        if not any(ids for ids, _soft in picked.values()):
            return None
        return picked

    @staticmethod
    def _native_transfer_mesh(mesh_from, mesh_to, transfer_mode, stage=None):
        """mesh_from 의 skinCluster 를 mesh_to 로 전이(B 를 A 본으로 새로 바인드).

        stage : `weight_transfer_manager._stage` 가 만든 단계 보고 함수(없으면 보고 안 함, v01.53).
        """
        stage = stage or wt._no_stage
        stage(0.05, "binding to the source joints")
        sc_from = SkinMigrateManager._find_skincluster(mesh_from)
        inf_from = cmds.skinCluster(sc_from, q=True, influence=True) or []

        sc_to_old = SkinMigrateManager._find_skincluster(mesh_to)
        if sc_to_old:
            cmds.delete(sc_to_old)

        sc_to = cmds.skinCluster(
            inf_from + [mesh_to], toSelectedBones=True,
            name=SkinMigrateManager._leaf(mesh_to) + "_skinCluster")[0]

        surface_assoc = SkinMigrateManager._NATIVE_SURFACE_ASSOC.get(
            transfer_mode, "closestPoint")
        stage(0.30, "copying weights")
        cmds.copySkinWeights(
            sourceSkin=sc_from, destinationSkin=sc_to,
            noMirror=True, surfaceAssociation=surface_assoc,
            influenceAssociation=["name", "closestJoint", "oneToOne"])
        return sc_to

    # ==================================================
    # Validation
    # ==================================================

    @staticmethod
    def _validate(mesh_a, mesh_b, joints_a, joints_b, strict_joints):

        if not mesh_a or not mesh_b:
            return (False, "[Warning] Set both Source Mesh A and Target Mesh B.")

        if not SkinMigrateManager._is_mesh(mesh_a):
            return (False, "[Warning] Source A '{0}' is not a polygon mesh.".format(mesh_a))
        if not SkinMigrateManager._is_mesh(mesh_b):
            return (False, "[Warning] Target B '{0}' is not a polygon mesh.".format(mesh_b))

        if mesh_a == mesh_b:
            return (False, "[Warning] Source A and Target B are the same mesh.")

        sc_a = SkinMigrateManager._find_skincluster(mesh_a)
        if not sc_a:
            return (False, "[Warning] Source A '{0}' has no skinCluster.".format(mesh_a))

        if not joints_a or not joints_b:
            return (False, "[Warning] Fill both Joints A (From) and Joints B (To).")

        if len(joints_a) != len(joints_b):
            return (False, "[Warning] Joints A ({0}) / Joints B ({1}) count mismatch.".format(
                len(joints_a), len(joints_b)))

        missing = [j for j in (joints_a + joints_b)
                   if not cmds.objExists(j) or "joint" not in cmds.nodeType(j)]
        if missing:
            return (False, "[Warning] Not existing joint(s): {0}".format(", ".join(missing)))

        # joints_a 가 실제로 A 의 인플루언스인지 확인 (순서 실수/오타 조기 발견).
        inf_a = SkinMigrateManager._influence_paths(sc_a)
        not_bound = [j for j in joints_a if SkinMigrateManager._long(j) not in inf_a]
        if not_bound and strict_joints:
            return (False,
                    "[Warning] These From-joints are not bound to A "
                    "(check order/names, or turn off Strict): {0}".format(
                        ", ".join(not_bound)))

        same = [ja for ja, jb in zip(joints_a, joints_b)
                if SkinMigrateManager._long(ja) == SkinMigrateManager._long(jb)]
        if same:
            return (False,
                    "[Warning] Joints A and Joints B hold the same joint(s): {0}".format(
                        ", ".join(same)))

        return (True, "")

    # ==================================================
    # Engine : Kangaroo (사용자 수동 워크플로우와 동일)
    # ==================================================

    @staticmethod
    def _run_kangaroo(mesh_a, mesh_b, joints_a, joints_b, transfer_mode, logs, stage=None):

        stage = stage or wt._no_stage
        ktw = SkinMigrateManager._import_kangaroo(
            extra=" or switch the engine to 'Native'")

        # --- Step 1 : Transfer A -> B (B 를 A 의 본으로 새로 바인드) ---
        # Kangaroo 는 단계 하나가 호출 하나다 - 그 안쪽 진행은 알 수 없다.
        stage(0.05, "transferring (kangaroo)")
        ktw.transferSkinCluster(
            _pSelection=[mesh_b],
            sFrom=[mesh_a],
            iMode=transfer_mode,
            bAutoCreateNewSkinCluster=True,
        )
        logs.append("Transfer done (mode={0}).".format(
            SkinMigrateManager.TRANSFER_MODES[transfer_mode]))

        # --- Step 2 : Move joints A[] -> B[] ---
        # A00020 검증된 포맷: 키/값을 list-literal 문자열로 주면 Kangaroo 가
        # evalValueFromString 으로 풀어 본 이름으로 해석한다.
        x_joints = {
            "['{0}']".format(ja): "['{0}']".format(jb)
            for ja, jb in zip(joints_a, joints_b)
        }
        stage(0.50, "moving {0} joint pair(s) (kangaroo)".format(len(joints_a)))
        ktw.moveSkinClusterWeights(
            _pSelection=[mesh_b],
            xJoints=x_joints,
            bDisableIslandCheck=True,
            sChooseSkinCluster=None,
            iSmoothBorderMask=1,
        )
        logs.append("Move done ({0} joint pair(s)).".format(len(joints_a)))

    # ==================================================
    # Engine : Native (cmds.copySkinWeights + maya.api setWeights)
    # ==================================================

    @staticmethod
    def _run_native(mesh_a, mesh_b, joints_a, joints_b, transfer_mode, logs,
                    skipped=None, stage=None):
        """반환: 옮긴 본 쌍 수. 못 옮긴 쌍 `(ja, jb)` 는 `skipped` 리스트에 담는다."""

        stage = stage or wt._no_stage
        stage(0.02, "binding to the source joints")
        sc_a = SkinMigrateManager._find_skincluster(mesh_a)
        inf_a = cmds.skinCluster(sc_a, q=True, influence=True) or []

        # --- Step 1 : Transfer A -> B ---
        # B 에 기존 skinCluster 가 있으면 제거하고, A 의 본으로 새로 바인드.
        # (skinCluster 명령에는 unbind 플래그가 없으므로 노드를 직접 삭제해 디태치한다.)
        sc_b_old = SkinMigrateManager._find_skincluster(mesh_b)
        if sc_b_old:
            cmds.delete(sc_b_old)

        sc_b = cmds.skinCluster(
            inf_a + [mesh_b], toSelectedBones=True,
            name=SkinMigrateManager._leaf(mesh_b) + "_skinCluster")[0]

        surface_assoc = SkinMigrateManager._NATIVE_SURFACE_ASSOC.get(
            transfer_mode, "closestPoint")
        # copySkinWeights 한 번 안의 진행은 마야가 주지 않는다 - 그동안 이 글자가 떠 있다.
        stage(0.08, "copying weights")
        cmds.copySkinWeights(
            sourceSkin=sc_a, destinationSkin=sc_b,
            noMirror=True,
            surfaceAssociation=surface_assoc,
            influenceAssociation=["name", "closestJoint", "oneToOne"],
        )
        logs.append("Transfer done (copySkinWeights, surface={0}).".format(surface_assoc))

        # --- Step 2 : Move joints A[] -> B[] (본 1:1 컬럼 이동) ---
        # B 에 To 본을 인플루언스로 추가(weight 0)한 뒤, 가중치 컬럼을 옮긴다.
        # 본은 **풀패스**로 구별한다. 끝 이름(leaf)으로 보면 A 본과 B 본의 이름이 같을 때
        # (다른 그룹 · 다른 네임스페이스의 같은 이름) B 본이 "이미 있다" 로 읽혀 추가되지 않고,
        # 컬럼 이동도 제자리라 B 가 A 본에 남는다(v01.58 수정).
        existing = SkinMigrateManager._influence_paths(sc_b)
        n_b = len(joints_b)
        for i, jb in enumerate(joints_b):
            stage(0.40 + 0.25 * i / n_b, "adding joint {0} ({1}/{2})".format(
                SkinMigrateManager._leaf(jb), i + 1, n_b))
            if SkinMigrateManager._long(jb) not in existing:
                cmds.skinCluster(sc_b, edit=True, addInfluence=jb, weight=0.0)
                existing.add(SkinMigrateManager._long(jb))

        # 못 옮긴 쌍(From 본이 A 의 인플루언스가 아님 - Strict 를 끈 경우)은 에러가 아니다 :
        # 옮길 웨이트가 없을 뿐이라 건너뛰고 알린다. 나머지 쌍과 뒤 단계(Remove unused)는 그대로 간다.
        def move_stage(fraction, text=None):
            stage(0.65 + 0.25 * fraction, text)

        moved, _n = SkinMigrateManager._native_move_columns(
            sc_b, mesh_b, list(zip(joints_a, joints_b)), skipped=skipped, stage=move_stage)
        logs.append("Move done (native column move).")
        logs.append("(Native move uses maya.api setWeights; not granularly undoable.)")
        return moved

    @staticmethod
    def _native_move_columns(sc_name, mesh, pairs, vtx_ids=None, soft=None,
                             skipped=None, stage=None):
        """maya.api 로 전체 웨이트 행렬을 읽어, From 본 컬럼을 To 본 컬럼에 더하고
        From 컬럼을 0 으로 만든 뒤 다시 쓴다 (본 1:1 이동).

        vtx_ids : 주면 그 버텍스만 읽고 쓴다(나머지는 건드리지 않음). None 이면 전체.
        soft    : {vtx: falloff} - 주면 From 웨이트의 그 비율만 To 로 옮긴다.
        skipped : 리스트를 주면 못 옮긴 쌍 `(ja, jb)` 을 담는다(본이 인플루언스가 아니거나 같은 본).
        stage   : `stage(fraction, text)` - 쌍마다 부른다(없으면 보고 안 함, v01.59).
        반환    : (옮긴 본 쌍 수, 처리한 버텍스 수)

        주의: MFnSkinCluster.setWeights 는 일반적으로 Ctrl+Z 로 세밀하게 되돌릴 수 없다.
        세밀한 undo 가 필요하면 Kangaroo 엔진을 권장한다.
        """
        from maya.api import OpenMaya as om
        from maya.api import OpenMayaAnim as oma

        sel = om.MSelectionList()
        sel.add(sc_name)
        fn = oma.MFnSkinCluster(sel.getDependNode(0))

        # 메시 dagPath + 전체 버텍스 컴포넌트.
        # 셰이프는 **그 skinCluster 가 변형하는 것**으로 확정한다. extendToShape 로
        # 잡으면 셰이프가 여럿인 트랜스폼에서 엉뚱한 셰이프가 나와 getWeights 가
        # "(kInvalidParameter): Object is incompatible with this method" 로 죽는다.
        dag = maya_shape.shape_dag(mesh, deformer=sc_name)

        n_all = maya_shape.vertex_count(mesh, deformer=sc_name)
        if vtx_ids:
            ids = sorted({v for v in vtx_ids if 0 <= v < n_all})
        else:
            ids = list(range(n_all))
        n_verts = len(ids)
        if not n_verts:
            return 0, 0
        comp_fn = om.MFnSingleIndexedComponent()
        comp = comp_fn.create(om.MFn.kMeshVertComponent)
        comp_fn.addElements(ids)

        # influenceObjects() 순서 = getWeights 의 컬럼 순서 = get/setWeights 에 넘길
        # **물리** 인덱스. logical index(indexForInfluenceObject)를 넘기면 undo 등으로
        # 인덱스가 듬성해진 skinCluster 에서 죽는다(Framework.core.maya_skin 참고).
        infl_dags = fn.influenceObjects()
        inf_count = len(infl_dags)
        # 컬럼은 **풀패스**로 찾는다(끝 이름이 같은 본을 구별, v01.58).
        path_to_col = {}
        for i in range(inf_count):
            path_to_col[infl_dags[i].fullPathName()] = i
        infl_indices = maya_skin.weight_indices(inf_count)

        # MDoubleArray, 길이 = n_verts * inf_count. 행 순서 = comp 의 ids 순서.
        weights, _ = fn.getWeights(dag, comp)
        falloff = [soft.get(v, 0.0) for v in ids] if soft else None

        stage = stage or wt._no_stage
        n_pairs = len(pairs)
        moved = 0
        for i, (ja, jb) in enumerate(pairs):
            stage(0.9 * i / n_pairs, "moving {0} ({1}/{2})".format(
                SkinMigrateManager._leaf(ja), i + 1, n_pairs))
            ca = path_to_col.get(SkinMigrateManager._long(ja))
            cb = path_to_col.get(SkinMigrateManager._long(jb))
            if ca is None or cb is None or ca == cb:
                if skipped is not None:
                    skipped.append((ja, jb))
                continue
            for r in range(n_verts):
                base = r * inf_count
                w = weights[base + ca]
                if w != 0.0:
                    if falloff is not None:
                        w *= falloff[r]
                    weights[base + cb] += w
                    weights[base + ca] -= w
            moved += 1

        stage(0.92, "writing weights")
        fn.setWeights(dag, comp, infl_indices, weights, False)
        return moved, n_verts

    # ==================================================
    # Helpers
    # ==================================================

    @staticmethod
    def _import_kangaroo(extra=""):
        """kangarooTabTools.weights 를 lazy import. 실패 시 RuntimeError.

        외부 3rd-party Kangaroo Builder 플러그인이라 import 가능해야 한다.
        """
        try:
            import kangarooTabTools.weights as ktw
            return ktw
        except Exception:
            raise RuntimeError(
                "Kangaroo plugin not importable (kangarooTabTools). "
                "Load Kangaroo Builder first{0}.".format(extra))

    @staticmethod
    def _long(name):
        """노드의 풀패스. 같은 끝 이름의 본을 구별하는 기준(못 풀면 받은 이름 그대로)."""
        found = cmds.ls(name, long=True) or []
        return found[0] if len(found) == 1 else name

    @staticmethod
    def _influence_paths(sc):
        """skinCluster 인플루언스의 풀패스 집합."""
        return set(cmds.ls(cmds.skinCluster(sc, q=True, influence=True) or [], long=True) or [])

    @staticmethod
    def _leaf(name):
        """fullpath/namespace 를 떼어낸 leaf 본 이름."""
        return name.split("|")[-1].split(":")[-1]

    @staticmethod
    def _is_mesh(node):
        if not cmds.objExists(node):
            return False
        if cmds.objectType(node) == "mesh":
            return True
        shapes = cmds.listRelatives(node, shapes=True, type="mesh", fullPath=True) or []
        return bool(shapes)

    @staticmethod
    def _find_skincluster(mesh):
        """메시 히스토리에서 skinCluster 노드를 찾아 반환(없으면 None)."""
        if not cmds.objExists(mesh):
            return None
        history = cmds.listHistory(mesh, pruneDagObjects=True) or []
        skins = cmds.ls(history, type="skinCluster") or []
        return skins[0] if skins else None
