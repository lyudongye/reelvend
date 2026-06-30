"""内存存储（开发/参考实现）。生产环境替换为 PostgreSQL（见 0001_initial_schema.sql）。

仅用于让 API 在无数据库时可运行联调；接口形状与正式 schema 对齐。
"""
from __future__ import annotations

import uuid

DB: dict[str, dict] = {
    "users": {},     # uid -> user
    "tokens": {},    # token -> uid
    "products": {},  # pid -> product
    "jobs": {},      # jid -> job
    "variants": {},  # vid -> variant(含 script/compliance/videos)
    "ledger": {},    # idempotency_key -> entry
    "metrics": [],   # 投放回收数据（数据飞轮）
    "pending_pay": {},  # ref -> {user_id, credits}（待支付）
}


def nid() -> str:
    return str(uuid.uuid4())


def add_ledger(uid: str, delta: int, reason: str, key: str, ref_job=None) -> bool:
    """幂等记账：同 key 不重复扣/退。返回 True=本次生效。"""
    if key in DB["ledger"]:
        return False
    user = DB["users"][uid]
    user["credits"] += delta
    DB["ledger"][key] = {"id": nid(), "user_id": uid, "delta": delta,
                         "balance_after": user["credits"], "reason": reason,
                         "ref_job_id": ref_job, "idempotency_key": key}
    return True
