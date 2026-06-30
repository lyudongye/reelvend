"""真实 Gemini 冒烟测试：用真实 LLM 生成带货脚本(英/西)并直出成片。

用法（服务器上，已 export GEMINI_API_KEY）：
    python run_real_test.py
说明：首条测试不依赖真实商品图——注入一份"视觉理解"样本，让 Gemini 真实完成
S2 卖点排序 / S3 脚本 / S4 多语种转创（这是核心"大脑"）。画面暂为品牌底色占位
（接可灵后变真实画面），配音暂静音（接 TTS 后有声）。产物在 out_real/ 。
"""
from __future__ import annotations

import json
import os

from app.engine.pipeline import EngineInput, run_engine
from app.pipeline.run_job import run_full
from app.providers.registry import get_llm

assert os.environ.get("DASHSCOPE_API_KEY") or os.environ.get("GEMINI_API_KEY"), "请先 export DASHSCOPE_API_KEY=你的key"

# 注入视觉理解（便携榨汁杯）——无需真实图即可让 Gemini 跑真实文案
SAMPLE_UNDERSTANDING = {
    "category": "portable blender",
    "product_type": "portable USB blender",
    "visible_features": ["USB-C charging", "transparent cup", "carry handle",
                         "6-blade head", "one-button operation"],
    "scenes_inferable": ["gym", "office", "outdoor commute"],
    "target_audience_guess": ["fitness", "commuters", "students"],
    "visual_highlights": ["vivid juice color", "fits in one hand"],
    "confidence": 0.85,
}

llm = get_llm()  # 按环境变量自动选：千问/Gemini
llm.vision_analyze = lambda image_keys, ctx: SAMPLE_UNDERSTANDING  # type: ignore

product = EngineInput(
    image_keys=["sample.jpg"], market="US", platform="tiktok_shop",
    title="Portable USB Blender", category="portable blender",
    selling_points=["wireless", "USB-C", "easy clean"],
    duration=30, languages=["en", "es"],
)

print(">> 调用真实大模型生成脚本（英/西）...")
eng = run_engine(product, llm)
for v in eng["variants"]:
    print("\n===== [%s] hook=%s 合规=%s =====" % (
        v["language"], v["hook_angle"], v["compliance"]["passed"]))
    for shot in v["script"]["shots"]:
        print("  [%s] %s" % (shot.get("section", "?"), shot.get("voiceover", "")))

print("\n>> 合成成片中（FFmpeg）...")
m = run_full(product, llm, out_dir="out_real", ratios=("9:16",))
print("\n状态:", m["status"])
for v in m["variants"]:
    for vid in v.get("videos", []):
        print("  成片:", vid["language"], vid["ratio"], vid["resolution"],
              str(vid["duration"]) + "s ->", vid["path"])
with open("out_real/scripts.json", "w", encoding="utf-8") as f:
    json.dump(eng["variants"], f, ensure_ascii=False, indent=2)
print("\n脚本明细: out_real/scripts.json")
print("成片目录: out_real/")
