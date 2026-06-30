"""Stripe 支付实现（需海外主体；中国大陆主体不支持，见选型说明）。

key 从 STRIPE_API_KEY / STRIPE_WEBHOOK_SECRET 读取。
注意：端点/字段以 Stripe 最新 API 与 stripe-python SDK 为准；标 TODO 处上线核对。
"""
from __future__ import annotations

import os

from app.payments.base import Checkout, PaymentEvent

_SUCCESS_URL = os.environ.get("BILLING_SUCCESS_URL", "https://reelvend.com/app/")


class StripePayment:
    def __init__(self, key: str | None = None, webhook_secret: str | None = None):
        self.key = key or os.environ.get("STRIPE_API_KEY", "")
        self.webhook_secret = webhook_secret or os.environ.get("STRIPE_WEBHOOK_SECRET", "")

    def create_checkout(self, user_id: str, pack: str, credits: int) -> Checkout:
        import stripe  # 依赖 stripe SDK；requirements 增补
        stripe.api_key = self.key
        # TODO 核对：用 Price ID 或 price_data；金额按 pack 定价
        session = stripe.checkout.Session.create(
            mode="payment",
            success_url=_SUCCESS_URL,
            line_items=[{"price_data": {"currency": "usd",
                        "product_data": {"name": "Reelvend credits: " + pack},
                        "unit_amount": credits},  # TODO 用真实定价，分为单位
                        "quantity": 1}],
            metadata={"user_id": user_id, "credits": str(credits)},
        )
        return Checkout(checkout_url=session.url, ref=session.id)

    def parse_webhook(self, body: bytes, signature: str) -> PaymentEvent:
        import stripe
        event = stripe.Webhook.construct_event(body, signature, self.webhook_secret)
        if event["type"] != "checkout.session.completed":
            return PaymentEvent(ref="", user_id="", credits=0, ok=False)
        s = event["data"]["object"]
        md = s.get("metadata", {})
        return PaymentEvent(ref=s["id"], user_id=md.get("user_id", ""),
                            credits=int(md.get("credits", 0)), ok=True)
