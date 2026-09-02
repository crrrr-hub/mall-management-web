"""批量写入更多商品并生成对应图片。

生成商品主图（Pillow 渐变产品卡）到 app/static/img/products/，
并 upsert 分类 / 商品 / 规格（一个规格值）/ 图库。可重复执行（幂等）。

    python scripts/seed_extra_products.py
"""
import time
from pathlib import Path

import pymysql
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "app" / "static" / "img" / "products"
IMG_DIR.mkdir(parents=True, exist_ok=True)

DB = dict(host="127.0.0.1", port=3306, user="root", password="123456", database="hongxingshop", charset="utf8mb4")

# 新分类（父分类：1 手机数码 / 2 家用电器）
CATEGORIES = [
    (5, "小米配件", 1),
    (6, "厨房电器", 2),
    (7, "生活小电", 2),
]

# 商品列表（title, subtitle, cate_id, price, original, stock, sales, is_new, is_recommend, sort, dept_id, img, params, desc）
PRODUCTS = [
    ("小米 13", "徕卡影像旗舰", 3, 3999, 4399, 120, 45, 1, 1, 100, 2, "mi13.png", {"品牌": "小米", "屏幕": "6.36 英寸"}, "小米 13，轻巧旗舰，徕卡影像。"),
    ("红米 K70", "性能旗舰 2K 屏", 3, 2499, 2799, 200, 90, 1, 0, 98, 2, "redmi_k70.png", {"品牌": "红米", "处理器": "骁龙 8 Gen2"}, "红米 K70，旗舰性能，超值之选。"),
    ("小米平板 6", "学习办公平板", 3, 1899, 2199, 80, 30, 1, 0, 96, 2, "mi_pad6.png", {"品牌": "小米", "屏幕": "11 英寸"}, "小米平板 6，高效学习办公。"),
    ("小米手环 8", "全天候健康监测", 5, 249, 299, 300, 200, 1, 1, 94, 2, "mi_band8.png", {"品牌": "小米", "续航": "16 天"}, "小米手环 8，轻巧百搭。"),
    ("小米耳机 Air2", "主动降噪", 5, 199, 299, 350, 150, 0, 0, 92, 2, "mi_earphone.png", {"品牌": "小米", "类型": "真无线"}, "小米真无线耳机 Air2。"),
    ("小米移动电源 3", "10000mAh 快充", 5, 129, 169, 400, 320, 0, 0, 90, 3, "mi_powerbank.png", {"品牌": "小米", "容量": "10000mAh"}, "小米移动电源 3，出行续航无忧。"),
    ("小米扫地机器人", "激光导航 扫拖一体", 4, 1999, 2499, 60, 20, 1, 1, 88, 3, "mi_vacuum.png", {"品牌": "小米", "功能": "扫拖一体"}, "小米扫地机器人，解放双手。"),
    ("小米电饭煲", "IH 电磁加热", 6, 299, 399, 150, 60, 0, 0, 86, 3, "mi_cooker.png", {"品牌": "小米", "容量": "3L"}, "小米 IH 电饭煲，粒粒饱满。"),
    ("小米电热水壶", "快速沸腾 恒温", 6, 129, 169, 250, 180, 0, 0, 84, 3, "mi_kettle.png", {"品牌": "小米", "容量": "1.5L"}, "小米电热水壶，一键保温。"),
    ("小米空气净化器 Pro", "除醛除菌 Pro", 4, 1499, 1899, 70, 15, 1, 0, 82, 3, "mi_airpurifier.png", {"品牌": "小米", "适用": "60㎡"}, "小米空气净化器 Pro。"),
    ("小米智能台灯", "无频闪 护眼", 7, 169, 199, 200, 90, 0, 0, 80, 2, "mi_lamp.png", {"品牌": "小米", "色温": "2700-6500K"}, "小米智能台灯，书桌良伴。"),
    ("小米加湿器", "大雾量 静音", 7, 149, 199, 180, 70, 0, 0, 78, 3, "mi_humidifier.png", {"品牌": "小米", "容量": "4.5L"}, "小米加湿器，滋润空气。"),
]


# 每类颜色（用于产品图背景）
CATEGORY_COLORS = {
    3: (255, 105, 0),
    5: (64, 158, 255),
    4: (7, 193, 96),
    6: (255, 184, 0),
    7: (155, 120, 255),
}


