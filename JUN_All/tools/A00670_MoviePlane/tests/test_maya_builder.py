# -*- coding: utf-8 -*-
# A00670_MoviePlane - 마야 core 시험 (계획서 8-2 E0 ~ E10). mayapy standalone.
#   mayapy test_maya_builder.py <work_dir>
# work_dir 에 시험 영상 · 캐시를 만든다 (test_core_pure 와 같은 폴더를 써도 된다).

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import maya.standalone                                               # noqa: E402
maya.standalone.initialize()
import maya.cmds as cmds                                             # noqa: E402
import maya.mel as mel                                               # noqa: E402

import make_test_media as MK                                        # noqa: E402
from tools.A00670_MoviePlane.app.core import cache as CA           # noqa: E402
from tools.A00670_MoviePlane.app.core import ffmpeg_tools as FT    # noqa: E402
from tools.A00670_MoviePlane.app.core import pipeline as PL        # noqa: E402
from tools.A00670_MoviePlane.app.core import plane_builder as PB   # noqa: E402
from tools.A00670_MoviePlane.app.core import plane_registry as PR  # noqa: E402
from tools.A00670_MoviePlane.app.core import timing as TM          # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("{0} {1} {2}".format("PASS" if cond else "FAIL", name, detail))


def fe_at(shape, t):
    cmds.currentTime(t)
    return cmds.getAttr(shape + ".frameExtension")


def spec_for(ex, info, plan, **kw):
    w, h = TM.scaled_size(info.width, info.height, plan.scale)
    return PB.BuildSpec(info.path, ex.first_image, ex.cache_dir, ex.slug, ex.count,
                        plan.out_fps or info.fps, w, h, **kw)


