# -*- coding: utf-8 -*-
# Framework.license 온라인 해지 · 오프라인 수명 · 집행(guard) 시험 (python, 마야 불필요)
#
#   python Framework/tests/test_license_online.py
#
# 네트워크를 타지 않는다 - fetcher · state_io · today · opener 를 주입한다.
# 임시 키쌍을 만들어 쓰고, guard 시험에서만 TRUSTED_PUBLIC_KEYS 를 잠깐 바꿔 끼운다(끝나면 되돌림).
# 계획서 docs/plans/JUN_License_C_Rollout_plan.md 10장.

import base64
import datetime
import os
import sys
import tempfile

_JUN_ALL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if _JUN_ALL not in sys.path:
    sys.path.insert(0, _JUN_ALL)

from Framework.license import ed25519
from Framework.license import jun_license as JL
from Framework.license import online as ONLINE

PASSED = []
FAILED = []


def check(name, cond, detail=""):
    (PASSED if cond else FAILED).append(name)
    print("[{0}] {1}{2}".format("OK" if cond else "FAIL", name, "  " + str(detail) if detail and not cond else ""))


SEED = os.urandom(ed25519.SEED_SIZE)
PUB = ed25519.public_key_from_seed(SEED)
D = datetime.date


def sign_payload(payload):
    return ed25519.sign(SEED, JL.canonical_payload(payload))


def make_license_result(expires="2099-01-01", grace=7, lid="JLIC-T-0001", tools=None, machine="*"):
    """서명된 라이선스를 임시 파일에 써서 OK 결과(LicenseResult)를 얻는다."""
    payload = {
        "licensee": "t", "machine_id": machine, "issued": "2026-01-01",
        "expires": expires, "tools": tools or ["*"], "license_id": lid, "grace_days": grace,
    }
    data = '{{"payload": {0}, "signature": "{1}"}}'.format(
        JL.canonical_payload(payload).decode("utf-8"),
        base64.b64encode(sign_payload(payload)).decode("ascii"))
    fd, path = tempfile.mkstemp(suffix=JL.LICENSE_EXT)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(data)
    res = JL.evaluate_file(path, machine="*", public_key=PUB, today=D(2026, 1, 1))
    return res, path


def rev_payload(revoked, server="2026-06-01"):
    return {"revoked": list(revoked), "server_date": server, "updated": server + "T00:00:00Z", "format": 1}


def mem_state():
    box = {}
    return box, (lambda: box.get("v"), lambda rec: box.__setitem__("v", rec))


# ----------------------------------------------------------------------
# online.py - fetch/검증 (opener 주입)
# ----------------------------------------------------------------------

def rev_file_bytes(payload, seed=SEED):
    sig = base64.b64encode(ed25519.sign(seed, JL.canonical_payload(payload))).decode("ascii")
    return ('{{"payload": {0}, "signature": "{1}"}}'.format(
        JL.canonical_payload(payload).decode("utf-8"), sig)).encode("utf-8")

p = rev_payload(["JLIC-X"])
got = ONLINE.fetch_revocation(public_key=PUB, opener=lambda u, t: rev_file_bytes(p))
check("fetch: valid signature returns payload", got is not None and got.get("revoked") == ["JLIC-X"])

other = os.urandom(ed25519.SEED_SIZE)
got2 = ONLINE.fetch_revocation(public_key=PUB, opener=lambda u, t: rev_file_bytes(p, seed=other))
check("fetch: wrong-key signature rejected (None)", got2 is None)


def boom(u, t):
    raise IOError("no network")

check("fetch: network error -> None", ONLINE.fetch_revocation(public_key=PUB, opener=boom) is None)
check("is_revoked true", ONLINE.is_revoked(p, "JLIC-X"))
check("is_revoked false", not ONLINE.is_revoked(p, "JLIC-NOPE"))
check("server_date parse", ONLINE.server_date(rev_payload([], "2026-06-01")) == D(2026, 6, 1))


# ----------------------------------------------------------------------
# evaluate_online
# ----------------------------------------------------------------------

res, _ = make_license_result(lid="JLIC-A")
box, sio = mem_state()
out = JL.evaluate_online(res, today=D(2026, 6, 1), fetcher=lambda: rev_payload([]), state_io=sio)
check("online ok -> OK", out.status == JL.OK, out.status)
check("online ok writes state", box.get("v", {}).get("last_server_date") == "2026-06-01")

res, _ = make_license_result(lid="JLIC-B")
out = JL.evaluate_online(res, today=D(2026, 6, 1), fetcher=lambda: rev_payload(["JLIC-B"]), state_io=mem_state()[1])
check("online revoked -> REVOKED", out.status == JL.REVOKED and not out.ok, out.status)

# 서버 날짜가 만료를 지났으면, 로컬 시계로는 통과여도 EXPIRED (시계 되돌림 방어)
res, _ = make_license_result(expires="2026-01-10", grace=7, lid="JLIC-C")
out = JL.evaluate_online(res, today=D(2026, 1, 5), fetcher=lambda: rev_payload([], "2026-03-01"), state_io=mem_state()[1])
check("online server_date past expiry -> EXPIRED", out.status == JL.EXPIRED, out.status)

