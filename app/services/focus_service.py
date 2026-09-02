"""轮播图管理服务。"""
import time

from app.core.db import execute, get_one, query
from app.models.tables import FOCUS
from app.utils.pagination import normalize_page_limit


def list_focus(page, limit):
    page, limit = normalize_page_limit(page, limit)
    total = query(f"SELECT COUNT(*) n FROM {FOCUS}")[0]["n"]
    rows = query(f"SELECT * FROM {FOCUS} ORDER BY sort, id DESC LIMIT %s OFFSET %s", (limit, (page - 1) * limit))
    return rows, total, page, limit


def get_focus(fid):
    return get_one(f"SELECT * FROM {FOCUS} WHERE id=%s", (fid,))


def validate(data):
    errors = {}
    title = (data.get("title") or "").strip()
    img = (data.get("focus_img") or "").strip()
    if not title:
        errors["title"] = "标题不能为空"
    if not img:
        errors["focus_img"] = "请上传轮播图片"
    return errors, {
        "title": title,
        "focus_type": int(data.get("focus_type") or 1),
        "focus_img": img,
        "link": (data.get("link") or "").strip(),
        "sort": int(data.get("sort") or 100),
        "status": int(data.get("status") or 1),
    }


def create(data):
    _, lastid = execute(
        f"""INSERT INTO {FOCUS} (title,focus_type,focus_img,link,sort,status,add_time)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (data["title"], data["focus_type"], data["focus_img"], data["link"], data["sort"], data["status"], int(time.time())),
    )
    return lastid


def update(fid, data):
    execute(
        f"""UPDATE {FOCUS} SET title=%s,focus_type=%s,focus_img=%s,link=%s,sort=%s,status=%s WHERE id=%s""",
        (data["title"], data["focus_type"], data["focus_img"], data["link"], data["sort"], data["status"], fid),
    )


def delete(fid):
    execute(f"DELETE FROM {FOCUS} WHERE id=%s", (fid,))


def toggle_status(fid):
    row = get_one(f"SELECT status FROM {FOCUS} WHERE id=%s", (fid,))
    if row:
        execute(f"UPDATE {FOCUS} SET status=%s WHERE id=%s", (0 if row["status"] else 1, fid))
