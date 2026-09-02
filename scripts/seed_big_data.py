"""批量扩充演示数据：重构分类树 + 100+ 商品(含图片) + 55 条评价 + 55 笔订单。

幂等：按标题/手机号/订单号判断存在性，重复执行不会产生重复数据。
被 scripts/init_db.py 在初始化后调用，保证 `--reset` 可复现。
"""
import json
import random
import time
from pathlib import Path

import pymysql
from pymysql.cursors import DictCursor

from seed_extra_products import make_image


DB = dict(
    host="127.0.0.1", port=3306, user="root", password="123456",
    database="hongxingshop", charset="utf8mb4", cursorclass=DictCursor,
)
rng = random.Random(20260902)

# 分类树：(id, title, parent_id)
CATEGORIES = [
    (1, "手机数码", 0), (2, "家用电器", 0), (3, "电脑办公", 0), (4, "穿戴数码", 0), (5, "数码配件", 0),
    (10, "智能手机", 1), (11, "平板电脑", 1),
    (20, "电视", 2), (21, "冰箱冷柜", 2), (22, "空调", 2), (23, "洗衣机", 2), (24, "厨房电器", 2), (25, "生活电器", 2),
    (30, "笔记本电脑", 3), (31, "台式机", 3), (32, "显示器", 3),
    (40, "智能手表", 4), (41, "智能手环", 4), (42, "无线耳机", 4), (43, "蓝牙音箱", 4),
    (50, "移动电源", 5), (51, "充电/数据线", 5), (52, "保护壳/贴膜", 5), (53, "其他配件", 5),
]

# 商品规格：(cate_id, [ (名称, 价格), ... ])
PRODUCT_SPECS = {
    10: [("小米 15", 4299), ("小米 15 Pro", 5299), ("小米 16", 4599), ("小米 16 Pro", 5599),
         ("红米 K80", 2599), ("红米 K80 Pro", 3299), ("红米 Note 14", 1399), ("红米 Note 15", 1599),
         ("小米 MIX Flip", 5999), ("小米 MIX Fold 4", 8999), ("小米 Civi 5", 2899), ("红米 Turbo 4", 1999)],
    11: [("小米平板 6 Pro", 2299), ("小米平板 7", 1899), ("小米平板 7 Pro", 2499), ("红米平板 Pro", 1599), ("小米平板 5", 1499)],
    20: [("小米电视 65 英寸", 2599), ("小米电视 85 英寸", 4999), ("小米电视大师 77 英寸", 12999),
         ("红米电视 A75", 3299), ("小米电视 ES 55", 2199), ("小米电视 S Pro 75", 4999)],
    21: [("米家冰箱 501L", 2499), ("米家冰箱 610L", 3999), ("米家冰箱 450L", 1999), ("米家冰箱三门 216L", 1299), ("米家冰箱十字 452L", 2799)],
    22: [("米家新风空调 1.5匹", 2999), ("米家空调 2匹", 3299), ("米家空调 1匹", 2299), ("米家中央空调风管机", 6999), ("米家空调 3匹立柜", 5999)],
    23: [("米家滚筒洗衣机 10kg", 1999), ("米家洗烘一体机 12kg", 3499), ("米家波轮洗衣机 8kg", 999), ("米家迷你洗衣机 3kg", 699)],
    24: [("米家电磁炉", 299), ("米家微波炉", 499), ("米家空气炸锅", 399), ("米家破壁机", 799), ("米家咖啡机", 999),
         ("米家蒸烤箱", 1599), ("米家电饼铛", 199), ("米家榨汁机", 249), ("米家消毒柜", 1299), ("米家抽油烟机", 1899)],
    25: [("米家扫地机器人 Pro", 2399), ("米家扫拖机器人 2", 1599), ("米家吸尘器", 999), ("米家洗地机", 1899),
         ("米家挂烫机", 399), ("米家电风扇", 299), ("米家取暖器", 449), ("米家加湿器 2", 199), ("米家空气净化器 5", 1599),
         ("米家智能门锁 Pro", 1699), ("米家智能台灯 2", 199), ("米家吹风机", 349)],
    30: [("红米笔记本 Pro 15", 4499), ("红米笔记本 14", 3299), ("小米笔记本 Air 13", 4999), ("小米笔记本 Pro X 14", 6999),
         ("红米游戏本 G16", 5999), ("小米笔记本 16", 5299)],
    31: [("小米迷你主机", 3299), ("红米台式机", 4599), ("小米一体机", 4999)],
    32: [("小米显示器 24 英寸", 699), ("小米显示器 27 英寸 2K", 1299), ("红米显示器 34 英寸", 1999)],
    40: [("小米手表 S4", 1099), ("小米手表 S3", 999), ("小米手表 Color 2", 899), ("红米手表 5", 499), ("小米手表 Watch 2", 1299)],
    41: [("小米手环 9", 249), ("小米手环 9 Pro", 399), ("红米手环 3", 169), ("小米手环 8 Pro", 399)],
    42: [("小米耳机 FreeBuds 5", 599), ("红米耳机 Pro 4", 399), ("小米耳机 Air 3", 299), ("红米耳机 6", 249),
         ("小米降噪耳机 4", 899), ("红米耳机 Buds 5", 199)],
    43: [("小米音箱 Sound", 699), ("小米音箱 Pro", 999), ("红米音箱 2", 199), ("小米户外音箱", 299)],
    50: [("小米移动电源 3 20000mAh", 199), ("小米移动电源 4", 249), ("红米移动电源 2", 99), ("小米移动电源 3 快充", 149), ("小米移动电源 迷你", 129)],
    51: [("小米 120W 充电器", 249), ("小米氮化镓充电器 65W", 129), ("小米数据线 6A", 39), ("小米无线充电器", 199)],
    52: [("小米手机壳 透明", 39), ("小米磁吸手机壳", 99), ("红米保护壳", 49), ("小米钢化膜", 29)],
    53: [("小米路由器 7000", 699), ("小米路由器 BE6500", 499), ("小米摄像头 2K", 199)],
}

