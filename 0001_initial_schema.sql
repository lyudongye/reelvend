-- Reelvend · MVP 初始数据库结构 (PostgreSQL 14+)
-- 对应设计文档《05_工程详细设计_数据库与API.md》
-- 本文件为 schema 的“真相源”；Alembic 迁移与之保持一致。

CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- 提供 gen_random_uuid()

-- updated_at 自动维护
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- =========================================================
-- 用户与计费
-- =========================================================
CREATE TABLE users (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email         text UNIQUE NOT NULL,
  password_hash text NOT NULL,
  plan          text NOT NULL DEFAULT 'free'
                  CHECK (plan IN ('free','starter','growth','pro')),
  credits       integer NOT NULL DEFAULT 0 CHECK (credits >= 0),
  locale_pref   text DEFAULT 'en',
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER trg_users_updated BEFORE UPDATE ON users
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 计费流水：余额的真相源；users.credits 为快照
CREATE TABLE credit_ledger (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  delta           integer NOT NULL,                 -- 正=充值/返还，负=扣减
  balance_after   integer NOT NULL,
  reason          text NOT NULL
                    CHECK (reason IN ('topup','job_hold','job_settle','job_refund')),
  ref_job_id      uuid,
  idempotency_key text UNIQUE NOT NULL,             -- 幂等防重复扣费
  created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_ledger_user ON credit_ledger(user_id, created_at DESC);

-- =========================================================
-- 商品与上传素材
-- =========================================================
CREATE TABLE products (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id        uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title          text,
  category       text,
  selling_points jsonb NOT NULL DEFAULT '[]'::jsonb,  -- 卖家手填卖点(事实白名单)
  created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_products_user ON products(user_id, created_at DESC);

CREATE TABLE product_images (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  product_id  uuid NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  idx         integer NOT NULL,                     -- 顺序，脚本 image_index 引用
  object_key  text NOT NULL,
  width       integer,
  height      integer,
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX idx_img_product_idx ON product_images(product_id, idx);

-- =========================================================
-- 生成任务与流水线
-- =========================================================
CREATE TABLE jobs (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  product_id    uuid NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
  target_market text NOT NULL,
  platform      text NOT NULL
                  CHECK (platform IN ('tiktok_shop','amazon','shopify')),
  languages     jsonb NOT NULL DEFAULT '["en"]'::jsonb,
  duration      integer NOT NULL DEFAULT 30 CHECK (duration > 0),
  tone          text,
  variant_count integer NOT NULL DEFAULT 1 CHECK (variant_count BETWEEN 1 AND 5),
  status        text NOT NULL DEFAULT 'queued'
                  CHECK (status IN ('queued','validating','generating_script',
                                    'needs_review','rendering','done',
                                    'partial_failed','failed')),
  cost_hold     integer NOT NULL DEFAULT 0,
  error         jsonb,
  s1_result     jsonb,                              -- 视觉识别缓存(可复用)
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_jobs_user   ON jobs(user_id, created_at DESC);
CREATE INDEX idx_jobs_status ON jobs(status);
CREATE TRIGGER trg_jobs_updated BEFORE UPDATE ON jobs
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TABLE variants (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id        uuid NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
  language      text NOT NULL,
  hook_angle    text,
  primary_point text,
  status        text NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending','script_ready','rendering','done','failed')),
  created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_variants_job ON variants(job_id);

CREATE TABLE scripts (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  variant_id     uuid NOT NULL REFERENCES variants(id) ON DELETE CASCADE,
  version        integer NOT NULL DEFAULT 1,
  shots          jsonb NOT NULL,                    -- 分镜数组(见文档01)
  cta            text,
  edited_by_user boolean NOT NULL DEFAULT false,
  created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX idx_script_variant_ver ON scripts(variant_id, version);

CREATE TABLE compliance_results (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  script_id   uuid NOT NULL REFERENCES scripts(id) ON DELETE CASCADE,
  passed      boolean NOT NULL,
  violations  jsonb NOT NULL DEFAULT '[]'::jsonb,
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_compliance_script ON compliance_results(script_id);

-- =========================================================
-- 生成产物与成片
-- =========================================================
CREATE TABLE shot_assets (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  variant_id     uuid NOT NULL REFERENCES variants(id) ON DELETE CASCADE,
  seq            integer NOT NULL,
  audio_key      text,
  audio_duration numeric(6,2),
  video_key      text,
  motion         text,
  status         text NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending','tts_done','video_done','failed')),
  retry_count    integer NOT NULL DEFAULT 0,
  provider_meta  jsonb,                             -- 供应商/成本/耗时
  created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX idx_shot_variant_seq ON shot_assets(variant_id, seq);

CREATE TABLE videos (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  variant_id  uuid NOT NULL REFERENCES variants(id) ON DELETE CASCADE,
  ratio       text NOT NULL CHECK (ratio IN ('9:16','1:1','16:9')),
  resolution  text NOT NULL,
  object_key  text NOT NULL,
  watermarked boolean NOT NULL DEFAULT true,
  ai_labeled  boolean NOT NULL DEFAULT false,
  duration    numeric(6,2),
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_videos_variant ON videos(variant_id);

-- 数据飞轮：投放回收指标(按 variant 归因)
CREATE TABLE variant_metrics (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  variant_id     uuid NOT NULL REFERENCES variants(id) ON DELETE CASCADE,
  source         text NOT NULL CHECK (source IN ('manual','utm','platform_api')),
  impressions    integer,
  hook_retain_3s numeric(5,4),
  ctr            numeric(5,4),
  add_to_cart    integer,
  orders         integer,
  gmv            numeric(12,2),
  reported_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX idx_metrics_variant ON variant_metrics(variant_id, reported_at DESC);
