"""ElevenLabs 多语种 TTS 实现（TTSProvider）。

文本 → 语音字节 → 保存 + 用 ffprobe 测真实时长（驱动镜头时长）。
key 从环境变量 ELEVENLABS_API_KEY 读取；voice 为 ElevenLabs voice_id。
注意：端点/字段以 ElevenLabs 最新 API 文档为准；标 TODO 处上线前核对。
运行需联网 + 有效 key（在你的服务器上验证）。
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile

import httpx

from app.providers.base import Audio

_BASE = "https://api.elevenlabs.io/v1/text-to-speech/"   # + voice_id


def _probe_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True)
    return float(json.loads(out.stdout)["format"]["duration"])


class ElevenLabsTTS:
    def __init__(self, key: str | None = None,
                 model: str = "eleven_multilingual_v2"):
        self.key = key or os.environ.get("ELEVENLABS_API_KEY", "")
        self.model = model

    def synthesize(self, text: str, lang: str, voice: str) -> Audio:
        headers = {"xi-api-key": self.key, "Content-Type": "application/json"}
        payload = {"text": text, "model_id": self.model}   # 多语种模型自动识别 lang
        r = httpx.post(_BASE + voice, json=payload, headers=headers, timeout=120)
        r.raise_for_status()
        out = tempfile.mktemp(suffix=".mp3", prefix="tts_")
        with open(out, "wb") as f:
            f.write(r.content)
        return Audio(object_key=out, duration=_probe_duration(out))
