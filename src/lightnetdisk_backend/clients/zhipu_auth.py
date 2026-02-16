from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

_TOKEN_TTL_SECONDS = 180
_CACHE_TTL_SECONDS = 150


class _TokenCacheEntry:
    __slots__ = ("created_at", "token")

    def __init__(self, *, token: str, created_at: float) -> None:
        self.token = token
        self.created_at = created_at


_token_cache: dict[str, _TokenCacheEntry] = {}


def get_bearer_token(api_secret_key: str) -> str:
    """将配置密钥转换为 Bearer token, 并做短期缓存。

    - 输入 `APIKey.Secret`: 签发 HS256 JWT。
    - 输入非点号字符串: 视为已是 Bearer token, 原样返回。
    """
    api_secret_key = api_secret_key.strip()
    cached = _token_cache.get(api_secret_key)
    now = time.time()
    if cached is not None and (now - cached.created_at) < _CACHE_TTL_SECONDS:
        return cached.token

    if "." not in api_secret_key:
        # NOTE: 兼容直接传入上游 Bearer token 的场景。
        _token_cache[api_secret_key] = _TokenCacheEntry(token=api_secret_key, created_at=now)
        return api_secret_key

    api_key, secret = api_secret_key.split(".", 1)

    # IMPORTANT: 与官方/SDK常见时间戳语义保持一致, 降低签名校验不一致风险。
    now_ms = int(time.time() * 1000)
    now_unit = now_ms * 1000
    payload: dict[str, object] = {
        "api_key": api_key,
        "exp": now_unit + _TOKEN_TTL_SECONDS * 1000,
        "timestamp": now_unit,
    }
    header: dict[str, object] = {"alg": "HS256", "sign_type": "SIGN"}

    token = _jwt_hs256(header=header, payload=payload, secret=secret)
    _token_cache[api_secret_key] = _TokenCacheEntry(token=token, created_at=now)
    return token


def _jwt_hs256(*, header: dict[str, object], payload: dict[str, object], secret: str) -> str:
    """使用 HS256 生成 JWT。"""
    header_b64 = _b64url_json(header)
    payload_b64 = _b64url_json(payload)
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    # SECURITY: 使用 HMAC-SHA256 且不输出 secret 到日志。
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    sig_b64 = _b64url_bytes(sig)
    return f"{header_b64}.{payload_b64}.{sig_b64}"


def _b64url_json(data: dict[str, object]) -> str:
    raw = json.dumps(data, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return _b64url_bytes(raw)


def _b64url_bytes(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
