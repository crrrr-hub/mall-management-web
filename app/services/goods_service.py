"""商品管理服务：商品 + 分类 + 规格分组 + 图库。"""
import json
import time

from app.core.db import execute, get_one, query, transaction
from app.models.tables import CATEGORY, GOODS, GOODS_ATTR, GOODS_ATTR_VALUE, GOODS_IMAGE
from app.utils.pagination import normalize_page_limit


def category_options():
    rows = query(f"SELECT id,title,module_id FROM {CATEGORY} ORDER BY sort,id")
    roots = [r for r in rows if not r["module_id"]]
    result = []
    for root in roots:
        root["path"] = root["title"]
        result.append({"id": root["id"], "title": root["title"], "path": root["title"]})
        for r in rows:
            if r["module_id"] == root["id"]:
                result.append({
                    "id": r["id"],
                    "title": r["title"],
                    "path": f"{root['title']} / {r['title']}",
                })
    return result


def category_tree():
    """分类树：一级 -> 二级，含完整路径。"""
    rows = query(f"SELECT id,title,module_id FROM {CATEGORY} ORDER BY sort,id")
    roots = [r for r in rows if not r["module_id"]]
    children_map = {}
    for r in rows:
        if r["module_id"]:
            children_map.setdefault(r["module_id"], []).append(r)
    tree = []
    for root in roots:
        root["path"] = root["title"]
        root["children"] = []
        for child in children_map.get(root["id"], []):
            child["path"] = f"{root['title']} / {child['title']}"
            root["children"].append(child)
        tree.append(root)
    return tree


def category_path_map():
    """返回 {cate_id: 完整路径}。"""
    result = {}
    for root in category_tree():
        result[root["id"]] = root["path"]
        for child in root["children"]:
            result[child["id"]] = child["path"]
    return result


def _category_self_and_children(cate_id):
    """返回分类自身及其直接子分类 id（两级分类）。"""
    ids = [int(cate_id)]
    children = query(f"SELECT id FROM {CATEGORY} WHERE module_id=%s", (cate_id,))
    ids += [c["id"] for c in children]
    return ids


def list_goods(page, limit, keyword="", cate_id=0, status="", scope_clause=""):
    page, limit = normalize_page_limit(page, limit)
    where = ["goods.is_delete=0"]
    args = []
    if keyword:
        where.append("(goods.title LIKE %s OR goods.subtitle LIKE %s)")
        args += [f"%{keyword}%", f"%{keyword}%"]
    if cate_id:
        ids = _category_self_and_children(cate_id)
        placeholders = ", ".join(["%s"] * len(ids))
        where.append(f"goods.cate_id IN ({placeholders})")
        args += ids
    if status != "":
        where.append("goods.status=%s")
        args.append(int(status))
    where_sql = " AND ".join(where) + scope_clause
    total = query(f"SELECT COUNT(*) n FROM {GOODS} WHERE {where_sql}", tuple(args))[0]["n"]
    rows = query(
        f"""SELECT goods.*, c.title AS cate_title FROM {GOODS}
            LEFT JOIN {CATEGORY} c ON c.id = goods.cate_id
            WHERE {where_sql} ORDER BY goods.sort, goods.id DESC
            LIMIT %s OFFSET %s""",
        tuple(args) + (limit, (page - 1) * limit),
    )
    return rows, total, page, limit


def get_goods(goods_id):
    goods = get_one(f"SELECT * FROM {GOODS} WHERE id=%s", (goods_id,))
    if not goods:
        return None
    goods["attrs"] = query(
        f"SELECT * FROM {GOODS_ATTR} WHERE goods_id=%s ORDER BY sort,id", (goods_id,)
    )
    for attr in goods["attrs"]:
        attr["values"] = query(
            f"SELECT * FROM {GOODS_ATTR_VALUE} WHERE attr_id=%s ORDER BY sort,id",
            (attr["id"],),
        )
    goods["images"] = query(
        f"SELECT * FROM {GOODS_IMAGE} WHERE goods_id=%s ORDER BY sort,id", (goods_id,)
    )
    goods["params_json"] = goods.get("params") or "{}"
    return goods


