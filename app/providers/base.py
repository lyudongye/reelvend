"""模型供应商抽象层。

所有外部模型调用都经过这些 Protocol，使可灵 / 即梦 / Runway、各家 LLM / TTS
可在配置层切换，避免被单一供应商锁定（见架构图阶段一与文档 05 §5）。
每个实现内部负责：鉴权、超时、重试、成本计量（写入 shot_assets.provider_meta）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass
class Audio:
    object_key: str
    duration: float          # 秒，决定该镜头画面时长
    cost: float = 0.0


@dataclass
class Video:
    object_key: str
    seconds: float
    cost: float = 0.0


@runtime_checkable
class LLMProvider(Protocol):
    def vision_analyze(self, image_keys: list[str], ctx: dict) -> dict:
        """S1：看懂商品图，返回结构化商品理解 JSON。"""
        ...

    def generate_json(self, system: str, user: str, schema: dict) -> dict:
        """S2/S3/S4：按 schema 产出结构化 JSON（排序 / 脚本 / 本地化）。"""
        ...


@runtime_checkable
class TTSProvider(Protocol):
    def synthesize(self, text: str, lang: str, voice: str) -> Audio:
        """口播配音，返回音频与真实时长。"""
        ...


@runtime_checkable
class VideoProvider(Protocol):
    def image_to_video(self, image_key: str, motion: str, seconds: float) -> Video:
        """图生视频：按运镜预设把单张图生成动态片段。"""
        ...
