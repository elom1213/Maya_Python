# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-10
# B00000_License_Checker - 라이선스 등록 (Qt · maya 비의존)
#
# "등록" = 라이선스 파일을 툴이 찾는 기본 폴더(jun_license.default_dir())로 복사하는 것.
# 릴리즈 툴의 guard 는 그 폴더들만 본다 - 다른 곳에 있는 파일은 검사기에서 VALID 여도 툴이 못 찾는다.
# 검사 규칙은 여기 없다 (Framework/license/jun_license 하나만). 여기는 파일을 옮기기만 한다.

import os
import shutil

from Framework.license import jun_license as JL

REGISTERED = "REGISTERED"            # 새로 복사함
REPLACED = "REPLACED"                # 같은 이름의 다른 내용을 덮어씀
ALREADY = "ALREADY"                  # 이미 등록돼 있음 (같은 폴더의 파일이거나 내용이 같음)


def _same_path(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def is_registered(path):
    """path 가 툴이 찾는 폴더 바로 아래에 있는가 (= guard 가 이 파일을 본다)."""
    path = os.path.abspath(path)
    for folder in JL.search_dirs():
        if _same_path(folder, path) or _same_path(folder, os.path.dirname(path)):
            return True
    return False


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def register(path):
    """라이선스 파일을 기본 폴더로 복사한다. -> (state, 등록된 경로).

    유효한지는 묻지 않는다 - 부르는 쪽이 먼저 검사한다. 못 쓰면 OSError.
    """
    path = os.path.abspath(path)
    if is_registered(path):
        return ALREADY, path

    folder = JL.default_dir()
    name = os.path.basename(path)
    if not name.lower().endswith(JL.LICENSE_EXT):
        name += JL.LICENSE_EXT                    # 확장자가 다르면 guard 가 찾지 못한다
    dest = os.path.join(folder, name)

    state = REGISTERED
    if os.path.isfile(dest):
        if _read(dest) == _read(path):
            return ALREADY, dest
        state = REPLACED

    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(path, dest)
    return state, dest
