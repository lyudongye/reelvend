"""OpenAI 多模态 LLM 实现（S1 视觉识别 + S2/S3/S4 结构化文案）。

实现 LLMProvider 协议。key 从环境变量 OPENAI_API_KEY 读取。
注意：字段/端点以 OpenAI 最新 API 文档为准；标 TODO 处上线前核对。
运行需联网 + 有效 key（在你的服务器上验证）。
"""
from __future__ import annotations

import json
import os

import httpx

from app.engine import prompts

_URL = "https://api.openai.com/v1/chat/completions"


class OpenAILLM:
    def __init__(self, key: str | None = None, model: str = "gpt-4o"):
        self.key = key or os.environ.get("OPENAI_API_KEY", "")
        self.model = model

    def _post(self, messages: list) -> dict:
        headers = {"Authorization": "Bearer " + self.key,
                   "Content-Type": "application/json"}
        payload = {"model": self.model, "messages": messages,
                   "response_format": {"type": "json_object"}}
        r = httpx.post(_URL, json=payload, headers=headers, timeout=120)
        r.raise_for_status()
        return json.loads(r.json()["choices"][0]["message"]["content"])

    def vision_analyze(self, image_keys: list[str], ctx: dict) -> dict:
        # image_keys 需为可访问 URL（对象存储签名 URL）；如为本地 key 需先转 URL/base64。TODO 核对
        user_text = prompts.S1_USER.format(
            image_count=len(image_keys), title=ctx.get("title"),
            category=ctx.get("category"), selling_points=ctx.get("selling_points"),
            market=ctx.get("market"), platform=ctx.get("platform"))
        content: list = [{"type": "text", "text": user_text}]
        for url in image_keys:
            content.append({"type": "image_url", "image_url": {"url": url}})
        return self._post([
            {"role": "system", "content": prompts.S1_SYSTEM},
            {"role": "user", "content": content},
        ])

    def generate_json(self, system: str, user: str, schema: dict) -> dict:
        # 把目标 schema 附在系统提示里，强约束输出结构
        sys = system + "\n严格输出符合此 JSON Schema 的对象：\n" + json.dumps(
            schema, ensure_ascii=False)
        return self._post([
            {"role": "system", "content": sys},
            {"role": "user", "content": user},
        ])