# 各细类对应的真实图片池（/static/img 相对路径）
REAL_IMG_POOL = {
    10: [f"products/phone_{i:02d}.png" for i in range(1, 26)],
    11: ["goods/laptop1.png"],
    20: ["goods/tv.png"],
    30: ["goods/laptop1.png"],
    40: ["goods/watch.png"],
    41: ["goods/band.png"],
    42: ["goods/earbuds.png"] + [f"products/accessory_{i:02d}.png" for i in range(1, 6)],
    43: ["goods/speaker.png"],
    50: ["goods/powerbank.png", "products/accessory_13.png"],
    51: [f"products/accessory_{i:02d}.png" for i in range(6, 11)],
    52: [f"products/accessory_{i:02d}.png" for i in range(10, 13)],
    53: ["goods/router.png", "goods/speaker.png"],
}

# 需要本地生成图片的细类
GEN_IMG_CATS = {21, 22, 23, 24, 25, 31, 32}

# 已有商品标题 -> 新分类 id
TITLE_CATE = {
    "小米 14": 10, "小米智能门锁": 25, "小米空气净化器": 25, "小米电视 75": 20, "小米 13": 10,
    "红米 K70": 10, "小米平板 6": 11, "小米手环 8": 41, "小米耳机 Air2": 42, "小米移动电源 3": 50,
    "小米扫地机器人": 25, "小米电饭煲": 24, "小米电热水壶": 24, "小米空气净化器 Pro": 25,
    "小米智能台灯": 25, "小米加湿器": 25,
}

REVIEW_TEXTS = [
    "质量很好，外观好看，使用流畅。", "物流很快，包装完好，性价比高。", "客服耐心，宝贝很实用。",
    "用了一周来评价，非常满意。", "做工精致，续航给力，推荐购买。", "家人也很喜欢，好评！",
    "性价比之王，没有失望。", "这款真不错，功能齐全。", "颜值在线，使用体验好。",
    "第一次买小米产品，超出预期。", "配送及时，服务很贴心。", "用起来很顺手，值得入手。",
    "屏幕清晰，反应灵敏。", "电池耐用，充电快。", "安装简单，配件齐全。",
    "整体不错，就是颜色略单一。", "价格实惠，品质稳定。", "非常实用，家里人都喜欢。",
]

