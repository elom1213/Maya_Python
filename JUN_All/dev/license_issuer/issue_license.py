# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-08
# dev/license_issuer/issue_license.py - 라이선스 발급 CLI (개발자 PC 전용, 릴리즈 제외)
#
# 계획서 docs/plans/JUN_Tool_Licensing_plan.md 3-3 의 최소판 (PySide 발급 창은 P2).
#
#   python issue_license.py keygen
#   python issue_license.py pubkey
#   python issue_license.py issue --licensee "studio-A" --machine 3F2A-... --expires 2027-03-07
#                                 [--tools "*"] [--grace 7] [--id JLIC-...] [--out a.jlic]
#
# ★ 개인키는 저장소 밖 %USERPROFILE%/.jun_license/ 에 둔다 (환경변수 JUN_LICENSE_KEY_DIR 로 옮길 수 있다).
#   이 파일을 잃으면 새 라이선스를 발급할 수 없고, 남에게 넘어가면 누구나 발급할 수 있다.
#   keygen 뒤에 나온 공개키를 Framework/license/jun_license.py 의 TRUSTED_PUBLIC_KEYS 에 더한다.
#   발급 PC 가 여러 대면 PC 마다 keygen 을 따로 한다 - 개인키를 옮기지 않는다 (계획서 3-4).
#
# 발급할 때마다 같은 폴더의 issued.jsonl 에 한 줄 남긴다 (누구 · 어느 PC · 언제까지).

import argparse
import base64
import datetime
import json
import os
import sys

_JUN_ALL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if _JUN_ALL not in sys.path:
    sys.path.insert(0, _JUN_ALL)

from Framework.license import ed25519
from Framework.license import jun_license

KEY_FILE = "jun_license_private.key"
LEDGER_FILE = "issued.jsonl"


def key_dir():
    return os.environ.get("JUN_LICENSE_KEY_DIR") or os.path.join(
        os.path.expanduser("~"), ".jun_license")


def key_path():
    return os.path.join(key_dir(), KEY_FILE)


def load_seed():
    with open(key_path(), "r") as f:
        seed = bytes.fromhex(f.read().strip())
    if len(seed) != ed25519.SEED_SIZE:
        raise ValueError("private key file is damaged: {0}".format(key_path()))
    return seed


def build_license(seed, licensee, machine, expires, tools, grace_days, license_id, issued=None):
    """서명된 라이선스 dict 를 만든다. 시험에서도 이 함수를 쓴다."""
    payload = {
        "licensee": licensee,
        "machine_id": machine,
        "issued": issued or datetime.date.today().isoformat(),
        "expires": expires,
        "tools": list(tools),
        "license_id": license_id,
        "grace_days": int(grace_days),
    }
    signature = ed25519.sign(seed, jun_license.canonical_payload(payload))
    return {"payload": payload, "signature": base64.b64encode(signature).decode("ascii")}


def write_license(data, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def cmd_keygen(args):
    path = key_path()
    if os.path.exists(path) and not args.force:
        print("[ERROR] A private key already exists: {0}".format(path))
        print("        Replacing it invalidates every license issued so far. Use --force to replace.")
        return 1

    os.makedirs(key_dir(), exist_ok=True)
    seed = os.urandom(ed25519.SEED_SIZE)
    with open(path, "w") as f:
        f.write(seed.hex() + "\n")

    print("[OK] Private key written: {0}".format(path))
    print("     Keep it out of any repository and back it up.")
    print("Public key (add to Framework/license/jun_license.py TRUSTED_PUBLIC_KEYS):")
    print(ed25519.public_key_from_seed(seed).hex())
    return 0


def cmd_pubkey(args):
    public = ed25519.public_key_from_seed(load_seed()).hex()
    print(public)
    if public not in jun_license.TRUSTED_PUBLIC_KEYS:
        print("[WARN] Not in jun_license.TRUSTED_PUBLIC_KEYS - licenses from this key will be rejected.")
    return 0


def cmd_issue(args):
    datetime.datetime.strptime(args.expires, "%Y-%m-%d")       # 형식이 틀리면 여기서 멈춘다

    seed = load_seed()
    public = ed25519.public_key_from_seed(seed)
    if public.hex() not in jun_license.TRUSTED_PUBLIC_KEYS:
        print("[ERROR] The public key of this private key is not in jun_license.TRUSTED_PUBLIC_KEYS.")
        return 1

    tools = [t.strip() for t in args.tools.split(",") if t.strip()]
    license_id = args.id or "JLIC-{0}-{1}".format(
        datetime.date.today().strftime("%Y%m%d"), os.urandom(2).hex().upper())

    data = build_license(seed, args.licensee, args.machine, args.expires, tools, args.grace, license_id)

    out = args.out or "{0}{1}".format(license_id, jun_license.LICENSE_EXT)
    write_license(data, out)

    with open(os.path.join(key_dir(), LEDGER_FILE), "a", encoding="utf-8") as f:
        f.write(json.dumps(data["payload"], ensure_ascii=False, sort_keys=True) + "\n")

    # 방금 쓴 파일을 검사 쪽 코드로 되읽어 본다 (PC 지문은 발급 대상 것으로).
    result = jun_license.evaluate_file(out, machine=None if args.machine == "*" else args.machine)
    print("[OK] Issued: {0}".format(os.path.abspath(out)))
    print("     {0} - {1}".format(result.status, result.message))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="JUN tool license issuer")
    sub = parser.add_subparsers(dest="command")
    sub.required = True

    p = sub.add_parser("keygen", help="create the private key (once)")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_keygen)

    p = sub.add_parser("pubkey", help="print the public key")
    p.set_defaults(func=cmd_pubkey)

    p = sub.add_parser("issue", help="issue a signed license file")
    p.add_argument("--licensee", required=True)
    p.add_argument("--machine", required=True, help="Machine ID from License Checker, or * for any PC")
    p.add_argument("--expires", required=True, help="YYYY-MM-DD (valid through this day)")
    p.add_argument("--tools", default="*", help="comma separated tool folder names, or *")
    p.add_argument("--grace", type=int, default=7)
    p.add_argument("--id", default=None)
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_issue)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
