import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services import mall_service

try:
    g = mall_service.goods_detail(1)
    print("goods ok:", g["id"], g["title"], "images:", len(g["images"]), "attrs:", len(g["attrs"]), "params:", len(g["param_items"]))
    rows, total, page, limit = mall_service.goods_comments(1, 1, 6)
    print("comments ok:", len(rows), total)
    rel = mall_service.related_goods(1, g["cate_id"], 8)
    print("related ok:", len(rel))
except Exception:
    traceback.print_exc()

from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from app.core.template import templates
import inspect

# 使用 TestClient 渲染整页以捕获模板错误
from fastapi import FastAPI
from starlette.testclient import TestClient
from app.api.mall import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)
try:
    r = client.get("/mall/goods/1")
    print("GET /mall/goods/1 ->", r.status_code)
    if r.status_code != 200:
        print(r.text[:3000])
except Exception:
    traceback.print_exc()