def parse_attrs(attrs_json):
    """解析规格分组 JSON -> list[dict]。"""
    if not attrs_json:
        return []
    try:
        data = json.loads(attrs_json)
    except (ValueError, TypeError):
        return []
    if not isinstance(data, list):
        return []
    result = []
    for group in data:
        name = (group.get("attr_name") or "").strip()
        if not name:
            continue
        values = []
        for v in group.get("values", []):
            val = (v.get("value") or "").strip()
            if not val:
                continue
            values.append(
                {
                    "value": val,
                    "price_diff": float(v.get("price_diff") or 0),
                    "image": (v.get("image") or "").strip(),
                    "stock": int(v.get("stock") or 0),
                }
            )
        result.append({"attr_name": name, "values": values})
    return result


def parse_images(images_json):
    if not images_json:
        return []
    if isinstance(images_json, str):
        try:
            data = json.loads(images_json)
        except (ValueError, TypeError):
            data = []
    else:
        data = images_json
    return [u.strip() for u in data if u and u.strip()]


def save_goods(data, attrs, images, goods_id=None):
    """事务保存商品基础 + 规格 + 图库。"""
    now = int(time.time())
    with transaction() as conn:
        cur = conn.cursor()
        if data.get("cate_id"):
            cur.execute(
                "SELECT id FROM category WHERE id=%s", (data["cate_id"],)
            )
        if goods_id:
            cur.execute(
                f"""UPDATE {GOODS} SET title=%s,subtitle=%s,cate_id=%s,goods_type=%s,goods_img=%s,
                    price=%s,original_price=%s,stock=%s,sort=%s,status=%s,is_new=%s,is_recommend=%s,
                    content=%s,params=%s,update_time=%s WHERE id=%s""",
                (
                    data["title"], data["subtitle"], data["cate_id"], data["goods_type"], data["goods_img"],
                    data["price"], data["original_price"], data["stock"], data["sort"], data["status"],
                    data["is_new"], data["is_recommend"], data["content"], data["params"], now, goods_id,
                ),
            )
            gid = goods_id
            cur.execute("DELETE FROM goods_attr WHERE goods_id=%s", (gid,))
            cur.execute("DELETE FROM goods_image WHERE goods_id=%s", (gid,))
        else:
            cur.execute(
                f"""INSERT INTO {GOODS}
                    (title,subtitle,cate_id,goods_type,goods_img,price,original_price,stock,sales,status,
                     is_new,is_recommend,sort,content,params,add_time,update_time,is_delete,dept_id)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,0,%s,%s,%s,%s,%s,%s,%s,%s,0,%s)""",
                (
                    data["title"], data["subtitle"], data["cate_id"], data["goods_type"], data["goods_img"],
                    data["price"], data["original_price"], data["stock"], data["status"],
                    data["is_new"], data["is_recommend"], data["sort"], data["content"], data["params"],
                    now, now, data["dept_id"],
                ),
            )
            gid = cur.lastrowid

        # 规格分组
        for si, group in enumerate(attrs):
            cur.execute(
                "INSERT INTO goods_attr (goods_id, attr_name, sort) VALUES (%s,%s,%s)",
                (gid, group["attr_name"], si + 1),
            )
            attr_id = cur.lastrowid
            for vi, v in enumerate(group["values"]):
                cur.execute(
                    """INSERT INTO goods_attr_value
                       (attr_id, goods_id, attr_value, price_diff, image, stock, sort)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (attr_id, gid, v["value"], v["price_diff"], v["image"], v["stock"], vi + 1),
                )
        # 图库
        for ii, img in enumerate(images):
            cur.execute(
                "INSERT INTO goods_image (goods_id, image_url, sort) VALUES (%s,%s,%s)",
                (gid, img, ii + 1),
            )
    return gid


def toggle_status(goods_id):
    row = get_one(f"SELECT status FROM {GOODS} WHERE id=%s", (goods_id,))
    if row:
        execute(
            f"UPDATE {GOODS} SET status=%s WHERE id=%s",
            (0 if row["status"] else 1, goods_id),
        )


def soft_delete(goods_id):
    execute(f"UPDATE {GOODS} SET is_delete=1 WHERE id=%s", (goods_id,))


def adjust_stock(goods_id, delta):
    """库存调整（可正可负，结果不得为负）。返回是否成功。"""
    row = get_one(f"SELECT stock FROM {GOODS} WHERE id=%s", (goods_id,))
    if not row:
        return False, "商品不存在"
    new_stock = int(row["stock"]) + int(delta)
    if new_stock < 0:
        return False, "库存不能为负数"
    execute(f"UPDATE {GOODS} SET stock=%s WHERE id=%s", (new_stock, goods_id))
    return True, ""


def get_stock_warning_list():
    return query(f"SELECT id,title,stock FROM {GOODS} WHERE is_delete=0 AND stock < 10")
