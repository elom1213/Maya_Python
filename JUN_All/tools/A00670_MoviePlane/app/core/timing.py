# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-03
# A00670_MoviePlane - 시간 매핑 (순수 함수, maya · Qt 비의존)
#
# 계획서 docs/plans/A00670_MoviePlane_plan.md 3-3, 4-4, 5-3.
#   - fps <-> 마야 시간 단위 이름
#   - 추출 계획 (몇 fps 로 몇 장)
#   - 이미지 플레인 expression 문자열
#   - frame_for_time : 마야 프레임 -> (장 번호, 보임) 기준 구현 (시험에서 expression 결과와 대조)

import math
from fractions import Fraction


# fps -> currentUnit 이름 (Maya 2024). mayapy 에서 currentTimeUnitToFPS 로 실측 확정 (tests/test_maya_builder.py E0).
MAYA_UNITS = [
    (15.0, "game"),
    (24.0, "film"),
    (25.0, "pal"),
    (30.0, "ntsc"),
    (48.0, "show"),
    (50.0, "palf"),
    (60.0, "ntscf"),
    (24000.0 / 1001.0, "23.976fps"),
    (30000.0 / 1001.0, "29.97fps"),
    (48000.0 / 1001.0, "47.952fps"),
    (60000.0 / 1001.0, "59.94fps"),
    (2.0, "2fps"),
    (3.0, "3fps"),
    (4.0, "4fps"),
    (5.0, "5fps"),
    (6.0, "6fps"),
    (8.0, "8fps"),
    (10.0, "10fps"),
    (12.0, "12fps"),
    (16.0, "16fps"),
    (20.0, "20fps"),
    (40.0, "40fps"),
    (75.0, "75fps"),
    (80.0, "80fps"),
    (100.0, "100fps"),
    (120.0, "120fps"),
    (125.0, "125fps"),
    (150.0, "150fps"),
    (200.0, "200fps"),
    (240.0, "240fps"),
    (250.0, "250fps"),
    (300.0, "300fps"),
    (375.0, "375fps"),
    (400.0, "400fps"),
    (500.0, "500fps"),
    (600.0, "600fps"),
    (750.0, "750fps"),
    (1200.0, "1200fps"),
    (1500.0, "1500fps"),
    (2000.0, "2000fps"),
    (3000.0, "3000fps"),
    (6000.0, "6000fps"),
]

FPS_TOLERANCE = 0.01

MODE_RETIME = "retime"            # 씬 fps 로 리타임 추출 (기본)
MODE_SET_SCENE = "set_scene"      # 씬 fps 를 영상 fps 로 바꾸고 추출
MODE_ONE_TO_ONE = "one_to_one"    # 영상 한 프레임 = 마야 한 프레임

SCALES = ("full", "half", "quarter")
OUTSIDE_HOLD = "hold"
OUTSIDE_HIDE = "hide"


def same_fps(a, b):
    return abs(float(a) - float(b)) < FPS_TOLERANCE


def fps_to_maya_unit(fps):
    """fps 에 맞는 마야 시간 단위 이름. 없으면 None."""
    for value, name in MAYA_UNITS:
        if same_fps(value, fps):
            return name
    return None


def fps_fraction(fps):
    """ffmpeg fps 필터용 분수 문자열. 29.97 -> '30000/1001', 30 -> '30'.

    소수를 그대로 넘기면 장수가 길이에 따라 한두 장씩 어긋난다 - NTSC 계열은 정확한 분수로."""
    fps = float(fps)
    for num in (24000, 30000, 48000, 60000, 120000):
        exact = num / 1001.0
        if abs(fps - exact) < 0.005:
            return "{0}/1001".format(num)
    if abs(fps - round(fps)) < 1e-6:
        return str(int(round(fps)))
    frac = Fraction(fps).limit_denominator(1001)
    return "{0}/{1}".format(frac.numerator, frac.denominator)


def fps_tag(fps):
    """캐시 폴더 이름 조각. 30 -> '30fps', 29.97 -> '29_97fps'."""
    fps = float(fps)
    if abs(fps - round(fps)) < 1e-6:
        return "{0}fps".format(int(round(fps)))
    return "{0:.3f}".format(fps).rstrip("0").rstrip(".").replace(".", "_") + "fps"


