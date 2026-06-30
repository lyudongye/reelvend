"""Gemini 多模态 LLM 实现（S1 视觉识别 + S2/S3/S4 结构化文案）。

实现 LLMProvider 协议（vision_analyze / generate_json），与 OpenAILLM 可互换。
key 从环境变量 GEMINI_API_KEY（或 GOOGLE_API_KEY）读取；模型可用 GEMINI_MODEL 覆盖。
图片：Gemini 不直接抓 URL，这里把图下载后以 base64 内联（inline_data）。
运行需联网 + 有效 key（在你的海外服务器上验证）。
"""
from __future__ import annotations

import base64
import json
import os

import httpx

from app.engine import prompts

_BASE = "https://generativelanguage.googleapis.com/v1beta/models/"


def _guess_mime(ref: str) -> str:
    r = ref.lower().split("?")[0]
    if r.endswith(".png"):
        return "image/png"
    if r.endswith(".webp"):
        return "image/webp"
    return "image/jpeg"


def _load_image_b64(ref: str) -> bytes:
    """ref 为 http(s) URL 则下载，否则当本地文件读取；返回原始字节。"""
    if ref.startswith("http://") or ref.startswith("https://"):
        resp = httpx.get(ref, timeout=60)
        resp.raise_for_status()
        return resp.content
    with open(ref, "rb") as f:
        return f.read()


class GeminiLLM:
    def __init__(self, key: str | None = None, model: str | None = None):
        self.key = key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY", "")
        # 默认用稳定可用的 flash；上线后可在 .env 设 GEMINI_MODEL=gemini-3-flash
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

    def _generate(self, parts: list, system: str | None = None) -> dict:
        url = _BASE + self.model + ":generateContent?key=" + self.key
        body: dict = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        r = httpx.post(url, json=body, timeout=120)
        r.raise_for_status()
        data = r.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)

    def vision_analyze(self, image_keys: list[str], ctx: dict) -> dict:
        user_text = prompts.S1_USER.format(
            image_count=len(image_keys), title=ctx.get("title"),
            category=ctx.get("category"), selling_points=ctx.get("selling_points"),
            market=ctx.get("market"), platform=ctx.get("platform"))
        parts: list = [{"text": user_text}]
        for ref in image_keys:
            raw = _load_image_b64(ref)
            parts.append({"inline_data": {
                "mime_type": _guess_mime(ref),
                "data": base64.b64encode(raw).decode("ascii"),
            }})
        return self._generate(parts, system=prompts.S1_SYSTEM)

    def generate_json(self, system: str, user: str, schema: dict) -> dict:
        sys = system + "\n严格输出符合此 JSON Schema 的对象：\n" + json.dumps(
            schema, ensure_ascii=False)
        return self._generate([{"text": user}], system=sys)
