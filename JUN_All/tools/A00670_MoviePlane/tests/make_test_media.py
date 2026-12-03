# -*- coding: utf-8 -*-
# A00670_MoviePlane - 시험 영상 만들기 (ffmpeg lavfi). 계획서 10-2.
#   python make_test_media.py <out_dir>
# ffmpeg 위치 : 환경변수 A00670_FFMPEG(파일 또는 폴더) -> PATH -> %TEMP%\ffmpeg.exe

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JUN_ALL = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if JUN_ALL not in sys.path:
    sys.path.insert(0, JUN_ALL)

from tools.A00670_MoviePlane.app.core import ffmpeg_tools as FT   # noqa: E402

MEDIA = {
    # 이름 : (lavfi 영상, 오디오 여부, 길이 초)
    "30fps_audio.mp4": ("testsrc=size=320x240:rate=30", True, 2),
    "23976_noaudio.mp4": ("testsrc=size=320x240:rate=24000/1001", False, 2),
    "25fps_odd_size.mp4": ("testsrc=size=321x241:rate=25", False, 2),
    u"한글 샷 (ref).mp4": ("testsrc=size=320x240:rate=24", True, 1),
}


def find_tools():
    ffmpeg, ffprobe = FT.find_ffmpeg(os.environ.get("A00670_FFMPEG"))
    if not ffmpeg:
        ffmpeg, ffprobe = FT.find_ffmpeg(os.environ.get("TEMP", ""))
    return ffmpeg, ffprobe


def make(out_dir):
    ffmpeg, _ = find_tools()
    if not ffmpeg:
        raise SystemExit("ffmpeg not found (set A00670_FFMPEG).")
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    paths = {}
    for name, (video, audio, dur) in MEDIA.items():
        dst = os.path.join(out_dir, name)
        paths[name] = dst
        if os.path.isfile(dst):
            continue
        cmd = [ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", video]
        if audio:
            cmd += ["-f", "lavfi", "-i", "sine=frequency=440"]
        cmd += ["-t", str(dur), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2"]
        if audio:
            cmd += ["-c:a", "aac"]
        cmd.append(dst)
        subprocess.check_call(cmd)
    return paths


if __name__ == "__main__":
    for p in make(sys.argv[1]).values():
        print(p)
