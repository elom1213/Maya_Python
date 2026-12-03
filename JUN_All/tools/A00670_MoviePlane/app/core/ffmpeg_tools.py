# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-03
# A00670_MoviePlane - ffmpeg / ffprobe (maya · Qt 비의존)
#
# 계획서 docs/plans/A00670_MoviePlane_plan.md 5-1.
#   find_ffmpeg  : 설정 경로 -> PATH
#   probe        : ffprobe json -> MovieInfo
#   build_*_cmd  : 명령 리스트 (shell=False)
#   run_ffmpeg   : 별도 스레드가 stdout(-progress) 을 읽고, 호출 스레드는 짧게 돌며 콜백을 부른다.
#                  콜백 안에서 UI 가 processEvents · 취소 예외를 던질 수 있다 -> 그때 프로세스를 죽인다.

import json
import os
import shutil
import subprocess
import threading
import time

from .timing import fps_fraction

try:
    import queue
except ImportError:          # pragma: no cover - py2
    import Queue as queue


# 마야(GUI) 에서 콘솔 창이 번쩍 뜨지 않게
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _exe_name(base):
    return base + ".exe" if os.name == "nt" else base


def find_ffmpeg(user_path=None):
    """(ffmpeg, ffprobe) 경로. 못 찾은 쪽은 None.

    user_path : ffmpeg 실행 파일 또는 그 폴더. 있으면 같은 폴더의 ffprobe 를 함께 쓴다.
    없으면 시스템 PATH (A00200 · A00480 과 같은 방식)."""
    ffmpeg = ffprobe = None
    if user_path:
        p = os.path.expandvars(os.path.expanduser(user_path.strip().strip('"')))
        folder = p if os.path.isdir(p) else os.path.dirname(p)
        cand = p if os.path.isfile(p) else os.path.join(folder, _exe_name("ffmpeg"))
        if os.path.isfile(cand):
            ffmpeg = cand
        cand = os.path.join(folder, _exe_name("ffprobe"))
        if os.path.isfile(cand):
            ffprobe = cand
    if not ffmpeg:
        ffmpeg = shutil.which("ffmpeg")
    if not ffprobe:
        ffprobe = shutil.which("ffprobe")
    return ffmpeg, ffprobe


# ----------------------------------------------------------------------
# probe
# ----------------------------------------------------------------------

class MovieInfo(object):
    def __init__(self, path, width, height, fps, duration, frames, has_audio, codec, audio_codec=None):
        self.path = path
        self.width = int(width)
        self.height = int(height)
        self.fps = float(fps)
        self.duration = float(duration)
        self.frames = int(frames)
        self.has_audio = bool(has_audio)
        self.codec = codec or ""
        self.audio_codec = audio_codec or ""

    def to_dict(self):
        return {"width": self.width, "height": self.height, "fps": self.fps,
                "duration": self.duration, "frames": self.frames,
                "has_audio": self.has_audio, "codec": self.codec}

    def __repr__(self):
        return "MovieInfo({0}x{1}, {2:.3f} fps, {3:.3f} s, {4} fr, audio={5})".format(
            self.width, self.height, self.fps, self.duration, self.frames, self.has_audio)


def _rate(text):
    """'30000/1001' -> 29.97. 0 · 빈 값은 0.0."""
    try:
        if "/" in str(text):
            num, den = str(text).split("/", 1)
            den = float(den)
            return float(num) / den if den else 0.0
        return float(text)
    except (TypeError, ValueError):
        return 0.0


def parse_probe_json(path, data):
    """ffprobe json(dict) -> MovieInfo. 영상 스트림이 없으면 ValueError."""
    streams = data.get("streams") or []
    video = None
    audio = None
    for s in streams:
        kind = s.get("codec_type")
        if kind == "video" and video is None:
            # 앨범 아트(attached_pic) 는 영상이 아니다
            if (s.get("disposition") or {}).get("attached_pic"):
                continue
            video = s
        elif kind == "audio" and audio is None:
            audio = s
    if video is None:
        raise ValueError("No video stream: {0}".format(path))

    fps = _rate(video.get("avg_frame_rate")) or _rate(video.get("r_frame_rate"))
    if fps <= 0:
        raise ValueError("Cannot read the frame rate: {0}".format(path))

    duration = _rate(video.get("duration")) or _rate((data.get("format") or {}).get("duration"))
    frames = 0
    try:
        frames = int(video.get("nb_frames") or 0)
    except (TypeError, ValueError):
        frames = 0
    if duration <= 0 and frames:
        duration = frames / fps
    if duration <= 0:
        raise ValueError("Cannot read the duration: {0}".format(path))
    if not frames:
        frames = int(round(duration * fps))

    return MovieInfo(path, video.get("width") or 0, video.get("height") or 0, fps, duration, frames,
                     audio is not None, video.get("codec_name"),
                     audio.get("codec_name") if audio else None)


