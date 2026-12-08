# -*- coding: utf-8 -*-
# Framework.license 순수 시험 (python · mayapy 어느 쪽으로도, 마야 불필요)
#
#   python Framework/tests/test_license.py
#
# 시험마다 임시 키쌍을 만들어 public_key= 로 주입한다 - 실제 개인키를 읽지 않는다.
# 계획서 docs/plans/B00000_License_Checker_plan.md 7장.

import base64
import datetime
import json
import os
import shutil
import sys
import tempfile

_JUN_ALL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if _JUN_ALL not in sys.path:
    sys.path.insert(0, _JUN_ALL)

from Framework.license import ed25519
from Framework.license import jun_license as JL
from Framework.license import machine_id as MID

sys.path.insert(0, os.path.join(_JUN_ALL, "dev", "license_issuer"))
import issue_license as ISS

PASSED = []
FAILED = []


def check(name, cond, detail=""):
    (PASSED if cond else FAILED).append(name)
    print("[{0}] {1}{2}".format("OK" if cond else "FAIL", name, "  " + str(detail) if detail and not cond else ""))


# ----------------------------------------------------------------------
# Ed25519 - RFC 8032 7.1 시험 벡터
# ----------------------------------------------------------------------

VECTORS = [
    # (seed, public, message, signature)
    ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
     "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
     "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
     "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
    ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
     "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
     "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
     "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
    ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
     "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
     "af82",
     "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac"
     "18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a"),
]


def test_ed25519():
    for i, (seed, public, message, signature) in enumerate(VECTORS):
        seed, public = bytes.fromhex(seed), bytes.fromhex(public)
        message, signature = bytes.fromhex(message), bytes.fromhex(signature)

        check("E{0}a public key from seed".format(i), ed25519.public_key_from_seed(seed) == public)
        check("E{0}b sign matches RFC".format(i), ed25519.sign(seed, message) == signature)
        check("E{0}c verify".format(i), ed25519.verify(public, message, signature))

        bad = bytearray(signature)
        bad[5] ^= 1
        check("E{0}d flipped signature bit fails".format(i), not ed25519.verify(public, message, bytes(bad)))
        check("E{0}e other message fails".format(i), not ed25519.verify(public, message + b"x", signature))

    check("E9 garbage input returns False", not ed25519.verify(b"\x00" * 5, b"m", b"\x01" * 64)
          and not ed25519.verify(b"\xff" * 32, b"m", b"\xff" * 64))


# ----------------------------------------------------------------------
# 라이선스
# ----------------------------------------------------------------------

SEED = os.urandom(32)
PUBLIC = ed25519.public_key_from_seed(SEED)
MACHINE = "AAAA-BBBB-CCCC-DDDD-EEEE-FFFF-0000-1111"
TODAY = datetime.date(2027, 1, 10)


def make(folder, name="a.jlic", seed=SEED, machine=MACHINE, expires="2027-03-07",
         tools=("*",), grace=7, mutate=None):
    data = ISS.build_license(seed, u"studio-A / 홍길동", machine, expires, tools, grace, "JLIC-TEST-0001",
                             issued="2026-12-08")
    if mutate:
        mutate(data)
    path = os.path.join(folder, name)
    ISS.write_license(data, path)
    return path


def ev(path, tool=None, today=TODAY, machine=MACHINE):
    return JL.evaluate_file(path, tool, today=today, machine=machine, public_key=PUBLIC)


