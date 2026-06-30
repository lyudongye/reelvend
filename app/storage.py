"""对象存储：S3 兼容（AWS S3 / Cloudflare R2 / 阿里 OSS 均可）。

按环境变量自动选择：
- 设了 S3_ENDPOINT + S3_ACCESS_KEY → 用真实对象存储（R2 填 endpoint 即可）。
- 否则回退本地（开发：预签名给占位 URL，上传/下载走本地文件）。
R2 配置示例（.env）：
  S3_ENDPOINT=https://<accountid>.r2.cloudflarestorage.com
  S3_BUCKET=reelvend-assets
  S3_ACCESS_KEY=...      S3_SECRET_KEY=...
  CDN_BASE_URL=https://cdn.reelvend.com   # R2 自定义域/公共域，用于成片外链
"""
from __future__ import annotations

import os

_BUCKET = os.environ.get("S3_BUCKET", "reelvend-assets")
_REGION = os.environ.get("S3_REGION", "auto")          # R2 用 "auto"
_ENDPOINT = os.environ.get("S3_ENDPOINT", "")           # R2/兼容存储的 endpoint
_CDN = os.environ.get("CDN_BASE_URL", "")               # 成片对外访问基址


def enabled() -> bool:
    """是否已配置真实对象存储。"""
    return bool(_ENDPOINT and os.environ.get("S3_ACCESS_KEY"))


def _client():
    import boto3
    return boto3.client(
        "s3",
        region_name=_REGION,
        endpoint_url=_ENDPOINT or None,
        aws_access_key_id=os.environ["S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["S3_SECRET_KEY"],
    )


def presign_put(object_key: str, content_type: str) -> str:
    """前端直传用的预签名 PUT URL（无配置则回退本地占位）。"""
    if not enabled():
        return "/dev-upload/" + object_key
    return _client().generate_presigned_url(
        "put_object",
        Params={"Bucket": _BUCKET, "Key": object_key, "ContentType": content_type},
        ExpiresIn=3600,
    )


def upload_file(local_path: str, object_key: str, content_type: str = "video/mp4") -> str:
    """上传成片到对象存储，返回可访问 URL。无配置则回退本地 /media 路径。"""
    if not enabled():
        return "/media/" + object_key
    _client().upload_file(local_path, _BUCKET, object_key,
                          ExtraArgs={"ContentType": content_type})
    if _CDN:
        return _CDN.rstrip("/") + "/" + object_key
    # 无 CDN 时给一个有效期签名下载 URL
    return _client().generate_presigned_url(
        "get_object", Params={"Bucket": _BUCKET, "Key": object_key}, ExpiresIn=86400)