def main(work):
    cmds.undoInfo(state=True, infinity=True)
    media = MK.make(work)
    ffmpeg, ffprobe = MK.find_tools()

    # E0 : 시간 단위 표
    bad = []
    for fps, unit in TM.MAYA_UNITS:
        try:
            cmds.currentUnit(time=unit)
            got = float(mel.eval("currentTimeUnitToFPS"))
            if not TM.same_fps(got, fps):
                bad.append((unit, fps, got))
        except Exception as e:
            bad.append((unit, fps, str(e)))
    check("E0 MAYA_UNITS", not bad, str(bad))
    cmds.currentUnit(time="film")

    info = FT.probe(media["30fps_audio.mp4"], ffprobe)
    plan = TM.plan_extract(info, 24.0, TM.MODE_RETIME, "half")
    res = CA.resolve(info, plan)
    ex = PL.from_cache(res, True) if res["reusable"] else PL.extract(ffmpeg, info, plan, res, True)

    # E1 / E2 : free 카메라
    cmds.file(new=True, force=True)
    cmds.currentUnit(time="film")
    out = PB.build(spec_for(ex, info, plan, camera_mode=PB.CAMERA_FREE, start_frame=1,
                            sound_wav=ex.wav, set_range=True))
    sh, tr = out["shape"], out["transform"]
    tags = ["jun_movieSource", "jun_movieCache", "jun_startFrame", "jun_frameCount", "jun_outFps",
            "jun_outside", "jun_sound"]
    check("E1 tags", all(cmds.attributeQuery(a, node=sh, exists=True) for a in tags))
    check("E1b image/type", cmds.getAttr(sh + ".imageName") == ex.first_image and cmds.getAttr(sh + ".type") == 0)
    check("E1c free plane aspect", abs(cmds.getAttr(sh + ".width") / cmds.getAttr(sh + ".height") - 4 / 3.0) < 0.01,
          "{0} x {1}".format(cmds.getAttr(sh + ".width"), cmds.getAttr(sh + ".height")))
    src = cmds.listConnections(sh + ".frameExtension", s=True, d=False) or []
    check("E2 driver is expression", len(src) == 1 and cmds.nodeType(src[0]) == "expression", str(src))
    check("E2b range", (cmds.playbackOptions(q=True, min=True), cmds.playbackOptions(q=True, max=True)) == (1, 48))
    check("E2c sound", out["sound"] and cmds.getAttr(out["sound"] + ".offset") == 1)

    # E3 : fps 변경
    a = fe_at(sh, 37)
    cmds.currentUnit(time="ntsc")
    b = fe_at(sh, 37)
    cmds.currentUnit(time="film")
    check("E3 fps change keeps frame", a == 37 and b == 37, "film={0} ntsc={1}".format(a, b))

    # E4 : start 101, hold / hide
    PR.set_start(sh, 101)
    got = []
    ok = True
    for mode in (TM.OUTSIDE_HOLD, TM.OUTSIDE_HIDE):
        PR.set_outside(sh, mode)
        for k in (100, 101, 148, 149):
            fe = fe_at(sh, k)
            vis = bool(cmds.getAttr(tr + ".visibility"))
            exp = TM.frame_for_time(k, 101, ex.count, mode)
            got.append((mode, k, fe, vis))
            ok = ok and (fe, vis) == exp
    check("E4 hold/hide matches frame_for_time", ok, str(got))
    PR.set_outside(sh, TM.OUTSIDE_HOLD)
    check("E4b back to hold: visible, no vis connection",
          cmds.getAttr(tr + ".visibility") and not cmds.listConnections(tr + ".visibility", s=True, d=False))

    # E5 : set_start -> sound offset
    PR.set_start(sh, 11)
    check("E5 start 11", fe_at(sh, 11) == 1 and cmds.getAttr(out["sound"] + ".offset") == 11)

    # E6 : 서브프레임
    PR.set_start(sh, 1)
    # 마야 시간 해상도 때문에 currentTime(36.9999) 은 37 로 반올림된다 - 그래서 36.75 까지만 본다
    got = (fe_at(sh, 36.5), fe_at(sh, 36.75), fe_at(sh, 37))
    check("E6 subframe floors", got == (36, 36, 37), str(got))

    # E7 : undo 한 번
    cmds.file(new=True, force=True)
    cmds.currentUnit(time="film")
    cmds.flushUndo()
    before = set(cmds.ls())
    out = PB.build(spec_for(ex, info, plan, camera_mode=PB.CAMERA_CURRENT, start_frame=1,
                            sound_wav=ex.wav))
    check("E7a current camera = persp (batch)", out["camera"] == "persp", str(out["camera"]))
    cmds.undo()
    after = set(cmds.ls())
    check("E7 one undo removes all", after == before, str(sorted(after - before)))

    # E8 : set scene fps - 키가 있는 씬
    cmds.file(new=True, force=True)
    cmds.currentUnit(time="film")
    loc = cmds.spaceLocator()[0]
    cmds.setKeyframe(loc, attribute="tx", time=48, value=1)
    PB.set_scene_fps(30000 / 1001.0)
    keys = cmds.keyframe(loc + ".tx", q=True, timeChange=True)
    print("E8 info: key at film 48 -> {0} after switching to 29.97 fps".format(keys))
    check("E8 set_scene_fps", cmds.currentUnit(q=True, time=True) == "29.97fps")
    cmds.currentUnit(time="film")

    # E9 : 셰이프 숨김 + hide 모드
    out = PB.build(spec_for(ex, info, plan, camera_mode=PB.CAMERA_NEW, start_frame=1,
                            outside=TM.OUTSIDE_HIDE))
    sh, tr = out["shape"], out["transform"]
    PR.set_visible(sh, False)
    fe_at(sh, 10)
    check("E9 shape hidden, transform driven", not cmds.getAttr(sh + ".visibility")
          and cmds.getAttr(tr + ".visibility"))
    check("E9b new camera", out["camera"] and cmds.objExists(out["camera"]) and out["camera"].startswith("mov_30fps_audio_cam"),
          str(out["camera"]))
    entries = PR.list_planes()
    check("E9c registry", len(entries) == 1 and entries[0].count == ex.count and entries[0].cache_ok
          and entries[0].camera, str([(e.name, e.camera, e.count) for e in entries]))

    # E10 : 삭제 - 캐시 공유면 남김
    out2 = PB.build(spec_for(ex, info, plan, camera_mode=PB.CAMERA_FREE, sound_wav=ex.wav))
    removed, msg = PR.delete(out2["shape"], delete_cache=True)
    check("E10a shared cache kept", not removed and os.path.isdir(ex.cache_dir)
          and not cmds.objExists(out2["sound"]), msg)
    removed, msg = PR.delete(sh, delete_cache=True)
    check("E10 delete + cache", removed and not os.path.isdir(ex.cache_dir) and not PR.list_planes(), msg)

    # Relink : 다시 뽑고 다른 폴더로 옮긴 뒤 다시 잇기
    res = CA.resolve(info, plan)
    ex = PL.extract(ffmpeg, info, plan, res, True)
    out = PB.build(spec_for(ex, info, plan, camera_mode=PB.CAMERA_FREE, sound_wav=ex.wav))
    moved = ex.cache_dir + "_moved"
    if os.path.isdir(moved):
        import shutil
        shutil.rmtree(moved)
    os.rename(ex.cache_dir, moved)
    check("E11a missing after move", not PR.list_planes()[0].cache_ok)
    n = PR.relink(out["shape"], moved)
    e = PR.list_planes()[0]
    check("E11 relink", n == ex.count and e.cache_ok
          and cmds.getAttr(out["sound"] + ".filename").startswith(moved.replace("\\", "/")))
    os.rename(moved, ex.cache_dir)

    fails = [n for n, ok in RESULTS if not ok]
    print("\n{0}/{1} passed".format(len(RESULTS) - len(fails), len(RESULTS)))
    return 1 if fails else 0


if __name__ == "__main__":
    code = main(sys.argv[1])
    maya.standalone.uninitialize()
    os._exit(code)
