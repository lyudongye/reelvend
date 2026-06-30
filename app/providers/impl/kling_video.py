"""可灵 Kling 图生视频实现（VideoProvider）。

提交图生视频任务 → 轮询直到完成 → 下载片段到本地（后续由调用方上传对象存储）。
key 从环境变量 KLING_API_KEY 读取。
注意：可灵 API 的鉴权方式、端点、字段名以官方最新文档为准；标 TODO 处上线前务必核对。
运行需联网 + 有效 key（在你的服务器上验证）。
"""
from __future__ import annotations

import os
import tempfile
import time

import httpx

from app.providers.base import Video

# TODO 核对：以下端点/字段为占位，按可灵开放平台文档替换
_BASE = "https://api.klingai.com"
_CREATE = _BASE + "/v1/videos/image2video"
_QUERY = _BASE + "/v1/videos/image2video/"   # + task_id


class KlingVideo:
    def __init__(self, key: str | None = None):
        self.key = key or os.environ.get("KLING_API_KEY", "")

    def _headers(self) -> dict:
        return {"Authorization": "Bearer " + self.key, "Content-Type": "application/json"}

    def image_to_video(self, image_key: str, motion: str, seconds: float) -> Video:
        # image_key 需为可访问 URL；motion 映射到可灵运镜/相机预设。TODO 核对字段
        payload = {"image_url": image_key, "duration": round(seconds),
                   "camera_control": motion}
        r = httpx.post(_CREATE, json=payload, headers=self._headers(), timeout=60)
        r.raise_for_status()
        task_id = r.json()["data"]["task_id"]            # TODO 核对路径

        # 轮询直到完成
        video_url = None
        for _ in range(60):
            q = httpx.get(_QUERY + task_id, headers=self._headers(), timeout=30)
            q.raise_for_status()
            data = q.json()["data"]
            if data.get("task_status") == "succeed":      # TODO 核对枚举
                video_url = data["works"][0]["video"]["url"]
                break
            if data.get("task_status") == "failed":
                raise RuntimeError("kling task failed: " + str(data))
            time.sleep(5)
        if not video_url:
            raise TimeoutError("kling task timeout: " + task_id)

        # 下载片段（调用方负责上传对象存储并替换 key）
        out = tempfile.mktemp(suffix=".mp4", prefix="kling_")
        with httpx.stream("GET", video_url, timeout=120) as resp:
            resp.raise_for_status()
            with open(out, "wb") as f:
                for chunk in resp.iter_bytes():
                    f.write(chunk)
        return Video(object_key=out, seconds=seconds)
