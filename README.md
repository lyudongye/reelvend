# Reelvend · 工程脚手架

后端工程起点，对应设计文档《04 PRD》《05 工程详设》。技术栈：FastAPI + PostgreSQL + Celery/Redis + S3 对象存储。

## 目录结构

```
engineering/
├── openapi.yaml                 # REST 接口契约（OpenAPI 3.1，已校验）
├── 0001_initial_schema.sql      # 数据库 DDL（schema 真相源，11 张表）
├── alembic.ini                  # Alembic 配置
├── alembic/
│   ├── env.py                   # 迁移环境（DATABASE_URL 注入）
│   └── versions/0001_initial.py # 初始迁移（执行上面的 .sql）
├── requirements.txt
├── .env.example                 # 环境变量样例
├── web/index.html               # 前端控制台（单文件，调 API，/app/）
├── wordpress-plugin/reelvend/   # WooCommerce/WordPress 连接器插件（独立站渠道）
├── shopify-app/                 # Shopify App 连接器骨架（独立站渠道）
└── app/
    ├── main.py                  # FastAPI 入口（路由 + /media 成片 + /app 控制台）
    ├── config.py                # 配置
    ├── store.py                 # 内存存储（参考实现，生产换 Postgres）
    ├── deps.py                  # 鉴权(JWT) + 供应商注入
    ├── security.py              # JWT 签发/校验（stdlib HS256）
    ├── storage.py               # S3 预签名直传（无 key 回退 mock）
    ├── flywheel.py              # 数据飞轮：回收 / 判定胜出钩子 / 权重回喂
    ├── db.py + models.py        # SQLAlchemy 引擎 + 11 表 ORM 模型（Postgres 持久化）
    ├── api/                     # auth/products/jobs/insights/billing/integrations
    ├── engine/                  # 脚本引擎：prompts/schemas/compliance/pipeline/mock
    ├── compose/render.py        # FFmpeg 成片（真实 Kling/ElevenLabs 或占位）
    ├── providers/ + payments/   # 模型 / 支付 抽象层（按 key 自动切换）
    └── pipeline/                # run_job 参考实现 + Celery 异步任务
```

## 渠道与集成

同一后端,三个入口共用：
- **主站 SaaS**：`/app/` 控制台（web/index.html）。
- **WooCommerce/WordPress 插件**：`wordpress-plugin/reelvend/`，商家后台选品一键出片，调 `integrations/quick_generate`。
- **Shopify App**：`shopify-app/`，OAuth + GraphQL 读商品 → 同一端点。

便捷端点 `POST /api/v1/integrations/quick_generate`：商品信息一步出片（脚本→多语种→A/B→飞轮回喂→合规→成片）。

完整闭环：浏览器开 `http://127.0.0.1:8000/app/` → 填商品信息 → 生成脚本（可编辑、实时合规）
→ 确认出片 → 页面内直接播放 9:16 / 1:1 成片。前后端打通、可演示。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env   # 填入数据库、密钥、供应商 key

# 3. 建库（二选一）
psql "$DATABASE_URL" -f 0001_initial_schema.sql   # 直接执行 DDL
#   或
export DATABASE_URL=postgresql+psycopg://...:5432/reelvend
alembic upgrade head                               # 用 Alembic 迁移

# 4. 起服务
uvicorn app.main:app --reload                      # API
celery -A app.pipeline.tasks worker -l info        # 流水线 worker
```

打开 `/docs` 查看交互式 API 文档（FastAPI 自动生成），或用 `openapi.yaml` 生成客户端 SDK。

## 一键端到端演示（无需任何 API key）

```bash
export PYTHONPATH=.
python pipeline_demo.py     # 商品信息 → 脚本 → 合规 → 成片（CLI 直跑）
python tests/test_engine.py # 引擎与合规测试
python tests/test_api.py    # HTTP API 端到端测试（注册→建任务→出片→取片）
```

API 联调（内存存储参考实现，无需数据库）：

```bash
pip install fastapi "uvicorn[standard]" email-validator
export PYTHONPATH=.
uvicorn app.main:app --reload    # 打开 http://127.0.0.1:8000/docs 直接点
```

`pipeline_demo.py` 用 MockLLM + FFmpeg 跑通全链路，产出 `out/reelvend_9x16.mp4`、
`out/reelvend_1x1.mp4` 与 `out/manifest.json`。接入真实 LLM/TTS/图生视频后，
把 `providers/registry.py` 的 Stub 换成真实实现即可，编排逻辑（`pipeline/run_job.py`）不变。

引擎与合成的纵切代码：`app/engine/`（脚本生成 + 规则合规）、`app/compose/render.py`
（FFmpeg 成片）、`app/pipeline/run_job.py`（同步参考实现，Celery 任务包装它）。

## 已校验

- `openapi.yaml`：OpenAPI 3.1 通过 openapi-spec-validator（16 接口 / 19 模型）。
- `0001_initial_schema.sql`：DDL 通过 sqlglot(postgres) 语法解析。
- `app/**`：Python 全部通过 py_compile 语法校验。
- 端到端：`pipeline_demo.py` 实跑通过，产出可播放 mp4 + manifest；`tests/test_engine.py` 全过。
- 模块：全部 30 个 app 模块导入通过；Celery 任务 `tests/test_tasks.py` 全过。
- HTTP API：`tests/test_api.py` 全过（含数据飞轮：回填投放→判定胜出钩子→回喂引擎排序）（注册→建商品→建任务→脚本→出片→取片，含计费扣减、401、403 高风险拦截）。

## 真实模型接入（已写好代码，填 key 即用）

推荐（2026 现状，架构可随时换厂商）：图生视频 **可灵/Seedance**（避免将停服的 Sora）、LLM **Gemini 3 Flash 或 GPT-5.x/Claude**、TTS **ElevenLabs 或 Fish/Inworld**。已就位的参考实现：

- `app/providers/impl/openai_llm.py`（S1 视觉 + S2/S3/S4 文案）
- `app/providers/impl/kling_video.py`（图生视频）
- `app/providers/impl/elevenlabs_tts.py`（多语种 TTS）

`providers/registry.py` 会**按 key 自动切换**：填了 `OPENAI_API_KEY` / `KLING_API_KEY` /
`ELEVENLABS_API_KEY` 就用真实模型，否则回退 Mock/占位（无 key 也能跑测试）。
标 `TODO 核对` 处为各厂商 API 端点/字段，上线前对照最新文档确认，并在你的服务器联网验证。

## 完成度

已就位（代码 + 测试）：脚本引擎(多语种+A/B) · 规则合规 · 真实/占位成片 · 数据飞轮 ·
账户 · JWT 鉴权 · S3 预签名直传 · 计费充值(支付抽象层) · Celery 异步 ·
WooCommerce 插件 · Shopify App · Docker 编排。

仍待生产化：ORM 模型(`models.py`,11 表)与会话(`db.py`)已就位、SQLite 往返测试通过；下一步把路由层从内存 `store` 切到 SQLAlchemy 会话（仓储层替换）；`pipeline/tasks.py` 拆细粒度镜头级
DAG(现为整 job 异步)；各厂商 provider 的 `TODO 核对` 端点字段；真实 key + 服务器联调。

## 关键工程原则（勿丢）

- **供应商解耦**：所有外部模型调用必须经 `providers`，禁止在业务层直连某家 API。
- **失败隔离**：单镜头失败只重试该镜头，不重跑全片。
- **计费幂等**：扣 / 退 credits 用 `credit_ledger.idempotency_key`，重复回调不重复扣。
- **S1 缓存**：同 job 多变体 / 多语种只跑一次视觉识别。
