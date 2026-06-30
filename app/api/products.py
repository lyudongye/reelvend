"""商品路由（参考实现）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.deps import current_user, err
from app.storage import presign_put
from app.store import DB, nid

router = APIRouter(prefix="/api/v1", tags=["products"])


class ProductCreate(BaseModel):
    title: str | None = None
    category: str | None = None
    selling_points: list[str] = []


class ImageKeys(BaseModel):
    object_keys: list[str]   # 真实环境为预签名直传后回调的 key


class PresignReq(BaseModel):
    filename: str
    content_type: str = "image/jpeg"


@router.post("/products", status_code=201)
def create_product(body: ProductCreate, user: dict = Depends(current_user)) -> dict:
    pid = nid()
    DB["products"][pid] = {"id": pid, "user_id": user["id"], "title": body.title,
                           "category": body.category,
                           "selling_points": body.selling_points, "images": []}
    return {"id": pid, "title": body.title, "category": body.category,
            "selling_points": body.selling_points}


@router.post("/products/{pid}/images", status_code=201)
def add_images(pid: str, body: ImageKeys, user: dict = Depends(current_user)) -> dict:
    p = DB["products"].get(pid)
    if not p or p["user_id"] != user["id"]:
        raise err("NOT_FOUND", "product not found", 404)
    start = len(p["images"])
    imgs = [{"id": nid(), "idx": start + i, "object_key": k}
            for i, k in enumerate(body.object_keys)]
    p["images"].extend(imgs)
    return {"images": imgs}


@router.post("/products/{pid}/images/presign")
def presign(pid: str, body: PresignReq, user: dict = Depends(current_user)) -> dict:
    p = DB["products"].get(pid)
    if not p or p["user_id"] != user["id"]:
        raise err("NOT_FOUND", "product not found", 404)
    key = "products/%s/img/%s_%s" % (pid, nid()[:8], body.filename)
    return {"upload_url": presign_put(key, body.content_type), "object_key": key}
