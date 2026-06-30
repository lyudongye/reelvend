"""Celery 任务测试（eager 本地执行，无需 broker/redis）。"""
from __future__ import annotations

import os
import tempfile

os.environ["CELERY_EAGER"] = "1"

from app.pipeline.tasks import generate_job


def test_generate_job_eager():
    out = tempfile.mkdtemp(prefix="task_out_")
    payload = dict(image_keys=["a", "b", "c"], market="US",
                   platform="tiktok_shop", category="portable blender",
                   languages=["en"])
    m = generate_job.apply(args=[payload, out]).get()
    assert m["status"] == "done", m
    assert len(m["variants"][0]["videos"]) == 2
    print("OK celery generate_job (eager): status=" + m["status"])


if __name__ == "__main__":
    test_generate_job_eager()
    print("\nALL TASK TESTS PASSED")
