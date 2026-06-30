"""鉴权路由（参考实现，内存存储、明文 token）。生产请用 JWT + 哈希口令。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr

from app.deps import current_user, err
from app.security import create_token
from app.store import DB, nid

router = APIRouter(prefix="/api/v1", tags=["auth"])

FREE_CREDITS = 200


class Credentials(BaseModel):
    email: EmailStr
    password: str


def _public(user: dict) -> dict:
    return {k: user[k] for k in ("id", "email", "plan", "credits", "locale_pref")}


@router.post("/auth/register", status_code=201)
def register(body: Credentials) -> dict:
    if any(u["email"] == body.email for u in DB["users"].values()):
        raise err("CONFLICT", "email exists", 409)
    uid = nid()
    DB["users"][uid] = {"id": uid, "email": body.email, "password": body.password,
                        "plan": "free", "credits": FREE_CREDITS, "locale_pref": "en"}
    return {"token": create_token(uid), "user": _public(DB["users"][uid])}


@router.post("/auth/login")
def login(body: Credentials) -> dict:
    for uid, u in DB["users"].items():
        if u["email"] == body.email and u["password"] == body.password:
            return {"token": create_token(uid), "user": _public(u)}
    raise err("UNAUTHORIZED", "bad credentials", 401)


@router.get("/me")
def me(user: dict = Depends(current_user)) -> dict:
    return _public(user)
