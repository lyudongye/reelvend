"""合规过滤（S5）——基于规则库，无需外部模型。

对脚本所有 voiceover / on_screen_text 扫描违禁/夸大表述。
分级：block（必须改，否则不出片）/ warn（提示卖家）。
高风险类目（医疗/保健/金融）由上层直接拒绝，不在此处理。
规则可按市场扩展；此处给出英文 + 通用基线。
"""
from __future__ import annotations

import re

# (正则, 规则名, 级别, 建议)
_RULES: list[tuple[str, str, str, str]] = [
    # 医疗 / 功效宣称
    (r"\b(cure|cures|heal|heals|treat|treats|prevents?)\b",
     "medical_claim", "block", "改为体验性表述，如 helps you feel…"),
    (r"\b(clinically proven|fda[- ]?approved|doctor[- ]?recommended)\b",
     "unverified_authority", "block", "去除未经证实的权威/认证宣称"),
    (r"\b(lose \d+\s?(kg|lbs|pounds)|weight loss guaranteed)\b",
     "weight_loss_claim", "block", "去除具体减重/保证类宣称"),
    # 绝对化 / 夸大
    (r"\b(100%|guaranteed?|risk[- ]?free|miracle|permanent(ly)?)\b",
     "absolute_claim", "warn", "弱化绝对化表述"),
    (r"\b(best in the world|no\.?\s?1|number one)\b",
     "superlative_claim", "warn", "避免最高级/排名类宣称，除非有依据"),
    # 金融 / 收益
    (r"\b(get rich|double your money|guaranteed returns?)\b",
     "financial_claim", "block", "去除收益承诺类表述"),
]

_COMPILED = [(re.compile(p, re.I), name, sev, sug) for p, name, sev, sug in _RULES]

# 高风险类目（命中则上层应拒绝自动生成）
HIGH_RISK_CATEGORIES = {
    "medical", "medicine", "supplement", "supplements", "health supplement",
    "finance", "investment", "loan", "weight loss", "pharmaceutical",
}


def is_high_risk_category(category: str | None) -> bool:
    if not category:
        return False
    c = category.lower()
    return any(k in c for k in HIGH_RISK_CATEGORIES)


def _scan(text: str) -> list[tuple[str, str, str]]:
    hits = []
    for rx, name, sev, sug in _COMPILED:
        if rx.search(text or ""):
            hits.append((name, sev, sug))
    return hits


def check_compliance(script: dict) -> dict:
    """返回 {passed, violations[]}；含任一 block 则 passed=False。"""
    violations = []
    for shot in script.get("shots", []):
        for field in ("voiceover", "on_screen_text"):
            for name, sev, sug in _scan(shot.get(field, "")):
                violations.append({
                    "shot_seq": shot.get("seq"),
                    "field": field,
                    "text": shot.get(field),
                    "rule": name,
                    "severity": sev,
                    "suggestion": sug,
                })
    for name, sev, sug in _scan(script.get("cta", "")):
        violations.append({"shot_seq": None, "field": "cta",
                           "text": script.get("cta"), "rule": name,
                           "severity": sev, "suggestion": sug})
    passed = not any(v["severity"] == "block" for v in violations)
    return {"passed": passed, "violations": violations}
