import json
import random
import sys
import time
import urllib.request
import pymysql

BASE = "http://127.0.0.1:8000"
PHONE = "139%08d" % random.randint(0, 99999999)


def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method="POST" if data else "GET")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"code": 1, "msg": "HTTP %s" % e.code, "raw": e.read()[:300].decode()}


def ok(resp, step):
    if not resp or resp.get("code") != 0:
        print("FAIL @", step, resp)
        return False
    print("OK  @", step, "->", resp.get("data"))
    return True


# 1) 注册
r = call("/api/register", {"phone": PHONE, "password": "abc12345", "nickname": "测试用户"})
if not ok(r, "register"):
    sys.exit(1)
uid = r["data"]["user_id"]

# 2) 加地址
r = call("/api/address", {"user_id": uid, "name": "测试员", "phone": PHONE,
                          "region": "广东省 深圳市 南山区", "detail": "科技园路 1 号", "tag": "公司"})
if not ok(r, "address create"):
    sys.exit(1)
addr_id = r["data"]["address_id"]
addr_list = call("/api/address?user_id=%d" % uid)
if not ok(addr_list, "address list"):
    sys.exit(1)

# 3) 下单
r = call("/api/order", {"user_id": uid, "address_id": addr_id,
                        "items": [{"goods_id": 1, "num": 1, "goods_attr": "标准版"}]})
if not ok(r, "order create"):
    sys.exit(1)
order_id = r["data"]["order_id"]
order_sn = r["data"]["order_sn"]

# 4) 订单详情
r = call("/api/order/%d" % order_id)
if not ok(r, "order detail"):
    sys.exit(1)

# 5) 模拟支付(真实置为已支付)
r = call("/api/pay?order_sn=" + urllib.request.quote(order_sn))
if not ok(r, "pay"):
    sys.exit(1)

# 6) 校验订单状态
conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456",
                       database="hongxingshop", charset="utf8mb4")
cur = conn.cursor()
cur.execute("SELECT status, pay_time FROM `order` WHERE id=%s", (order_id,))
row = cur.fetchone()
print("order status:", row)
assert row and row[0] == 2 and row[1], "支付状态未更新"
# 清理测试数据
for sql, args in [
    ("DELETE FROM order_goods WHERE order_id=%s", (order_id,)),
    ("DELETE FROM order_log WHERE order_id=%s", (order_id,)),
    ("DELETE FROM `order` WHERE id=%s", (order_id,)),
    ("DELETE FROM address WHERE id=%s", (addr_id,)),
    ("DELETE FROM user WHERE id=%s", (uid,)),
]:
    cur.execute(sql, args)
conn.commit()
conn.close()
print("SMOKE ALL OK")