# 오프라인: 기록 없음
res, _ = make_license_result(lid="JLIC-D")
out = JL.evaluate_online(res, today=D(2026, 6, 1), fetcher=lambda: None, state_io=mem_state()[1])
check("offline no record -> OFFLINE_STALE", out.status == JL.OFFLINE_STALE and not out.ok, out.status)

# 오프라인: 6일 전 확인 -> 통과
box, sio = mem_state()
box["v"] = {"last_server_date": "2026-05-26"}
res, _ = make_license_result(lid="JLIC-E")
out = JL.evaluate_online(res, today=D(2026, 6, 1), fetcher=lambda: None, state_io=sio)
check("offline 6 days -> OK_OFFLINE (ok)", out.status == JL.OK_OFFLINE and out.ok, out.status)

# 오프라인: 8일 전 확인 -> 차단
box, sio = mem_state()
box["v"] = {"last_server_date": "2026-05-24"}
out = JL.evaluate_online(res, today=D(2026, 6, 1), fetcher=lambda: None, state_io=sio)
check("offline 8 days -> OFFLINE_STALE", out.status == JL.OFFLINE_STALE, out.status)

# 오프라인: 시계를 과거로
box, sio = mem_state()
box["v"] = {"last_server_date": "2026-06-10"}
out = JL.evaluate_online(res, today=D(2026, 6, 1), fetcher=lambda: None, state_io=sio)
check("offline clock rolled back -> OFFLINE_STALE", out.status == JL.OFFLINE_STALE, out.status)

# 실패 결과는 그대로 통과 (evaluate_online 이 손대지 않음)
bad = JL.LicenseResult(JL.EXPIRED, "x")
check("evaluate_online passes through a failed result", JL.evaluate_online(bad).status == JL.EXPIRED)


# ----------------------------------------------------------------------
# guard - 관찰 모드 vs enforce
# ----------------------------------------------------------------------

_tmpdir = tempfile.mkdtemp(prefix="jl_guard_")
_payload = {
    "licensee": "t", "machine_id": "*", "issued": "2026-01-01", "expires": "2099-01-01",
    "tools": ["*"], "license_id": "JLIC-G", "grace_days": 7,
}
with open(os.path.join(_tmpdir, "g.jlic"), "w", encoding="utf-8") as f:
    f.write('{{"payload": {0}, "signature": "{1}"}}'.format(
        JL.canonical_payload(_payload).decode("utf-8"),
        base64.b64encode(sign_payload(_payload)).decode("ascii")))

_saved_keys = JL.TRUSTED_PUBLIC_KEYS
JL.TRUSTED_PUBLIC_KEYS = [PUB.hex()]            # 이 시험 동안만 임시 키를 신뢰
try:
    revoked_fetch = {"fetcher": lambda: rev_payload(["JLIC-G"]), "state_io": mem_state()[1]}
    ok_fetch = {"fetcher": lambda: rev_payload([]), "state_io": mem_state()[1]}

    # 유효 + 해지 안 됨 -> 두 모드 다 True
    check("guard valid (observe) -> True",
          JL.guard("A00050_uvTool", enforce=False, extra_dirs=[_tmpdir], online_deps=ok_fetch) is True)
    check("guard valid (enforce) -> True",
          JL.guard("A00050_uvTool", enforce=True, extra_dirs=[_tmpdir], online_deps=ok_fetch) is True)

    # 해지됨 -> 관찰은 True(로그만), enforce 는 False
    logs = []
    r_obs = JL.guard("A00050_uvTool", logger=logs.append, enforce=False,
                     extra_dirs=[_tmpdir], online_deps=revoked_fetch)
    check("guard revoked (observe) -> True", r_obs is True)
    check("guard revoked (observe) logs would-block",
          any("OBSERVE" in m and "REVOKED" in m for m in logs), logs)

    r_enf = JL.guard("A00050_uvTool", enforce=True, extra_dirs=[_tmpdir], online_deps=revoked_fetch)
    check("guard revoked (enforce) -> False", r_enf is False)

    # 라이선스 없음 -> 관찰 True / enforce False
    empty = tempfile.mkdtemp(prefix="jl_empty_")
    check("guard no-license (observe) -> True",
          JL.guard("A00050_uvTool", enforce=False, extra_dirs=[empty], online_deps=ok_fetch) is True)
    check("guard no-license (enforce) -> False",
          JL.guard("A00050_uvTool", enforce=True, extra_dirs=[empty], online_deps=ok_fetch) is False)
finally:
    JL.TRUSTED_PUBLIC_KEYS = _saved_keys


# ----------------------------------------------------------------------
print("\n{0} passed, {1} failed".format(len(PASSED), len(FAILED)))
if FAILED:
    print("FAILED:", ", ".join(FAILED))
    sys.exit(1)
