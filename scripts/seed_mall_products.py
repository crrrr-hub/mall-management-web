# -*- coding: utf-8 -*-
"""
商城前台数据填充：
1) 按 shop_project 原型的商品数据(36个)生成商品记录，挂靠已有分类；
2) 每个商品生成主图记录；
3) 重建首页轮播(focus)为三张真实 banner 图。
"""
import os
import re
import time

import pymysql

BASE = r"d:\cr\92shopsystem\app\static\img\products"
IMG = "/static/img/products/%s"

# id/文件名必须与 shop_project/js/common.js 中 PRODUCTS 一致
# (file, name, price, original, cate_id, remark)
# cate_id 见 app 数据库分类：11 Xiaomi数字旗舰 26 REDMI K 28 Note 25 Civi 27 Turbo 12 REDMI数字
# 102/100/110/106/103 耳机；88 Watch；94 REDMI手环3；85 手环10Pro；50 扫地机；172/164/170/167 配件
PRODUCTS = [
    ("phone_01.png", "Xiaomi 17 Pro Max 12GB+512GB 黑色", 6999, 7999, 11),
    ("phone_02.png", "Xiaomi 17T Pro 12GB+256GB 黑色", 4299, 4999, 11),
    ("phone_03.png", "REDMI K100 Pro Max 16GB+512GB", 5499, 5999, 26),
    ("phone_04.png", "Xiaomi 15 Ultra 12GB+256GB", 4999, 5999, 11),
    ("phone_05.png", "Xiaomi 17 Ultra 12GB+512GB", 6999, 7999, 11),
    ("phone_06.png", "REDMI Note 17 Pro 8GB+256GB", 1699, 1899, 28),
    ("phone_07.png", "Xiaomi Civi 4 Pro 12GB+512GB", 2399, 2999, 25),
    ("phone_08.png", "Redmi Note 14 5G 8GB+256GB", 1499, 1699, 28),
    ("phone_09.png", "Redmi Note 13 Pro 12GB+256GB", 1099, 1399, 28),
    ("phone_10.png", "Xiaomi 15 Pro 12GB+256GB", 4999, 5499, 11),
    ("phone_11.png", "REDMI K80 Pro 16GB+512GB", 3399, 3899, 26),
    ("phone_12.png", "Redmi K70 至尊版 12GB+512GB", 2249, 2899, 26),
    ("phone_13.png", "Redmi 14C 4GB+128GB", 789, 899, 12),
    ("phone_14.png", "REDMI K100 Pro 12GB+256GB", 3999, 4499, 26),
    ("phone_15.png", "Redmi Note 14 Pro 12GB+256GB", 1399, 1799, 28),
    ("phone_16.png", "Xiaomi 14 12GB+256GB", 3999, 4499, 11),
    ("phone_17.png", "Redmi Note 14 Pro+ 16GB+512GB", 1999, 2399, 28),
    ("phone_18.png", "Xiaomi 17 Pro Max 12GB+512GB 雪山白", 6999, 7499, 11),
    ("phone_19.png", "Xiaomi 17 Ultra 徕卡版 16GB+512GB", 7999, 8499, 11),
    ("phone_20.png", "Xiaomi 17 12GB+256GB", 5399, 5999, 11),
    ("phone_21.png", "REDMI Turbo 4 16GB+512GB", 1999, 2499, 27),
    ("phone_22.png", "REDMI Note 17 8GB+128GB", 1399, 1499, 28),
    ("accessory_01.png", "REDMI Buds 8 Pro", 399, 499, 102),
    ("accessory_02.png", "REDMI Buds 8 活力版", 119, 149, 100),
    ("accessory_03.png", "Xiaomi 开放式耳机 Pro", 699, 799, 106),
    ("accessory_04.png", "REDMI Buds 6 青春版", 139, 169, 110),
    ("accessory_05.png", "Xiaomi Buds 6 Pro", 649, 699, 103),
    ("accessory_06.png", "REDMI Watch 6", 569, 599, 88),
    ("accessory_07.png", "REDMI 手环 3", 169, 199, 94),
    ("accessory_08.png", "小米手环 10 Pro", 429, 499, 85),
    ("accessory_09.png", "米家扫拖机器人 7C", 2999, 3499, 50),
    ("accessory_10.png", "小米30W磁吸无线充", 149, 199, 172),
    ("accessory_11.png", "小米50W立式风冷无线充 Pro", 249, 299, 172),
    ("accessory_12.png", "小米6A L型Type-C快充数据线", 39, 49, 164),
    ("accessory_13.png", "Xiaomi 17 系列 透明保护壳", 29, 39, 170),
    ("accessory_14.png", "小米桌面充电站 140W", 299, 349, 167),
]

