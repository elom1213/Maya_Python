# -*- coding: utf-8 -*-
# B00000_License_Checker - 이 PC 에서 라이선스 파일(*.jlic)을 찾아 유효한지 알려 주는 검사기
#   run() - 마야에서 창을 연다 (스탠드얼론은 launch.py 의 main() / run_standalone.bat)
# launch 는 Qt · Framework 를 부르므로 run() 안에서 늦게 import 한다.


def run(reload_module=True):
    from .launch import run as _run
    return _run(reload_module)


__all__ = ["run"]
