"""支付抽象层：Stripe / Paddle / Airwallex 按配置切换，业务层不锁定单一渠道。

credits 账本（credit_ledger）是余额真相源；支付成功仅触发一次幂等充值。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass
class Checkout:
    checkout_url: str
    ref: str            # 本次充值的唯一引用，用作幂等键


@dataclass
class PaymentEvent:
    ref: str
    user_id: str
    credits: int
    ok: bool = True


@runtime_checkable
class PaymentProvider(Protocol):
    def create_checkout(self, user_id: str, pack: str, credits: int) -> Checkout:
        """创建支付会话，返回跳转 URL 与幂等引用。"""
        ...

    def parse_webhook(self, body: bytes, signature: str) -> PaymentEvent:
        """校验并解析回调，返回应充值的用户与额度。"""
        ...