# 型号名称 -> 一句话卖点
TAG = [
    (r"Xiaomi 1[0-9] (Ultra|Pro Max)|17 Ultra|15 Ultra", "徕卡光学影像 · 骁龙旗舰平台"),
    (r"Xiaomi 1[0-9]( |$)|17T", "小尺寸手感 · 徕卡联合影像"),
    (r"K100|K80 Pro|K70", "狂暴性能 · 旗舰直屏"),
    (r"Note", "小金刚品质 · 超长续航"),
    (r"Turbo", "性能越级 · 电竞直屏"),
    (r"Civi", "潮流轻薄 · 人像旗舰"),
    (r"Redmi 14C|Redmi 14", "国民手机 · 长续航大屏"),
    (r"Buds", "沉浸声场 · 主动降噪"),
    (r"开放式", "不入耳更舒适 · 定向传音"),
    (r"Watch|手环", "腕上健康 · 全时守护"),
    (r"扫拖|扫地", "扫拖一体 · 智能路径规划"),
    (r"无线充", "随手即充 · 低温快充"),
    (r"数据线", "大电流快充 · 加固耐用"),
    (r"保护壳", "轻薄高透 · 原厂贴合"),
    (r"充电站", "桌面整理 · 多口快充"),
]
FALLBACK_TAG = "官方正品 · 极速发货"


def tag_of(title):
    for pat, tag in TAG:
        if re.search(pat, title):
            return tag
    return FALLBACK_TAG


def content_of(title, tag):
    now = time.strftime("%Y年%m月")
    return (
        f"「{title}」{tag}。\n"
        f"{now} 上市，红星商城官方自营渠道发售，全国联保，支持 7 天无理由退换。\n"
        f"本页面商品图与规格参数为教学演示数据，仅供参考，请以实物为准。"
    )


def params_of(title):
    p = {}
    m = re.search(r"(\d+GB(?:\+\d+GB|GB)?|(?:TB))", title)
    if m:
        p["内存 / 存储"] = m.group(1)
    return p


def main():
    conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456",
                           database="hongxingshop", charset="utf8mb4")
    cur = conn.cursor()
    try:
        # 1. 校验图片
        missing = [f for f, *_ in PRODUCTS if not os.path.exists(os.path.join(BASE, f))]
        if missing:
            raise SystemExit("缺失图片: " + str(missing))

        # 2. 清空旧目录数据（商品、图库、规格、评价，无外键依赖）
        for t in ("goods_attr_value", "goods_attr", "goods_image", "goods_comment", "goods"):
            cur.execute(f"TRUNCATE TABLE {t}")

        # 3. 批量写商品
        now = int(time.time())
        new_ids = []
        # 新品8件 与 推荐8件 互不重叠，保证首页三个 8 件区块不重复
        NEW_SET = {2, 5, 19, 20, 25, 26, 31, 36}
        REC_SET = {1, 3, 6, 11, 23, 28, 30, 33}
        for i, (fname, title, price, original, cate) in enumerate(PRODUCTS, start=1):
            is_new = 1 if i in NEW_SET else 0
            is_rec = 1 if i in REC_SET else 0
            sales = 1200 + i * 233 if i <= 12 else 300 + (i - 12) * 97
            tag = tag_of(title)
            img = IMG % fname
            cur.execute(
                "INSERT INTO goods (title, subtitle, cate_id, goods_img, price, original_price, "
                "stock, sales, status, is_new, is_recommend, sort, content, params, add_time, "
                "update_time, is_delete, dept_id) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s,%s,0,1)",
                (title, tag, cate, img, price, original, 30 + (i * 17) % 200, sales,
                 is_new, is_rec, i, content_of(title, tag), "{}", now, now),
            )
            new_ids.append(cur.lastrowid)
            # 主图即图库首图
            cur.execute("INSERT INTO goods_image (goods_id, image_url, sort) VALUES (%s,%s,0)",
                        (cur.lastrowid, img))

        # 4. 重建首页轮播
        cur.execute("TRUNCATE TABLE focus")
        focuses = [
            ("小米 17 系列 · 新品首发", "/static/img/banners/banner1.png",
             "/mall/list?sort=new", 1),
            ("轻装上阵 · 智能新品上市", "/static/img/banners/banner2.png",
             "/mall/list?sort=new", 2),
            ("米家扫拖机器人 · 焕新上市", "/static/img/banners/banner3.png",
             "/mall/list?kw=%E6%89%AB%E6%8B%96%E6%9C%BA%E5%99%A8%E4%BA%BA", 3),
        ]
        for i, (title, img, link, sort) in enumerate(focuses, start=1):
            cur.execute(
                "INSERT INTO focus (title, focus_type, focus_img, link, sort, status, add_time) "
                "VALUES (%s,1,%s,%s,%s,1,%s)",
                (title, img, link, sort * 10, now),
            )

        conn.commit()
        print(f"OK 商品 {len(new_ids)} 个(id {new_ids[0]}~{new_ids[-1]})，焦点图 3 张")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
