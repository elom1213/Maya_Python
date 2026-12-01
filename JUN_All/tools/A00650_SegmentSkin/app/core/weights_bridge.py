# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-01
# A00650_SegmentSkin - undo 되는 웨이트 쓰기 명령(app/plugin/jun_seg_skin_weights.py)에 데이터를 넘기는 다리
"""
명령 인자로 큰 배열을 넘기지 않는다 - 여기에 놓고(put) 명령의 doIt 이 가져간다(take).
플러그인은 반드시 이 canonical 경로(tools.A00650_SegmentSkin.app.core.weights_bridge)로 import 해야 같은 모듈 객체를 공유한다.
(A00180_abSymMesh undo_bridge 와 같은 방식)
"""

PENDING = []


def put(payload):
    del PENDING[:]
    PENDING.append(payload)


def take():
    return PENDING.pop() if PENDING else None