def probe(path, ffprobe):
    """ffprobe 로 영상 정보를 읽는다. 실패하면 ValueError (영어 메시지)."""
    if not ffprobe:
        raise ValueError("ffprobe not found.")
    if not os.path.isfile(path):
        raise ValueError("File not found: {0}".format(path))
    cmd = [ffprobe, "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path]
    try:
        out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        raise ValueError("ffprobe failed: {0}".format(e))
    if out.returncode != 0:
        err = out.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ValueError("Not a readable video: {0}{1}".format(
            os.path.basename(path), (" - " + err[-1]) if err else ""))
    try:
        data = json.loads(out.stdout.decode("utf-8", "replace"))
    except ValueError:
        raise ValueError("ffprobe returned unreadable data.")
    return parse_probe_json(path, data)


# ----------------------------------------------------------------------
# 명령
# ----------------------------------------------------------------------

SCALE_FILTERS = {
    "full": None,
    "half": "scale=trunc(iw/4)*2:-2",
    "quarter": "scale=trunc(iw/8)*2:-2",
}


def frame_pad(count):
    """번호 자릿수 - 4 자리, 1 만 장 이상이면 늘린다."""
    return max(4, len(str(int(count))))


def frame_pattern(slug, pad, ext="jpg"):
    return "{0}.%0{1}d.{2}".format(slug, pad, ext)


def frame_name(slug, index, pad, ext="jpg"):
    return "{0}.{1}.{2}".format(slug, str(int(index)).zfill(pad), ext)


def build_frames_cmd(ffmpeg, src, out_dir, slug, out_fps=None, scale="half", quality=3, pad=4):
    """이미지 시퀀스 추출 명령. 번호는 1 부터."""
    filters = []
    if out_fps:
        filters.append("fps=" + fps_fraction(out_fps))
    if SCALE_FILTERS.get(scale):
        filters.append(SCALE_FILTERS[scale])
    cmd = [ffmpeg, "-hide_banner", "-nostdin", "-y", "-i", src]
    if filters:
        cmd += ["-vf", ",".join(filters)]
    cmd += ["-start_number", "1", "-q:v", str(int(quality)),
            "-progress", "pipe:1", "-nostats",
            os.path.join(out_dir, frame_pattern(slug, pad)).replace("\\", "/")]
    return cmd


def build_audio_cmd(ffmpeg, src, out_wav):
    """오디오 wav 추출 명령 (PCM 16bit, A00480 csv_ops 와 같은 계열)."""
    return [ffmpeg, "-hide_banner", "-nostdin", "-y", "-i", src, "-vn",
            "-acodec", "pcm_s16le", "-ar", "48000", "-ac", "2",
            "-progress", "pipe:1", "-nostats",
            out_wav.replace("\\", "/")]


def parse_progress_line(line):
    """-progress 출력 한 줄. 'frame=12' -> ('frame', 12), 'out_time_us=..' -> ('time', 초),
    'progress=end' -> ('end', None). 그 밖은 None."""
    line = (line or "").strip()
    if "=" not in line:
        return None
    key, value = line.split("=", 1)
    if key == "frame":
        try:
            return ("frame", int(value))
        except ValueError:
            return None
    if key in ("out_time_us", "out_time_ms"):       # ffmpeg 버전에 따라 둘 다 마이크로초
        try:
            return ("time", int(value) / 1000000.0)
        except ValueError:
            return None
    if key == "progress" and value == "end":
        return ("end", None)
    return None


class FfmpegError(Exception):
    pass


def run_ffmpeg(cmd, on_progress=None, poll=0.05):
    """ffmpeg 를 돌리고 끝날 때까지 기다린다.

    on_progress(kind, value) : parse_progress_line 결과마다, 그리고 poll 초마다 (None, None) 으로 부른다.
    콜백이 예외를 던지면(취소 등) 프로세스를 죽이고 그 예외를 그대로 올린다.
    실패(종료 코드 != 0)면 FfmpegError(stderr 마지막 줄들)."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
    lines = queue.Queue()
    err_tail = []

    def _read_out():
        for raw in iter(proc.stdout.readline, b""):
            lines.put(raw.decode("utf-8", "replace"))
        proc.stdout.close()

    def _read_err():
        for raw in iter(proc.stderr.readline, b""):
            err_tail.append(raw.decode("utf-8", "replace").rstrip())
            if len(err_tail) > 20:
                del err_tail[0]
        proc.stderr.close()

    readers = [threading.Thread(target=_read_out), threading.Thread(target=_read_err)]
    for t in readers:
        t.daemon = True
        t.start()

    try:
        while True:
            try:
                line = lines.get(timeout=poll)
                item = parse_progress_line(line)
                if item and on_progress:
                    on_progress(item[0], item[1])
            except queue.Empty:
                if on_progress:
                    on_progress(None, None)
                if proc.poll() is not None and lines.empty() and not readers[0].is_alive():
                    break
    except BaseException:
        kill(proc)
        raise
    for t in readers:
        t.join(2.0)
    if proc.returncode != 0:
        tail = [l for l in err_tail if l.strip()][-3:]
        raise FfmpegError("ffmpeg failed (code {0}): {1}".format(proc.returncode, " | ".join(tail)))
    return proc.returncode


def kill(proc):
    try:
        proc.kill()
        proc.wait(5)
    except Exception:
        pass
    time.sleep(0.05)        # Windows : 파일 핸들이 풀릴 시간 (곧바로 폴더를 지우므로)
