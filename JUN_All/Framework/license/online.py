# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-08
# Framework.license.online - 서명된 해지 목록(revocation.json)을 받아 검증 (방식 C, P4)
#
# 계획서 docs/plans/JUN_License_C_Rollout_plan.md 2-2 · 3-1.
# 표준 라이브러리(urllib)만 쓴다 - 마야 번들 파이썬에서도 돈다. 예외를 밖으로 내지 않는다.
#
#   fetch_revocation(url, timeout, public_key) -> payload dict 또는 None (서명 검증 통과분만)
#   is_revoked(payload, license_id)            -> bool
#   server_date(payload)                       -> datetime.date 또는 None
#
# 검증 실패 · 네트워크 실패는 모두 None 으로 돌려준다 (호출 쪽에서 오프라인 수명 로직으로 간다).
# 위조된 목록(개발자 개인키로 서명 안 된 것)은 받아들이지 않는다 - 공격자가 빈 목록을 끼워 넣어도 무시된다.

import base64
import datetime
import json

try:
    from urllib.request import urlopen, Request
except ImportError:                                    # 쓸 일 없는 py2 안전장치
    urlopen = None
    Request = None

from Framework.license import jun_license as _jl

REVOCATION_URL = "https://raw.githubusercontent.com/elom1213/Maya_Tool_Revoke/main/revocation.json"
TIMEOUT_SEC = 4
MAX_BYTES = 256 * 1024
# 개인정보를 담지 않는 일반 클라이언트 이름 (전역 규칙 - 사용자 · 프로젝트 식별 정보 금지).
USER_AGENT = "JUN-license/1"


def _default_opener(url, timeout):
    if urlopen is None:
        return None
    req = Request(url, headers={"User-Agent": USER_AGENT})
    resp = urlopen(req, timeout=timeout)
    try:
        return resp.read(MAX_BYTES + 1)
    finally:
        try:
            resp.close()
        except Exception:
            pass


def fetch_revocation(url=REVOCATION_URL, timeout=TIMEOUT_SEC, public_key=None, opener=None):
    """해지 목록을 받아 서명을 검증한다. 통과하면 payload dict, 아니면 None. 예외 없음.

    opener : (url, timeout) -> bytes 주입 (시험용). 기본 = urllib.
    public_key : 시험용 주입. 기본 = jun_license.TRUSTED_PUBLIC_KEYS.
    """
    try:
        raw = (opener or _default_opener)(url, timeout)
        if not raw or len(raw) > MAX_BYTES:
            return None
        data = json.loads(raw.decode("utf-8-sig"))
        payload = data.get("payload")
        signature = data.get("signature")
        if not isinstance(payload, dict) or not isinstance(signature, str):
            return None
        sig = base64.b64decode(signature.encode("ascii"), validate=True)
        if not _jl.signature_ok(payload, sig, public_key):
            return None
        return payload
    except Exception:
        return None


def is_revoked(payload, license_id):
    if not isinstance(payload, dict) or not license_id:
        return False
    revoked = payload.get("revoked")
    return isinstance(revoked, list) and license_id in revoked


def server_date(payload):
    if not isinstance(payload, dict):
        return None
    try:
        return datetime.datetime.strptime(str(payload.get("server_date")), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
