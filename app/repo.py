"""仓储层：把业务操作收敛到 SQLAlchemy 之上（路由从内存 store 迁移到 DB 的样板）。

先实现最关键的「账户 + 计费」切片，证明迁移模式；其余实体按同样模式补全。
计费用 credit_ledger 的唯一 idempotency_key 做幂等，余额随之更新（同一事务）。
"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models as M


class UserRepo:
    def __init__(self, session: Session):
        self.s = session

    def create(self, email: str, password_hash: str, credits: int = 200) -> M.User:
        u = M.User(email=email, password_hash=password_hash, credits=credits)
        self.s.add(u)
        self.s.flush()
        return u

    def by_id(self, uid: uuid.UUID) -> M.User | None:
        return self.s.get(M.User, uid)

    def by_email(self, email: str) -> M.User | None:
        return self.s.execute(select(M.User).where(M.User.email == email)).scalar_one_or_none()

    def adjust_credits(self, uid: uuid.UUID, delta: int, reason: str,
                       key: str, ref_job: uuid.UUID | None = None) -> bool:
        """幂等记账：同 key 不重复生效。返回 True=本次生效。"""
        exists = self.s.execute(
            select(M.CreditLedger.id).where(M.CreditLedger.idempotency_key == key)
        ).first()
        if exists:
            return False
        user = self.s.get(M.User, uid)
        user.credits += delta
        self.s.add(M.CreditLedger(user_id=uid, delta=delta, balance_after=user.credits,
                                  reason=reason, ref_job_id=ref_job, idempotency_key=key))
        try:
            self.s.flush()
        except IntegrityError:   # 并发下唯一键冲突 → 视为已处理
            self.s.rollback()
            return False
        return True


class ProductRepo:
    def __init__(self, session: Session):
        self.s = session

    def create(self, user_id: uuid.UUID, title=None, category=None,
               selling_points=None) -> M.Product:
        p = M.Product(user_id=user_id, title=title, category=category,
                      selling_points=selling_points or [])
        self.s.add(p)
        self.s.flush()
        return p

    def by_id(self, pid: uuid.UUID) -> M.Product | None:
        return self.s.get(M.Product, pid)

    def add_images(self, product: M.Product, object_keys: list[str]) -> list[M.ProductImage]:
        start = len(product.images)
        imgs = [M.ProductImage(product_id=product.id, idx=start + i, object_key=k)
                for i, k in enumerate(object_keys)]
        for im in imgs:
            self.s.add(im)
        self.s.flush()
        return imgs
