"""计费路由：充值下单 + 渠道回调（credits 充值，账本幂等）。

渠道无关：Stripe/Paddle/Airwallex 经 payments.registry 切换。
/billing/confirm 仅供 Mock 开发演示（无真实渠道时模拟支付成功）。
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.deps import current_user, err
from app.payments.registry import get_payment
from app.store import DB, add_ledger

router = APIRouter(prefix="/api/v1", tags=["billing"])

# 充值包 -> 到账 credits
PACKS = {"starter": 500, "growth": 2000, "pro": 8000}


class CheckoutReq(BaseModel):
    pack: str


class ConfirmReq(BaseModel):
    ref: str


@router.post("/billing/checkout")
def checkout(body: CheckoutReq, user: dict = Depends(current_user)) -> dict:
    if body.pack not in PACKS:
        raise err("VALIDATION", "unknown pack", 422)
    credits = PACKS[body.pack]
    c = get_payment().create_checkout(user["id"], body.pack, credits)
    DB["pending_pay"][c.ref] = {"user_id": user["id"], "credits": credits}
    return {"checkout_url": c.checkout_url, "ref": c.ref, "credits": credits}


@router.post("/billing/webhook")
async def webhook(request: Request) -> dict:
    body = await request.body()
    sig = request.headers.get("stripe-signature", "")
    ev = get_payment().parse_webhook(body, sig)
    if not ev.ok or not ev.user_id:
        return {"status": "ignored"}
    applied = add_ledger(ev.user_id, ev.credits, "topup", "topup:" + ev.ref)
    return {"status": "applied" if applied else "duplicate"}


@router.post("/billing/confirm")
def confirm(body: ConfirmReq, user: dict = Depends(current_user)) -> dict:
    """开发用：模拟支付成功并到账（仅 Mock 渠道场景）。"""
    pending = DB["pending_pay"].get(body.ref)
    if not pending or pending["user_id"] != user["id"]:
        raise err("NOT_FOUND", "pending payment not found", 404)
    applied = add_ledger(user["id"], pending["credits"], "topup", "topup:" + body.ref)
    return {"credits": user["credits"], "applied": applied}