ORDER_STATUS = [1, 2, 3, 4, 5, 6, 7]
COMPANIES = ["顺丰速运", "圆通速递", "中通快递", "京东物流", "韵达快递"]


def _now():
    return int(time.time())


def _slug(name):
    return name.replace(" ", "").replace("/", "")


def _ensure_categories(cur):
    cur.execute("DELETE FROM category")
    for cid, title, parent in CATEGORIES:
        cur.execute(
            "INSERT INTO category (id,title,module_id,sort,status,add_time) VALUES (%s,%s,%s,100,1,%s)",
            (cid, title, parent, _now()),
        )


def _image_for(cate, name, idx, img_dir):
    if cate in REAL_IMG_POOL:
        pool = REAL_IMG_POOL[cate]
        return f"/static/img/{pool[idx % len(pool)]}"
    if cate in GEN_IMG_CATS:
        fname = f"misc_{idx}_{_slug(name)[:12]}.png"
        if not (img_dir / fname).exists():
            make_image(name, cate, fname)
        return f"/static/img/products/{fname}"
    return f"/static/img/products/mi_misc_{idx}.png"


def seed_products(cur, img_dir):
    created = 0
    for cate, specs in PRODUCT_SPECS.items():
        for idx, (name, price) in enumerate(specs):
            cur.execute("SELECT id FROM goods WHERE title=%s", (name,))
            if cur.fetchone():
                continue
            url = _image_for(cate, name, idx, img_dir)
            original = round(price * 1.18, 2)
            stock = rng.randint(20, 300)
            sales = rng.randint(0, 200)
            is_new = 1 if idx % 3 == 0 else 0
            is_recommend = 1 if idx % 4 == 0 else 0
            sort = 100 - idx
            content = f"<p>{name}，小米生态链好物，品质之选。</p>"
            params = json.dumps({"品牌": "小米", "型号": name}, ensure_ascii=False)
            dept = 2 if (idx % 2 == 0) else 3
            cur.execute(
                """INSERT INTO goods (title,subtitle,cate_id,goods_type,goods_img,price,original_price,stock,sales,status,
                   is_new,is_recommend,sort,content,params,add_time,update_time,is_delete,dept_id)
                   VALUES (%s,%s,%s,1,%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s,%s,0,%s)""",
                (name, "生态链严选", cate, url, price, original, stock, sales, is_new, is_recommend,
                 sort, content, params, _now(), _now(), dept),
            )
            gid = cur.lastrowid
            created += 1
            cur.execute("INSERT INTO goods_attr (goods_id,attr_name,sort) VALUES (%s,'版本',1)", (gid,))
            aid = cur.lastrowid
            cur.execute(
                "INSERT INTO goods_attr_value (attr_id,goods_id,attr_value,price_diff,image,stock,sort) VALUES (%s,%s,'标准版',0,%s,%s,1)",
                (aid, gid, url, stock),
            )
            cur.execute("INSERT INTO goods_image (goods_id,image_url,sort) VALUES (%s,%s,1)", (gid, url))
    return created


def remap_existing_goods(cur):
    """把已存在商品归类到新分类。"""
    cur.execute("SELECT id,title,cate_id FROM goods")
    rows = cur.fetchall()
    cur.execute("SELECT id,module_id FROM category")
    leaf_ids = {r["id"] for r in cur.fetchall() if r["module_id"] != 0}
    old_to_new = {1: 10, 2: 25, 3: 10, 4: 25, 5: 53, 6: 24, 7: 25}
    for row in rows:
        gid, title, cate = row["id"], row["title"], row["cate_id"]
        # 已是正确叶子分类则跳过
        if cate in leaf_ids:
            continue
        target = TITLE_CATE.get(title) or old_to_new.get(cate) or _guess_cate(title)
        if target:
            cur.execute("UPDATE goods SET cate_id=%s WHERE id=%s", (target, gid))


