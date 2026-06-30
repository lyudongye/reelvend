"""Mock 支付：无渠道 key 时用于开发与测试。create→confirm 即视为支付成功。"""
from __future__ import annotations

import json

from app.payments.base import Checkout, PaymentEvent
from app.store import nid


class MockPayment:
    def create_checkout(self, user_id: str, pack: str, credits: int) -> Checkout:
        ref = "mock_" + nid()
        # 真实渠道这里是托管支付页；mock 直接给一个可被 /billing/confirm 调用的引用
        return Checkout(checkout_url="/app/?mock_checkout=" + ref, ref=ref)

    def parse_webhook(self, body: bytes, signature: str) -> PaymentEvent:
        d = json.loads(body or b"{}")
        return PaymentEvent(ref=d.get("ref", ""), user_id=d.get("user_id", ""),
                            credits=int(d.get("credits", 0)), ok=bool(d.get("ok", True)))
