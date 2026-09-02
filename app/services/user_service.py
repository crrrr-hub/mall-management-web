"""前台用户管理服务。"""
import time

from app.core.db import execute, get_one, query
from app.core.security import md5
from app.models.tables import ADDRESS, ORDER, USER
from app.utils.pagination import normalize_page_limit


def list_users(page, limit, keyword=""):
    page, limit = normalize_page_limit(page, limit)
    where = ["1=1"]
    args = []
    if keyword:
        where.append("(u.phone LIKE %s OR u.nickname LIKE %s)")
        args += [f"%{keyword}%", f"%{keyword}%"]
    where_sql = " AND ".join(where)
    total = query(f"SELECT COUNT(*) n FROM {USER} u WHERE {where_sql}", tuple(args))[0]["n"]
    rows = query(
        f"""SELECT u.*,
            (SELECT COUNT(*) FROM {ORDER} o WHERE o.user_id=u.id) AS order_count,
            (SELECT COALESCE(SUM(o.pay_amount),0) FROM {ORDER} o WHERE o.user_id=u.id AND o.status NOT IN (5,7)) AS spend
            FROM {USER} u WHERE {where_sql} ORDER BY u.id DESC LIMIT %s OFFSET %s""",
        tuple(args) + (limit, (page - 1) * limit),
    )
    return rows, total, page, limit


def get_user(user_id):
    user = get_one(f"SELECT * FROM {USER} WHERE id=%s", (user_id,))
    if not user:
        return None
    user["addresses"] = query(f"SELECT * FROM {ADDRESS} WHERE user_id=%s ORDER BY is_default DESC,id", (user_id,))
    user["order_count"] = query(f"SELECT COUNT(*) n FROM {ORDER} WHERE user_id=%s", (user_id,))[0]["n"]
    user["spend"] = query(
        f"SELECT COALESCE(SUM(pay_amount),0) s FROM {ORDER} WHERE user_id=%s AND status NOT IN (5,7)",
        (user_id,),
    )[0]["s"]
    user["order_status_dist"] = query(
        f"SELECT status,COUNT(*) n FROM {ORDER} WHERE user_id=%s GROUP BY status", (user_id,)
    )
    return user


def toggle_status(user_id):
    row = get_one(f"SELECT status FROM {USER} WHERE id=%s", (user_id,))
    if row:
        execute(f"UPDATE {USER} SET status=%s WHERE id=%s", (0 if row["status"] else 1, user_id))


def reset_password(user_id):
    execute(f"UPDATE {USER} SET password=%s WHERE id=%s", (md5("123456"), user_id))


def has_order(user_id):
    return query(f"SELECT COUNT(*) n FROM {ORDER} WHERE user_id=%s", (user_id,))[0]["n"] > 0


def delete(user_id):
    execute(f"DELETE FROM {USER} WHERE id=%s", (user_id,))
