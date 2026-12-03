# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-03
# A00670_MoviePlane - 씬의 무비 플레인 목록 · 수정 · 삭제 (maya.cmds)
#
# 계획서 5-5. 목록은 모듈 전역에 두지 않고 **매번 씬에서 태그 어트리뷰트로 찾는다** (T13 - 리로드 안전).

import os

import maya.cmds as cmds

from . import cache as CA
from . import ffmpeg_tools as FT
from . import plane_builder as PB
from . import timing as TM


class PlaneEntry(object):
    def __init__(self, shape):
        self.shape = shape
        self.transform = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
        self.name = self.transform.split("|")[-1]
        self.camera = None
        cams = cmds.listConnections(shape + ".message", type="camera") or []
        if cams:
            self.camera = cmds.listRelatives(cams[0], parent=True)[0] if cmds.nodeType(cams[0]) == "camera" else cams[0]
        self.source = cmds.getAttr(shape + "." + PB.TAG_ATTR) or ""
        self.cache = cmds.getAttr(shape + ".jun_movieCache") or ""
        self.start = cmds.getAttr(shape + ".jun_startFrame")
        self.count = cmds.getAttr(shape + ".jun_frameCount")
        self.fps = cmds.getAttr(shape + ".jun_outFps")
        self.outside = TM.OUTSIDE_HIDE if cmds.getAttr(shape + ".jun_outside") == 1 else TM.OUTSIDE_HOLD
        self.opacity = cmds.getAttr(shape + ".alphaGain")
        self.only_if_current = bool(cmds.getAttr(shape + ".displayOnlyIfCurrent"))
        self.visible = bool(cmds.getAttr(shape + ".visibility"))
        snd = cmds.listConnections(shape + ".jun_sound", source=True, destination=False) or []
        self.sound = snd[0] if snd else None
        self.image = cmds.getAttr(shape + ".imageName") or ""

    @property
    def cache_ok(self):
        """첫 장과 끝 장이 디스크에 있는가."""
        if not self.image or not os.path.isfile(self.image):
            return False
        last = _image_for_index(self.image, self.count)
        return bool(last and os.path.isfile(last))


def _image_for_index(first_image, index):
    """'.../slug.0001.jpg' -> 같은 자릿수의 index 번 이름."""
    folder, name = os.path.split(first_image)
    parts = name.split(".")
    if len(parts) < 3 or not parts[-2].isdigit():
        return None
    parts[-2] = str(int(index)).zfill(len(parts[-2]))
    return os.path.join(folder, ".".join(parts))


def list_planes():
    out = []
    for shape in cmds.ls(type="imagePlane", long=True) or []:
        if cmds.attributeQuery(PB.TAG_ATTR, node=shape, exists=True):
            try:
                out.append(PlaneEntry(shape))
            except Exception:
                continue
    return out


def _chunk(name):
    class _C(object):
        def __enter__(self):
            cmds.undoInfo(openChunk=True, chunkName=name)

        def __exit__(self, *exc):
            cmds.undoInfo(closeChunk=True)
            return False
    return _C()


def set_start(shape, frame):
    """시작 프레임. 연결된 소리의 offset 도 함께 옮긴다."""
    with _chunk("A00670 Set Start"):
        cmds.setAttr(shape + ".jun_startFrame", float(frame))
        for snd in cmds.listConnections(shape + ".jun_sound", source=True, destination=False) or []:
            cmds.setAttr(snd + ".offset", float(frame))


def set_opacity(shape, value):
    cmds.setAttr(shape + ".alphaGain", max(0.0, min(1.0, float(value))))


def set_only_if_current(shape, on):
    cmds.setAttr(shape + ".displayOnlyIfCurrent", 1 if on else 0)


def set_outside(shape, mode):
    """범위 밖 동작. hide 만 트랜스폼 visibility 를 쓰므로 expression 을 다시 만든다."""
    with _chunk("A00670 Set Outside"):
        cmds.setAttr(shape + ".jun_outside", 1 if mode == TM.OUTSIDE_HIDE else 0)
        transform = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
        PB.install_expression(shape, transform, mode)


def set_visible(shape, on):
    """셰이프 visibility - 트랜스폼(hide 모드 expression 이 씀)과 따로라 서로 덮지 않는다."""
    cmds.setAttr(shape + ".visibility", 1 if on else 0)


def select(shape):
    transform = cmds.listRelatives(shape, parent=True, fullPath=True)[0]
    cmds.select(transform, replace=True)


