"""供应商路由：有真实 key 用真实实现，否则回退到占位/Mock。

这样无 key 时整套仍可运行（开发/测试），填了 key 即自动切真实模型，
业务层（engine / pipeline / api）零改动。
LLM 优先级：Gemini（推荐）> OpenAI > Mock。
"""
from __future__ import annotations

import os


class _StubTTS:
    def synthesize(self, text, lang, voice):
        raise NotImplementedError("配置 ELEVENLABS_API_KEY 以启用真实 TTS")


class _StubVideo:
    def image_to_video(self, image_key, motion, seconds):
        raise NotImplementedError("配置 KLING_API_KEY 以启用真实图生视频")


def get_llm():
    """S1 视觉 + S2/S3/S4 文案。优先 通义千问 > Gemini > OpenAI > Mock。"""
    if os.environ.get("DASHSCOPE_API_KEY"):
        from app.providers.impl.qwen_llm import QwenLLM
        return QwenLLM()
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        from app.providers.impl.gemini_llm import GeminiLLM
        return GeminiLLM()
    if os.environ.get("OPENAI_API_KEY"):
        from app.providers.impl.openai_llm import OpenAILLM
        return OpenAILLM()
    from app.engine.mock_provider import MockLLM
    return MockLLM()


def get_video():
    if os.environ.get("KLING_API_KEY"):
        from app.providers.impl.kling_video import KlingVideo
        return KlingVideo()
    return _StubVideo()


def get_tts():
    if os.environ.get("ELEVENLABS_API_KEY"):
        from app.providers.impl.elevenlabs_tts import ElevenLabsTTS
        return ElevenLabsTTS()
    return _StubTTS()


def get_tts_or_none():
    """有 ELEVENLABS_API_KEY 返回真实 TTS，否则 None（成片回退占位时长）。"""
    if os.environ.get("ELEVENLABS_API_KEY"):
        from app.providers.impl.elevenlabs_tts import ElevenLabsTTS
        return ElevenLabsTTS()
    return None


def get_video_or_none():
    """有 KLING_API_KEY 返回真实图生视频，否则 None（成片回退品牌底色占位）。"""
    if os.environ.get("KLING_API_KEY"):
        from app.providers.impl.kling_video import KlingVideo
        return KlingVideo()
    return None
