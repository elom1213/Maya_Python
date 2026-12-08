# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-08
# Framework.license.jun_license - 서명된 라이선스 파일(.jlic) 찾기 + 검사
#
# 계획서 docs/plans/JUN_Tool_Licensing_plan.md 의 방식 A (오프라인 서명 파일), 단계 P1.
# 세부 결정은 docs/plans/B00000_License_Checker_plan.md 3장.
# Qt · maya 에 기대지 않는다 - 마야 안에서도 윈도우 파이썬에서도 같은 결과를 내야 한다.
#
#   check(tool_name)               -> (ok, reason)          # 릴리즈 툴 진입 파일이 부를 한 줄
#   find_license_files()           -> [경로, ...]
#   evaluate_file(path, tool_name) -> LicenseResult          # 파일 하나를 자세히
#   evaluate_all(tool_name)        -> [LicenseResult, ...]
#   best(results)                  -> LicenseResult 또는 None
#
# 검사 순서 : 파일 읽기 -> 서명 -> PC 지문 -> 만료(+유예) -> 툴 범위.
# 아직 없는 것 : 온라인 해지 목록 · 서버 시각 (P4), 마지막 확인 시각 기록.
#
# 여기에는 공개키(검증 전용)만 있다. 개인키는 dev/license_issuer 가 저장소 밖에 둔다.
# 사용자 눈에 닿는 문장(LicenseResult.message)은 영어 (전역 규칙).

import base64
import datetime
import json
import os
import sys

from Framework.license import ed25519
from Framework.license import machine_id as _machine

# 라이선스를 검증하는 공개키 목록 (Ed25519, 16진 64 글자). 이 중 아무 키로든 서명이 맞으면 유효.
# 발급 PC 마다 다른 키쌍을 쓰고 공개키만 여기에 더한다 (계획서 JUN_Tool_Licensing_plan.md 3-4, D8) -
# 개인키를 PC 사이로 옮기지 않고, 한 PC 가 털리면 그 줄만 빼면 된다.
# 줄을 빼면 그 키로 서명한 파일은 전부 무효가 된다.
TRUSTED_PUBLIC_KEYS = [
    "ccd11ebae70149b0ee2b66fefe03c6366172c652cf153d09d80cf64cc1a0a071",     # 발급 PC 1 (2026-12-08)
]

LICENSE_EXT = ".jlic"
ENV_DIR = "JUN_LICENSE_DIR"            # 폴더 또는 파일 경로. 여러 개는 os.pathsep 로.
FOLDER_NAME = "JUN_License"            # <Documents>/maya/JUN_License
MAX_FILE_BYTES = 64 * 1024             # 라이선스는 1 KB 안팎 - 이보다 크면 다른 파일이다.

ANY = "*"                              # tools / machine_id 의 "전부"

# 집행 모드 (계획서 JUN_License_C_Rollout_plan.md D10). 릴리즈 빌더가 산출물에서 True 로 바꾼다.
ENFORCE = False                        # False = 관찰 모드 (로그만, 차단 안 함)
OFFLINE_MAX_DAYS = 7                   # 마지막 온라인 확인이 이보다 오래면 차단 (enforce 시, D11)

# 결과 코드
OK = "OK"
OK_GRACE = "OK_GRACE"                  # 만료됐지만 유예일 안 - 통과
OK_OFFLINE = "OK_OFFLINE"              # 오프라인이지만 마지막 온라인 확인이 OFFLINE_MAX_DAYS 이내 - 통과
NOT_FOUND = "NOT_FOUND"
UNREADABLE = "UNREADABLE"
BAD_FORMAT = "BAD_FORMAT"
BAD_SIGNATURE = "BAD_SIGNATURE"
WRONG_MACHINE = "WRONG_MACHINE"
EXPIRED = "EXPIRED"
TOOL_NOT_COVERED = "TOOL_NOT_COVERED"
REVOKED = "REVOKED"                    # 개발자가 해지 목록에 올림 (온라인, P4)
OFFLINE_STALE = "OFFLINE_STALE"        # 오프라인인데 마지막 온라인 확인이 너무 오래됨 / 시계 되돌림

