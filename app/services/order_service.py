"""订单管理服务：列表、详情、状态机、导出。"""
import time

from app.core.db import execute, get_one, query, transaction
from app.models.tables import (
    ORDER,
    ORDER_GOODS,
    ORDER_LOG,
    USER,
)
from app.utils.export import dump_csv
from app.utils.pagination import normalize_page_limit


def list_orders(page, limit, keyword="", status="", start="", end="", scope_clause=""):
    page, limit = normalize_page_limit(page, limit)
    where = ["1=1"]
    args = []
    if keyword:
        where.append(
            """(o.order_sn LIKE %s OR u.phone LIKE %s OR o.id IN
                (SELECT oo.order_id FROM order_goods oo WHERE oo.goods_title LIKE %s))"""
        )
        args += [f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"]
    if status != "":
        where.append("o.status=%s")
        args.append(int(status))
    if start:
        where.append("o.add_time >= %s")
        args.append(int(start))
    if end:
        where.append("o.add_time <= %s")
        args.append(int(end))
    where_sql = " AND ".join(where) + scope_clause
    total = query(f"SELECT COUNT(*) n FROM {ORDER} o LEFT JOIN {USER} u ON u.id=o.user_id WHERE {where_sql}", tuple(args))[0]["n"]
    rows = query(
        f"""SELECT o.*, u.phone, u.nickname FROM {ORDER} o
            LEFT JOIN {USER} u ON u.id=o.user_id
            WHERE {where_sql} ORDER BY o.id DESC LIMIT %s OFFSET %s""",
        tuple(args) + (limit, (page - 1) * limit),
    )
    return rows, total, page, limit


def get_order(order_id):
    order = get_one(
        f"""SELECT o.*, u.phone, u.nickname FROM {ORDER} o
            LEFT JOIN {USER} u ON u.id=o.user_id WHERE o.id=%s""",
        (order_id,),
    )
    if not order:
        return None
    order["goods"] = query(f"SELECT * FROM {ORDER_GOODS} WHERE order_id=%s", (order_id,))
    order["logs"] = query(f"SELECT * FROM {ORDER_LOG} WHERE order_id=%s ORDER BY id", (order_id,))
    return order


STATUS_NAMES = {1: "待支付", 2: "已支付", 3: "已发货", 4: "已完成", 5: "已取消", 6: "退款中", 7: "已退款"}


def _log(order_id, manager_id, action, remark=""):
    execute(
        f"INSERT INTO {ORDER_LOG} (order_id,manager_id,action,remark,add_time) VALUES (%s,%s,%s,%s,%s)",
        (order_id, manager_id, action, remark, int(time.time())),
    )


def ship(order_id, manager_id, company, no):
    """发货：状态 2 -> 3。返回 (ok, msg)。"""
    order = get_one(f"SELECT id,status FROM {ORDER} WHERE id=%s", (order_id,))
    if not order:
        return False, "订单不存在"
    if order["status"] != 2:
        return False, "只有已支付订单可发货"
    with transaction() as conn:
        cur = conn.cursor()
        cur.execute(
            f"UPDATE {ORDER} SET status=3,shipping_company=%s,shipping_no=%s,ship_time=%s,update_time=%s WHERE id=%s",
            (company, no, int(time.time()), int(time.time()), order_id),
        )
        cur.execute(
            f"INSERT INTO {ORDER_LOG} (order_id,manager_id,action,remark,add_time) VALUES (%s,%s,%s,%s,%s)",
            (order_id, manager_id, "ship", f"{company} {no}", int(time.time())),
        )
    return True, ""


def note(order_id, manager_id, remark):
    execute(
        f"UPDATE {ORDER} SET remark=%s,update_time=%s WHERE id=%s",
        (remark, int(time.time()), order_id),
    )
    _log(order_id, manager_id, "note", remark)


def close(order_id, manager_id):
    """关闭：仅状态 1 -> 5。"""
    order = get_one(f"SELECT id,status FROM {ORDER} WHERE id=%s", (order_id,))
    if not order:
        return False, "订单不存在"
    if order["status"] != 1:
        return False, "只有待支付订单可关闭"
    with transaction() as conn:
        cur = conn.cursor()
        cur.execute(
            f"UPDATE {ORDER} SET status=5,update_time=%s WHERE id=%s",
            (int(time.time()), order_id),
        )
        cur.execute(
            f"INSERT INTO {ORDER_LOG} (order_id,manager_id,action,remark,add_time) VALUES (%s,%s,%s,%s,%s)",
            (order_id, manager_id, "close", "后台关闭订单", int(time.time())),
        )
    return True, ""


def refund(order_id, manager_id, action):
    """退款处理：action=agree 状态 6->7；action=reject 状态 6->2。"""
    order = get_one(f"SELECT id,status FROM {ORDER} WHERE id=%s", (order_id,))
    if not order:
        return False, "订单不存在"
    if order["status"] != 6:
        return False, "只有退款中订单可处理"
    target = 7 if action == "agree" else 2
    with transaction() as conn:
        cur = conn.cursor()
        cur.execute(
            f"UPDATE {ORDER} SET status=%s,update_time=%s WHERE id=%s",
            (target, int(time.time()), order_id),
        )
        cur.execute(
            f"INSERT INTO {ORDER_LOG} (order_id,manager_id,action,remark,add_time) VALUES (%s,%s,%s,%s,%s)",
            (order_id, manager_id, "refund", f"退款{'同意' if action=='agree' else '拒绝'}", int(time.time())),
        )
    return True, ""


def export_orders(keyword="", status="", start="", end="", scope_clause=""):
    where = ["1=1"]
    args = []
    if keyword:
        where.append("(o.order_sn LIKE %s OR u.phone LIKE %s)")
        args += [f"%{keyword}%", f"%{keyword}%"]
    if status != "":
        where.append("o.status=%s")
        args.append(int(status))
    if start:
        where.append("o.add_time >= %s")
        args.append(int(start))
    if end:
        where.append("o.add_time <= %s")
        args.append(int(end))
    where_sql = " AND ".join(where) + scope_clause
    rows = query(
        f"""SELECT o.*, u.phone, u.nickname FROM {ORDER} o
            LEFT JOIN {USER} u ON u.id=o.user_id
            WHERE {where_sql} ORDER BY o.id DESC LIMIT %s""",
        tuple(args) + (10000,),
    )
    headers = ["订单号", "用户", "收货人", "订单金额", "实付", "状态", "下单时间", "物流公司", "物流单号"]
    data = []
    for r in rows:
        data.append([
            r["order_sn"],
            r["phone"],
            r.get("address_snapshot") or "",
            r["goods_amount"],
            r["pay_amount"],
            STATUS_NAMES.get(r["status"], r["status"]),
            time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["add_time"])),
            r["shipping_company"],
            r["shipping_no"],
        ])
    return dump_csv(headers, data)