def _font(size):
    for path in ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/msyh.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def make_image(title, cate_id, filename):
    """生成一张 600x600 的产品卡图。"""
    w, h = 600, 600
    base = CATEGORY_COLORS.get(cate_id, (255, 105, 0))
    # 垂直渐变
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        ratio = y / h
        color = tuple(int(base[i] * (1 - ratio * 0.35)) for i in range(3))
        draw.line((0, y, w, y), fill=color)
    # 中心产品主体卡片
    ox, oy, ow, oh = w // 2 - 130, h // 2 - 150, 260, 300
    draw.rounded_rectangle((ox, oy, ox + ow, oy + oh), radius=24, fill=(255, 255, 255))
    accent = tuple(min(255, base[i] + 40) for i in range(3))
    draw.rounded_rectangle((ox + 30, oy + 30, ox + ow - 30, oy + 130), radius=18, fill=accent)
    draw.ellipse((ox + 80, oy + 50, ox + ow - 80, oy + 110), fill=(255, 255, 255))
    # 标题 / 副标题
    title_font = _font(30)
    sub_font = _font(20)
    draw.text((20, 18), "XIAOMI STORE", font=_font(16), fill=(255, 255, 255))
    # 标题居中底部
    tw = draw.textlength(title, font=title_font)
    draw.text(((w - tw) / 2, h - 92), title, font=title_font, fill=(40, 40, 40))
    caption = "了解更多 >"
    cw = draw.textlength(caption, font=sub_font)
    draw.text(((w - cw) / 2, h - 50), caption, font=sub_font, fill=(120, 120, 120))
    img.save(IMG_DIR / filename, "PNG")


def run():
    gen_images = True
    if gen_images:
        for p in PRODUCTS:
            make_image(p[0], p[2], p[11])

    conn = pymysql.connect(**DB, autocommit=True)
    cur = conn.cursor()
    now = int(time.time())

    # 分类
    for cid, title, module_id in CATEGORIES:
        cur.execute("SELECT id FROM category WHERE id=%s", (cid,))
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO category (id,title,module_id,sort,status,add_time) VALUES (%s,%s,%s,100,1,%s)",
                (cid, title, module_id, now),
            )

    for title, subtitle, cate_id, price, original, stock, sales, is_new, is_recommend, sort, dept_id, img, params, content in PRODUCTS:
        cur.execute("SELECT id FROM goods WHERE title=%s", (title,))
        row = cur.fetchone()
        url = f"/static/img/products/{img}"
        import json as _json

        params_json = _json.dumps(params, ensure_ascii=False)
        if row:
            gid = row[0]
            cur.execute(
                """UPDATE goods SET subtitle=%s,cate_id=%s,goods_img=%s,price=%s,original_price=%s,stock=%s,
                   sales=%s,is_new=%s,is_recommend=%s,sort=%s,dept_id=%s,content=%s,params=%s,status=1,is_delete=0,update_time=%s
                   WHERE id=%s""",
                (subtitle, cate_id, url, price, original, stock, sales, is_new, is_recommend, sort, dept_id, content, params_json, now, gid),
            )
            cur.execute("DELETE FROM goods_attr WHERE goods_id=%s", (gid,))
            cur.execute("DELETE FROM goods_image WHERE goods_id=%s", (gid,))
        else:
            cur.execute(
                """INSERT INTO goods (title,subtitle,cate_id,goods_type,goods_img,price,original_price,stock,sales,status,
                   is_new,is_recommend,sort,content,params,add_time,update_time,is_delete,dept_id)
                   VALUES (%s,%s,%s,1,%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s,%s,0,%s)""",
                (title, subtitle, cate_id, url, price, original, stock, sales, is_new, is_recommend, sort, content, params_json, now, now, dept_id),
            )
            gid = cur.lastrowid
        # 规格分组（一个规格值）+ 图库
        cur.execute("INSERT INTO goods_attr (goods_id,attr_name,sort) VALUES (%s,'版本',1)", (gid,))
        attr_id = cur.lastrowid
        cur.execute(
            "INSERT INTO goods_attr_value (attr_id,goods_id,attr_value,price_diff,image,stock,sort) VALUES (%s,%s,'标准版',0,%s,%s,1)",
            (attr_id, gid, url, stock),
        )
        cur.execute("INSERT INTO goods_image (goods_id,image_url,sort) VALUES (%s,%s,1)", (gid, url))
        cur.execute("INSERT INTO goods_image (goods_id,image_url,sort) VALUES (%s,%s,2)", (gid, url))

    conn.close()
    print(f"[OK] 已写入 {len(PRODUCTS)} 件商品与对应图片：{IMG_DIR}")


if __name__ == "__main__":
    run()
