# -*- coding: utf-8 -*-
import sys
import urllib.request

BASE = "http://127.0.0.1:8000"
BAD = []
UA = {"User-Agent": "curl/8"}


def get(path, head=False):
    try:
        req = urllib.request.Request(BASE + path, headers=UA)
        if head:
            return urllib.request.urlopen(req, timeout=6).status
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except Exception as e:
        return getattr(e, "code", None)


code, body = get("/mall")
if code != 200:
    BAD.append(("/mall", code))
else:
    for kw in ["/static/img/banners/banner1.png", "新品首发", "人气推荐", "热销榜单"]:
        if kw not in body:
            BAD.append(("/mall missing %s" % kw, None))
    print("home banner count:", body.count("banner-slide"), "img refs products:", body.count("/static/img/products/"))

# 每个商品的详情页
for gid in range(1, 37):
    code, _ = get("/mall/goods/%d" % gid)
    if code != 200:
        BAD.append(("/mall/goods/%d" % gid, code))

# 所有商品主图与 3 张轮播图静态可达
import re
code, body = get("/mall/list?sort=new")
imgs = set(re.findall(r'/static/img/products/[\w.]+', body))
for i in imgs:
    c = get(i, head=True)
    if c != 200:
        BAD.append(("img " + i, c))
for i in ("/static/img/banners/banner1.png", "/static/img/banners/banner2.png", "/static/img/banners/banner3.png"):
    if get(i, head=True) != 200:
        BAD.append(("img " + i, None))

print("list page imgs:", len(imgs))
if BAD:
    print("FAILED:", BAD[:30], "count", len(BAD))
    sys.exit(1)
print("ALL OK")
