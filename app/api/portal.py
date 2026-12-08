"""前台商城 JSON API（预留，模拟环境不强制鉴权）。"""
import time

from fastapi import APIRouter, Request

from app.core.db import get_one, query, transaction
from app.utils.order_no import gen_order_no
from app.utils.json_resp import fail, ok

router = APIRouter(prefix="/api")


@router.get("/index")
def api_index():
    banners = query("SELECT * FROM focus WHERE status=1 ORDER BY sort")
    goods = query("SELECT id,title,goods_img,price FROM goods WHERE is_delete=0 AND status=1 ORDER BY sort LIMIT 10")
    return ok({"banners": banners, "goods": goods})


@router.get("/goods")
def api_goods(request: Request):
    cate_id = request.query_params.get("cate_id", 0)
    kw = request.query_params.get("kw", "")
    where = ["is_delete=0", "status=1"]
    args = []
    if cate_id:
        where.append("cate_id=%s")
        args.append(cate_id)
    if kw:
        where.append("title LIKE %s")
        args.append(f"%{kw}%")
    rows = query(f"SELECT * FROM goods WHERE {' AND '.join(where)}", tuple(args))
    return ok(rows)


@router.get("/goods/{goods_id}")
def api_goods_detail(goods_id: int):
    goods = get_one("SELECT * FROM goods WHERE id=%s AND is_delete=0", (goods_id,))
    if not goods:
        return fail("商品不存在")
    attrs = query("SELECT * FROM goods_attr WHERE goods_id=%s", (goods_id,))
    for a in attrs:
        a["values"] = query("SELECT * FROM goods_attr_value WHERE attr_id=%s", (a["id"],))
    images = query("SELECT * FROM goods_image WHERE goods_id=%s", (goods_id,))
    goods["attrs"] = attrs
    goods["images"] = images
    return ok(goods)


@router.get("/goods/{goods_id}/comments")
def api_goods_comments(goods_id: int):
    rows = query("SELECT * FROM goods_comment WHERE goods_id=%s AND status=1", (goods_id,))
    return ok(rows)


@router.get("/cart")
def api_cart(request: Request):
    user_id = request.query_params.get("user_id", 0)
    rows = query("SELECT * FROM cart WHERE user_id=%s", (user_id,))
    return ok(rows)


@router.get("/order")
def api_orders(request: Request):
    user_id = request.query_params.get("user_id", 0)
    rows = query("SELECT * FROM `order` WHERE user_id=%s ORDER BY id DESC", (user_id,))
    return ok(rows)


@router.get("/pay")
def api_pay(request: Request):
    """模拟支付：将待支付订单置为已支付并写入操作日志。"""
    order_no = request.query_params.get("order_sn", "")
    order = get_one("SELECT * FROM `order` WHERE order_sn=%s", (order_no,))
    if not order:
        return fail("订单不存在")
    if int(order["status"]) == 1:
        from app.core.db import execute

        now = int(time.time())
        execute(
            "UPDATE `order` SET status=2,pay_time=%s,update_time=%s WHERE id=%s AND status=1",
            (now, now, order["id"]),
        )
        execute(
            "INSERT INTO order_log (order_id,manager_id,action,remark,add_time) VALUES (%s,0,'pay','前台模拟支付成功',%s)",
            (order["id"], now),
        )
    return ok({"order_sn": order["order_sn"], "paid": True, "order_id": order["id"]})


@router.get("/address")
def api_address_list(request: Request):
    user_id = request.query_params.get("user_id", 0)
    if not user_id:
        return fail("缺少 user_id")
    rows = query("SELECT * FROM address WHERE user_id=%s ORDER BY is_default DESC, id DESC", (user_id,))
    return ok(rows)


@router.get("/order/{order_id}")
def api_order_detail(order_id: int):
    order = get_one("SELECT * FROM `order` WHERE id=%s", (order_id,))
    if not order:
        return fail("订单不存在")
    items = query("SELECT * FROM order_goods WHERE order_id=%s ORDER BY id", (order_id,))
    return ok({"order": order, "items": items})


