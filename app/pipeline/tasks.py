"""生成流水线（Celery 异步）。

生产用：API 收到出片请求 → enqueue generate_job → worker 异步执行 run_full，
出片不阻塞请求。开发/测试用 .apply()（本地同步执行，无需 broker）。

更细粒度的镜头级 DAG（S1 缓存、镜头并行、失败隔离）见文档 05 §6；
当前以 run_job 为“真相核心”，后续可拆分为下方 stub 任务。
"""
from __future__ import annotations

import os

from celery import Celery

from app.engine.pipeline import EngineInput
from app.pipeline.run_job import run_full
from app.providers.registry import get_llm

_EAGER = os.environ.get("CELERY_EAGER", "0") == "1"
_REDIS = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
# eager（开发/测试）用内存 broker，免装 redis；生产用 Redis
_BROKER = "memory://" if _EAGER else _REDIS
_BACKEND = "cache+memory://" if _EAGER else _REDIS
celery_app = Celery("reelvend", broker=_BROKER, backend=_BACKEND)
celery_app.conf.task_always_eager = _EAGER


@celery_app.task(name="reelvend.generate_job")
def generate_job(payload: dict, out_dir: str) -> dict:
    """异步出片任务：payload 为 EngineInput 字段，返回 manifest。"""
    inp = EngineInput(**payload)
    return run_full(inp, get_llm(), out_dir)


# ---- 细粒度 DAG 占位（后续按文档 05 §6 拆分；现由 run_job 内部完成）----
@celery_app.task(bind=True, max_retries=2, name="reelvend.shot_tts")
def shot_tts(self, shot_asset_id: str) -> None:
    ...


@celery_app.task(bind=True, max_retries=2, name="reelvend.shot_video")
def shot_video(self, shot_asset_id: str) -> None:
    ...
