"""各阶段输出的 JSON Schema（供 LLMProvider.generate_json 约束输出）。

用 $id 标记阶段，供应商实现可据此分支；下游也用它做结构校验。
"""
from __future__ import annotations

S1_UNDERSTANDING = {
    "$id": "s1_understanding",
    "type": "object",
    "required": ["category", "visible_features", "uncertain", "confidence"],
    "properties": {
        "category": {"type": "string"},
        "product_type": {"type": "string"},
        "visible_features": {"type": "array", "items": {"type": "string"}},
        "materials_visible": {"type": "array", "items": {"type": "string"}},
        "scenes_inferable": {"type": "array", "items": {"type": "string"}},
        "target_audience_guess": {"type": "array", "items": {"type": "string"}},
        "visual_highlights": {"type": "array", "items": {"type": "string"}},
        "uncertain": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number"},
    },
}

S2_RANKING = {
    "$id": "s2_ranking",
    "type": "object",
    "required": ["ranked_points", "hook_angles", "primary_audience"],
    "properties": {
        "ranked_points": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["point", "audience_fit", "benefit"],
                "properties": {
                    "point": {"type": "string"},
                    "audience_fit": {"type": "string"},
                    "benefit": {"type": "string"},
                },
            },
        },
        "hook_angles": {"type": "array", "items": {"type": "string"}},
        "primary_audience": {"type": "string"},
    },
}

SHOT = {
    "type": "object",
    "required": ["seq", "section", "duration", "image_index", "voiceover"],
    "properties": {
        "seq": {"type": "integer"},
        "section": {"enum": ["hook", "pain", "feature", "proof", "cta"]},
        "duration": {"type": "number"},
        "image_index": {"type": "integer"},
        "voiceover": {"type": "string"},
        "on_screen_text": {"type": "string"},
        "motion_hint": {"type": "string"},
    },
}

S3_SCRIPT = {
    "$id": "s3_script",
    "type": "object",
    "required": ["language", "shots", "cta"],
    "properties": {
        "language": {"type": "string"},
        "total_duration": {"type": "number"},
        "hook_angle": {"type": "string"},
        "shots": {"type": "array", "items": SHOT},
        "cta": {"type": "string"},
    },
}


# S4 多语种本地化输出（与 S3 同结构，独立 $id 便于供应商分支）
S4_LOCALIZED = dict(S3_SCRIPT, **{"$id": "s4_localized"})
