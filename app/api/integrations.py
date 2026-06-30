"""集成便捷端点：供 WooCommerce/Shopify 等连接器一步出片。

商品信息（标题/类目/图URL）→ 脚本(多语种+A/B+飞轮回喂) → 合规 → 成片 → 返回视频。
鉴权同主站（Bearer token）。计费走 credits 账本。
"""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.jobs import estimate_cost
from app.compose.render import render
from app.deps import current_user, err, get_llm
from app.engine.pipeline import EngineInput, HighRiskCategoryError, run_engine
from app.flywheel import hook_weights
from app.store import add_ledger, nid
from app import storage

router = APIRouter(prefix="/api/v1", tags=["integrations"])
PLATFORMS = {"tiktok_shop", "amazon", "shopify"}


class QuickReq(BaseModel):
    title: str | None = None
    category: str | None = None
    selling_points: list[str] = []
    image_urls: list[str] = []
    target_market: str = Field(default="US")
    platform: str = "shopify"
    languages: list[str] = ["en"]
    ab_variants: int = Field(default=1, ge=1, le=3)


@router.post("/integrations/quick_generate", status_code=201)
def quick_generate(body: QuickReq, user: dict = Depends(current_user), llm=Depends(get_llm)) -> dict:
    if body.platform not in PLATFORMS:
        raise err("VALIDATION", "unknown platform", 422)
    cost = estimate_cost(body.ab_variants, body.languages, 30)
    if user["credits"] < cost:
        raise err("INSUFFICIENT_CREDITS", f"need {cost}, have {user['credits']}", 402)

    inp = EngineInput(image_keys=body.image_urls or ["placeholder.jpg"],
                      market=body.target_market, platform=body.platform,
                      title=body.title, category=body.category,
                      selling_points=body.selling_points,
                      languages=body.languages, ab_variants=body.ab_variants)
    try:
        eng = run_engine(inp, llm, hook_weights(body.target_market, body.category))
    except HighRiskCategoryError:
        raise err("HIGH_RISK_CATEGORY", "category not allowed", 403)

    for v in eng["variants"]:
        if not v["compliance"]["passed"]:
            raise err("COMPLIANCE_BLOCKED", "fix violations before render", 422)

    add_ledger(user["id"], -cost, "job_hold", nid() + ":quick", ref_job=None)
    images = {i + 1: u for i, u in enumerate(body.image_urls or [])}
    out_dir = os.path.join("out", "integrations", nid())
    videos = []
    for idx, v in enumerate(eng["variants"]):
        for ratio in ("9:16", "1:1"):
            fn = os.path.join(out_dir, "%d_%s_%s.mp4" % (idx, v["language"], ratio.replace(":", "x")))
            meta = render(v["script"], fn, ratio=ratio,
                          watermark=(user["plan"] == "free"), images=images)
            rel = os.path.relpath(meta["path"], "out").replace(os.sep, "/")
            url = storage.upload_file(meta["path"], rel) if storage.enabled() else "/media/" + rel
            videos.append({"language": v["language"], "hook_angle": v.get("hook_angle"),
                           "ratio": ratio, "download_url": url})
    return {"status": "done", "credits_left": user["credits"], "videos": videos}
