# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-03
# A00670_MoviePlane - 이미지 캐시 폴더 (maya · Qt 비의존)
#
# 계획서 docs/plans/A00670_MoviePlane_plan.md 4-3, 5-2.
# 캐시 위치 = **영상이 있는 폴더 아래 movie_cache/** (사용자 결정 D2, 2026-12-03).
#   <video_dir>/movie_cache/<slug>_<hash8>_<fpsTag>_<scaleTag>/
#       _movie_meta.json, <slug>.0001.jpg ..., <slug>.wav
# hash8 은 파일 이름 + 크기 + mtime 으로 만든다 - 영상 폴더째 옮겨도 캐시를 다시 쓸 수 있게 폴더 경로는 빼다.

import datetime
import hashlib
import json
import os
import re
import shutil

from . import ffmpeg_tools as FT
from .timing import fps_tag


CACHE_FOLDER = "movie_cache"
META_NAME = "_movie_meta.json"
META_VERSION = 1
TOOL_NAME = "A00670_MoviePlane"


def cache_root(video_path):
    return os.path.join(os.path.dirname(os.path.abspath(video_path)), CACHE_FOLDER)


def make_slug(path):
    """원본 파일 stem -> ASCII 슬러그 (마야 텍스처 경로 함정 T6). 비면 'movie', 최대 40 자."""
    stem = os.path.splitext(os.path.basename(path))[0]
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")
    slug = re.sub(r"_+", "_", slug)[:40].strip("_")
    return slug or "movie"


def _stat(path):
    st = os.stat(path)
    return st.st_size, int(st.st_mtime)


def source_hash(path):
    size, mtime = _stat(path)
    key = "{0}|{1}|{2}".format(os.path.basename(path).lower(), size, mtime)
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


def make_dir_name(info, plan):
    fps_part = fps_tag(plan.out_fps) if plan.out_fps else "src"
    return "{0}_{1}_{2}_{3}".format(make_slug(info.path), source_hash(info.path), fps_part, plan.scale)


def is_path_safe(path):
    """마야가 텍스처로 읽을 수 있는 경로인가 - cp949 로 인코딩되는가 (메모 maya-codepage-nonascii-traps)."""
    try:
        path.encode("cp949")
        return True
    except UnicodeError:
        return False


def read_meta(cache_dir):
    try:
        with open(os.path.join(cache_dir, META_NAME), "r", encoding="utf-8") as f:
            return json.load(f)
    except (IOError, OSError, ValueError):
        return None


def count_frames(cache_dir, slug, pad):
    """1 번부터 연속된 jpg 장수. 중간이 빠져 있으면 ValueError."""
    if not os.path.isdir(cache_dir):
        return 0
    pat = re.compile(r"^{0}\.(\d+)\.jpg$".format(re.escape(slug)))
    nums = sorted(int(m.group(1)) for m in (pat.match(n) for n in os.listdir(cache_dir)) if m)
    if not nums:
        return 0
    if nums[0] != 1 or nums[-1] != len(nums):
        raise ValueError("Cached frames are not continuous in {0}".format(cache_dir))
    return len(nums)


def resolve(info, plan):
    """캐시 폴더를 정한다. 같은 원본 · 같은 추출 옵션의 온전한 캐시가 있으면 reusable=True.

    반환 dict : path, slug, pad, reusable, meta"""
    root = cache_root(info.path)
    path = os.path.join(root, make_dir_name(info, plan))
    slug = make_slug(info.path)
    pad = FT.frame_pad(plan.expected_count + 2)
    result = {"path": path, "slug": slug, "pad": pad, "reusable": False, "meta": None}

    meta = read_meta(path)
    if not meta:
        return result
    size, mtime = _stat(info.path)
    src = meta.get("source") or {}
    res = meta.get("result") or {}
    if (src.get("size") != size or int(src.get("mtime", -1)) != mtime
            or meta.get("extract") != plan.to_dict()):
        return result
    try:
        pad = int(res.get("pad", pad))
        count = count_frames(path, slug, pad)
    except (ValueError, TypeError):
        return result
    if count and count == res.get("count"):
        result.update(pad=pad, reusable=True, meta=meta)
    return result


def write_meta(cache_dir, info, plan, slug, pad, count, audio_name=None):
    size, mtime = _stat(info.path)
    meta = {
        "tool": TOOL_NAME,
        "version": META_VERSION,
        "source": {"path": os.path.abspath(info.path).replace("\\", "/"), "size": size, "mtime": mtime},
        "probe": info.to_dict(),
        "extract": plan.to_dict(),
        "result": {"count": count, "pad": pad, "slug": slug,
                   "pattern": FT.frame_pattern(slug, pad), "audio": audio_name},
        "created": datetime.datetime.now().replace(microsecond=0).isoformat(),
    }
    with open(os.path.join(cache_dir, META_NAME), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    return meta


def prepare_dir(cache_dir):
    """새로 추출할 폴더 - 예전 내용이 있으면 비우고 만든다 (반쯤 남은 캐시를 섞지 않게)."""
    if os.path.isdir(cache_dir):
        shutil.rmtree(cache_dir)
    os.makedirs(cache_dir)


def remove_dir(cache_dir):
    """캐시 폴더 삭제. movie_cache 아래 폴더만 지운다 (엉뚱한 폴더 보호)."""
    if not cache_dir or not os.path.isdir(cache_dir):
        return False
    if os.path.basename(os.path.dirname(os.path.normpath(cache_dir))) != CACHE_FOLDER:
        raise ValueError("Refusing to delete a folder outside movie_cache: {0}".format(cache_dir))
    shutil.rmtree(cache_dir, ignore_errors=True)
    root = os.path.dirname(os.path.normpath(cache_dir))
    try:
        if not os.listdir(root):
            os.rmdir(root)
    except OSError:
        pass
    return True


def estimate_bytes(width, height, count):
    """jpg q3 기준 대략 용량 (표시용). 장당 픽셀 x 0.12 바이트."""
    return int(width * height * 0.12 * count)


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024.0 or unit == "GB":
            return "{0:.0f} {1}".format(n, unit) if unit != "GB" else "{0:.1f} {1}".format(n, unit)
        n /= 1024.0