# 실패가 여럿일 때 사용자에게 보여 줄 순서 - "거의 맞았던" 것이 먼저.
_FAIL_ORDER = [REVOKED, OFFLINE_STALE, EXPIRED, TOOL_NOT_COVERED, WRONG_MACHINE, BAD_SIGNATURE, BAD_FORMAT, UNREADABLE]


class LicenseResult(object):
    """파일 하나를 검사한 결과."""

    def __init__(self, status, message, path="", payload=None, days_left=None):
        self.status = status
        self.message = message
        self.path = path
        self.payload = payload or {}       # 서명이 맞았을 때만 채운다 (틀린 파일의 내용은 믿지 않는다)
        self.days_left = days_left         # 만료일까지 남은 날 (당일 = 0, 지났으면 음수)

    @property
    def ok(self):
        return self.status in (OK, OK_GRACE, OK_OFFLINE)

    def __repr__(self):
        return "<LicenseResult {0} {1}>".format(self.status, os.path.basename(self.path))


class _FormatError(Exception):
    pass


# ----------------------------------------------------------------------
# 찾기
# ----------------------------------------------------------------------

def _documents_dir():
    # 윈도우가 아는 Documents. OneDrive 로 옮겨진 PC 에서는 ~/Documents 가 아니다.
    # 마야도 같은 값을 쓰므로 마야 안팎에서 같은 폴더가 나온다.
    if sys.platform.startswith("win"):
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            # CSIDL_PERSONAL = 5, SHGFP_TYPE_CURRENT = 0
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def _maya_app_dir():
    env = os.environ.get("MAYA_APP_DIR")
    if env:
        return env.split(os.pathsep)[0]
    return os.path.join(_documents_dir(), "maya")


def default_dir():
    """라이선스 파일을 두라고 안내하는 기본 폴더."""
    return os.path.normpath(os.path.join(_maya_app_dir(), FOLDER_NAME))


def search_dirs(extra_dirs=None):
    """라이선스를 찾는 곳. 앞에 있을수록 먼저. 없는 폴더도 목록에는 넣는다(화면에 보여 주려고)."""
    found = []

    def add(path):
        if not path:
            return
        path = os.path.normpath(os.path.expandvars(os.path.expanduser(str(path))))
        if os.path.normcase(path) not in [os.path.normcase(p) for p in found]:
            found.append(path)

    for part in os.environ.get(ENV_DIR, "").split(os.pathsep):
        add(part.strip())

    add(default_dir())

    appdata = os.environ.get("APPDATA")
    if appdata:
        add(os.path.join(appdata, "JUN", "license"))

    for path in extra_dirs or []:
        add(path)

    return found


def find_license_files(extra_dirs=None):
    """search_dirs 바로 아래의 *.jlic (하위 폴더는 보지 않는다). 파일을 직접 가리킨 경로도 받는다."""
    files = []

    def add(path):
        if os.path.normcase(path) not in [os.path.normcase(p) for p in files]:
            files.append(path)

    for folder in search_dirs(extra_dirs):
        if os.path.isfile(folder):
            if folder.lower().endswith(LICENSE_EXT):
                add(folder)
            continue
        if not os.path.isdir(folder):
            continue
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        for name in names:
            path = os.path.join(folder, name)
            if name.lower().endswith(LICENSE_EXT) and os.path.isfile(path):
                add(path)

    return files


# ----------------------------------------------------------------------
# 읽기 · 서명
# ----------------------------------------------------------------------

def canonical_payload(payload):
    """서명 대상 바이트. 발급 쪽과 검사 쪽이 글자 하나까지 같아야 한다 - 이 함수 하나만 쓴다."""
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def read_license(path):
    """-> (payload dict, signature bytes). 모양이 틀리면 _FormatError, 못 읽으면 OSError."""
    if os.path.getsize(path) > MAX_FILE_BYTES:
        raise _FormatError("file is too large to be a license")

    with open(path, "rb") as f:
        raw = f.read()

    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        raise _FormatError("JSON expected")

    if not isinstance(data, dict):
        raise _FormatError("JSON object expected")

    payload = data.get("payload")
    signature = data.get("signature")
    if not isinstance(payload, dict) or not isinstance(signature, str):
        raise _FormatError("payload or signature is missing")

    try:
        signature = base64.b64decode(signature.encode("ascii"), validate=True)
    except Exception:
        raise _FormatError("signature is not valid base64")

    return payload, signature


