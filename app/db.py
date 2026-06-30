"""数据库引擎与会话（SQLAlchemy 2.0）。

DATABASE_URL 缺省用内存 SQLite（开发/测试）；生产设为 PostgreSQL：
  postgresql+psycopg://user:pass@host:5432/reelvend
"""
from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite+pysqlite:///:memory:")
engine = create_engine(DATABASE_URL, future=True, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)