@router.post("/register")
async def api_register(request: Request):
    body = await request.json()
    phone = (body.get("phone") or "").strip()
    password = body.get("password") or ""
    nickname = (body.get("nickname") or "").strip() or f"用户{phone[-4:]}"
    if not phone or len(phone) != 11 or not password:
        return fail("参数错误")
    try:
        from app.core.db import execute
        from app.core.security import md5
        _, uid = execute(
            "INSERT INTO user (phone,password,nickname,status,reg_time,last_login_time) VALUES (%s,%s,%s,1,%s,%s)",
            (phone, md5(password), nickname, int(time.time()), int(time.time())),
        )
        return ok({"user_id": uid})
    except Exception:
        return fail("注册失败（手机号可能已存在）")


@router.post("/login")
async def api_login(request: Request):
    body = await request.json()
    phone = body.get("phone") or ""
    password = body.get("password") or ""
    from app.core.security import verify_password
    user = get_one("SELECT * FROM user WHERE phone=%s", (phone,))
    if user and verify_password(password, user["password"]):
        return ok({"token": "mock-token", "user_id": user["id"], "nickname": user["nickname"]})
    return fail("用户名或密码错误")


@router.post("/address")
async def api_address(request: Request):
    body = await request.json()
    user_id = body.get("user_id")
    if not user_id:
        return fail("缺少 user_id")
    from app.core.db import execute
    _, aid = execute(
        "INSERT INTO address (user_id,name,phone,region,detail,tag,is_default,add_time) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (user_id, body.get("name", ""), body.get("phone", ""), body.get("region", ""), body.get("detail", ""), body.get("tag", ""), 0 if body.get("is_default", 0) else 0, int(time.time())),
    )
    return ok({"address_id": aid})


@router.post("/order")
async def api_create_order(request: Request):
    """下单：事务 + 条件更新扣库存，防超卖。"""
    body = await request.json()
    user_id = body.get("user_id")
    address_id = body.get("address_id")
    items = body.get("items") or []
    if not user_id or not address_id or not items:
        return fail("参数错误")
    address = get_one("SELECT * FROM address WHERE id=%s AND user_id=%s", (address_id, user_id))
    if not address:
        return fail("收货地址不存在")
    snapshot = f"{address['name']} {address['phone']} {address['region']} {address['detail']}"
    now = int(time.time())
    order_sn = gen_order_no()
    try:
        with transaction() as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO `order` (order_sn,user_id,address_snapshot,goods_amount,freight,coupon_amount,pay_amount,pay_type,status,add_time,update_time,dept_id) VALUES (%s,%s,%s,%s,%s,%s,%s,1,1,%s,%s,0)",
                (order_sn, user_id, snapshot, 0, 0, 0, 0, now, now),
            )
            order_id = cur.lastrowid
            goods_amount = 0.0
            for it in items:
                goods_id = it.get("goods_id")
                num = int(it.get("num") or 1)
                if num <= 0:
                    return fail("数量必须大于 0")
                # 条件更新扣库存（防超卖）
                cur.execute(
                    "UPDATE goods SET stock=stock-%s WHERE id=%s AND stock>=%s AND is_delete=0",
                    (num, goods_id, num),
                )
                if cur.rowcount == 0:
                    return fail(f"商品 {goods_id} 库存不足")
                cur.execute("UPDATE goods SET sales=sales+%s WHERE id=%s", (num, goods_id))
                cur.execute("SELECT * FROM goods WHERE id=%s", (goods_id,))
                g = cur.fetchone()
                price = float(g["price"])
                subtotal = round(price * num, 2)
                goods_amount += subtotal
                cur.execute(
                    "INSERT INTO order_goods (order_id,goods_id,goods_title,goods_img,goods_attr,goods_price,goods_num,subtotal) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    (order_id, goods_id, g["title"], g["goods_img"], it.get("goods_attr", ""), price, num, subtotal),
                )
            cur.execute("UPDATE `order` SET goods_amount=%s,pay_amount=%s WHERE id=%s", (round(goods_amount, 2), round(goods_amount, 2), order_id))
            cur.execute(
                "INSERT INTO order_log (order_id,manager_id,action,remark,add_time) VALUES (%s,%s,%s,%s,%s)",
                (order_id, 0, "create", "前台下单", now),
            )
        return ok({"order_id": order_id, "order_sn": order_sn})
    except Exception as e:
        return fail("下单失败：" + str(e))
