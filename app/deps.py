"""依赖注入：鉴权 + 模型供应商。"""
from __future__ import annotations

from fastapi import Header, HTTPException

from app.providers.registry import get_llm as _resolve_llm
from app.security import decode_token
from app.store import DB


def err(code: str, message: str, status: int):
    return HTTPException(status, detail={"error": {"code": code, "message": message}})


def current_user(authorization: str = Header(default="")) -> dict:
    token = authorization.removeprefix("Bearer ").strip()
    uid = decode_token(token)
    if not uid or uid not in DB["users"]:
        raise err("UNAUTHORIZED", "missing or invalid token", 401)
    return DB["users"][uid]


def get_llm():
    """有 key 走真实模型，否则回退 Mock（见 providers/registry）。"""
    return _resolve_llm()