def test_license(tmp):
    r = ev(make(tmp))
    check("L1 valid -> OK", r.status == JL.OK and r.ok and r.days_left == 56, r.status)
    check("L1b payload kept (unicode licensee)", r.payload.get("licensee") == u"studio-A / 홍길동")

    path = make(tmp, expires="2027-01-10")
    check("L2 expiry day itself -> OK", ev(path).status == JL.OK)
    check("L3 day after expiry, grace 7 -> OK_GRACE",
          ev(path, today=datetime.date(2027, 1, 11)).status == JL.OK_GRACE)
    check("L4 last grace day -> OK_GRACE", ev(path, today=datetime.date(2027, 1, 17)).status == JL.OK_GRACE)
    check("L5 after grace -> EXPIRED", ev(path, today=datetime.date(2027, 1, 18)).status == JL.EXPIRED)
    check("L6 grace 0, day after -> EXPIRED",
          ev(make(tmp, expires="2027-01-10", grace=0), today=datetime.date(2027, 1, 11)).status == JL.EXPIRED)

    def tamper_expires(data):
        data["payload"]["expires"] = "2099-01-01"
    r = ev(make(tmp, mutate=tamper_expires))
    check("L7 edited payload -> BAD_SIGNATURE", r.status == JL.BAD_SIGNATURE and not r.payload, r.status)

    check("L8 forged with another key -> BAD_SIGNATURE",
          ev(make(tmp, seed=os.urandom(32))).status == JL.BAD_SIGNATURE)

    # 내장 공개키로는 임시 키 서명이 통과하면 안 된다 (공개키만으로 위조 불가).
    check("L9 temp key vs built-in public key -> BAD_SIGNATURE",
          JL.evaluate_file(make(tmp), today=TODAY, machine=MACHINE).status == JL.BAD_SIGNATURE)

    other = ed25519.public_key_from_seed(os.urandom(32))
    check("L9b trusted list: any matching key passes",
          JL.evaluate_file(make(tmp), today=TODAY, machine=MACHINE, public_key=[other, PUBLIC]).status == JL.OK)
    check("L9c trusted list without the signer -> BAD_SIGNATURE",
          JL.evaluate_file(make(tmp), today=TODAY, machine=MACHINE, public_key=[other]).status == JL.BAD_SIGNATURE)

    check("L10 other machine -> WRONG_MACHINE", ev(make(tmp), machine="1111-2222").status == JL.WRONG_MACHINE)
    check("L11 machine id typed differently -> OK",
          ev(make(tmp, machine="aaaabbbbccccddddeeeeffff00001111")).status == JL.OK)
    check("L12 machine * -> OK", ev(make(tmp, machine="*"), machine="ZZZZ").status == JL.OK)

    path = make(tmp, tools=("A00410_SecondaryMotion",))
    check("L13 tool in list -> OK", ev(path, "A00410_SecondaryMotion").status == JL.OK)
    check("L14 tool not in list -> TOOL_NOT_COVERED", ev(path, "A00110_animTool").status == JL.TOOL_NOT_COVERED)
    check("L15 no tool given -> tools not checked", ev(path).status == JL.OK)
    check("L16 tools * covers anything", ev(make(tmp), "Whatever").status == JL.OK)

    # 형식
    def write(name, raw):
        p = os.path.join(tmp, name)
        with open(p, "wb") as f:
            f.write(raw)
        return p

    check("F1 broken json -> BAD_FORMAT", ev(write("f1.jlic", b"{not json")).status == JL.BAD_FORMAT)
    check("F2 empty file -> BAD_FORMAT", ev(write("f2.jlic", b"")).status == JL.BAD_FORMAT)
    check("F3 json list -> BAD_FORMAT", ev(write("f3.jlic", b"[1,2]")).status == JL.BAD_FORMAT)
    check("F4 no signature -> BAD_FORMAT", ev(write("f4.jlic", b'{"payload":{}}')).status == JL.BAD_FORMAT)
    check("F5 signature not base64 -> BAD_FORMAT",
          ev(write("f5.jlic", b'{"payload":{},"signature":"!!!"}')).status == JL.BAD_FORMAT)
    check("F6 huge file -> BAD_FORMAT", ev(write("f6.jlic", b" " * (JL.MAX_FILE_BYTES + 1))).status == JL.BAD_FORMAT)
    check("F7 missing file -> UNREADABLE", ev(os.path.join(tmp, "nope.jlic")).status == JL.UNREADABLE)
    check("F8 binary garbage -> BAD_FORMAT", ev(write("f8.jlic", os.urandom(300))).status == JL.BAD_FORMAT)

    # 서명은 맞는데 내용이 이상한 것 (발급 실수)
    def signed(payload):
        sig = ed25519.sign(SEED, JL.canonical_payload(payload))
        return json.dumps({"payload": payload, "signature": base64.b64encode(sig).decode()}).encode()

    good = {"licensee": "x", "machine_id": MACHINE, "expires": "2027-03-07", "tools": ["*"], "grace_days": 0}
    check("F9 signed minimal payload -> OK", ev(write("f9.jlic", signed(good))).status == JL.OK)
    for i, (key, value) in enumerate([("expires", "07/03/2027"), ("grace_days", -1), ("grace_days", "7"),
                                      ("tools", "*"), ("machine_id", "")]):
        bad = dict(good)
        bad[key] = value
        check("F10.{0} signed but bad {1} -> BAD_FORMAT".format(i, key),
              ev(write("f10.jlic", signed(bad))).status == JL.BAD_FORMAT)

    # BOM 이 붙은 파일 (메모장으로 다시 저장)
    with open(make(tmp, "bom.jlic"), "rb") as f:
        raw = f.read()
    check("F11 utf-8 BOM -> OK", ev(write("bom.jlic", b"\xef\xbb\xbf" + raw)).status == JL.OK)