def _parse_date(value, field):
    try:
        return datetime.datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise _FormatError("'{0}' is not a YYYY-MM-DD date".format(field))


def _public_keys(public_key=None):
    # 시험용 주입은 키 하나(bytes) 또는 여러 개(list).
    if public_key is None:
        return [bytes.fromhex(key) for key in TRUSTED_PUBLIC_KEYS]
    if isinstance(public_key, (bytes, bytearray)):
        return [bytes(public_key)]
    return list(public_key)


def signature_ok(payload, signature, public_key=None):
    """신뢰 목록의 아무 키로든 서명이 맞으면 True."""
    message = canonical_payload(payload)
    return any(ed25519.verify(key, message, signature) for key in _public_keys(public_key))


# ----------------------------------------------------------------------
# 검사
# ----------------------------------------------------------------------

def covers_tool(payload, tool_name):
    tools = payload.get("tools")
    if not isinstance(tools, list):
        return False
    return ANY in tools or tool_name in tools


def evaluate_file(path, tool_name=None, today=None, machine=None, public_key=None):
    """파일 하나를 검사한다. 예외를 내지 않는다.

    tool_name : 주면 payload.tools 가 그 툴을 여는지도 본다. None 이면 툴 범위는 보지 않는다.
    today · machine · public_key : 시험용 주입 (기본 = 오늘 · 이 PC · 내장 공개키 목록).
    """
    try:
        payload, signature = read_license(path)
    except _FormatError as exc:
        return LicenseResult(BAD_FORMAT, "Not a valid license file ({0}).".format(exc), path)
    except (IOError, OSError) as exc:
        return LicenseResult(UNREADABLE, "Cannot read the file ({0}).".format(exc), path)

    # 서명부터. 틀리면 내용은 하나도 믿지 않는다 (payload 를 결과에 싣지 않는다).
    if not signature_ok(payload, signature, public_key):
        return LicenseResult(
            BAD_SIGNATURE,
            "Signature check failed. The file was modified or was not issued by the developer.",
            path)

    # 서명은 맞는데 내용이 이상하면 발급 쪽 실수다.
    try:
        expires = _parse_date(payload.get("expires"), "expires")
        grace = payload.get("grace_days", 0)
        if isinstance(grace, bool) or not isinstance(grace, int) or grace < 0:
            raise _FormatError("'grace_days' is not a non-negative integer")
        if not isinstance(payload.get("tools"), list):
            raise _FormatError("'tools' is not a list")
        licensed_machine = payload.get("machine_id")
        if not isinstance(licensed_machine, str) or not licensed_machine:
            raise _FormatError("'machine_id' is missing")
    except _FormatError as exc:
        return LicenseResult(BAD_FORMAT, "License content is invalid ({0}).".format(exc), path, payload)

    today = today or datetime.date.today()
    days_left = (expires - today).days

    this_machine = machine or _machine.machine_id()
    if licensed_machine != ANY and _machine.normalize(licensed_machine) != _machine.normalize(this_machine):
        return LicenseResult(
            WRONG_MACHINE, "This license was issued for a different PC.", path, payload, days_left)

    if days_left < -grace:
        return LicenseResult(
            EXPIRED,
            "The license expired on {0} ({1} day(s) ago).".format(expires.isoformat(), -days_left),
            path, payload, days_left)

    if tool_name and not covers_tool(payload, tool_name):
        return LicenseResult(
            TOOL_NOT_COVERED,
            "This license does not include '{0}'.".format(tool_name), path, payload, days_left)

    if days_left < 0:
        return LicenseResult(
            OK_GRACE,
            "The license expired on {0}. Grace period: {1} more day(s).".format(
                expires.isoformat(), grace + days_left),
            path, payload, days_left)

    return LicenseResult(
        OK,
        "The license is valid until {0} ({1} day(s) left).".format(expires.isoformat(), days_left),
        path, payload, days_left)


