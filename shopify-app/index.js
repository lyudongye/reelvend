"use strict";
/**
 * Reelvend for Shopify — minimal connector skeleton.
 * 流程：OAuth 安装 → 读取商品(GraphQL Admin API) → 调 Reelvend quick_generate → 返回视频。
 * 要点(Shopify 2025)：必须先 OAuth；新公开应用须用 GraphQL Admin API；100 万美元内 0 抽成。
 * 生产请用 @shopify/shopify-api 处理会话/校验；此处用 stdlib 演示核心握手。
 */
const express = require("express");
const crypto = require("crypto");

const app = express();
const {
  SHOPIFY_API_KEY, SHOPIFY_API_SECRET, SCOPES = "read_products",
  APP_URL, REELVEND_API_BASE = "https://api.reelvend.com", REELVEND_API_TOKEN,
} = process.env;

const tokens = new Map(); // shop -> Shopify access token（生产存数据库）

// 1) 安装：跳转 Shopify 授权页（OAuth 必须最先发生）
app.get("/auth", (req, res) => {
  const shop = req.query.shop;
  if (!shop) return res.status(400).send("missing shop");
  const state = crypto.randomBytes(16).toString("hex");
  const redirectUri = `${APP_URL}/auth/callback`;
  const url = `https://${shop}/admin/oauth/authorize?client_id=${SHOPIFY_API_KEY}` +
    `&scope=${encodeURIComponent(SCOPES)}&redirect_uri=${encodeURIComponent(redirectUri)}` +
    `&state=${state}`;
  res.redirect(url);
});

// 2) 回调：校验 HMAC → 换取 access token
app.get("/auth/callback", async (req, res) => {
  const { shop, code, hmac } = req.query;
  const params = { ...req.query };
  delete params.hmac;
  delete params.signature;
  const msg = Object.keys(params).sort().map((k) => `${k}=${params[k]}`).join("&");
  const digest = crypto.createHmac("sha256", SHOPIFY_API_SECRET).update(msg).digest("hex");
  if (digest !== hmac) return res.status(400).send("hmac verification failed");

  const r = await fetch(`https://${shop}/admin/oauth/access_token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ client_id: SHOPIFY_API_KEY, client_secret: SHOPIFY_API_SECRET, code }),
  });
  const data = await r.json();
  tokens.set(shop, data.access_token);
  res.redirect(`/?shop=${encodeURIComponent(shop)}`);
});

// 3) 生成：读商品(GraphQL) → 调 Reelvend
app.post("/api/generate", express.json(), async (req, res) => {
  const { shop, productId } = req.body || {};
  const token = tokens.get(shop);
  if (!token) return res.status(401).json({ error: "app not installed for shop" });

  const query = `query($id: ID!) {
    product(id: $id) { title productType images(first: 5) { nodes { url } } }
  }`;
  const gr = await fetch(`https://${shop}/admin/api/2025-01/graphql.json`, {
    method: "POST",
    headers: { "X-Shopify-Access-Token": token, "Content-Type": "application/json" },
    body: JSON.stringify({ query, variables: { id: productId } }),
  });
  const gd = await gr.json();
  const p = (gd.data && gd.data.product) || {};
  const urls = ((p.images && p.images.nodes) || []).map((n) => n.url);

  const rr = await fetch(`${REELVEND_API_BASE}/api/v1/integrations/quick_generate`, {
    method: "POST",
    headers: { Authorization: `Bearer ${REELVEND_API_TOKEN}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      title: p.title, category: p.productType, image_urls: urls,
      target_market: "US", platform: "shopify", languages: ["en"],
    }),
  });
  const rd = await rr.json();
  res.status(rr.status).json(rd);
});

app.get("/", (req, res) => {
  res.send("<h3>Reelvend for Shopify</h3><p>Installed. Use the product action to generate videos.</p>");
});

app.listen(process.env.PORT || 3000, () => console.log("reelvend-shopify up"));
