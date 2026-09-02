"""商品评价管理服务。"""
import time

from app.core.db import execute, get_one, query
from app.models.tables import GOODS_COMMENT, GOODS, USER
from app.utils.pagination import normalize_page_limit


def list_comments(page, limit, goods_id=0, status=""):
    page, limit = normalize_page_limit(page, limit)
    where = ["1=1"]
    args = []
    if goods_id:
        where.append("c.goods_id=%s")
        args.append(goods_id)
    if status != "":
        where.append("c.status=%s")
        args.append(int(status))
    where_sql = " AND ".join(where)
    total = query(f"SELECT COUNT(*) n FROM {GOODS_COMMENT} c WHERE {where_sql}", tuple(args))[0]["n"]
    rows = query(
        f"""SELECT c.*, g.title AS goods_title, u.phone, u.nickname
            FROM {GOODS_COMMENT} c
            LEFT JOIN {GOODS} g ON g.id=c.goods_id
            LEFT JOIN {USER} u ON u.id=c.user_id
            WHERE {where_sql} ORDER BY c.id DESC LIMIT %s OFFSET %s""",
        tuple(args) + (limit, (page - 1) * limit),
    )
    return rows, total, page, limit


def get_comment(cid):
    return get_one(
        f"""SELECT c.*, g.title AS goods_title, u.phone, u.nickname
            FROM {GOODS_COMMENT} c
            LEFT JOIN {GOODS} g ON g.id=c.goods_id
            LEFT JOIN {USER} u ON u.id=c.user_id
            WHERE c.id=%s""",
        (cid,),
    )


def toggle_status(cid):
    row = get_one(f"SELECT status FROM {GOODS_COMMENT} WHERE id=%s", (cid,))
    if row:
        execute(f"UPDATE {GOODS_COMMENT} SET status=%s WHERE id=%s", (0 if row["status"] else 1, cid))


def delete_comment(cid):
    execute(f"DELETE FROM {GOODS_COMMENT} WHERE id=%s", (cid,))


def reply(cid, content):
    execute(f"UPDATE {GOODS_COMMENT} SET reply=%s WHERE id=%s", (content, cid))
