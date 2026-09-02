"""优惠券管理服务。"""
import time

from app.core.db import execute, get_one, query
from app.models.tables import COUPON, USER, USER_COUPON
from app.utils.pagination import normalize_page_limit


def list_coupons(page, limit):
    page, limit = normalize_page_limit(page, limit)
    total = query(f"SELECT COUNT(*) n FROM {COUPON}")[0]["n"]
    rows = query(f"SELECT * FROM {COUPON} ORDER BY id DESC LIMIT %s OFFSET %s", (limit, (page - 1) * limit))
    return rows, total, page, limit


def get_coupon(cid):
    return get_one(f"SELECT * FROM {COUPON} WHERE id=%s", (cid,))


def parse_date(ts):
    if not ts:
        return 0
    try:
        return int(time.mktime(time.strptime(ts, "%Y-%m-%d")))
    except ValueError:
        return 0


def validate(data, cid=None):
    errors = {}
    title = (data.get("title") or "").strip()
    coupon_type = int(data.get("coupon_type") or 1)
    amount = float(data.get("amount") or 0)
    discount = float(data.get("discount") or 0)
    min_amount = float(data.get("min_amount") or 0)
    total = int(data.get("total") or 0)
    if not title:
        errors["title"] = "优惠券名称不能为空"
    if coupon_type not in (1, 2):
        errors["coupon_type"] = "类型不正确"
    if coupon_type == 1 and amount <= 0:
        errors["amount"] = "满减券面额必须大于 0"
    if coupon_type == 2 and not (0 < discount < 1):
        errors["discount"] = "折扣率需在 0~1 之间"
    if total <= 0:
        errors["total"] = "发放总量必须大于 0"
    return errors, {
        "title": title,
        "coupon_type": coupon_type,
        "amount": amount,
        "discount": discount,
        "min_amount": min_amount,
        "total": total,
        "start_time": parse_date(data.get("start_time") or ""),
        "end_time": parse_date(data.get("end_time") or ""),
        "status": int(data.get("status") or 1),
    }


def create(data):
    _, lastid = execute(
        f"""INSERT INTO {COUPON} (title,coupon_type,amount,discount,min_amount,total,used,start_time,end_time,status,add_time)
            VALUES (%s,%s,%s,%s,%s,%s,0,%s,%s,%s,%s)""",
        (data["title"], data["coupon_type"], data["amount"], data["discount"], data["min_amount"], data["total"], data["start_time"], data["end_time"], data["status"], int(time.time())),
    )
    return lastid


def update(cid, data):
    execute(
        f"""UPDATE {COUPON} SET title=%s,amount=%s,discount=%s,min_amount=%s,total=%s,start_time=%s,end_time=%s,status=%s
            WHERE id=%s""",
        (data["title"], data["amount"], data["discount"], data["min_amount"], data["total"], data["start_time"], data["end_time"], data["status"], cid),
    )


def has_records(cid):
    return query(f"SELECT COUNT(*) n FROM {USER_COUPON} WHERE coupon_id=%s", (cid,))[0]["n"] > 0


def delete(cid):
    execute(f"DELETE FROM {COUPON} WHERE id=%s", (cid,))


def get_records(cid):
    return query(
        f"""SELECT uc.*, u.phone, u.nickname FROM {USER_COUPON} uc
            LEFT JOIN {USER} u ON u.id=uc.user_id
            WHERE uc.coupon_id=%s ORDER BY uc.id DESC""",
        (cid,),
    )
