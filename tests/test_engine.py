"""脚本引擎与合规的轻量测试（python tests/test_engine.py）。"""
from __future__ import annotations

from app.engine.compliance import check_compliance
from app.engine.mock_provider import MockLLM
from app.engine.pipeline import EngineInput, HighRiskCategoryError, run_engine


def test_end_to_end_clean():
    inp = EngineInput(image_keys=["a", "b", "c"], market="US",
                      platform="tiktok_shop", category="portable blender")
    r = run_engine(inp, MockLLM())
    assert len(r["script"]["shots"]) == 4
    assert r["script"]["shots"][0]["section"] == "hook"
    assert r["compliance"]["passed"] is True
    print("OK end-to-end clean script, compliance passed")


def test_multilingual_fanout():
    inp = EngineInput(image_keys=["a", "b", "c"], market="US",
                      platform="tiktok_shop", category="portable blender",
                      languages=["en", "es"])
    r = run_engine(inp, MockLLM())
    langs = [v["language"] for v in r["variants"]]
    assert langs == ["en", "es"], langs
    assert r["variants"][1]["script"]["language"] == "es"
    print("OK multilingual fan-out: " + str(langs))


def test_ab_hook_variants():
    inp = EngineInput(image_keys=["a", "b", "c"], market="US",
                      platform="tiktok_shop", category="portable blender",
                      languages=["en"], ab_variants=2)
    r = run_engine(inp, MockLLM())
    angles = [v["hook_angle"] for v in r["variants"]]
    assert len(r["variants"]) == 2, r["variants"]
    assert len(set(angles)) == 2, angles  # 两个不同钩子角度
    print("OK A/B hook variants: " + str(angles))


def test_ab_plus_multilingual():
    inp = EngineInput(image_keys=["a"], market="US", platform="tiktok_shop",
                      category="portable blender", languages=["en", "es"], ab_variants=2)
    r = run_engine(inp, MockLLM())
    # 2 个英文钩子变体 + 1 个西语转创 = 3
    assert len(r["variants"]) == 3, r["variants"]
    print("OK A/B x multilingual = " + str(len(r["variants"])) + " variants")


def test_compliance_blocks_medical_claim():
    risky = {"shots": [{"seq": 1, "voiceover": "This will cure your insomnia, FDA-approved!",
                        "on_screen_text": ""}], "cta": ""}
    res = check_compliance(risky)
    assert res["passed"] is False
    rules = {v["rule"] for v in res["violations"]}
    assert "medical_claim" in rules and "unverified_authority" in rules
    print("OK compliance blocked: " + str(sorted(rules)))


def test_high_risk_category_rejected():
    inp = EngineInput(image_keys=["a"], market="US", platform="tiktok_shop",
                      category="health supplement")
    try:
        run_engine(inp, MockLLM())
        assert False
    except HighRiskCategoryError:
        print("OK high-risk category rejected")


if __name__ == "__main__":
    test_end_to_end_clean()
    test_multilingual_fanout()
    test_ab_hook_variants()
    test_ab_plus_multilingual()
    test_compliance_blocks_medical_claim()
    test_high_risk_category_rejected()
    print("\nALL TESTS PASSED")
