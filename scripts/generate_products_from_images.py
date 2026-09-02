"""根据已搬入项目的 92.商城 产品图批量生成对应商品（越多越好）。

- 为每一张尚未被商品使用的产品图（products/phone_*.png、accessory_*.png、
  goods/*.png）生成一件商品，保证每件商品都有对应图片。
- 清理：商品 goods_img 为空或文件不存在者，置为删除。
- 幂等：按标题判断存在性，可重复执行。
"""
import json
import random
import time
from pathlib import Path

import pymysql
from pymysql.cursors import DictCursor

DB = dict(host="127.0.0.1", port=3306, user="root", password="123456",
          database="hongxingshop", charset="utf8mb4", cursorclass=DictCursor)
rng = random.Random(20260903)
IMG_ROOT = Path(r"D:\cr\92shopsystem\app\static\img")

# 手机型号名（对应 products/phone_01..25）
PHONE_NAMES = [
    "小米 15 Ultra", "小米 15", "小米 15 Pro", "小米 14 Ultra", "小米 14 Pro", "小米 14",
    "小米 13 Ultra", "小米 13 Pro", "小米 13", "小米 12S Ultra", "小米 12S", "小米 12",
    "红米 K80", "红米 K70 Pro", "红米 K60", "红米 Note 14 Pro", "红米 Note 13", "红米 Note 12",
    "红米 Turbo 3", "小米 Civi 4", "小米 MIX 4", "小米 MIX Fold 3", "小米 MIX Fold 2", "红米 K50", "红米 12C",
]


def _specs():
    specs = []
    for i in range(1, 26):
        idx = f"{i:02d}"
        specs.append({
            "rel": f"products/phone_{idx}.png",
            "name": PHONE_NAMES[i - 1],
            "cate": 10,
            "price": round(1299 + (i - 1) * 320, 2),
            "sub": "5G 旗舰智能手机",
        })
    # accessory_01..14 按类型归类
    acc = [
        (1, 42, "真无线耳机"), (2, 42, "真无线耳机"), (3, 42, "真无线耳机"), (4, 42, "真无线耳机"), (5, 42, "真无线耳机"),
        (6, 51, "快充套装"), (7, 51, "快充套装"), (8, 51, "快充套装"), (9, 51, "快充套装"), (10, 51, "快充套装"),
        (11, 52, "保护壳"), (12, 52, "保护壳"), (13, 50, "移动电源"), (14, 50, "移动电源"),
    ]
    for i, cate, thing in acc:
        specs.append({
            "rel": f"products/accessory_{i:02d}.png",
            "name": f"小米 {thing} {i:02d}",
            "cate": cate,
            "price": round(99 + i * 40, 2),
            "sub": "原厂配件，品质保障",
        })
    # goods/ 明细图
    goods_specs = [
        ("goods/phone1.png", "小米 MIX 折叠屏", 10, 7999, "折叠旗舰"),
        ("goods/phone2.png", "小米 Note 手机", 10, 2099, "均衡之选"),
        ("goods/phone3.png", "索尼 Xperia 手机", 10, 4999, "影像旗舰"),
        ("goods/phone4.png", "realme 真我手机", 10, 2499, "性能轻薄"),
        ("goods/router.png", "小米路由器 AX7000", 53, 699, "万兆路由"),
        ("goods/speaker.png", "小米智能音箱 Pro", 43, 599, "智能声控"),
        ("goods/watch.png", "小米手表 S4 Pro", 40, 1299, "全天候健康"),
    ]
    for rel, name, cate, price, sub in goods_specs:
        specs.append({"rel": rel, "name": name, "cate": cate, "price": float(price), "sub": sub})
    return specs


def _file_exists(rel):
    return (IMG_ROOT / rel).exists()


def run():
    conn = pymysql.connect(**DB, autocommit=True)
    cur = conn.cursor()
    now = int(time.time())

    cur.execute("SELECT DISTINCT goods_img FROM goods WHERE is_delete=0")
    existing = {r["goods_img"] for r in cur.fetchall()}

    created = 0
    added_titles = set()
    for spec in _specs():
        url = f"/static/img/{spec['rel']}"
        if url in existing or not _file_exists(spec["rel"]):
            continue
        name = spec["name"]
        # 处理重名：若商品表已存在同名，追加后缀直到唯一
        suffix_idx = 1
        while True:
            cur.execute("SELECT id FROM goods WHERE title=%s", (name,))
            if not cur.fetchone() and name not in added_titles:
                break
            suffix_idx += 1
            name = f"{spec['name']} {int(suffix_idx - 1):02d} 号" if suffix_idx > 2 else f"{spec['name']} SE"
        added_titles.add(name)
        stock = rng.randint(30, 200)
        sales = rng.randint(0, 120)
        original = round(spec["price"] * 1.2, 2)
        content = f"<p>{name}，{spec['sub']}，匠心之选。</p>"
        params = json.dumps({"品牌": "小米", "型号": name}, ensure_ascii=False)
        dept = 2 if created % 2 == 0 else 3
        cur.execute(
            """INSERT INTO goods (title,subtitle,cate_id,goods_type,goods_img,price,original_price,stock,sales,status,
               is_new,is_recommend,sort,content,params,add_time,update_time,is_delete,dept_id)
               VALUES (%s,%s,%s,1,%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s,%s,0,%s)""",
            (name, spec["sub"], spec["cate"], url, spec["price"], original, stock, sales,
             1 if created % 3 == 0 else 0, 1 if created % 5 == 0 else 0, 100 - (created % 50),
             content, params, now, now, dept),
        )
        gid = cur.lastrowid
        cur.execute("INSERT INTO goods_attr (goods_id,attr_name,sort) VALUES (%s,'版本',1)", (gid,))
        aid = cur.lastrowid
        cur.execute(
            "INSERT INTO goods_attr_value (attr_id,goods_id,attr_value,price_diff,image,stock,sort) VALUES (%s,%s,'标准版',0,%s,%s,1)",
            (aid, gid, url, stock),
        )
        cur.execute("INSERT INTO goods_image (goods_id,image_url,sort) VALUES (%s,%s,1)", (gid, url))
        existing.add(url)
        created += 1

    # 清理无图/坏图商品（软删除）
    cleaned = 0
    cur.execute("SELECT id,title,goods_img FROM goods WHERE is_delete=0")
    for r in cur.fetchall():
        img = r["goods_img"]
        bad = (not img) or (not _file_exists(img.split("/static/img/", 1)[-1]))
        if bad:
            cur.execute("UPDATE goods SET is_delete=1 WHERE id=%s", (r["id"],))
            cleaned += 1

    conn.close()
    print(f"[OK] 依据产品图新增商品 {created} 件；清理无图商品 {cleaned} 件")


if __name__ == "__main__":
    run()