class ExtractPlan(object):
    """추출 계획. out_fps = None 이면 fps 필터 없이 원본 프레임 그대로(1:1)."""

    def __init__(self, mode, out_fps, expected_count, scale, play_fps):
        self.mode = mode
        self.out_fps = out_fps              # ffmpeg 에 줄 fps (None = 필터 없음)
        self.expected_count = expected_count
        self.scale = scale
        self.play_fps = play_fps            # 마야에서 재생될 fps (태그 · 메타 기록용)

    def to_dict(self):
        return {"mode": self.mode, "out_fps": self.out_fps, "scale": self.scale}

    def __repr__(self):
        return "ExtractPlan({0}, out_fps={1}, count~{2}, {3})".format(
            self.mode, self.out_fps, self.expected_count, self.scale)


def plan_extract(info, scene_fps, mode=MODE_RETIME, scale="half"):
    """MovieInfo 와 씬 fps 로 추출 계획을 만든다.

    expected_count 는 표시용 추정치다. 최종 장수는 추출 뒤 실제로 센다(fps 필터가 ±1 장 다를 수 있음)."""
    if scale not in SCALES:
        raise ValueError("Unknown size: {0}".format(scale))
    if mode == MODE_RETIME:
        out_fps = float(scene_fps)
        count = int(round(info.duration * out_fps))
        return ExtractPlan(mode, out_fps, count, scale, out_fps)
    if mode == MODE_SET_SCENE:
        if fps_to_maya_unit(info.fps) is None:
            raise ValueError("Maya has no time unit for {0:.3f} fps.".format(info.fps))
        out_fps = float(info.fps)
        count = int(round(info.duration * out_fps))
        return ExtractPlan(mode, out_fps, count, scale, out_fps)
    if mode == MODE_ONE_TO_ONE:
        count = int(info.frames or round(info.duration * info.fps))
        return ExtractPlan(mode, None, count, scale, float(scene_fps))
    raise ValueError("Unknown timing mode: {0}".format(mode))


def scaled_size(width, height, scale):
    """ffmpeg 스케일 필터 결과 크기 (짝수 맞춤 포함) - 표시 · 자유 플레인 비율용."""
    if scale == "full":
        return int(width), int(height)
    div = 2 if scale == "half" else 4
    w = int(width // (2 * div)) * 2
    if w <= 0:
        w = 2
    h = int(round(height * w / float(width) / 2.0)) * 2
    return w, max(h, 2)


# ----------------------------------------------------------------------
# expression
# ----------------------------------------------------------------------

EXPR_TAG = "// A00670_MoviePlane - generated, do not edit by hand"


def build_expression(shape, transform, outside=OUTSIDE_HOLD):
    """이미지 플레인 expression 문자열.

    frame 은 현재 시간 단위의 프레임이라 씬 fps 를 바꿔도 맞다 (계획서 2-1 M5).
    hide 일 때만 트랜스폼 visibility 를 쓴다 - hold 에서는 사용자가 트랜스폼을 자유롭게 숨길 수 있게."""
    lines = [
        EXPR_TAG,
        "float $k = floor(frame + 0.0001) - {s}.jun_startFrame + 1;",
        "{s}.frameExtension = clamp(1, {s}.jun_frameCount, $k);",
    ]
    if outside == OUTSIDE_HIDE:
        lines += [
            "if ($k < 1 || $k > {s}.jun_frameCount)",
            "    {t}.visibility = 0;",
            "else",
            "    {t}.visibility = 1;",
        ]
    return "\n".join(lines).format(s=shape, t=transform)


def frame_for_time(k, start, count, outside=OUTSIDE_HOLD):
    """마야 프레임 k 에서 (보일 장 번호 1..count, 보임 여부). expression 의 기준 구현."""
    idx = math.floor(k + 0.0001) - start + 1
    shown = min(max(idx, 1), count)
    visible = True
    if outside == OUTSIDE_HIDE and (idx < 1 or idx > count):
        visible = False
    return int(shown), visible
