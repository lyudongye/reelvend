"""API 端到端测试（TestClient）：注册→建商品→建任务→看脚本→编辑→出片→取片。"""
from __future__ import annotations

import os

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth():
    r = client.post("/api/v1/auth/register",
                    json={"email": "seller@test.com", "password": "password1"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_full_api_flow():
    h = _auth()

    me = client.get("/api/v1/me", headers=h).json()
    assert me["credits"] == 200

    pid = client.post("/api/v1/products", headers=h,
                      json={"title": "Portable USB Blender",
                            "category": "portable blender",
                            "selling_points": ["wireless", "USB-C"]}).json()["id"]
    client.post(f"/api/v1/products/{pid}/images", headers=h,
                json={"object_keys": ["a.jpg", "b.jpg", "c.jpg"]})

    job = client.post("/api/v1/jobs", headers=h,
                      json={"product_id": pid, "target_market": "US",
                            "platform": "tiktok_shop", "languages": ["en"]})
    assert job.status_code == 201, job.text
    jid = job.json()["job_id"]
    assert job.json()["status"] == "needs_review"

    scripts = client.get(f"/api/v1/jobs/{jid}/scripts", headers=h).json()
    assert scripts["variants"][0]["compliance"]["passed"] is True

    r = client.post(f"/api/v1/jobs/{jid}/render", headers=h)
    assert r.status_code == 202, r.text
    assert r.json()["status"] == "done"

    vids = client.get(f"/api/v1/jobs/{jid}/videos", headers=h).json()["videos"]
    assert len(vids) == 2
    for v in vids:
        assert v["download_url"].startswith("/media/")
        assert client.get(v["download_url"]).status_code == 200, v["download_url"]

    me2 = client.get("/api/v1/me", headers=h).json()
    assert me2["credits"] < 200   # 已扣费

    page = client.get("/app/")
    assert page.status_code == 200 and "Reelvend" in page.text
    print(f"✓ full API flow: job={jid[:8]} videos={len(vids)} "
          f"credits {me['credits']}->{me2['credits']}; console served at /app/")


def test_unauth_rejected():
    assert client.get("/api/v1/me").status_code == 401
    print("✓ unauthorized rejected (401)")


def test_high_risk_rejected():
    h = _auth_other()
    pid = client.post("/api/v1/products", headers=h,
                      json={"title": "X", "category": "health supplement"}).json()["id"]
    r = client.post("/api/v1/jobs", headers=h,
                    json={"product_id": pid, "target_market": "US", "platform": "amazon"})
    assert r.status_code == 403 and r.json()["detail"]["error"]["code"] == "HIGH_RISK_CATEGORY"
    print("✓ high-risk category rejected via API (403)")


def _auth_other():
    r = client.post("/api/v1/auth/register",
                    json={"email": "seller2@test.com", "password": "password1"})
    return {"Authorization": f"Bearer {r.json()['token']}"}



def test_flywheel_loop():
    h = _auth_fw()
    pid = client.post("/api/v1/products", headers=h,
                      json={"title": "Blender", "category": "portable blender"}).json()["id"]
    client.post(f"/api/v1/products/{pid}/images", headers=h,
                json={"object_keys": ["a.jpg"]})
    # 出 2 个钩子变体
    job = client.post("/api/v1/jobs", headers=h,
                      json={"product_id": pid, "target_market": "US",
                            "platform": "tiktok_shop", "languages": ["en"],
                            "ab_variants": 2}).json()
    sc = client.get(f"/api/v1/jobs/{job['job_id']}/scripts", headers=h).json()["variants"]
    vmap = {client.get(f"/api/v1/jobs/{job['job_id']}", headers=h).json()["variants"][i]["hook_angle"]:
            sc[i]["variant_id"] for i in range(len(sc))}
    # pain-relate 表现好，result-first 差
    client.post(f"/api/v1/variants/{vmap['pain-relate']}/metrics", headers=h,
                json={"source": "manual", "ctr": 0.04, "hook_retain_3s": 0.5, "orders": 30})
    client.post(f"/api/v1/variants/{vmap['result-first']}/metrics", headers=h,
                json={"source": "manual", "ctr": 0.01, "hook_retain_3s": 0.2, "orders": 5})
    ins = client.get(f"/api/v1/products/{pid}/insights", headers=h).json()
    assert ins["winning_hook_angle"] == "pain-relate", ins
    # 回喂：下个单语种任务首选应变为 pain-relate
    job2 = client.post("/api/v1/jobs", headers=h,
                       json={"product_id": pid, "target_market": "US",
                             "platform": "tiktok_shop", "languages": ["en"]}).json()
    v2 = client.get(f"/api/v1/jobs/{job2['job_id']}", headers=h).json()["variants"]
    assert v2[0]["hook_angle"] == "pain-relate", v2
    print("OK flywheel: winning=" + ins["winning_hook_angle"] + ", fed back to next job")


def _auth_fw():
    r = client.post("/api/v1/auth/register",
                    json={"email": "fw@test.com", "password": "password1"})
    return {"Authorization": f"Bearer {r.json()['token']}"}



def test_billing_topup():
    r = client.post("/api/v1/auth/register",
                    json={"email": "pay@test.com", "password": "password1"}).json()
    h = {"Authorization": f"Bearer {r['token']}"}
    assert client.get("/api/v1/me", headers=h).json()["credits"] == 200
    co = client.post("/api/v1/billing/checkout", headers=h, json={"pack": "starter"}).json()
    assert co["credits"] == 500 and co["ref"]
    c1 = client.post("/api/v1/billing/confirm", headers=h, json={"ref": co["ref"]}).json()
    assert c1["applied"] is True and c1["credits"] == 700
    # 幂等：重复确认不重复到账
    c2 = client.post("/api/v1/billing/confirm", headers=h, json={"ref": co["ref"]}).json()
    assert c2["applied"] is False and c2["credits"] == 700
    print("OK billing top-up + idempotent: 200 -> 700 (dup ignored)")



def test_jwt_and_presign():
    r = client.post("/api/v1/auth/register",
                    json={"email": "jp@test.com", "password": "password1"})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    # 篡改/无效 JWT 应被拒
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer not.a.jwt"}).status_code == 401
    pid = client.post("/api/v1/products", headers=h,
                      json={"title": "X", "category": "portable blender"}).json()["id"]
    pr = client.post(f"/api/v1/products/{pid}/images/presign", headers=h,
                     json={"filename": "a.jpg", "content_type": "image/jpeg"}).json()
    assert pr["object_key"].startswith(f"products/{pid}/img/"), pr
    assert pr["upload_url"]
    print("OK JWT rejects tampered token + presign URL issued")



def test_integration_quick_generate():
    r = client.post("/api/v1/auth/register",
                    json={"email": "woo@test.com", "password": "password1"})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    resp = client.post("/api/v1/integrations/quick_generate", headers=h, json={
        "title": "Portable USB Blender", "category": "portable blender",
        "image_urls": ["https://x/a.jpg", "https://x/b.jpg"],
        "target_market": "US", "platform": "shopify", "languages": ["en"]})
    assert resp.status_code == 201, resp.text
    d = resp.json()
    assert d["status"] == "done" and len(d["videos"]) == 2, d
    print("OK integration quick_generate: videos=" + str(len(d["videos"])))


if __name__ == "__main__":
    test_full_api_flow()
    test_unauth_rejected()
    test_high_risk_rejected()
    test_flywheel_loop()
    test_billing_topup()
    test_jwt_and_presign()
    test_integration_quick_generate()
    print("\nALL API TESTS PASSED")
