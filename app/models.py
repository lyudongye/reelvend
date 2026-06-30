"""SQLAlchemy ORM 模型，对应 0001_initial_schema.sql 的 11 张表。

类型用可移植类型（Uuid/JSON/Numeric），PostgreSQL 与 SQLite 均可建表，
便于本地用 SQLite 测试、生产用 PostgreSQL。
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (JSON, Boolean, DateTime, ForeignKey, Integer, Numeric,
                        String, Uuid, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _uid() -> uuid.UUID:
    return uuid.uuid4()


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    email: Mapped[str] = mapped_column(String, unique=True)
    password_hash: Mapped[str] = mapped_column(String)
    plan: Mapped[str] = mapped_column(String, default="free")
    credits: Mapped[int] = mapped_column(Integer, default=0)
    locale_pref: Mapped[str] = mapped_column(String, default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CreditLedger(Base):
    __tablename__ = "credit_ledger"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    delta: Mapped[int] = mapped_column(Integer)
    balance_after: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String)
    ref_job_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Product(Base):
    __tablename__ = "products"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    category: Mapped[str | None] = mapped_column(String, nullable=True)
    selling_points: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    images: Mapped[list["ProductImage"]] = relationship(cascade="all, delete-orphan")


class ProductImage(Base):
    __tablename__ = "product_images"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    idx: Mapped[int] = mapped_column(Integer)
    object_key: Mapped[str] = mapped_column(String)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    target_market: Mapped[str] = mapped_column(String)
    platform: Mapped[str] = mapped_column(String)
    languages: Mapped[list] = mapped_column(JSON, default=lambda: ["en"])
    duration: Mapped[int] = mapped_column(Integer, default=30)
    tone: Mapped[str | None] = mapped_column(String, nullable=True)
    variant_count: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String, default="queued")
    cost_hold: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    s1_result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Variant(Base):
    __tablename__ = "variants"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    language: Mapped[str] = mapped_column(String)
    hook_angle: Mapped[str | None] = mapped_column(String, nullable=True)
    primary_point: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Script(Base):
    __tablename__ = "scripts"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    variant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("variants.id", ondelete="CASCADE"))
    version: Mapped[int] = mapped_column(Integer, default=1)
    shots: Mapped[list] = mapped_column(JSON)
    cta: Mapped[str | None] = mapped_column(String, nullable=True)
    edited_by_user: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ComplianceResult(Base):
    __tablename__ = "compliance_results"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    script_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scripts.id", ondelete="CASCADE"))
    passed: Mapped[bool] = mapped_column(Boolean)
    violations: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ShotAsset(Base):
    __tablename__ = "shot_assets"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    variant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("variants.id", ondelete="CASCADE"))
    seq: Mapped[int] = mapped_column(Integer)
    audio_key: Mapped[str | None] = mapped_column(String, nullable=True)
    audio_duration: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    video_key: Mapped[str | None] = mapped_column(String, nullable=True)
    motion: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="pending")
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    provider_meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Video(Base):
    __tablename__ = "videos"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    variant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("variants.id", ondelete="CASCADE"))
    ratio: Mapped[str] = mapped_column(String)
    resolution: Mapped[str] = mapped_column(String)
    object_key: Mapped[str] = mapped_column(String)
    watermarked: Mapped[bool] = mapped_column(Boolean, default=True)
    ai_labeled: Mapped[bool] = mapped_column(Boolean, default=False)
    duration: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class VariantMetric(Base):
    __tablename__ = "variant_metrics"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=_uid)
    variant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("variants.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(String)
    impressions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hook_retain_3s: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    ctr: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    add_to_cart: Mapped[int | None] = mapped_column(Integer, nullable=True)
    orders: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gmv: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
