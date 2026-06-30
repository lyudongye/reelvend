"""支付渠道路由：有 STRIPE_API_KEY 用 Stripe，否则用 Mock。
（Paddle / Airwallex 实现后在此登记即可，业务层不改。）
"""
from __future__ import annotations

import os


def get_payment():
    if os.environ.get("STRIPE_API_KEY"):
        from app.payments.impl.stripe_pay import StripePayment
        return StripePayment()
    from app.payments.mock_pay import MockPayment
    return MockPayment()
