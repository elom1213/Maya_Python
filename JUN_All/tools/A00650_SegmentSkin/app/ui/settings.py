# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - 창 설정 (optionVar, 접두 JUN_A00650_ - A00630 과 같은 방식, 계획서 §7)
import maya.cmds as cmds

PREFIX = "JUN_A00650_"

DEFAULTS = {
    # Planes
    "group": "segPlanes_GRP",
    "u": 4,
    "v": 4,
    "size": 0.6,
    "normal": 0,
    "skip_origin_root": True,
    "recreate": False,
    # Mirror
    "mirror_axis": 0,
    "mirror_direction": 0,
    "mirror_create_missing": True,
    # Skin
    "skin_mode": 0,
    "original_leftover": False,
    "smooth": 2,
    "max_influences": 0,
    "skin_target": 0,
    "joint_locks": 0,
    "blend": 1.0,
    # Proxy
    "proxy_mode": 0,
    "proxy_split": 0,
}


def get(key):
    default = DEFAULTS[key]
    name = PREFIX + key
    if not cmds.optionVar(exists=name):
        return default
    value = cmds.optionVar(q=name)
    try:
        if isinstance(default, bool):
            return bool(value)
        if isinstance(default, int):
            return int(value)
        if isinstance(default, float):
            return float(value)
        return str(value)
    except (TypeError, ValueError):
        return default


def put(key, value):
    name = PREFIX + key
    default = DEFAULTS[key]
    if isinstance(default, bool) or isinstance(default, int):
        cmds.optionVar(iv=(name, int(value)))
    elif isinstance(default, float):
        cmds.optionVar(fv=(name, float(value)))
    else:
        cmds.optionVar(sv=(name, str(value)))


def reset_all():
    """시험용 - 저장값을 지운다."""
    for key in DEFAULTS:
        cmds.optionVar(remove=PREFIX + key)
