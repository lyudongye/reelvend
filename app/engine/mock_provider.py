"""Mock LLM 供应商：实现 LLMProvider 协议，返回确定性样例。

用途：无外部 API key 时端到端跑通脚本引擎，做开发与回归测试。
真实接入时换成 providers/registry 的真实实现即可，pipeline 无需改动。
样例对应文档 01 的便携榨汁杯。
"""
from __future__ import annotations


class MockLLM:
    def vision_analyze(self, image_keys: list[str], ctx: dict) -> dict:
        return {
            "category": ctx.get("category") or "portable blender",
            "product_type": "portable blender",
            "visible_features": ["USB-C charging", "transparent cup", "carry handle",
                                 "6-blade head", "one-button operation"],
            "materials_visible": ["Tritan-like body", "food-grade plastic"],
            "scenes_inferable": ["gym", "office", "outdoor"],
            "target_audience_guess": ["fitness", "commuters", "students"],
            "visual_highlights": ["vivid juice color", "fits in one hand"],
            "uncertain": ["battery capacity", "blade material", "leak-proof?"],
            "confidence": 0.82,
        }

    def generate_json(self, system: str, user: str, schema: dict) -> dict:
        sid = schema.get("$id")
        if sid == "s2_ranking":
            return {
                "ranked_points": [
                    {"point": "wireless & portable", "audience_fit": "fitness/commute",
                     "benefit": "fresh juice anywhere, anytime"},
                    {"point": "USB-C, juice in 30s", "audience_fit": "busy workers",
                     "benefit": "breakfast without the wait"},
                    {"point": "one-button rinse-clean", "audience_fit": "low-effort users",
                     "benefit": "no messy cleanup"},
                ],
                "hook_angles": ["result-first", "pain-relate", "curiosity"],
                "primary_audience": "fitness + busy commuters",
            }
        if sid == "s3_script":
            return {
                "language": "en",
                "total_duration": 30,
                "hook_angle": "result-first",
                "shots": [
                    {"seq": 1, "section": "hook", "duration": 3, "image_index": 1,
                     "voiceover": "Out the door in 30 seconds, fresh juice ready to go.",
                     "on_screen_text": "30-sec fresh juice", "motion_hint": "product zoom"},
                    {"seq": 2, "section": "pain", "duration": 5, "image_index": 2,
                     "voiceover": "No time to buy juice, no patience to clean a bulky blender every morning.",
                     "on_screen_text": "mornings are chaos", "motion_hint": "scene pan"},
                    {"seq": 3, "section": "feature", "duration": 14, "image_index": 3,
                     "voiceover": "USB-C charge, one button, juice in thirty seconds. Rinse and you're done.",
                     "on_screen_text": "one button, easy rinse", "motion_hint": "detail push-in"},
                    {"seq": 4, "section": "cta", "duration": 8, "image_index": 1,
                     "voiceover": "Tap the cart below, today only, grab yours at a discount.",
                     "on_screen_text": "today only", "motion_hint": "freeze + text pop"},
                ],
                "cta": "Tap the cart below, today only, grab yours at a discount.",
            }
        if sid == "s4_localized":
            return {
                "language": "es",
                "total_duration": 30,
                "hook_angle": "result-first",
                "shots": [
                    {"seq": 1, "section": "hook", "duration": 3, "image_index": 1,
                     "voiceover": "Sal de casa en 30 segundos con tu jugo recien hecho.",
                     "on_screen_text": "jugo en 30s", "motion_hint": "product zoom"},
                    {"seq": 2, "section": "pain", "duration": 5, "image_index": 2,
                     "voiceover": "Sin tiempo para comprar jugo ni para lavar una licuadora enorme.",
                     "on_screen_text": "las mananas son un caos", "motion_hint": "scene pan"},
                    {"seq": 3, "section": "feature", "duration": 14, "image_index": 3,
                     "voiceover": "Carga USB-C, un boton, jugo en treinta segundos. Enjuaga y listo.",
                     "on_screen_text": "un boton, facil de limpiar", "motion_hint": "detail push-in"},
                    {"seq": 4, "section": "cta", "duration": 8, "image_index": 1,
                     "voiceover": "Toca el carrito abajo, solo por hoy, llevatela con descuento.",
                     "on_screen_text": "solo hoy", "motion_hint": "freeze + text pop"},
                ],
                "cta": "Toca el carrito abajo, solo por hoy, llevatela con descuento.",
            }
        raise ValueError("MockLLM 未覆盖的 schema: " + str(sid))
