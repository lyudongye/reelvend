"""ORM 模型自洽性测试：内存 SQLite 建全表 + 增查往返（无需 PostgreSQL）。"""
from __future__ import annotations

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app import models as M


def _session():
    eng = create_engine("sqlite+pysqlite:///:memory:", future=True,
                        connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(eng)
    return sessionmaker(bind=eng, future=True)()


def test_create_all_and_roundtrip():
    s = _session()
    assert len(Base.metadata.tables) == 11, list(Base.metadata.tables)

    u = M.User(email="a@b.com", password_hash="x", credits=200)
    s.add(u); s.flush()
    p = M.Product(user_id=u.id, title="Blender", category="portable blender",
                  selling_points=["wireless"])
    s.add(p); s.flush()
    p.images.append(M.ProductImage(product_id=p.id, idx=0, object_key="a.jpg"))
    j = M.Job(user_id=u.id, product_id=p.id, target_market="US",
              platform="tiktok_shop", languages=["en", "es"])
    s.add(j); s.flush()
    v = M.Variant(job_id=j.id, language="en", hook_angle="result-first")
    s.add(v); s.flush()
    s.add(M.Script(variant_id=v.id, shots=[{"seq": 1}], cta="buy"))
    s.add(M.VariantMetric(variant_id=v.id, source="manual", ctr=0.04))
    s.commit()

    got = s.execute(select(M.Product).where(M.Product.user_id == u.id)).scalar_one()
    assert got.title == "Blender" and got.selling_points == ["wireless"]
    assert len(got.images) == 1
    job = s.execute(select(M.Job)).scalar_one()
    assert job.languages == ["en", "es"]
    print("OK ORM: 11 tables created; user/product/image/job/variant/script/metric round-trip")


if __name__ == "__main__":
    test_create_all_and_roundtrip()
    print("\nALL MODEL TESTS PASSED")
