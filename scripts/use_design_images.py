"""将商品/轮播图切换到 92.商城 设计资源中的真实图片。

对无对应设计图的部分商品（智能门锁、空气净化器等）仍使用本地生成的店铺图，
其余商品（手机/平板/电视/手环/耳机/移动电源）使用真实产品图。
幂等，可重复执行。
"""
from pathlib import Path

import pymysql

from seed_extra_products import IMG_DIR, make_image


DB = dict(host="127.0.0.1", port=3306, user="root", password="123456", database="hongxingshop", charset="utf8mb4")

# 商品标题 -> 图片路径（/static/img 下）
TITLE_IMG = {
    "小米 14": "products/phone_01.png",
    "小米智能门锁": "products/mi_doorlock.png",
    "小米空气净化器": "products/mi_purifier.png",
    "小米电视 75": "goods/tv.png",
    "小米 13": "products/phone_03.png",
    "红米 K70": "products/phone_02.png",
    "小米平板 6": "goods/laptop1.png",
    "小米手环 8": "goods/band.png",
    "小米耳机 Air2": "goods/earbuds.png",
    "小米移动电源 3": "goods/powerbank.png",
    "小米扫地机器人": "products/mi_vacuum.png",
    "小米电饭煲": "products/mi_cooker.png",
    "小米电热水壶": "products/mi_kettle.png",
    "小米空气净化器 Pro": "products/mi_airpurifier.png",
    "小米智能台灯": "products/mi_lamp.png",
    "小米加湿器": "products/mi_humidifier.png",
}


def _ensure_generated():
    # 仅两张需要额外生成的（原库存商品无对应设计图）
    for title, cate, fname in [
        ("小米智能门锁", 4, "mi_doorlock.png"),
        ("小米空气净化器", 4, "mi_purifier.png"),
    ]:
        if not (IMG_DIR / fname).exists():
            make_image(title, cate, fname)


def run():
    _ensure_generated()
    conn = pymysql.connect(**DB, autocommit=True)
    cur = conn.cursor()
    for title, rel in TITLE_IMG.items():
        url = f"/static/img/{rel}"
        cur.execute("SELECT id FROM goods WHERE title=%s", (title,))
        rows = cur.fetchall()
        if not rows:
            continue
        for (gid,) in rows:
            cur.execute("UPDATE goods SET goods_img=%s WHERE id=%s", (url, gid))
            cur.execute("UPDATE goods_image SET image_url=%s WHERE goods_id=%s", (url, gid))
            cur.execute("UPDATE goods_attr_value SET image=%s WHERE goods_id=%s", (url, gid))

    # 轮播图使用真实横幅
    banners = {
        1: "/static/img/banners/banner1.png",
        2: "/static/img/banners/banner2.png",
    }
    for fid, url in banners.items():
        cur.execute("UPDATE focus SET focus_img=%s WHERE id=%s", (url, fid))
    cur.execute("SELECT id FROM focus WHERE id=3")
    if not cur.fetchone():
        import time

        cur.execute(
            "INSERT INTO focus (title,focus_type,focus_img,link,sort,status,add_time) VALUES (%s,1,%s,'#',80,1,%s)",
            ("大促专场", "/static/img/banners/banner3.png", int(time.time())),
        )
    conn.close()
    print("[OK] 商品与轮播图已切换为 92.商城 设计图片")


if __name__ == "__main__":
    run()
