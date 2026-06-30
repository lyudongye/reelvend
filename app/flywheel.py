"""数据飞轮：回收投放数据 → 判定胜出钩子 → 回喂引擎排序（对应文档 03）。

最小可用实现：以 3 秒完播率 / CTR 作为主指标，按 hook_angle 聚合，
得出每个市场×类目的钩子角度权重，下次生成时优先高权重角度。
"""
from __future__ import annotations

from app.store import DB, nid


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def record_metric(variant_id: str, payload: dict) -> dict:
    """回填一条投放数据；从变体/任务/商品反查并冗余 market/category/hook_angle。"""
    v = DB["variants"].get(variant_id)
    if not v:
        raise KeyError("variant not found")
    job = DB["jobs"][v["job_id"]]
    product = DB["products"][job["product_id"]]
    rec = {
        "id": nid(), "variant_id": variant_id, "job_id": v["job_id"],
        "product_id": job["product_id"], "market": job["target_market"],
        "category": product.get("category"), "hook_angle": v.get("hook_angle"),
        "language": v.get("language"),
        "source": payload.get("source", "manual"),
        "impressions": payload.get("impressions"),
        "hook_retain_3s": _num(payload.get("hook_retain_3s")),
        "ctr": _num(payload.get("ctr")),
        "add_to_cart": payload.get("add_to_cart"),
        "orders": payload.get("orders"),
        "gmv": _num(payload.get("gmv")),
    }
    DB["metrics"].append(rec)
    return rec


def _score(m: dict):
    """单条素材效果分：优先 CTR，缺失则用 3 秒完播率。"""
    return m.get("ctr") if m.get("ctr") is not None else m.get("hook_retain_3s")


def _agg(metrics: list) -> dict:
    """按 hook_angle 聚合。"""
    groups: dict = {}
    for m in metrics:
        groups.setdefault(m.get("hook_angle") or "?", []).append(m)
    out = {}
    for angle, ms in groups.items():
        scores = [s for s in (_score(m) for m in ms) if s is not None]
        retains = [m["hook_retain_3s"] for m in ms if m.get("hook_retain_3s") is not None]
        out[angle] = {
            "samples": len(ms),
            "avg_score": round(sum(scores) / len(scores), 4) if scores else None,
            "avg_hook_retain_3s": round(sum(retains) / len(retains), 4) if retains else None,
            "total_orders": sum((m.get("orders") or 0) for m in ms),
            "total_gmv": round(sum((m.get("gmv") or 0.0) for m in ms), 2),
        }
    return out


def product_insights(product_id: str) -> dict:
    ms = [m for m in DB["metrics"] if m["product_id"] == product_id]
    by_angle = _agg(ms)
    ranked = [a for a, _ in sorted(
        by_angle.items(),
        key=lambda kv: (kv[1]["avg_score"] is not None, kv[1]["avg_score"] or 0),
        reverse=True)]
    return {"winning_hook_angle": ranked[0] if ranked else None,
            "by_hook_angle": by_angle, "total_samples": len(ms)}


def hook_weights(market: str, category: str | None) -> dict:
    """市场×类目下各钩子角度的权重（avg_score / 全局均值），用于回喂 S2 排序。"""
    ms = [m for m in DB["metrics"]
          if m["market"] == market and m.get("category") == category]
    by_angle = _agg(ms)
    scores = [v["avg_score"] for v in by_angle.values() if v["avg_score"] is not None]
    if not scores:
        return {}
    overall = sum(scores) / len(scores)
    if overall == 0:
        return {}
    return {a: round(v["avg_score"] / overall, 3)
            for a, v in by_angle.items() if v["avg_score"] is not None}
