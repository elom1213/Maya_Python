# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-10
# Framework - 씬 정리(cleanup) 공용 함수. A00600_SceneCleanup 이 쓰고, 다른 툴도 그대로 쓸 수 있다.
#
#   delete_display_layers()   디스플레이 레이어 전부 (defaultLayer · 레퍼런스 레이어 제외)
#   delete_animation_layers() 애니메이션 레이어 전부 - **루트(BaseAnimation)까지** 지워 Layer Editor 에 안 보이게
#   delete_namespaces()       네임스페이스 전부 - 노드는 루트로 옮겨 남긴다 (레퍼런스 네임스페이스 · 그 부모 제외)
#   delete_joint_keys()       모든 조인트의 키프레임 전부 (드리븐 키 · 레퍼런스 파일 안의 커브 제외)
#   delete_unused_nodes()     Hypershade > Edit > Delete Unused Nodes 와 같은 것 = MEL MLdeleteUnused 그대로
#   refresh_layer_editors()   GUI 의 Layer Editor Anim 탭 다시 그리기 (없으면 아무것도 안 함)
#
# 모두 CleanupResult(removed, warnings) 를 돌려준다. 메시지(warnings)는 UI 로그에 붙으므로 영어.
# 실측 근거는 docs/plans/A00600_SceneCleanup_plan.md §2 (mayapy 2024).

import maya.cmds as cmds
import maya.mel as mel


class CleanupResult(object):
    """정리 한 번의 결과. removed = 지운 노드 이름, warnings = 사용자에게 보일 경고(영어)."""

    def __init__(self, removed=None, warnings=None):
        self.removed = list(removed or [])
        self.warnings = list(warnings or [])

    def __repr__(self):
        return "CleanupResult(removed={0!r}, warnings={1!r})".format(self.removed, self.warnings)


def _is_referenced(node):
    try:
        return bool(cmds.referenceQuery(node, isNodeReferenced=True))
    except (RuntimeError, ValueError):
        return False


def _unlock(node):
    try:
        if cmds.lockNode(node, q=True, lock=True)[0]:
            cmds.lockNode(node, lock=False)
    except (RuntimeError, ValueError, IndexError):
        pass


# ------------------------------------------------------------------ display layers

def delete_display_layers():
    """디스플레이 레이어를 전부 지운다. 멤버 노드는 그대로(레이어 소속만 풀린다).

    `defaultLayer` 는 마야 내부 노드라 남긴다. 레퍼런스 레이어는 지울 수 없어 건너뛰고 경고한다.
    (A00210 ref_importer.delete_display_layers 와 같은 규칙)
    """
    result = CleanupResult()
    skipped = []
    for layer in cmds.ls(type="displayLayer") or []:
        if layer.split(":")[-1] == "defaultLayer":
            continue
        if _is_referenced(layer):
            skipped.append(layer)
            continue
        try:
            _unlock(layer)
            cmds.delete(layer)
            result.removed.append(layer)
        except (RuntimeError, ValueError) as exc:
            result.warnings.append("Could not delete display layer {0} : {1}".format(layer, str(exc).strip()))
    if skipped:
        result.warnings.append("Kept {0} referenced display layer(s) : {1}".format(len(skipped), ", ".join(skipped)))
    return result


# ------------------------------------------------------------------ animation layers

