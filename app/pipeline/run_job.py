"""同步参考实现：商品信息 → 脚本 → 多语种/AB → 合规 → 成片。

整条生成流水线的“真相核心”：CLI demo 与 Celery 任务都应包装它。
真实运行注入真实 LLM；离线注入 MockLLM。每个变体各出一组多比例成片。
"""
from __future__ import annotations

import json
import os

from app.compose.render import render
from app.engine.pipeline import EngineInput, HighRiskCategoryError, run_engine


def run_full(inp: EngineInput, llm, out_dir: str,
             ratios: tuple[str, ...] = ("9:16", "1:1"),
             watermark: bool = True) -> dict:
    os.makedirs(out_dir, exist_ok=True)

    try:
        eng = run_engine(inp, llm)
    except HighRiskCategoryError as e:
        return {"status": "rejected", "reason": "high_risk_category",
                "category": str(e)}

    out_variants = []
    any_block = False
    for i, v in enumerate(eng["variants"]):
        lang, angle = v["language"], v.get("hook_angle", "")
        if not v["compliance"]["passed"]:
            any_block = True
            out_variants.append({"language": lang, "hook_angle": angle,
                                 "status": "needs_review",
                                 "compliance": v["compliance"], "script": v["script"]})
            continue
        videos = []
        for r in ratios:
            fn = os.path.join(
                out_dir, "reelvend_%d_%s_%s.mp4" % (i, lang, r.replace(":", "x")))
            videos.append(render(v["script"], fn, ratio=r, watermark=watermark))
        out_variants.append({"language": lang, "hook_angle": angle, "status": "done",
                             "compliance": v["compliance"], "script": v["script"],
                             "videos": videos})

    manifest = {
        "status": "needs_review" if any_block else "done",
        "market": inp.market, "platform": inp.platform,
        "variants": out_variants,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    return manifest