def _guess_cate(title):
    """按关键词推断叶子分类，兜底用。"""
    if any(k in title for k in ("手机", "MIX", "Note", "Xperia", "realme", "红米", "Civi", "Turbo", "智慧屏")):
        return 10
    if "平板" in title:
        return 11
    if "电视" in title:
        return 20
    if "冰箱" in title:
        return 21
    if "空调" in title:
        return 22
    if "洗衣" in title:
        return 23
    if any(k in title for k in ("电饭煲", "微波炉", "空气炸锅", "破壁机", "咖啡机", "蒸烤箱", "电饼铛", "榨汁机", "消毒柜", "抽油烟机", "电磁炉")):
        return 24
    if any(k in title for k in ("扫地", "吸尘器", "洗地机", "挂烫机", "风扇", "取暖", "加湿", "净化器", "门锁", "台灯", "吹风")):
        return 25
    if any(k in title for k in ("笔记本", "游戏本")):
        return 30
    if "台式机" in title or "主机" in title or "一体机" in title:
        return 31
    if "显示器" in title:
        return 32
    if "手表" in title:
        return 40
    if "手环" in title:
        return 41
    if "耳机" in title:
        return 42
    if "音箱" in title or "音响" in title:
        return 43
    if "移动电源" in title:
        return 50
    if any(k in title for k in ("充电", "数据线", "无线充")):
        return 51
    if any(k in title for k in ("手机壳", "保护壳", "贴膜", "钢化膜")):
        return 52
    return 53


def seed_users(cur):
    cur.execute("SELECT COUNT(*) AS n FROM user")
    if cur.fetchone()["n"] >= 15:
        return
    cur.execute("SELECT phone FROM user")
    existing = {r["phone"] for r in cur.fetchall()}
    count = len(existing)
    for i in range(count + 1, 16):
        phone = f"1390000{i:04d}"
        if phone in existing:
            continue
        cur.execute(
            "INSERT INTO user (phone,password,nickname,status,reg_time,last_login_time) VALUES (%s,%s,%s,1,%s,%s)",
            (phone, "e10adc3949ba59abbe56e057f20f883e", f"用户{i}", _now() - rng.randint(86400 * 5, 86400 * 200), _now()),
        )
        # 至少一条收货地址
        cur.execute(
            "INSERT INTO address (user_id,name,phone,region,detail,tag,is_default,add_time) VALUES (%s,%s,%s,%s,%s,%s,1,%s)",
            (cur.lastrowid, f"收货人{i}", phone, "广东省 深圳市 南山区", f"科技园路{i}号", "家", _now()),
        )


def seed_reviews(cur):
    cur.execute("SELECT COUNT(*) AS n FROM goods_comment")
    have = cur.fetchone()["n"]
    target = 55
    if have >= target:
        return
    cur.execute("SELECT id FROM goods WHERE is_delete=0")
    goods_ids = [r["id"] for r in cur.fetchall()]
    cur.execute("SELECT id FROM user")
    user_ids = [r["id"] for r in cur.fetchall()]
    if not goods_ids or not user_ids:
        return
    for _ in range(target - have):
        gid = rng.choice(goods_ids)
        uid = rng.choice(user_ids)
        score = rng.choice([4, 4, 5, 5, 5, 3])
        content = rng.choice(REVIEW_TEXTS)
        reply = "感谢您的支持！" if rng.random() < 0.4 else ""
        status = 1 if rng.random() < 0.95 else 0
        cur.execute(
            """INSERT INTO goods_comment (goods_id,user_id,order_id,content,score,images,reply,status,add_time)
               VALUES (%s,%s,0,%s,%s,'',%s,%s,%s)""",
            (gid, uid, content, score, reply, status, _now() - rng.randint(0, 86400 * 30)),
        )


