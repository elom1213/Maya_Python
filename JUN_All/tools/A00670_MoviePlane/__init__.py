# -*- coding: utf-8 -*-
# A00670_MoviePlane - mp4 를 마야 프레임마다 한 장면씩 보이게 (ffmpeg 캐시 + 이미지 플레인)
#   run() - 창을 연다
# launch 는 Qt · Framework 를 부르므로 run() 안에서 늦게 import 한다
# (app/core 순수 모듈을 Qt 없는 python 으로 시험할 수 있게).


def run(reload_module=True):
    from .launch import run as _run
    return _run(reload_module)


__all__ = ["run"]
