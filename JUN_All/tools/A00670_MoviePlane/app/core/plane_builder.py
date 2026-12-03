# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-03
# A00670_MoviePlane - 이미지 플레인 만들기 (maya.cmds)
#
# 계획서 docs/plans/A00670_MoviePlane_plan.md 4-4, 5-4.
# 핵심 (mayapy 2024 실측):
#   - useFrameExtension 을 켜면 time1 -> unitConversion -> frameExtension 이 자동 연결되는데
#     그 변환 비율이 **만들 때 fps 로 굳는다** -> 씬 fps 를 바꾸면 틀린 장 (M3).
#     그래서 자동 연결을 disconnectAttr 로 끊고 (delete 만으로는 실패, M6) frame expression 으로 바꾼다 (M5).
#   - frameOffset 은 쓰지 않는다 (M7). 시작 프레임 = 커스텀 어트리뷰트 jun_startFrame.
#   - sound 는 mp4 를 못 읽는다 (M9) -> wav.

import maya.cmds as cmds
import maya.mel as mel

from . import timing as TM

TAG_ATTR = "jun_movieSource"
EXPR_SUFFIX = "_A00670_expr"
SOUND_SUFFIX = "_A00670_snd"

CAMERA_CURRENT = "current"
CAMERA_SELECTED = "selected"
CAMERA_NEW = "new"
CAMERA_FREE = "free"


class BuildSpec(object):
    def __init__(self, source_path, first_image, cache_dir, slug, count, out_fps,
                 width=0, height=0,
                 camera_mode=CAMERA_CURRENT, start_frame=1.0, outside=TM.OUTSIDE_HOLD,
                 opacity=1.0, only_if_current=True, sound_wav=None, set_range=True):
        self.source_path = source_path
        self.first_image = first_image
        self.cache_dir = cache_dir
        self.slug = slug
        self.count = int(count)
        self.out_fps = float(out_fps or 0.0)
        self.width = int(width)           # 뽑은 이미지 크기 (자유 플레인 비율)
        self.height = int(height)
        self.camera_mode = camera_mode
        self.start_frame = float(start_frame)
        self.outside = outside
        self.opacity = float(opacity)
        self.only_if_current = bool(only_if_current)
        self.sound_wav = sound_wav
        self.set_range = bool(set_range)


def node_base(slug):
    """노드 이름 바탕. 마야 이름은 숫자로 시작할 수 없어 앞 숫자를 떼어 버리므로 접두사를 붙인다."""
    return slug if slug[:1].isalpha() else "mov_" + slug


def is_gui():
    try:
        return not cmds.about(batch=True)
    except Exception:
        return False


# ----------------------------------------------------------------------
# 시간 단위
# ----------------------------------------------------------------------

def scene_fps():
    return float(mel.eval("currentTimeUnitToFPS"))


def set_scene_fps(fps):
    """씬 시간 단위를 fps 로. 맞는 단위가 없으면 ValueError. 반환 = 단위 이름."""
    unit = TM.fps_to_maya_unit(fps)
    if not unit:
        raise ValueError("Maya has no time unit for {0:.3f} fps.".format(fps))
    cmds.currentUnit(time=unit)
    return unit


# ----------------------------------------------------------------------
# 카메라
# ----------------------------------------------------------------------

def _camera_of_panel(panel):
    if panel and cmds.getPanel(typeOf=panel) == "modelPanel":
        return cmds.modelPanel(panel, q=True, camera=True)
    return None


def current_camera():
    """지금 보고 있는 뷰포트 카메라 (트랜스폼). 못 찾으면 persp."""
    if is_gui():
        cam = _camera_of_panel(cmds.getPanel(withFocus=True))
        if cam:
            return cam
        try:
            editor = cmds.playblast(activeEditor=True)
            cam = _camera_of_panel(editor.split("|")[-1])
            if cam:
                return cam
        except Exception:
            pass
        for panel in cmds.getPanel(visiblePanels=True) or []:
            cam = _camera_of_panel(panel)
            if cam:
                return cam
    return "persp"


def selected_camera():
    for node in cmds.ls(selection=True, long=True) or []:
        if cmds.nodeType(node) == "camera":
            return cmds.listRelatives(node, parent=True, fullPath=True)[0]
        shapes = cmds.listRelatives(node, shapes=True, type="camera", fullPath=True)
        if shapes:
            return node
    raise ValueError("Select a camera first.")


def resolve_camera(mode, slug):
    if mode == CAMERA_FREE:
        return None
    if mode == CAMERA_SELECTED:
        return selected_camera()
    if mode == CAMERA_NEW:
        return cmds.camera(name=node_base(slug) + "_cam")[0]
    return current_camera()


# ----------------------------------------------------------------------
# 어트리뷰트 · expression
# ----------------------------------------------------------------------

def _add_string(node, attr, value):
    if not cmds.attributeQuery(attr, node=node, exists=True):
        cmds.addAttr(node, longName=attr, dataType="string")
    cmds.setAttr(node + "." + attr, value or "", type="string")