def seed_orders(cur):
    cur.execute("SELECT COUNT(*) AS n FROM `order`")
    have = cur.fetchone()["n"]
    target = 55
    if have >= target:
        return
    cur.execute("SELECT id,title,price,stock,sales,dept_id,goods_img FROM goods WHERE is_delete=0")
    goods = cur.fetchall()
    cur.execute("SELECT id,phone FROM user")
    users = cur.fetchall()
    if not goods or not users:
        return
    seq = _now()
    for _ in range(target - have):
        u = rng.choice(users)
        uid = u["id"]
        phone = u["phone"]
        n_items = rng.randint(1, 2)
        chosen = rng.sample(goods, min(n_items, len(goods)))
        goods_amount = 0.0
        items = []
        for g in chosen:
            num = rng.randint(1, 2)
            subtotal = round(float(g["price"]) * num, 2)
            goods_amount += subtotal
            items.append((g, num, subtotal))
        freight = 0 if rng.random() < 0.5 else 10
        status = rng.choice(ORDER_STATUS)
        pay_amount = round(goods_amount + freight, 2)
        pay_type = rng.choice([1, 2]) if status != 1 else 0
        add_time = _now() - rng.randint(0, 86400 * 45)
        pay_time = add_time + 600 if status not in (1, 5) else 0
        ship_time = pay_time + 86400 if status in (3, 4) else 0
        finish_time = ship_time + 86400 * 3 if status == 4 else 0
        company = rng.choice(COMPANIES) if status in (3, 4) else ""
        shipping_no = f"SF{rng.randint(100000, 999999)}" if status in (3, 4) else ""
        # 取第一条地址快照
        cur.execute("SELECT name,phone,region,detail FROM address WHERE user_id=%s LIMIT 1", (uid,))
        addr = cur.fetchone()
        snapshot = f"{addr['name']} {addr['phone']} {addr['region']} {addr['detail']}" if addr else f"用户 {phone}"
        dept_id = chosen[0]["dept_id"]
        order_sn = f"17{seq}{rng.randint(0, 999):03d}"
        seq += 1
        cur.execute(
            """INSERT INTO `order` (order_sn,user_id,address_snapshot,goods_amount,freight,coupon_amount,pay_amount,
               pay_type,pay_time,status,shipping_company,shipping_no,ship_time,finish_time,remark,add_time,update_time,dept_id)
               VALUES (%s,%s,%s,%s,%s,0,%s,%s,%s,%s,%s,%s,%s,%s,'',%s,%s,%s)""",
            (order_sn, uid, snapshot, round(goods_amount, 2), freight, pay_amount, pay_type, pay_time, status,
             company, shipping_no, ship_time, finish_time, add_time, _now(), dept_id),
        )
        oid = cur.lastrowid
        for g, num, subtotal in items:
            cur.execute(
                """INSERT INTO order_goods (order_id,goods_id,goods_title,goods_img,goods_attr,goods_price,goods_num,subtotal)
                   VALUES (%s,%s,%s,%s,'标准版',%s,%s,%s)""",
                (oid, g["id"], g["title"], g["goods_img"], g["price"], num, subtotal),
            )
            # 已支付订单增加销量
            if status in (2, 3, 4, 6, 7):
                cur.execute("UPDATE goods SET sales=sales+%s WHERE id=%s", (num, g["id"]))
        # 订单日志
        cur.execute("INSERT INTO order_log (order_id,manager_id,action,remark,add_time) VALUES (%s,0,'create','下单',%s)", (oid, add_time))
        if status in (2, 3, 4, 6, 7):
            cur.execute("INSERT INTO order_log (order_id,manager_id,action,remark,add_time) VALUES (%s,0,'pay','支付',%s)", (oid, pay_time))
        if status in (3, 4):
            cur.execute("INSERT INTO order_log (order_id,manager_id,action,remark,add_time) VALUES (%s,0,'ship','发货',%s)", (oid, ship_time))
        if status == 6:
            cur.execute("INSERT INTO order_log (order_id,manager_id,action,remark,add_time) VALUES (%s,0,'refund','申请退款',%s)", (oid, add_time + 3600))


def run():
    img_dir = Path(__file__).resolve().parent.parent / "app" / "static" / "img" / "products"
    img_dir.mkdir(parents=True, exist_ok=True)
    conn = pymysql.connect(**DB, autocommit=True)
    cur = conn.cursor()
    _ensure_categories(cur)
    remap_existing_goods(cur)
    n_products = seed_products(cur, img_dir)
    seed_users(cur)
    seed_reviews(cur)
    seed_orders(cur)
    conn.close()
    print(f"[OK] 分类重构完成({len(CATEGORIES)})，新增商品 {n_products}，评价/订单已扩充至目标值")


if __name__ == "__main__":
    run()
