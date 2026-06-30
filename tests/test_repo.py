"""仓储层测试：SQLAlchemy 上的账户 + 计费幂等 + 商品（内存 SQLite，无需 PG）。"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.repo import ProductRepo, UserRepo


def _session():
    eng = create_engine("sqlite+pysqlite:///:memory:", future=True,
                        connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(eng)
    return sessionmaker(bind=eng, future=True)()


def test_user_and_idempotent_billing():
    s = _session()
    ur = UserRepo(s)
    u = ur.create("a@b.com", "hash", credits=200)
    s.commit()

    assert ur.by_email("a@b.com").id == u.id
    # 充值 +500，幂等键 topup:1
    assert ur.adjust_credits(u.id, 500, "topup", "topup:1") is True
    s.commit()
    assert ur.by_id(u.id).credits == 700
    # 同键重复 → 不重复到账
    assert ur.adjust_credits(u.id, 500, "topup", "topup:1") is False
    s.commit()
    assert ur.by_id(u.id).credits == 700
    print("OK repo billing idempotent: 200 -> 700 (dup ignored)")


def test_product_repo():
    s = _session()
    u = UserRepo(s).create("p@b.com", "hash")
    s.commit()
    pr = ProductRepo(s)
    p = pr.create(u.id, title="Blender", category="portable blender",
                  selling_points=["wireless"])
    pr.add_images(p, ["a.jpg", "b.jpg"])
    s.commit()
    got = pr.by_id(p.id)
    assert got.title == "Blender" and len(got.images) == 2
    print("OK repo product + images persisted: " + str(len(got.images)))


if __name__ == "__main__":
    test_user_and_idempotent_billing()
    test_product_repo()
    print("\nALL REPO TESTS PASSED")
