"""商品分类管理服务（两级）。"""
import time

from app.core.db import execute, get_one, query
from app.models.tables import CATEGORY, GOODS


def get_tree():
    """返回带缩进的两级分类列表。"""
    rows = query(f"SELECT * FROM {CATEGORY} ORDER BY sort, id")
    counts = {}
    for r in query(f"SELECT cate_id, COUNT(*) n FROM {GOODS} WHERE is_delete=0 GROUP BY cate_id"):
        counts[r["cate_id"]] = r["n"]
    roots = [r for r in rows if not r["module_id"]]
    children_map = {}
    for r in rows:
        if r["module_id"]:
            children_map.setdefault(r["module_id"], []).append(r)
    result = []
    for root in roots:
        root["children"] = children_map.get(root["id"], [])
        root["product_count"] = counts.get(root["id"], 0)
        for child in root["children"]:
            child["product_count"] = counts.get(child["id"], 0)
            root["product_count"] += child["product_count"]
        result.append(root)
    # 孤儿二级分类
    seen = {r["id"] for r in result} | {c["id"] for r in result for c in r["children"]}
    for r in rows:
        if r["id"] not in seen:
            r["children"] = []
            r["product_count"] = counts.get(r["id"], 0)
            result.append(r)
    return result


def get_category(cid):
    return get_one(f"SELECT * FROM {CATEGORY} WHERE id=%s", (cid,))


def parent_options():
    return query(f"SELECT id,title FROM {CATEGORY} WHERE module_id=0 ORDER BY sort,id")


def validate(data, cid=None):
    errors = {}
    title = (data.get("title") or "").strip()
    module_id = int(data.get("module_id") or 0)
    if not title:
        errors["title"] = "分类名称不能为空"
    if module_id:
        parent = get_category(module_id)
        if not parent or parent["module_id"] != 0:
            errors["module_id"] = "只允许两级分类"
    else:
        # 一级分类下不允许再有同名
        pass
    if not errors:
        dup = query(
            f"SELECT id FROM {CATEGORY} WHERE title=%s AND module_id=%s",
            (title, module_id),
        )
        if dup and (not cid or dup[0]["id"] != cid):
            errors["title"] = "同级分类名称已存在"
    return errors, {
        "title": title,
        "module_id": module_id,
        "icon": (data.get("icon") or "").strip(),
        "image": (data.get("image") or "").strip(),
        "sort": int(data.get("sort") or 100),
        "status": int(data.get("status") or 1),
    }


def create(data):
    _, lastid = execute(
        f"INSERT INTO {CATEGORY} (title,module_id,icon,image,sort,status,add_time) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (data["title"], data["module_id"], data["icon"], data["image"], data["sort"], data["status"], int(time.time())),
    )
    return lastid


def update(cid, data):
    execute(
        f"UPDATE {CATEGORY} SET title=%s,module_id=%s,icon=%s,image=%s,sort=%s,status=%s WHERE id=%s",
        (data["title"], data["module_id"], data["icon"], data["image"], data["sort"], data["status"], cid),
    )


def safe_delete(cid):
    """删除前检查无子分类且无商品，返回 (ok, msg)。"""
    child = query(f"SELECT COUNT(*) n FROM {CATEGORY} WHERE module_id=%s", (cid,))[0]["n"]
    if child:
        return False, "存在子分类，无法删除"
    goods = query(f"SELECT COUNT(*) n FROM {GOODS} WHERE cate_id=%s AND is_delete=0", (cid,))[0]["n"]
    if goods:
        return False, "该分类下存在商品，无法删除"
    execute(f"DELETE FROM {CATEGORY} WHERE id=%s", (cid,))
    return True, ""


def update_sort(cid, sort):
    execute(f"UPDATE {CATEGORY} SET sort=%s WHERE id=%s", (sort, cid))
