# Reelvend for Shopify（连接器骨架）

面向 Shopify 独立站卖家的连接器：在 Shopify 后台对商品一键生成 Reelvend 带货视频。
生成与计费在 Reelvend SaaS，本应用只做 OAuth + 读商品 + 转发。

## 结构
```
shopify-app/
├── package.json        # express 依赖
├── .env.example        # Shopify + Reelvend 凭据
└── index.js            # OAuth(/auth,/auth/callback) + /api/generate
```

## 本地起步
```bash
cp .env.example .env   # 填 Partner 后台的 API key/secret、APP_URL、Reelvend token
npm install && npm start
# 安装到测试店： {APP_URL}/auth?shop=your-store.myshopify.com
```

核心流程：OAuth 安装 → 校验 HMAC 换 token → 读商品(GraphQL Admin API) → 调
`POST {REELVEND_API_BASE}/api/v1/integrations/quick_generate` → 返回视频链接。

## Shopify App Store 要求（2025，已据官方核实）
- **抽成**：自 2025-01 起,**首个 100 万美元年收入 0 抽成**(你拿 100%),超出部分 85%;另收 2.9% 处理费。Partner 注册一次性 $19。
- **OAuth 必须最先发生**：商家在授权前不能看到任何 UI(本骨架已遵循)。
- **API**：2025-04-01 起新公开应用**必须只用 GraphQL Admin API**(本骨架用 GraphQL)。
- **Built for Shopify**：达标可获更多曝光,年度复审。
- **提交**：Partner Dashboard 配置 + App 提交表单(名称需一致)+ 演示录屏 + 隐私/支持信息。

## 生产化 TODO（骨架未含）
- 用 `@shopify/shopify-api` 管会话、Webhook(app/uninstalled)、token 持久化(数据库,非内存)。
- 多商户：每店铺绑定各自的 Reelvend token(应用设置页录入),而非单一 env token。
- 嵌入式 UI(App Bridge / Polaris)+ 商品页 Action Extension 触发生成。
- HMAC/会话校验、错误处理、CSP `frame-ancestors`。
