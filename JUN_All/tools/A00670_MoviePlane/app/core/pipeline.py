# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-03
# A00670_MoviePlane - 추출 순서 묶음 (maya · Qt 비의존)
#
# 계획서 4-2 : 폴더 준비 -> 프레임 추출 -> 실제 장수 확인 -> (오디오) -> 메타.
# 메타는 끝까지 성공했을 때만 쓴다. 실패 · 취소(BaseException 포함)면 그 폴더를 지운다
# -> 반쯤 만든 캐시를 다음에 재사용하지 않는다.

import os

from . import cache as CA
from . import ffmpeg_tools as FT

JPG_QUALITY = 3          # ffmpeg -q:v (2 ~ 10, 낮을수록 고화질)


class Extracted(object):
    def __init__(self, cache_dir, slug, pad, count, wav, reused):
        self.cache_dir = cache_dir
        self.slug = slug
        self.pad = pad
        self.count = count
        self.wav = wav            # 절대 경로 또는 None
        self.reused = reused

    @property
    def first_image(self):
        return os.path.join(self.cache_dir, FT.frame_name(self.slug, 1, self.pad)).replace("\\", "/")


def _wav_path(cache_dir, slug):
    return os.path.join(cache_dir, slug + ".wav")


def from_cache(resolved, with_audio):
    """재사용 가능한 캐시에서 Extracted 를 만든다."""
    meta = resolved["meta"]
    res = meta["result"]
    wav = None
    if with_audio and res.get("audio"):
        p = os.path.join(resolved["path"], res["audio"])
        if os.path.isfile(p):
            wav = p
    return Extracted(resolved["path"], resolved["slug"], resolved["pad"], res["count"], wav, True)


def ensure_audio(ffmpeg, info, extracted, on_progress=None):
    """재사용한 캐시에 wav 가 없는데 소리를 원할 때 - wav 만 뽑아 넣고 메타를 고친다."""
    if extracted.wav or not info.has_audio:
        return extracted
    wav = _wav_path(extracted.cache_dir, extracted.slug)
    dur = max(info.duration, 0.001)

    def _audio(kind, value):
        if on_progress:
            if kind == "time":
                on_progress("audio", min(value, dur), dur)
            else:
                on_progress(None, None, None)

    try:
        FT.run_ffmpeg(FT.build_audio_cmd(ffmpeg, info.path, wav), _audio)
    except BaseException:
        if os.path.isfile(wav):
            try:
                os.remove(wav)
            except OSError:
                pass
        raise
    meta = CA.read_meta(extracted.cache_dir)
    if meta:
        meta["result"]["audio"] = os.path.basename(wav)
        import json
        with open(os.path.join(extracted.cache_dir, CA.META_NAME), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
    extracted.wav = wav
    return extracted


def extract(ffmpeg, info, plan, resolved, with_audio=True, on_progress=None, quality=JPG_QUALITY):
    """영상을 캐시 폴더로 뽑는다.

    on_progress(phase, done, total) : phase = 'frames' | 'audio' | None(대기 중 틱, done/total 은 None).
    콜백이 던진 예외(취소)는 폴더를 지운 뒤 그대로 올라간다."""
    cache_dir = resolved["path"]
    slug = resolved["slug"]
    pad = resolved["pad"]
    want_audio = bool(with_audio and info.has_audio)

    CA.prepare_dir(cache_dir)
    try:
        total = max(plan.expected_count, 1)

        def _frames(kind, value):
            if not on_progress:
                return
            if kind == "frame":
                on_progress("frames", min(value, total), total)
            else:
                on_progress(None, None, None)

        FT.run_ffmpeg(FT.build_frames_cmd(ffmpeg, info.path, cache_dir, slug, plan.out_fps,
                                          plan.scale, quality, pad), _frames)
        count = CA.count_frames(cache_dir, slug, pad)
        if count <= 0:
            raise FT.FfmpegError("ffmpeg wrote no images.")

        wav = None
        if want_audio:
            wav = _wav_path(cache_dir, slug)
            dur = max(info.duration, 0.001)

            def _audio(kind, value):
                if not on_progress:
                    return
                if kind == "time":
                    on_progress("audio", min(value, dur), dur)
                else:
                    on_progress(None, None, None)

            FT.run_ffmpeg(FT.build_audio_cmd(ffmpeg, info.path, wav), _audio)
            if not os.path.isfile(wav):
                wav = None

        CA.write_meta(cache_dir, info, plan, slug, pad, count,
                      os.path.basename(wav) if wav else None)
    except BaseException:
        try:
            CA.remove_dir(cache_dir)
        except Exception:
            pass
        raise
    return Extracted(cache_dir, slug, pad, count, wav, False)
