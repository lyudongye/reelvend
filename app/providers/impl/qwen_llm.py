"""通义千问（DashScope/百炼）多模态 LLM 实现。

实现 LLMProvider 协议（vision_analyze / generate_json），与 Gemini/OpenAI 可互换。
走 DashScope 的 OpenAI 兼容端点；文案用 qwen-plus，看图用 qwen-vl-max（可用环境变量覆盖）。
key 从 DASHSCOPE_API_KEY 读取。海外服务器可直连，无需代理。
"""
from __future__ import annotations

import base64
import json
import os

import httpx

from app.engine import prompts

# DashScope OpenAI 兼容端点（国内主体账号用 .com；海外服务器可直连）
_URL = os.environ.get(
    "DASHSCOPE_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")


def _img_part(ref: str) -> dict:
    """http(s) 直接给 URL；本地文件转 base64 data URI。"""
    if ref.startswith("http://") or ref.startswith("https://"):
        return {"type": "image_url", "image_url": {"url": ref}}
    with open(ref, "rb") as f:
        b = base64.b64encode(f.read()).decode("ascii")
    mime = "image/png" if ref.lower().endswith(".png") else "image/jpeg"
    return {"type": "image_url", "image_url": {"url": "data:%s;base64,%s" % (mime, b)}}


class QwenLLM:
    def __init__(self, key: str | None = None,
                 text_model: str | None = None, vl_model: str | None = None):
        self.key = key or os.environ.get("DASHSCOPE_API_KEY", "")
        self.text_model = text_model or os.environ.get("QWEN_MODEL", "qwen-plus")
        self.vl_model = vl_model or os.environ.get("QWEN_VL_MODEL", "qwen-vl-max")

    def _post(self, model: str, messages: list, json_mode: bool = True) -> dict:
        headers = {"Authorization": "Bearer " + self.key,
                   "Content-Type": "application/json"}
        payload: dict = {"model": model, "messages": messages}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        r = httpx.post(_URL, json=payload, headers=headers, timeout=120)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        return json.loads(content)

    def vision_analyze(self, image_keys: list[str], ctx: dict) -> dict:
        user_text = prompts.S1_USER.format(
            image_count=len(image_keys), title=ctx.get("title"),
            category=ctx.get("category"), selling_points=ctx.get("selling_points"),
            market=ctx.get("market"), platform=ctx.get("platform"))
        content: list = [{"type": "text", "text": user_text}]
        for ref in image_keys:
            content.append(_img_part(ref))
        return self._post(self.vl_model, [
            {"role": "system", "content": prompts.S1_SYSTEM},
            {"role": "user", "content": content},
        ])

    def generate_json(self, system: str, user: str, schema: dict) -> dict:
        sys = system + "\n严格输出符合此 JSON Schema 的对象：\n" + json.dumps(
            schema, ensure_ascii=False)
        return self._post(self.text_model, [
            {"role": "system", "content": sys},
            {"role": "user", "content": user},
        ])