def _add_tags(shape, spec):
    _add_string(shape, TAG_ATTR, spec.source_path.replace("\\", "/"))
    _add_string(shape, "jun_movieCache", spec.cache_dir.replace("\\", "/"))
    cmds.addAttr(shape, longName="jun_startFrame", attributeType="double", defaultValue=1.0)
    cmds.addAttr(shape, longName="jun_frameCount", attributeType="long", minValue=1, defaultValue=1)
    cmds.addAttr(shape, longName="jun_outFps", attributeType="double", defaultValue=0.0)
    cmds.addAttr(shape, longName="jun_outside", attributeType="enum", enumName="Hold:Hide")
    cmds.addAttr(shape, longName="jun_sound", attributeType="message")
    cmds.setAttr(shape + ".jun_startFrame", spec.start_frame)
    cmds.setAttr(shape + ".jun_frameCount", spec.count)
    cmds.setAttr(shape + ".jun_outFps", spec.out_fps)
    cmds.setAttr(shape + ".jun_outside", 1 if spec.outside == TM.OUTSIDE_HIDE else 0)


def frame_driver(shape):
    """frameExtension 을 움직이는 expression 노드 (없으면 None)."""
    for node in cmds.listConnections(shape + ".frameExtension", source=True, destination=False) or []:
        if cmds.nodeType(node) == "expression":
            return node
    return None


def install_expression(shape, transform, outside):
    """frameExtension 입력을 끊고 expression 을 (다시) 건다. 반환 = expression 노드."""
    old = frame_driver(shape)
    if old:
        cmds.delete(old)
    src = cmds.listConnections(shape + ".frameExtension", source=True, destination=False, plugs=True)
    if src:
        cmds.disconnectAttr(src[0], shape + ".frameExtension")       # M6 - delete 만으로는 안 된다
    if outside != TM.OUTSIDE_HIDE:
        # hide -> hold : 예전 expression 이 0 으로 두고 갔을 수 있다
        plug = transform + ".visibility"
        if not cmds.listConnections(plug, source=True, destination=False) and not cmds.getAttr(plug, lock=True):
            cmds.setAttr(plug, 1)
    short = shape.split("|")[-1]
    return cmds.expression(name=short + EXPR_SUFFIX,
                           string=TM.build_expression(shape, transform, outside),
                           object=shape, alwaysEvaluate=True, unitConversion="all")


# ----------------------------------------------------------------------
# 소리 · 범위
# ----------------------------------------------------------------------

def attach_sound(shape, wav, start, slug):
    snd = cmds.sound(file=wav.replace("\\", "/"), offset=start, name=node_base(slug) + SOUND_SUFFIX)
    cmds.connectAttr(snd + ".message", shape + ".jun_sound", force=True)
    if is_gui():
        try:
            slider = mel.eval("$tmpVar=$gPlayBackSlider")
            cmds.timeControl(slider, edit=True, sound=snd, displaySound=True)
        except Exception:
            pass
    return snd


def set_playback_range(start, count):
    end = start + count - 1
    cmds.playbackOptions(minTime=start, maxTime=end)
    # 애니메이션 전체 범위는 넓히기만 한다 (다른 작업 범위를 줄이지 않게)
    ast = cmds.playbackOptions(q=True, animationStartTime=True)
    aet = cmds.playbackOptions(q=True, animationEndTime=True)
    cmds.playbackOptions(animationStartTime=min(ast, start), animationEndTime=max(aet, end))


# ----------------------------------------------------------------------
# build
# ----------------------------------------------------------------------

def _create_plane(spec, camera):
    if camera:
        transform, shape = cmds.imagePlane(camera=camera)
    else:
        transform, shape = cmds.imagePlane()
        if spec.width and spec.height:
            # 자유 플레인 : 높이 10 단위, 너비는 이미지 비율
            cmds.setAttr(shape + ".height", 10.0)
            cmds.setAttr(shape + ".width", 10.0 * spec.width / float(spec.height))
    transform = cmds.rename(transform, node_base(spec.slug) + "_moviePlane")
    shape = cmds.listRelatives(transform, shapes=True, fullPath=True)[0]
    shape = cmds.rename(shape, transform.split("|")[-1] + "Shape")
    transform = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
    shape = cmds.listRelatives(transform, shapes=True, fullPath=True)[0]
    return transform, shape


def build(spec, log=None):
    """이미지 플레인을 만든다. undo 한 번에 전부 사라진다. 반환 dict(shape, transform, camera, sound, expression)."""
    cmds.undoInfo(openChunk=True, chunkName="A00670 Create Movie Plane")
    try:
        camera = resolve_camera(spec.camera_mode, spec.slug)
        transform, shape = _create_plane(spec, camera)

        cmds.setAttr(shape + ".type", 0)
        cmds.setAttr(shape + ".imageName", spec.first_image, type="string")
        cmds.setAttr(shape + ".colorSpace", "sRGB", type="string")
        cmds.setAttr(shape + ".ignoreColorSpaceFileRules", 1)
        cmds.setAttr(shape + ".alphaGain", spec.opacity)
        if camera:
            cmds.setAttr(shape + ".displayOnlyIfCurrent", 1 if spec.only_if_current else 0)

        _add_tags(shape, spec)
        cmds.setAttr(shape + ".useFrameExtension", 1)       # 자동 연결이 생긴다 -> install_expression 이 교체
        expr = install_expression(shape, transform, spec.outside)

        snd = None
        if spec.sound_wav:
            snd = attach_sound(shape, spec.sound_wav, spec.start_frame, spec.slug)
        if spec.set_range:
            set_playback_range(spec.start_frame, spec.count)

        if log:
            log("Created {0} on {1}: {2} frames from frame {3:g}.".format(
                transform.split("|")[-1], camera.split("|")[-1] if camera else "(free)",
                spec.count, spec.start_frame))
        return {"shape": shape, "transform": transform, "camera": camera, "sound": snd, "expression": expr}
    finally:
        cmds.undoInfo(closeChunk=True)