def delete_animation_layers():
    """애니메이션 레이어를 **루트(BaseAnimation)까지** 전부 지운다 → Layer Editor 의 Anim 탭이 빈다.

    루트를 지우면 마야가 자식 레이어 · blend 노드 · 레이어 커브를 함께 지우고 Base 커브를 어트리뷰트에 다시 꽂는다
    → **Base 레이어 애니메이션만 남고 다른 레이어 키는 사라진다**(MEL `delete BaseAnimation;` 과 같다).
    자식을 하나씩 지우면 `BaseAnimation` 이 홀로 남으므로 반드시 루트를 지운다. 이름을 박지 않고 루트를 질의한다.

    레퍼런스 레이어가 있으면 루트를 지울 수 없다 → 로컬 레이어만 하나씩 지우고 루트가 남는다고 경고한다(마야 한계).
    """
    result = CleanupResult()
    layers = cmds.ls(type="animLayer") or []
    if not layers:
        return result
    try:
        root = cmds.animLayer(q=True, root=True) or ""
    except RuntimeError:
        root = ""
    referenced = [layer for layer in layers if _is_referenced(layer)]

    if root and not referenced:
        try:
            for layer in layers:
                _unlock(layer)
            cmds.delete(root)
        except (RuntimeError, ValueError) as exc:
            result.warnings.append("Could not delete {0} : {1} - deleting layer by layer".format(
                root, str(exc).strip()))
        else:
            result.removed = [layer for layer in layers if not cmds.objExists(layer)]
            leftover = cmds.ls(type="animLayer") or []
            if leftover:
                result.warnings.append("Animation layers still in the scene : {0}".format(", ".join(leftover)))
            return result

    # 하나씩 - 레퍼런스 레이어와 루트는 남긴다. 자식이 먼저 지워지도록 깊은 것부터.
    def depth(layer):
        d = 0
        parent = layer
        while True:
            try:
                parent = cmds.animLayer(parent, q=True, parent=True)
            except RuntimeError:
                parent = None
            if not parent:
                return d
            d += 1

    for layer in sorted(layers, key=depth, reverse=True):
        if layer == root or layer in referenced or not cmds.objExists(layer):
            continue
        try:
            _unlock(layer)
            cmds.delete(layer)
            result.removed.append(layer)
        except (RuntimeError, ValueError) as exc:
            result.warnings.append("Could not delete animation layer {0} : {1}".format(layer, str(exc).strip()))
    if referenced:
        result.warnings.append(
            "{0} stays visible : {1} referenced animation layer(s) can not be deleted ({2})".format(
                root or "BaseAnimation", len(referenced), ", ".join(referenced)))
    return result


# ------------------------------------------------------------------ namespaces

_SYSTEM_NAMESPACES = ("UI", "shared")     # 마야 내부 - 지울 수 없다


def _reference_namespaces():
    """레퍼런스 노드가 쓰는 네임스페이스(앞 ':' 없이). 지울 수 없다(read-only)."""
    spaces = set()
    for ref_node in cmds.ls(type="reference") or []:
        try:
            ns = cmds.referenceQuery(ref_node, namespace=True) or ""
        except RuntimeError:          # sharedReferenceNode · 파일 없는 레퍼런스 노드
            continue
        if ns.strip(":"):
            spaces.add(ns.strip(":"))
    return spaces


def delete_namespaces():
    """씬의 네임스페이스를 전부 지운다 - **안의 노드는 루트로 옮겨 남긴다**(`A:box` → `box`).

    `namespace -removeNamespace -mergeNamespaceWithRoot` 를 **깊은 것부터** 부른다. 부모를 바로 지우면
    자식 네임스페이스가 지워지지 않고 루트로 올라오기 때문(실측). 이름이 겹치면 마야가 `box1` 처럼 바꾼다.

    레퍼런스 네임스페이스는 read-only 라 못 지운다 → 남기고 경고. 그 **부모** 네임스페이스도 남긴다 -
    부모를 지우면 마야가 레퍼런스 네임스페이스를 루트로 옮겨 레퍼런스 이름이 바뀐다(실측).
    `UI` · `shared` 는 마야 내부라 대상이 아니다.
    """
    result = CleanupResult()
    spaces = [ns for ns in (cmds.namespaceInfo(":", listOnlyNamespaces=True, recurse=True) or [])
              if ns.split(":")[0] not in _SYSTEM_NAMESPACES]
    if not spaces:
        return result
    referenced = _reference_namespaces()
    kept = []           # 못 지운 네임스페이스 - 그 부모도 남긴다
    for ns in sorted(spaces, key=lambda n: n.count(":"), reverse=True):
        if ns in referenced:
            kept.append(ns)
            continue
        if any(k.startswith(ns + ":") for k in kept):
            kept.append(ns)
            result.warnings.append("Kept namespace {0} : it holds a namespace that can not be removed".format(ns))
            continue
        try:
            cmds.namespace(removeNamespace=":" + ns, mergeNamespaceWithRoot=True)
            result.removed.append(ns)
        except RuntimeError as exc:
            kept.append(ns)
            result.warnings.append("Could not remove namespace {0} : {1}".format(ns, str(exc).strip()))
    refs = sorted(ns for ns in kept if ns in referenced)
    if refs:
        result.warnings.append("Kept {0} referenced namespace(s) : {1} (import the reference to remove)".format(
            len(refs), ", ".join(refs)))
    return result


# ------------------------------------------------------------------ joint keyframes

_TIME_CURVES = ("animCurveTL", "animCurveTA", "animCurveTU", "animCurveTT")     # 시간 키. 드리븐 키(animCurveU*)는 아니다
# 커브와 어트리뷰트 사이에 낄 수 있는 노드 - 이 타입만 거슬러 올라간다(컨스트레인트 등은 안 넘어간다)
_KEY_PASS_THROUGH = ("animBlendNodeBase", "pairBlend", "unitConversion")


