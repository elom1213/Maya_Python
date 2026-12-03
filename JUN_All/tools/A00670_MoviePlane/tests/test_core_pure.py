# -*- coding: utf-8 -*-
# A00670_MoviePlane - 순수 core 시험 (계획서 8-1 C1 ~ C8 + 추가). maya · Qt 없이 일반 python.
#   python test_core_pure.py <work_dir>
# work_dir 아래 시험 영상을 만들고, 영상 옆 movie_cache/ 에 추출한다.

import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_test_media as MK                                        # noqa: E402

from tools.A00670_MoviePlane.app.core import cache as CA           # noqa: E402
from tools.A00670_MoviePlane.app.core import ffmpeg_tools as FT    # noqa: E402
from tools.A00670_MoviePlane.app.core import pipeline as PL        # noqa: E402
from tools.A00670_MoviePlane.app.core import timing as TM          # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("{0} {1} {2}".format("PASS" if cond else "FAIL", name, detail))


def main(work):
    if os.path.isdir(os.path.join(work, CA.CACHE_FOLDER)):
        shutil.rmtree(os.path.join(work, CA.CACHE_FOLDER))
    media = MK.make(work)
    ffmpeg, ffprobe = MK.find_tools()

    # C1
    check("C1 fps_fraction", (TM.fps_fraction(29.97), TM.fps_fraction(23.976), TM.fps_fraction(30),
                              TM.fps_fraction(30000 / 1001.0)) == ("30000/1001", "24000/1001", "30", "30000/1001"))
    check("C1b fps_tag", (TM.fps_tag(30), TM.fps_tag(29.97)) == ("30fps", "29_97fps"))
    check("C1c maya unit", (TM.fps_to_maya_unit(24), TM.fps_to_maya_unit(29.97), TM.fps_to_maya_unit(12.5))
          == ("film", "29.97fps", None))

    # C2 / C3
    i30 = FT.probe(media["30fps_audio.mp4"], ffprobe)
    check("C2 probe 30fps", abs(i30.fps - 30) < 1e-6 and abs(i30.duration - 2.0) < 0.05
          and i30.frames == 60 and i30.has_audio and (i30.width, i30.height) == (320, 240), repr(i30))
    i23 = FT.probe(media["23976_noaudio.mp4"], ffprobe)
    check("C3 probe 23.976", abs(i23.fps - 24000 / 1001.0) < 1e-3 and not i23.has_audio, repr(i23))
    try:
        FT.probe(os.path.join(HERE, "test_core_pure.py"), ffprobe)
        check("C3b probe non-video raises", False)
    except ValueError as e:
        check("C3b probe non-video raises", True, str(e))

    # C4
    cmd = FT.build_frames_cmd("ffmpeg", "in.mp4", "out", "slug", 24.0, "half", 3, 4)
    vf = cmd[cmd.index("-vf") + 1]
    check("C4 frames cmd", vf == "fps=24,scale=trunc(iw/4)*2:-2" and cmd[cmd.index("-start_number") + 1] == "1"
          and cmd[-1] == "out/slug.%04d.jpg", " ".join(cmd))
    cmd = FT.build_frames_cmd("ffmpeg", "in.mp4", "out", "slug", None, "full", 3, 4)
    check("C4b 1:1 full has no -vf", "-vf" not in cmd)

    # C5 : 30fps 2s -> retime 24 = 48 장
    plan = TM.plan_extract(i30, 24.0, TM.MODE_RETIME, "half")
    res = CA.resolve(i30, plan)
    check("C5a not reusable first", not res["reusable"])
    ticks = {"frames": 0, "audio": 0, "idle": 0}

    def prog(phase, done, total):
        ticks[phase or "idle"] += 1

    t0 = time.time()
    ex = PL.extract(ffmpeg, i30, plan, res, True, prog)
    check("C5 retime 24 count", ex.count == 48, "count={0} expected~{1} ({2:.2f}s)".format(
        ex.count, plan.expected_count, time.time() - t0))
    check("C5b wav", ex.wav and os.path.isfile(ex.wav))
    check("C5c progress ticks", ticks["frames"] > 0, str(ticks))
    check("C5d cache under video folder", os.path.normpath(os.path.dirname(os.path.dirname(ex.cache_dir)))
          == os.path.normpath(os.path.dirname(media["30fps_audio.mp4"])), ex.cache_dir)
    meta = CA.read_meta(ex.cache_dir)
    check("C5e meta", meta and meta["result"]["count"] == 48 and meta["extract"]["mode"] == "retime")

    # 1:1 과 set_scene
    plan11 = TM.plan_extract(i30, 24.0, TM.MODE_ONE_TO_ONE, "quarter")
    ex11 = PL.extract(ffmpeg, i30, plan11, CA.resolve(i30, plan11), False)
    check("C5f 1:1 count", ex11.count == 60 and ex11.wav is None, str(ex11.count))
    plan23 = TM.plan_extract(i23, 24.0, TM.MODE_SET_SCENE, "full")
    ex23 = PL.extract(ffmpeg, i23, plan23, CA.resolve(i23, plan23), True)
    check("C5g set_scene 23.976 count", abs(ex23.count - 48) <= 1 and ex23.wav is None, str(ex23.count))

    # 홀수 크기
    iodd = FT.probe(media["25fps_odd_size.mp4"], ffprobe)
    planodd = TM.plan_extract(iodd, 25.0, TM.MODE_RETIME, "half")
    exodd = PL.extract(ffmpeg, iodd, planodd, CA.resolve(iodd, planodd), False)
    check("C5h odd size half", exodd.count == 50, str(exodd.count))

    # C6
    slug = CA.make_slug(u"D:/x/샷 010 (ref).mp4")
    check("C6 slug ascii", slug and all(ord(c) < 128 for c in slug), slug)
    check("C6b slug empty -> movie", CA.make_slug(u"한글.mp4") == "movie")
    ik = FT.probe(media[u"한글 샷 (ref).mp4"], ffprobe)
    pk = TM.plan_extract(ik, 24.0, TM.MODE_RETIME, "half")
    exk = PL.extract(ffmpeg, ik, pk, CA.resolve(ik, pk), True)
    check("C6c korean file name extract", exk.count == 24 and os.path.basename(exk.first_image) == "ref.0001.jpg",
          exk.first_image)
    check("C6d cp949 safe", CA.is_path_safe(u"D:/한글/a") and not CA.is_path_safe(u"D:/\u00e9\u0101/a"))

    # C7 재사용
    res2 = CA.resolve(i30, plan)
    check("C7 reusable second", res2["reusable"] and PL.from_cache(res2, True).count == 48)
    plan_other = TM.plan_extract(i30, 30.0, TM.MODE_RETIME, "half")
    check("C7b other fps not reusable", not CA.resolve(i30, plan_other)["reusable"])
    # mtime 바꾸면 해시가 바뀌어 다른 폴더
    st = os.stat(media["30fps_audio.mp4"])
    os.utime(media["30fps_audio.mp4"], (st.st_atime, st.st_mtime + 10))
    check("C7c mtime change -> not reusable", not CA.resolve(i30, plan)["reusable"])
    os.utime(media["30fps_audio.mp4"], (st.st_atime, st.st_mtime))
    # 장 하나 지우면 재사용 안 함
    os.remove(os.path.join(ex.cache_dir, FT.frame_name(ex.slug, 10, ex.pad)))
    check("C7d broken cache not reusable", not CA.resolve(i30, plan)["reusable"])

    # 오디오만 보충
    res11 = CA.resolve(i30, plan11)
    ex11b = PL.from_cache(res11, True)
    PL.ensure_audio(ffmpeg, i30, ex11b)
    check("C7e ensure_audio", ex11b.wav and os.path.isfile(ex11b.wav)
          and CA.read_meta(ex11b.cache_dir)["result"]["audio"])

    # 취소 = 폴더 없음
    class Stop(BaseException):
        pass

    def cancel(phase, done, total):
        raise Stop()

    plan_c = TM.plan_extract(i30, 60.0, TM.MODE_RETIME, "full")
    res_c = CA.resolve(i30, plan_c)
    try:
        PL.extract(ffmpeg, i30, plan_c, res_c, True, cancel)
        check("C9 cancel raises", False)
    except Stop:
        check("C9 cancel removes folder", not os.path.isdir(res_c["path"]))

    # C8
    exp = [(100, "hold", (1, True)), (100, "hide", (1, False)), (101, "hold", (1, True)),
           (148, "hide", (48, True)), (149, "hold", (48, True)), (149, "hide", (48, False)),
           (120.9999, "hold", (21, True)), (120.99995, "hold", (21, True))]
    ok = all(TM.frame_for_time(k, 101, 48, o) == e for k, o, e in exp)
    check("C8 frame_for_time", ok, str([TM.frame_for_time(k, 101, 48, o) for k, o, _ in exp]))

    # 삭제 보호
    try:
        CA.remove_dir(work)
        check("C10 remove_dir guard", False)
    except ValueError:
        check("C10 remove_dir guard", True)

    fails = [n for n, ok in RESULTS if not ok]
    print("\n{0}/{1} passed".format(len(RESULTS) - len(fails), len(RESULTS)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