def evaluate_all(tool_name=None, extra_dirs=None, today=None, machine=None, public_key=None):
    """찾은 파일 전부를 검사한다 (찾은 순서)."""
    return [
        evaluate_file(path, tool_name, today=today, machine=machine, public_key=public_key)
        for path in find_license_files(extra_dirs)
    ]


def best(results):
    """여러 결과 중 사용자에게 보여 줄 하나. 통과가 있으면 가장 오래 남은 것, 없으면 가장 아까운 실패."""
    results = list(results)
    if not results:
        return None

    passed = [r for r in results if r.ok]
    if passed:
        return max(passed, key=lambda r: (r.status == OK, r.days_left))

    def rank(result):
        return _FAIL_ORDER.index(result.status) if result.status in _FAIL_ORDER else len(_FAIL_ORDER)

    return min(results, key=rank)


def not_found_result():
    return LicenseResult(
        NOT_FOUND,
        "No license file (*{0}) was found. Put the file in: {1}".format(LICENSE_EXT, default_dir()))


def check(tool_name, extra_dirs=None):
    """릴리즈 툴이 부르는 한 줄. -> (ok, reason). 어떤 경우에도 예외를 내지 않는다."""
    try:
        result = best(evaluate_all(tool_name, extra_dirs)) or not_found_result()
        return result.ok, "[{0}] {1}".format(result.status, result.message)
    except Exception as exc:                     # 검사 자체가 깨져도 툴을 예외로 죽이지 않는다
        return False, "[ERROR] License check failed: {0}".format(exc)


# ----------------------------------------------------------------------
# 온라인 해지 + 오프라인 수명 (방식 C, P4) · 집행(guard)
# 계획서 docs/plans/JUN_License_C_Rollout_plan.md 2-3 · 3-2.
# ----------------------------------------------------------------------

STATE_DIRNAME = ".state"
STATE_FILE = "state.json"


def state_path():
    """온라인 확인 기록을 두는 곳 (사용자 쓰기 가능 폴더 - Framework 안이 아니다)."""
    return os.path.join(default_dir(), STATE_DIRNAME, STATE_FILE)


def _state_read(state_io=None):
    if state_io is not None:
        data = state_io[0]()
        return data if isinstance(data, dict) else {}
    try:
        with open(state_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _state_write(server_date, state_io=None, today=None):
    rec = {
        "last_server_date": server_date.isoformat(),
        "last_online_check": (today or datetime.date.today()).isoformat(),
        "format": 1,
    }
    if state_io is not None:
        state_io[1](rec)
        return
    try:
        path = state_path()
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rec, f)
    except Exception:
        pass


def _expiry_at(payload, path, today):
    """서명 검증된 payload 의 만료를 주어진 '오늘'로 재평가한다 (서버 날짜로 시계 교정)."""
    expires = _parse_date(payload.get("expires"), "expires")
    grace = payload.get("grace_days", 0)
    if isinstance(grace, bool) or not isinstance(grace, int) or grace < 0:
        grace = 0
    days_left = (expires - today).days
    if days_left < -grace:
        return LicenseResult(
            EXPIRED, "The license expired on {0} ({1} day(s) ago).".format(
                expires.isoformat(), -days_left), path, payload, days_left)
    if days_left < 0:
        return LicenseResult(
            OK_GRACE, "The license expired on {0}. Grace period: {1} more day(s).".format(
                expires.isoformat(), grace + days_left), path, payload, days_left)
    return LicenseResult(
        OK, "The license is valid until {0} ({1} day(s) left).".format(
            expires.isoformat(), days_left), path, payload, days_left)


