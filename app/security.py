"""最小 JWT（HS256，stdlib 实现，无第三方依赖）。

生产可换 pyjwt/python-jose；此处保证零依赖即可签发/校验。
密钥从 JWT_SECRET 读取。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time

_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me").encode()


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _ub64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def create_token(uid: str, minutes: int = 10080) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": uid, "exp": int(time.time()) + minutes * 60}
    seg = (_b64(json.dumps(header, separators=(",", ":")).encode()) + "."
           + _b64(json.dumps(payload, separators=(",", ":")).encode()))
    sig = _b64(hmac.new(_SECRET, seg.encode(), hashlib.sha256).digest())
    return seg + "." + sig


def decode_token(token: str) -> str | None:
    try:
        seg, sig = token.rsplit(".", 1)
        expected = _b64(hmac.new(_SECRET, seg.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(_ub64(seg.split(".", 1)[1]))
        if int(payload.get("exp", 0)) < time.time():
            return None
        return payload.get("sub")
    except Exception:
        return None
