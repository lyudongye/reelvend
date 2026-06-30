"""数据飞轮路由：回填投放数据 + 产品洞察（胜出钩子）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.deps import current_user, err
from app.flywheel import product_insights, record_metric
from app.store import DB

router = APIRouter(prefix="/api/v1", tags=["insights"])


class MetricInput(BaseModel):
    source: str = "manual"
    impressions: int | None = None
    hook_retain_3s: float | None = None
    ctr: float | None = None
    add_to_cart: int | None = None
    orders: int | None = None
    gmv: float | None = None


@router.post("/variants/{vid}/metrics", status_code=201)
def post_metrics(vid: str, body: MetricInput, user: dict = Depends(current_user)) -> dict:
    v = DB["variants"].get(vid)
    if not v or DB["jobs"][v["job_id"]]["user_id"] != user["id"]:
        raise err("NOT_FOUND", "variant not found", 404)
    record_metric(vid, body.model_dump())
    return {"status": "recorded"}


@router.get("/products/{pid}/insights")
def get_insights(pid: str, user: dict = Depends(current_user)) -> dict:
    p = DB["products"].get(pid)
    if not p or p["user_id"] != user["id"]:
        raise err("NOT_FOUND", "product not found", 404)
    return product_insights(pid)
