"""任务路由（参考实现）：建任务→脚本→合规→（编辑）→出片→取片。完整契约见 openapi.yaml。"""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.compose.render import render
from app.deps import current_user, err, get_llm
from app.engine.pipeline import EngineInput, HighRiskCategoryError, run_engine
from app.engine.compliance import check_compliance
from app.flywheel import hook_weights
from app import storage
from app.store import DB, add_ledger, nid

router = APIRouter(prefix="/api/v1", tags=["jobs"])
PLATFORMS = {"tiktok_shop", "amazon", "shopify"}


class JobCreate(BaseModel):
    product_id: str
    target_market: str = Field(examples=["US"])
    platform: str
    languages: list[str] = ["en"]
    duration: int = 30
    tone: str | None = None
    variant_count: int = Field(default=1, ge=1, le=5)
    ab_variants: int = Field(default=1, ge=1, le=3)
    preview_before_render: bool = True


class ScriptEdit(BaseModel):
    shots: list[dict]
    cta: str | None = None


def estimate_cost(variant_count: int, languages: list[str], duration: int) -> int:
    return variant_count * max(1, len(languages)) * max(1, duration // 15) * 10


@router.post("/jobs", status_code=201)
def create_job(body: JobCreate, user: dict = Depends(current_user), llm=Depends(get_llm)) -> dict:
    if body.platform not in PLATFORMS:
        raise err("VALIDATION", "unknown platform", 422)
    product = DB["products"].get(body.product_id)
    if not product or product["user_id"] != user["id"]:
        raise err("NOT_FOUND", "product not found", 404)

    cost = estimate_cost(body.variant_count, body.languages, body.duration)
    if user["credits"] < cost:
        raise err("INSUFFICIENT_CREDITS", f"need {cost}, have {user['credits']}", 402)

    image_keys = [i["object_key"] for i in product["images"]] or ["placeholder.jpg"]
    inp = EngineInput(image_keys=image_keys, market=body.target_market,
                      platform=body.platform, title=product["title"],
                      category=product["category"],
                      selling_points=product["selling_points"],
                      duration=body.duration, languages=body.languages,
                      ab_variants=body.ab_variants)
    weights = hook_weights(body.target_market, product["category"])
    try:
        eng = run_engine(inp, llm, weights=weights)
    except HighRiskCategoryError:
        raise err("HIGH_RISK_CATEGORY", "category not allowed for auto-generation", 403)

    jid = nid()
    variant_ids = []
    for ev in eng["variants"]:
        vid = nid()
        DB["variants"][vid] = {"id": vid, "job_id": jid, "language": ev["language"],
                               "hook_angle": ev.get("hook_angle", eng["hook_angle"]), "status": "script_ready",
                               "script_version": 1, "script": ev["script"],
                               "compliance": ev["compliance"], "videos": []}
        variant_ids.append(vid)
    DB["jobs"][jid] = {"id": jid, "user_id": user["id"], "product_id": body.product_id,
                       "target_market": body.target_market, "platform": body.platform,
                       "cost_hold": cost, "status": "needs_review", "variants": variant_ids}
    return {"job_id": jid, "status": "needs_review", "cost_estimate": cost}


@router.get("/jobs/{jid}")
def get_job(jid: str, user: dict = Depends(current_user)) -> dict:
    job = _own_job(jid, user)
    variants = [{"id": v, "language": DB["variants"][v]["language"],
                 "hook_angle": DB["variants"][v]["hook_angle"],
                 "status": DB["variants"][v]["status"]} for v in job["variants"]]
    return {"id": jid, "status": job["status"], "variants": variants}


@router.get("/jobs/{jid}/scripts")
def get_scripts(jid: str, user: dict = Depends(current_user)) -> dict:
    job = _own_job(jid, user)
    return {"variants": [{"variant_id": v, "script": DB["variants"][v]["script"],
                          "compliance": DB["variants"][v]["compliance"]}
                         for v in job["variants"]]}


@router.put("/variants/{vid}/script")
def edit_script(vid: str, body: ScriptEdit, user: dict = Depends(current_user)) -> dict:
    v = DB["variants"].get(vid)
    if not v or DB["jobs"][v["job_id"]]["user_id"] != user["id"]:
        raise err("NOT_FOUND", "variant not found", 404)
    v["script"]["shots"] = body.shots
    if body.cta is not None:
        v["script"]["cta"] = body.cta
    v["script_version"] += 1
    v["compliance"] = check_compliance(v["script"])
    return {"script_id": vid, "version": v["script_version"], "compliance": v["compliance"]}


@router.post("/jobs/{jid}/render", status_code=202)
def render_job(jid: str, user: dict = Depends(current_user)) -> dict:
    job = _own_job(jid, user)
    if job["status"] not in {"needs_review", "queued"}:
        raise err("JOB_NOT_RENDERABLE", f"status={job['status']}", 409)

    # 任一变体含 block 违规则拒绝出片
    for vid in job["variants"]:
        if not DB["variants"][vid]["compliance"]["passed"]:
            raise err("COMPLIANCE_BLOCKED", "fix violations before render", 422)

    # 幂等预扣 credits
    add_ledger(user["id"], -job["cost_hold"], "job_hold", f"{jid}:hold", ref_job=jid)

    job["status"] = "rendering"
    out_dir = os.path.join("out", "api", jid)
    for vid in job["variants"]:
        v = DB["variants"][vid]
        v["videos"] = []
        for ratio in ("9:16", "1:1"):
            fn = os.path.join(out_dir, f"{vid}_{ratio.replace(':', 'x')}.mp4")
            meta = render(v["script"], fn, ratio=ratio,
                          watermark=(user["plan"] == "free"))
            rel = os.path.relpath(meta["path"], "out").replace(os.sep, "/")
            url = storage.upload_file(meta["path"], rel) if storage.enabled() else "/media/" + rel
            v["videos"].append({"id": nid(), "variant_id": vid, **meta,
                                "download_url": url})
        v["status"] = "done"
    job["status"] = "done"
    return {"status": "done"}


@router.get("/jobs/{jid}/videos")
def get_videos(jid: str, user: dict = Depends(current_user)) -> dict:
    job = _own_job(jid, user)
    vids = []
    for vid in job["variants"]:
        vids.extend(DB["variants"][vid]["videos"])
    return {"videos": vids}


def _own_job(jid: str, user: dict) -> dict:
    job = DB["jobs"].get(jid)
    if not job or job["user_id"] != user["id"]:
        raise err("NOT_FOUND", "job not found", 404)
    return job
