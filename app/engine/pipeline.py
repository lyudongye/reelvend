"""脚本生成引擎编排（S1→S2→S3→S4 多语种→S5），含 A/B 钩子变体。

- 多语种：languages[0] 为母版（S3），其余语种 S4 转创（非翻译）。
- A/B：母版语种可按不同 hook_angle 出多条变体，喂数据飞轮（文档 03）。
- 返回向后兼容：保留 script/compliance 为首个变体；variants 为全部变体。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.engine import prompts, schemas
from app.engine.compliance import check_compliance, is_high_risk_category


@dataclass
class EngineInput:
    image_keys: list[str]
    market: str
    platform: str
    title: str | None = None
    category: str | None = None
    selling_points: list[str] = field(default_factory=list)
    duration: int = 30
    language: str = "en"
    languages: list[str] | None = None   # 多语种；为空则用 [language]
    hook_angle: str | None = None         # 指定则只用该角度
    ab_variants: int = 1                  # 母版语种的 A/B 钩子变体数

    def langs(self) -> list[str]:
        return self.languages or [self.language]


class HighRiskCategoryError(Exception):
    pass


def _gen_script(llm, ranking, understanding, language, duration, angle):
    s = llm.generate_json(
        prompts.S3_SYSTEM,
        prompts.S3_USER.format(ranking=ranking, understanding=understanding,
                               language=language, duration=duration, hook_angle=angle),
        schemas.S3_SCRIPT,
    )
    s["hook_angle"] = angle   # 确保变体携带其钩子角度标签
    return s


def run_engine(inp: EngineInput, llm, weights: dict | None = None) -> dict:
    if is_high_risk_category(inp.category):
        raise HighRiskCategoryError(inp.category or "")

    ctx = {"image_count": len(inp.image_keys), "title": inp.title,
           "category": inp.category, "selling_points": inp.selling_points,
           "market": inp.market, "platform": inp.platform}

    understanding = llm.vision_analyze(inp.image_keys, ctx)

    ranking = llm.generate_json(
        prompts.S2_SYSTEM,
        prompts.S2_USER.format(understanding=understanding,
                               market=inp.market, platform=inp.platform),
        schemas.S2_RANKING,
    )

    # 选钩子角度：指定优先，否则取排序结果前 ab_variants 个
    if inp.hook_angle:
        angles = [inp.hook_angle]
    else:
        angles = ranking.get("hook_angles") or ["pain-relate"]
        if weights:  # 数据飞轮回喂：高权重钩子优先
            angles = sorted(angles, key=lambda a: weights.get(a, 1.0), reverse=True)
    angles = angles[:max(1, inp.ab_variants)]

    langs = inp.langs()
    variants = []

    # 母版语种：每个钩子角度一条（A/B）
    for angle in angles:
        s = _gen_script(llm, ranking, understanding, langs[0], inp.duration, angle)
        variants.append({"language": langs[0], "hook_angle": angle,
                         "script": s, "compliance": check_compliance(s)})

    # 其余语种：基于首个母版变体转创
    base_script = variants[0]["script"]
    base_angle = variants[0]["hook_angle"]
    for lang in langs[1:]:
        loc = llm.generate_json(
            prompts.S4_SYSTEM.format(market=inp.market),
            prompts.S4_USER.format(script=base_script, market=inp.market, language=lang),
            schemas.S4_LOCALIZED,
        )
        loc["hook_angle"] = base_angle
        variants.append({"language": lang, "hook_angle": base_angle,
                         "script": loc, "compliance": check_compliance(loc)})

    return {
        "understanding": understanding,
        "ranking": ranking,
        "hook_angle": variants[0]["hook_angle"],
        "script": variants[0]["script"],
        "compliance": variants[0]["compliance"],
        "variants": variants,
    }
