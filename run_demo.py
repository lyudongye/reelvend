"""端到端演示：用 MockLLM 跑通脚本引擎，产出真实结构的带货脚本。

运行：python run_demo.py
无需任何外部 API key。输出写入 sample_output.json。
"""
from __future__ import annotations

import json

from app.engine.mock_provider import MockLLM
from app.engine.pipeline import EngineInput, run_engine

inp = EngineInput(
    image_keys=["img1.jpg", "img2.jpg", "img3.jpg"],
    market="US",
    platform="tiktok_shop",
    title="Portable USB Blender",
    category="portable blender",
    selling_points=["wireless", "USB-C", "easy clean"],
    duration=30,
    language="en",
)

result = run_engine(inp, MockLLM())

with open("sample_output.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

s = result["script"]
print(f"hook angle: {result['hook_angle']}")
print(f"shots: {len(s['shots'])}  compliance.passed: {result['compliance']['passed']}")
print("--- script (voiceover) ---")
for shot in s["shots"]:
    print(f"  [{shot['section']:<7}] {shot['voiceover']}")
print("written -> sample_output.json")