def test_find(tmp):
    d1 = os.path.join(tmp, "d1")
    d2 = os.path.join(tmp, "d2")
    os.makedirs(os.path.join(d1, "sub"))
    os.makedirs(d2)
    a = make(d1, "a.jlic")
    make(os.path.join(d1, "sub"), "deep.jlic")
    with open(os.path.join(d1, "note.txt"), "w") as f:
        f.write("x")
    b = make(d2, "b.JLIC", expires="2026-01-01")

    old_env = dict(os.environ)
    try:
        os.environ["MAYA_APP_DIR"] = os.path.join(tmp, "maya_app")       # 실제 Documents 를 건드리지 않게
        os.environ["APPDATA"] = os.path.join(tmp, "appdata")
        os.environ[JL.ENV_DIR] = os.pathsep.join([d1, d1, os.path.join(tmp, "missing")])

        dirs = JL.search_dirs()
        check("S1 env dir first, duplicate removed", dirs[0] == os.path.normpath(d1) and dirs.count(dirs[0]) == 1, dirs)
        check("S2 default dir = MAYA_APP_DIR/JUN_License",
              JL.default_dir() == os.path.normpath(os.path.join(tmp, "maya_app", "JUN_License")), JL.default_dir())
        check("S3 only top level *.jlic", JL.find_license_files() == [a], JL.find_license_files())
        check("S4 extra dir, extension case ignored", JL.find_license_files([d2]) == [a, b])

        os.environ[JL.ENV_DIR] = b                                      # 파일을 직접 가리킴
        check("S5 env points at a file", JL.find_license_files() == [b])

        os.environ[JL.ENV_DIR] = d1
        results = JL.evaluate_all(extra_dirs=[d2], today=TODAY, machine=MACHINE, public_key=PUBLIC)
        check("S6 evaluate_all order + statuses", [r.status for r in results] == [JL.OK, JL.EXPIRED], results)
        check("S7 best = the passing one", JL.best(results).path == a)
        check("S8 best of failures = most useful", JL.best(
            [JL.LicenseResult(JL.BAD_FORMAT, ""), JL.LicenseResult(JL.EXPIRED, "")]).status == JL.EXPIRED)
        check("S9 best of nothing = None", JL.best([]) is None)

        # check() - 내장 공개키라 임시 키 파일은 전부 서명 실패
        ok, reason = JL.check("A00410_SecondaryMotion")
        check("C1 check() fails with reason", ok is False and reason.startswith("[BAD_SIGNATURE]"), reason)
        os.environ[JL.ENV_DIR] = os.path.join(tmp, "missing")
        ok, reason = JL.check("X")
        check("C2 check() no file -> NOT_FOUND", ok is False and reason.startswith("[NOT_FOUND]"), reason)
    finally:
        os.environ.clear()
        os.environ.update(old_env)


def test_machine():
    a, b = MID.machine_id(), MID.machine_id()
    parts = a.split("-")
    check("M1 stable", a == b)
    check("M2 format 8 x 4 hex", len(parts) == 8 and all(len(p) == 4 for p in parts)
          and all(c in "0123456789ABCDEF" for c in "".join(parts)), a)
    check("M3 normalize", MID.normalize("ab-cd ef") == "ABCDEF" and MID.normalize("*") == "*")
    check("M4 real documents dir exists", os.path.isdir(JL._documents_dir()), JL._documents_dir())


def test_real_key():
    # 저장소에 박힌 공개키가 형식에 맞는지 (0 으로만 찬 자리표시자가 아닌지).
    keys = JL.TRUSTED_PUBLIC_KEYS
    check("K1 built-in public keys are curve points", len(keys) >= 1 and len(set(keys)) == len(keys) and all(
        len(bytes.fromhex(k)) == 32 and ed25519._decompress(bytes.fromhex(k)) is not None and set(k) != {"0"}
        for k in keys))


def main():
    tmp = tempfile.mkdtemp(prefix="jun_license_test_")
    try:
        test_ed25519()
        test_license(tmp)
        test_find(tmp)
        test_machine()
        test_real_key()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n{0} passed, {1} failed".format(len(PASSED), len(FAILED)))
    for name in FAILED:
        print("  FAILED: " + name)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
