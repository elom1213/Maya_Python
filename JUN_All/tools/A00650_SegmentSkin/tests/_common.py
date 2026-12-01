# -*- coding: utf-8 -*-
# A00650 시험 공용: 경로 설정 · check · 결과 출력
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (JUN_ALL, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    tail = str(extra) if extra is not None else ""
    print(("PASS " if cond else "FAIL ") + name + ("  | " + tail if tail else ""))


def finish():
    """결과 한 줄을 찍고 standalone 을 내린 뒤 종료 코드(전부 통과 = 0)로 끝낸다."""
    print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
    sys.stdout.flush()
    try:
        import maya.standalone
        maya.standalone.uninitialize()
    except Exception:                                      # noqa: BLE001
        pass
    os._exit(0 if all(R) else 1)