def shared_cache_users(cache_dir, exclude_shape=None):
    """같은 캐시 폴더를 쓰는 다른 플레인."""
    key = os.path.normcase(os.path.normpath(cache_dir)) if cache_dir else None
    users = []
    for e in list_planes():
        if e.shape == exclude_shape or not e.cache:
            continue
        if os.path.normcase(os.path.normpath(e.cache)) == key:
            users.append(e)
    return users


def delete(shape, delete_cache=False):
    """플레인 · expression · 소리를 지운다. delete_cache 면 캐시 폴더도 (다른 플레인이 쓰면 남긴다).

    반환 (cache_removed(bool), message)."""
    entry = PlaneEntry(shape)
    with _chunk("A00670 Delete"):
        expr = PB.frame_driver(shape)
        nodes = [n for n in (expr, entry.sound) if n and cmds.objExists(n)]
        if nodes:
            cmds.delete(nodes)
        cmds.delete(entry.transform)
    if not delete_cache:
        return False, "Deleted {0}.".format(entry.name)
    others = shared_cache_users(entry.cache)
    if others:
        return False, "Deleted {0}. Kept the cached images - used by {1}.".format(
            entry.name, ", ".join(o.name for o in others))
    try:
        CA.remove_dir(entry.cache)
    except ValueError as e:
        return False, "Deleted {0}. {1}".format(entry.name, e)
    return True, "Deleted {0} and its cached images.".format(entry.name)


def relink(shape, new_cache_dir):
    """다른 폴더의 같은 이미지 시퀀스로 바꿔 건다 (씬을 다른 PC 로 옮긴 경우).

    폴더 안 메타에서 slug · pad 를 읽고, 없으면 지금 이미지 이름 규칙으로 찾는다."""
    entry = PlaneEntry(shape)
    meta = CA.read_meta(new_cache_dir)
    if meta:
        slug = meta["result"]["slug"]
        pad = int(meta["result"]["pad"])
    else:
        parts = os.path.basename(entry.image).split(".")
        if len(parts) < 3:
            raise ValueError("Cannot tell the image names - no {0} in that folder.".format(CA.META_NAME))
        slug, pad = ".".join(parts[:-2]), len(parts[-2])
    count = CA.count_frames(new_cache_dir, slug, pad)
    if count <= 0:
        raise ValueError("No {0}.####.jpg images in {1}".format(slug, new_cache_dir))
    first = os.path.join(new_cache_dir, FT.frame_name(slug, 1, pad)).replace("\\", "/")
    with _chunk("A00670 Relink"):
        cmds.setAttr(shape + ".imageName", first, type="string")
        cmds.setAttr(shape + ".jun_movieCache", new_cache_dir.replace("\\", "/"), type="string")
        cmds.setAttr(shape + ".jun_frameCount", count)
        wav = os.path.join(new_cache_dir, (meta or {}).get("result", {}).get("audio") or (slug + ".wav"))
        if entry.sound and os.path.isfile(wav):
            cmds.setAttr(entry.sound + ".filename", wav.replace("\\", "/"), type="string")
    return count


def update_after_rebuild(shape, extracted):
    """다시 뽑은 캐시로 장수 · 이름을 맞춘다."""
    with _chunk("A00670 Rebuild"):
        cmds.setAttr(shape + ".imageName", extracted.first_image, type="string")
        cmds.setAttr(shape + ".jun_movieCache", extracted.cache_dir.replace("\\", "/"), type="string")
        cmds.setAttr(shape + ".jun_frameCount", extracted.count)
        for snd in cmds.listConnections(shape + ".jun_sound", source=True, destination=False) or []:
            if extracted.wav:
                cmds.setAttr(snd + ".filename", extracted.wav.replace("\\", "/"), type="string")


def rebuild_plan(entry):
    """Rebuild 용 추출 계획 - 캐시 메타의 옵션 그대로. 메타가 없으면 지금 fps 로 리타임 · Half."""
    meta = CA.read_meta(entry.cache) if entry.cache else None
    ext = (meta or {}).get("extract") or {}
    mode = ext.get("mode") or TM.MODE_RETIME
    out_fps = ext.get("out_fps") if "out_fps" in ext else (entry.fps or None)
    scale = ext.get("scale") or "half"
    return TM.ExtractPlan(mode, out_fps, int(entry.count), scale, entry.fps)
