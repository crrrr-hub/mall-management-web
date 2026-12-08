"""前台商城数据服务（只读，页面 SSR 使用）。"""
import json

from app.core.db import get_one, query
from app.models.tables import (
    CATEGORY,
    FOCUS,
    GOODS,
    GOODS_ATTR,
    GOODS_ATTR_VALUE,
    GOODS_COMMENT,
    GOODS_IMAGE,
    USER,
)
from app.utils.pagination import mask_mobile, normalize_page_limit


def top_categories():
    """所有启用的顶级分类（导航用）。"""
    return query(
        f"SELECT id,title,icon,sort FROM {CATEGORY} WHERE module_id=0 AND status=1 ORDER BY sort,id"
    )


def sub_map():
    """module_id -> [二级分类]，供导航下拉。"""
    rows = query(
        f"SELECT id,title,module_id,icon FROM {CATEGORY} WHERE module_id>0 AND status=1 ORDER BY sort,id"
    )
    subs = {}
    for r in rows:
        subs.setdefault(r["module_id"], []).append(r)
    return subs


def banners():
    """首页轮播。"""
    rows = query(
        f"SELECT id,title,focus_img,link FROM {FOCUS} WHERE status=1 ORDER BY sort,id"
    )
    for b in rows:
        link = (b.get("link") or "").strip()
        if not link or not (link.startswith("/mall") or link.startswith("http")):
            b["link"] = "/mall/list"
    return rows


def home_goods():
    """首页三组商品：新品 / 推荐 / 热销（彼此不重复）。"""
    where = f"{GOODS}.is_delete=0 AND {GOODS}.status=1 AND {GOODS}.stock>0"
    base = f"SELECT {GOODS}.id,{GOODS}.title,{GOODS}.subtitle,{GOODS}.goods_img," \
           f"{GOODS}.price,{GOODS}.original_price,{GOODS}.sales,{GOODS}.is_new " \
           f"FROM {GOODS} WHERE "
    news = query(base + f"{where} AND {GOODS}.is_new=1 ORDER BY {GOODS}.id DESC LIMIT 8")
    recommends = query(
        base + f"{where} AND {GOODS}.is_recommend=1 AND {GOODS}.is_new=0 "
        f"ORDER BY {GOODS}.sales DESC LIMIT 8"
    )
    hots = query(
        base + f"{where} AND {GOODS}.is_recommend=0 AND {GOODS}.is_new=0 "
        f"ORDER BY {GOODS}.sales DESC LIMIT 8"
    )
    return {"news": news, "recommends": recommends, "hots": hots}


def _resolve_cate_ids(cate_id):
    """分类 id -> 自身及全部子分类 id 列表（兼容一级/二级挂商品）。"""
    cate_id = int(cate_id or 0)
    if cate_id <= 0:
        return []
    parent = get_one(f"SELECT id,module_id,title FROM {CATEGORY} WHERE id=%s", (cate_id,))
    if not parent:
        return []
    if int(parent["module_id"]) == 0:
        # 顶级分类：包含全部直接子分类
        subs = query(f"SELECT id FROM {CATEGORY} WHERE module_id=%s", (cate_id,))
        return [cate_id] + [s["id"] for s in subs]
    return [cate_id]


