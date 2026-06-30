"""端到端后半段演示：脚本 → 成片（mp4）。

读取 run_demo.py 产出的 sample_output.json（或现跑引擎），
用 FFmpeg 合成 9:16 与 1:1 两条成片。运行：python render_demo.py
"""
from __future__ import annotations

import json
import os

from app.compose.render import render
from app.engine.mock_provider import MockLLM
from app.engine.pipeline import EngineInput, run_engine

if os.path.exists("sample_output.json"):
    script = json.load(open("sample_output.json", encoding="utf-8"))["script"]
else:
    inp = EngineInput(image_keys=["a", "b", "c"], market="US",
                      platform="tiktok_shop", category="portable blender")
    script = run_engine(inp, MockLLM())["script"]

os.makedirs("out", exist_ok=True)
results = []
for ratio, name in [("9:16", "out/reelvend_9x16.mp4"), ("1:1", "out/reelvend_1x1.mp4")]:
    results.append(render(script, name, ratio=ratio, watermark=True))

for r in results:
    print(f"{r['ratio']:<5} {r['resolution']:<10} {r['duration']}s  "
          f"{r['shots']} shots -> {r['path']}")
print("done")
