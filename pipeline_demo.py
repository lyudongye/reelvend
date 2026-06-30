"""完整端到端演示：一条命令，从“商品信息”直出多语种带货成片。

    python pipeline_demo.py

无需任何外部 API key（MockLLM + FFmpeg）。产出 out/ 下英/西双语成片 + manifest.json。
"""
from __future__ import annotations

from app.engine.mock_provider import MockLLM
from app.engine.pipeline import EngineInput
from app.pipeline.run_job import run_full

product = EngineInput(
    image_keys=["img1.jpg", "img2.jpg", "img3.jpg"],
    market="US",
    platform="tiktok_shop",
    title="Portable USB Blender",
    category="portable blender",
    selling_points=["wireless", "USB-C", "easy clean"],
    duration=30,
    languages=["en", "es"],
)

m = run_full(product, MockLLM(), out_dir="out")

print("status     :", m["status"])
print("hook angle :", m["hook_angle"])
for v in m["variants"]:
    n = len(v.get("videos", []))
    print("  [" + v["language"] + "] compliance=" + str(v["compliance"]["passed"]) +
          " videos=" + str(n))
    for vid in v.get("videos", []):
        print("     - " + vid["ratio"] + " " + vid["resolution"] + " -> " + vid["path"])
print("manifest   : out/manifest.json")