def goods_list(cate_id, kw, sort, page, limit):
    """商品列表：分类 / 关键词 / 排序，返回 (rows,total,page,limit,total_pages)。"""
    page, limit = normalize_page_limit(page, limit)
    where = [f"{GOODS}.is_delete=0", f"{GOODS}.status=1"]
    args = []
    cate_ids = _resolve_cate_ids(cate_id)
    if cate_ids:
        where.append(f"{GOODS}.cate_id IN ({','.join(['%s'] * len(cate_ids))})")
        args += cate_ids
    if kw:
        where.append(f"({GOODS}.title LIKE %s OR {GOODS}.subtitle LIKE %s)")
        like = f"%{kw}%"
        args += [like, like]
    where_sql = " AND ".join(where)
    order_sql = {
        "price_asc": f"{GOODS}.price ASC",
        "price_desc": f"{GOODS}.price DESC",
        "sales": f"{GOODS}.sales DESC",
        "new": f"{GOODS}.id DESC",
        "default": f"{GOODS}.sort ASC, {GOODS}.id DESC",
    }.get(sort, f"{GOODS}.sort ASC, {GOODS}.id DESC")
    total = query(
        f"SELECT COUNT(*) n FROM {GOODS} WHERE {where_sql}", tuple(args)
    )[0]["n"]
    rows = query(
        f"SELECT id,title,subtitle,goods_img,price,original_price,sales,is_new,stock "
        f"FROM {GOODS} WHERE {where_sql} ORDER BY {order_sql} LIMIT %s OFFSET %s",
        tuple(args) + (limit, (page - 1) * limit),
    )
    total_pages = max(1, (total + limit - 1) // limit)
    return rows, total, page, limit, total_pages


def get_current_cate(cate_id):
    """列表页当前分类信息（含同级分类）。"""
    cate_id = int(cate_id or 0)
    if cate_id <= 0:
        return None
    row = get_one(f"SELECT * FROM {CATEGORY} WHERE id=%s AND status=1", (cate_id,))
    if not row:
        return None
    if int(row["module_id"]) == 0:
        siblings = query(
            f"SELECT id,title FROM {CATEGORY} WHERE module_id=%s AND status=1 ORDER BY sort,id",
            (cate_id,),
        )
    else:
        siblings = query(
            f"SELECT id,title FROM {CATEGORY} WHERE module_id=%s AND status=1 ORDER BY sort,id",
            (row["module_id"],),
        )
        parent = get_one(
            f"SELECT id,title FROM {CATEGORY} WHERE id=%s", (row["module_id"],)
        )
        row["parent"] = parent or {"id": 0, "title": "全部商品"}
    row["siblings"] = siblings
    return row


def goods_detail(goods_id):
    """商品详情聚合：基础 + 图库 + 规格 + 参数。"""
    goods = get_one(
        f"SELECT * FROM {GOODS} WHERE id=%s AND is_delete=0 AND status=1", (goods_id,)
    )
    if not goods:
        return None
    # 图库
    images = query(
        f"SELECT id,image_url FROM {GOODS_IMAGE} WHERE goods_id=%s ORDER BY sort,id",
        (goods_id,),
    )
    goods["images"] = images
    # 规格
    attrs = query(
        f"SELECT id,attr_name FROM {GOODS_ATTR} WHERE goods_id=%s ORDER BY sort,id",
        (goods_id,),
    )
    for a in attrs:
        a["values"] = query(
            f"SELECT id,attr_value,price_diff,image FROM {GOODS_ATTR_VALUE} "
            f"WHERE attr_id=%s ORDER BY sort,id",
            (a["id"],),
        )
    goods["attrs"] = attrs
    # 参数表（params 为 JSON 字符串）
    params = []
    try:
        p = json.loads(goods.get("params") or "{}")
        if isinstance(p, dict):
            params = [{"key": k, "value": v} for k, v in p.items()]
    except Exception:
        params = []
    goods["param_items"] = params
    # 图文详情（支持 HTML 原样输出或纯文本转行）
    content = goods.get("content") or ""
    content = content.strip()
    if content.startswith("<"):
        goods["content_html"] = content
    else:
        goods["content_html"] = "".join(
            f"<p>{line.strip()}</p>" for line in content.splitlines() if line.strip()
        )
    # 评价统计
    stat = query(
        f"SELECT COUNT(*) n, COALESCE(ROUND(AVG(score),1),0) avg FROM {GOODS_COMMENT} "
        f"WHERE goods_id=%s AND status=1",
        (goods_id,),
    )[0]
    goods["comment_count"] = stat["n"]
    goods["comment_avg"] = float(stat["avg"] or 0)
    return goods


def goods_comments(goods_id, page=1, limit=6):
    """已通过评价（分页）。"""
    page, limit = normalize_page_limit(page, limit)
    total = query(
        f"SELECT COUNT(*) n FROM {GOODS_COMMENT} WHERE goods_id=%s AND status=1",
        (goods_id,),
    )[0]["n"]
    rows = query(
        f"SELECT c.*, u.nickname, u.phone, u.avatar FROM {GOODS_COMMENT} c "
        f"LEFT JOIN {USER} u ON u.id=c.user_id "
        f"WHERE c.goods_id=%s AND c.status=1 ORDER BY c.id DESC LIMIT %s OFFSET %s",
        (goods_id, limit, (page - 1) * limit),
    )
    for r in rows:
        r["nickname"] = r.get("nickname") or "匿名用户"
        r["phone_masked"] = mask_mobile(r.get("phone"))
        r["score"] = int(r.get("score") or 5)
    return rows, total, page, limit


def related_goods(goods_id, cate_id, limit=8):
    return query(
        f"SELECT id,title,goods_img,price,original_price,sales FROM {GOODS} "
        f"WHERE id<>%s AND cate_id=%s AND is_delete=0 AND status=1 "
        f"ORDER BY sales DESC LIMIT %s",
        (goods_id, cate_id, limit),
    )
