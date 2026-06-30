"""Reelvend API 入口。"""
from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import auth, billing, insights, integrations, jobs, products

app = FastAPI(title="Reelvend API", version="0.1.0")
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(jobs.router)
app.include_router(insights.router)
app.include_router(billing.router)
app.include_router(integrations.router)


@app.get("/healthz", tags=["ops"])
def healthz() -> dict:
    return {"status": "ok"}


# 成片静态服务（开发用；生产走对象存储 + CDN 签名 URL）
os.makedirs("out", exist_ok=True)
app.mount("/media", StaticFiles(directory="out"), name="media")

# 前端控制台（单文件）：打开 http://127.0.0.1:8000/app/
_WEB = os.path.join(os.path.dirname(__file__), "..", "web")
if os.path.isdir(_WEB):
    app.mount("/app", StaticFiles(directory=_WEB, html=True), name="web")

# 运行：uvicorn app.main:app --reload
