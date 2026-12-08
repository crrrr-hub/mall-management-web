import sys
import urllib.request
import pymysql

BASE = "http://127.0.0.1:8000"
BAD = []

c = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456",
                    database="hongxingshop", charset="utf8mb4")
cur = c.cursor()
cur.execute("SELECT id FROM goods WHERE is_delete=0 AND status=1 ORDER BY id")
good_ids = [r[0] for r in cur.fetchall()]
cur.execute("SELECT id FROM category WHERE status=1 ORDER BY id")
cate_ids = [r[0] for r in cur.fetchall()]
c.close()


def get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=8) as r:
            return r.status
    except Exception as e:
        return getattr(e, "code", None)


for gid in good_ids:
    if get("/mall/goods/%d" % gid) != 200:
        BAD.append(("/mall/goods/%d" % gid, "not200"))

for cid in cate_ids:
    if get("/mall/list?cate=%d&page=2" % cid) != 200:
        BAD.append(("/mall/list?cate=%d" % cid, "not200"))

for p in ["/mall", "/mall/list", "/mall/login", "/mall/register", "/mall/cart", "/mall/checkout", "/mall/orders"]:
    if get(p) != 200:
        BAD.append((p, "not200"))

# 缺失商品应返回 404 页面而非 500
if get("/mall/goods/999999") not in (200, 404):
    BAD.append(("/mall/goods/999999", "want 404"))

print("goods total:", len(good_ids), " categories:", len(cate_ids))
if BAD:
    print("FAILED:", BAD[:20], "count", len(BAD))
    sys.exit(1)
print("ALL OK")