def _joint_time_curves(joint):
    """조인트의 어트리뷰트를 움직이는 **시간 키 커브** 전부. 애니 레이어 blend · pairBlend 뒤의 것까지.

    `keyframe -q -name` 은 활성 레이어의 커브만 주므로 쓰지 않고 연결을 직접 거슬러 올라간다.
    """
    curves = []
    seen = set()
    todo = [joint]
    while todo:
        node = todo.pop()
        for src in cmds.listConnections(node, source=True, destination=False) or []:
            if src in seen:
                continue
            seen.add(src)
            kinds = cmds.nodeType(src, inherited=True) or []
            if kinds and kinds[-1] in _TIME_CURVES:
                curves.append(src)
            elif any(kind in kinds for kind in _KEY_PASS_THROUGH):
                todo.append(src)
    return curves


def delete_joint_keys():
    """씬의 **모든 조인트**에서 키프레임을 전부 지운다(키가 하나뿐이어도). 조인트는 지금 자세로 남는다.

    조인트를 움직이는 시간 키 커브(animCurveT*)를 지운다 - 애니메이션 레이어에 있는 키도 함께.
    **드리븐 키(Set Driven Key)는 키프레임이 아니므로 남긴다.** 조인트가 아닌 노드의 키는 건드리지 않는다.
    레퍼런스 파일 안에 있는 커브는 지울 수 없어 남기고 경고한다(레퍼런스 조인트에 이 씬에서 찍은 키는 지워진다).

    result.removed = **키가 지워진 조인트 이름**(커브 이름이 아니다).
    """
    result = CleanupResult()
    kept = []           # 레퍼런스 커브 때문에 키가 남은 조인트
    for joint in cmds.ls(type="joint", long=True) or []:
        curves = _joint_time_curves(joint)
        if not curves:
            continue
        short = joint.split("|")[-1]
        deleted = 0
        referenced = 0
        for curve in curves:
            if not cmds.objExists(curve):
                continue
            if _is_referenced(curve):
                referenced += 1
                continue
            try:
                _unlock(curve)
                cmds.delete(curve)
                deleted += 1
            except (RuntimeError, ValueError) as exc:
                result.warnings.append("Could not delete keys of {0} ({1}) : {2}".format(
                    short, curve, str(exc).strip()))
        if deleted:
            result.removed.append(short)
        if referenced:
            kept.append(short)
    if kept:
        result.warnings.append(
            "Kept keys on {0} joint(s) : the animation curves are inside a referenced file ({1})".format(
                len(kept), ", ".join(kept[:12]) + (", ..." if len(kept) > 12 else "")))
    return result


# ------------------------------------------------------------------ unused shading nodes

def _ensure_mldeleteunused():
    """GUI 마야는 스크립트 경로에서 자동으로 찾지만 mayapy 는 source 가 먼저 필요했다(실측)."""
    if not mel.eval('exists "MLdeleteUnused"'):
        mel.eval('source "MLdeleteUnused.mel"')


def delete_unused_nodes():
    """Hypershade > Edit > **Delete Unused Nodes** 와 같은 것 - 마야 MEL `MLdeleteUnused` 를 그대로 부른다.

    빈 셰이딩 그룹 → 그룹에 안 물린 머티리얼 → 출력이 안 쓰이는 텍스처 · 유틸리티(반복). 기본 머티리얼과
    레퍼런스 노드는 마야가 지우지 않는다. 지운 이름은 실행 전후 노드 목록 차이로 얻는다.
    """
    result = CleanupResult()
    _ensure_mldeleteunused()
    before = cmds.ls(long=True) or []
    mel.eval("MLdeleteUnused")
    after = set(cmds.ls(long=True) or [])
    result.removed = [node.split("|")[-1] for node in before if node not in after]
    return result


# ------------------------------------------------------------------ UI refresh

def refresh_layer_editors():
    """GUI 의 Layer Editor Anim 탭을 다시 그린다. 배치(mayapy) · 에디터가 없으면 아무것도 안 한다."""
    if cmds.about(batch=True):
        return
    try:
        if cmds.treeView("AnimLayerTabanimLayerEditor", exists=True) and mel.eval('exists "updateAnimLayerEditor"'):
            mel.eval('updateAnimLayerEditor("AnimLayerTab")')
    except RuntimeError:
        pass
