"""一键初始化数据库：建库 + 建表 + 种子数据。

用法：
    python scripts/init_db.py            # 幂等初始化（存在则先清空重建）
    python scripts/init_db.py --reset    # 强制丢弃并重建数据库
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pymysql


ROOT = Path(__file__).resolve().parent.parent
SQL_PATH = ROOT / "db" / "init.sql"

DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = "123456"
DB_NAME = "hongxingshop"


def split_sql(content: str):
    """按分号拆分 SQL 语句，去除注释与空行。"""
    statements = []
    buf = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("--"):
            continue
        buf.append(line)
        if line.endswith(";"):
            statements.append("\n".join(buf).rstrip(";").strip())
            buf = []
    if buf:
        statements.append("\n".join(buf).strip())
    return statements


def main():
    reset = "--reset" in sys.argv
    content = SQL_PATH.read_text(encoding="utf-8")
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )
    cur = conn.cursor()
    try:
        if reset:
            cur.execute(f"DROP DATABASE IF EXISTS `{DB_NAME}`")
            print(f"[reset] 已丢弃数据库 {DB_NAME}")
        statements = split_sql(content)
        for stmt in statements:
            if not stmt:
                continue
            cur.execute(stmt)
        print(f"[OK] 初始化完成：共执行 {len(statements)} 条语句")

        # 追加更多商品与对应图片（幂等）
        from seed_extra_products import run as seed_extra

        seed_extra()

        # 让商品/轮播图使用 92.商城 设计资源中的真实图片
        from use_design_images import run as apply_design_images

        apply_design_images()

        # 批量扩充演示数据：分类树重构 + 商品 + 评价 + 订单
        from seed_big_data import run as seed_big

        seed_big()

        # 依据已搬入项目的产品图补充商品（保证每款图都有对应商品）
        from generate_products_from_images import run as gen_from_images

        gen_from_images()
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
