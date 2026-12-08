# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-08
# Framework.license.machine_id - PC 지문
#
# 라이선스를 "이 PC" 에 묶는 값 (계획서 JUN_Tool_Licensing_plan.md 3-1). 완벽한 식별이 아니라
# "폴더째 남에게 복사" (T2) 를 막는 수준이다.
#
#   machine_id() -> "3F2A-91C0-...."  (16진 32 글자, 4 글자씩)
#
# 재료 (Windows) : 레지스트리 MachineGuid + 시스템 드라이브 볼륨 시리얼
#   - MAC 주소(uuid.getnode)는 쓰지 않는다. VPN · 가상 어댑터 · 도킹에 따라 값이 바뀌고,
#     MAC 을 못 찾으면 매번 다른 난수를 돌려준다 -> 멀쩡한 라이선스가 어느 날 막힌다.
#   - 사용자명은 넣지 않는다. PC 단위로 묶는다 (같은 PC 의 다른 계정도 같은 지문).
# 재료의 원본은 어디에도 남기지 않고 해시만 돌려준다 (개인정보).
#
# 재료를 바꾸면 이미 발급한 라이선스가 전부 틀려진다. 바꿀 때는 SCHEME 을 올리고
# 옛 계산도 함께 남길 것.

import hashlib
import os
import sys

SCHEME = "jun-machine-v1"


def _windows_machine_guid():
    try:
        import winreg
    except ImportError:
        return ""

    # 32 비트 파이썬에서도 64 비트 쪽 값을 읽도록 KEY_WOW64_64KEY.
    for access in (winreg.KEY_READ | winreg.KEY_WOW64_64KEY, winreg.KEY_READ):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, access)
            try:
                value, _kind = winreg.QueryValueEx(key, "MachineGuid")
            finally:
                winreg.CloseKey(key)
            if value:
                return str(value).strip().lower()
        except OSError:
            continue
    return ""


def _windows_volume_serial():
    try:
        import ctypes

        drive = os.environ.get("SystemDrive", "C:") + "\\"
        serial = ctypes.c_ulong(0)
        ok = ctypes.windll.kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p(drive), None, 0, ctypes.byref(serial), None, None, None, 0)
        if ok:
            return "{0:08x}".format(serial.value)
    except Exception:
        pass
    return ""


def _fallback_material():
    # Windows 가 아닐 때 - /etc/machine-id, 없으면 MAC.
    for path in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            with open(path, "r") as f:
                value = f.read().strip()
            if value:
                return [value]
        except (IOError, OSError):
            continue

    import uuid
    return ["{0:012x}".format(uuid.getnode())]


def _material():
    if sys.platform.startswith("win"):
        parts = [_windows_machine_guid(), _windows_volume_serial()]
        if any(parts):
            return parts
    return _fallback_material()


def format_id(hex32):
    hex32 = hex32.upper()
    return "-".join(hex32[i:i + 4] for i in range(0, len(hex32), 4))


def normalize(value):
    """비교용 - 대소문자 · 하이픈 · 공백을 지운다 (사용자가 옮겨 적다 생기는 차이)."""
    return "".join(ch for ch in str(value or "").upper() if ch.isalnum() or ch == "*")


def machine_id():
    """이 PC 의 지문. 같은 PC 에서는 늘 같은 값."""
    text = SCHEME + "|" + "|".join(_material())
    return format_id(hashlib.sha256(text.encode("utf-8")).hexdigest()[:32])
