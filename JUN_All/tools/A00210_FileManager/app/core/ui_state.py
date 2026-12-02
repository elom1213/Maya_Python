# Python Script by Ji Hun Park
# last Update date : 2026-12-02
# A00210_FileManager - PC 단위 화면 상태 (UI/DCC 비의존) (v01.62)
#
# 프로파일과 무관한 화면 설정(예: Shrink 애니메이션 선택)을 PC 하나에 하나인 파일에 둔다.
# git 밖(~/.jun_filemanager)이라 Push 되지 않는다 - library_settings.py 와 같은 자리.
#
#   ~/.jun_filemanager/ui_state.json   {"shrink_anim": "log", ...}

import os
import json

from . import prefs as prefs_mod

STATE_NAME = "ui_state.json"

# 시험에서 바꿔 끼울 수 있게 모듈 속성. None 이면 **호출 시점의** prefs.PREFS_DIR 아래
# (prefs.PREFS_DIR 를 임시 폴더로 바꾸는 기존 시험들이 실제 ~/.jun_filemanager 를 건드리지 않게).
STATE_PATH = None


def state_path():
    return STATE_PATH or os.path.join(prefs_mod.PREFS_DIR, STATE_NAME)


def _read():
    try:
        with open(state_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def get(key, default=None):
    """값 하나. 없거나 못 읽으면 default."""
    return _read().get(key, default)


def set(key, value):  # noqa: A001 - 모듈 함수 이름 (ui_state.set)
    """값 하나를 저장(다른 키는 그대로). 저장 실패는 조용히 넘긴다 - 화면 설정일 뿐이다."""
    data = _read()
    data[key] = value
    path = state_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