def evaluate_online(result, today=None, fetcher=None, state_io=None, public_key=None):
    """오프라인 검사가 통과한 result 를 받아 온라인 해지 · 서버 시각 · 오프라인 수명까지 본다.

    fetcher  : () -> revocation payload(dict) 또는 None. 기본 = online.fetch_revocation (서명 검증 포함).
    state_io : (read()->dict, write(rec)) 주입 (시험용). 기본 = state_path() 파일.
    today    : 주입 (기본 오늘).
    result 가 None 이거나 이미 실패면 그대로 돌려준다.
    """
    if result is None or not result.ok:
        return result
    today = today or datetime.date.today()
    payload = result.payload
    license_id = payload.get("license_id")
    path = result.path

    if fetcher is None:
        from Framework.license import online as _online

        def fetcher():
            return _online.fetch_revocation(public_key=public_key)

    try:
        rev = fetcher()
    except Exception:
        rev = None

    if rev is not None:
        from Framework.license import online as _online
        sdate = _online.server_date(rev) or today
        _state_write(sdate, state_io, today=today)
        if license_id and _online.is_revoked(rev, license_id):
            return LicenseResult(
                REVOKED, "This license was revoked by the developer.", path, payload, result.days_left)
        try:
            return _expiry_at(payload, path, sdate)      # 서버 날짜로 만료 재평가
        except _FormatError:
            return result

    # 오프라인 - 마지막 성공한 온라인 확인을 본다
    state = _state_read(state_io)
    try:
        last = datetime.datetime.strptime(str(state.get("last_server_date")), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        last = None

    if last is None:
        return LicenseResult(
            OFFLINE_STALE,
            "Cannot verify online and no recent check is on record. Connect to the internet once.",
            path, payload, result.days_left)
    if today < last:
        return LicenseResult(
            OFFLINE_STALE, "The system clock is earlier than the last verification.",
            path, payload, result.days_left)
    age = (today - last).days
    if age > OFFLINE_MAX_DAYS:
        return LicenseResult(
            OFFLINE_STALE,
            "Not verified online for {0} day(s) (limit {1}). Connect to the internet.".format(
                age, OFFLINE_MAX_DAYS),
            path, payload, result.days_left)
    return LicenseResult(
        OK_OFFLINE, "Offline. Last verified {0} ({1} day(s) ago).".format(last.isoformat(), age),
        path, payload, result.days_left)


def guard(tool_name, logger=None, enforce=None, extra_dirs=None, online_deps=None):
    """릴리즈 진입 파일이 부르는 한 줄. -> bool (계속해도 되나). 어떤 예외도 내지 않는다.

    enforce     : None 이면 모듈 상수 ENFORCE 를 따른다.
                  관찰 모드(False)면 실패해도 로그만 남기고 True 를 돌려준다.
    online_deps : evaluate_online 에 넘길 시험용 주입 (today/fetcher/state_io/public_key).
    """
    if enforce is None:
        enforce = ENFORCE
    try:
        offline = best(evaluate_all(tool_name, extra_dirs)) or not_found_result()
        result = evaluate_online(offline, **(online_deps or {})) if offline.ok else offline
        reason = "[{0}] {1}".format(result.status, result.message)
        passed = result.ok
    except Exception as exc:
        reason = "[ERROR] License check failed: {0}".format(exc)
        passed = False

    if logger:
        try:
            logger(reason)
        except Exception:
            pass

    if passed:
        return True

    if not enforce:
        if logger:
            try:
                logger("[OBSERVE] would block: " + reason)
            except Exception:
                pass
        return True

    try:
        show_block_dialog(reason)
    except Exception:
        pass
    return False


def show_block_dialog(reason):
    """PySide 가 있고 QApplication 이 떠 있으면 영어 안내창, 아니면 print. 마야 · 스탠드얼론 안전."""
    text = ("This tool is not licensed on this computer.\n\n{0}\n\n"
            "Please contact the developer for a license or renewal.".format(reason))
    widgets = None
    for mod in ("PySide6", "PySide2"):
        try:
            widgets = __import__(mod, fromlist=["QtWidgets"]).QtWidgets
            break
        except Exception:
            widgets = None
    try:
        if widgets is not None and widgets.QApplication.instance() is not None:
            widgets.QMessageBox.warning(None, "License", text)
            return
    except Exception:
        pass
    print("[LICENSE] " + text)
