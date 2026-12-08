# -*- coding: utf-8 -*-
# Python Script by Ji Hun Park
# last Update date : 2026-12-08
# Framework.license.ed25519 - 순수 파이썬 Ed25519 (RFC 8032)
#
# 마야 번들 파이썬에는 `cryptography` 가 없다. 사용자 PC 에 설치를 요구하면 배포가 막히므로
# 표준 라이브러리(hashlib)만으로 서명을 검증한다 (계획서 JUN_Tool_Licensing_plan.md D3).
#
#   verify(public_key, message, signature) -> bool     # 릴리즈 툴이 쓰는 것은 이것뿐
#   public_key_from_seed(seed) / sign(seed, message)    # 발급 쪽(dev/license_issuer)과 시험용
#
# sign 이 여기 있어도 위험하지 않다 - 서명에는 개인키(seed)가 필요하고 그것은 배포하지 않는다.
# 순수 파이썬 서명은 시간 측정 공격에 약하지만 발급은 개발자 PC 에서 오프라인으로만 한다.
#
# 파이썬 3.7 (Maya 2022) 부터 돈다 - pow(x, -1, p) 를 쓰지 않는다.

import hashlib

_P = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_SQRT_M1 = pow(2, (_P - 1) // 4, _P)

SEED_SIZE = 32
PUBLIC_KEY_SIZE = 32
SIGNATURE_SIZE = 64


def _inv(x):
    return pow(x, _P - 2, _P)


def _sha512(data):
    return hashlib.sha512(data).digest()


# 점은 확장 좌표 (X, Y, Z, T), x = X/Z, y = Y/Z, x*y = T/Z.

def _add(p, q):
    a = (p[1] - p[0]) * (q[1] - q[0]) % _P
    b = (p[1] + p[0]) * (q[1] + q[0]) % _P
    c = 2 * p[3] * q[3] * _D % _P
    d = 2 * p[2] * q[2] % _P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _mul(s, p):
    q = (0, 1, 1, 0)                     # 항등원
    while s > 0:
        if s & 1:
            q = _add(q, p)
        p = _add(p, p)
        s >>= 1
    return q


def _equal(p, q):
    # x1/z1 == x2/z2  <=>  x1*z2 == x2*z1
    if (p[0] * q[2] - q[0] * p[2]) % _P != 0:
        return False
    if (p[1] * q[2] - q[1] * p[2]) % _P != 0:
        return False
    return True


def _recover_x(y, sign):
    if y >= _P:
        return None
    x2 = (y * y - 1) * _inv(_D * y * y + 1) % _P
    if x2 == 0:
        return None if sign else 0

    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P != 0:
        x = x * _SQRT_M1 % _P
    if (x * x - x2) % _P != 0:
        return None

    if (x & 1) != sign:
        x = _P - x
    return x


_GY = 4 * _inv(5) % _P
_GX = _recover_x(_GY, 0)
_G = (_GX, _GY, 1, _GX * _GY % _P)


def _compress(p):
    zinv = _inv(p[2])
    x = p[0] * zinv % _P
    y = p[1] * zinv % _P
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(data):
    if len(data) != 32:
        return None
    y = int.from_bytes(data, "little")
    sign = y >> 255
    y &= (1 << 255) - 1

    x = _recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _P)


def _expand_seed(seed):
    if len(seed) != SEED_SIZE:
        raise ValueError("seed must be 32 bytes")
    h = _sha512(seed)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= (1 << 254)
    return a, h[32:]


def public_key_from_seed(seed):
    """개인키(seed 32 바이트) -> 공개키 32 바이트."""
    a, _prefix = _expand_seed(seed)
    return _compress(_mul(a, _G))


def sign(seed, message):
    """seed 로 message 를 서명한다 -> 64 바이트. 발급 쪽에서만 쓴다."""
    a, prefix = _expand_seed(seed)
    public = _compress(_mul(a, _G))

    r = int.from_bytes(_sha512(prefix + message), "little") % _L
    rs = _compress(_mul(r, _G))
    h = int.from_bytes(_sha512(rs + public + message), "little") % _L
    s = (r + h * a) % _L

    return rs + int.to_bytes(s, 32, "little")


def verify(public_key, message, signature):
    """서명이 맞으면 True. 형식이 틀린 입력은 예외 없이 False."""
    try:
        if len(public_key) != PUBLIC_KEY_SIZE or len(signature) != SIGNATURE_SIZE:
            return False

        a = _decompress(bytes(public_key))
        if a is None:
            return False

        rs = bytes(signature[:32])
        r = _decompress(rs)
        if r is None:
            return False

        s = int.from_bytes(signature[32:], "little")
        if s >= _L:
            return False

        h = int.from_bytes(_sha512(rs + bytes(public_key) + bytes(message)), "little") % _L

        return _equal(_mul(s, _G), _add(r, _mul(h, a)))
    except Exception:
        return False
