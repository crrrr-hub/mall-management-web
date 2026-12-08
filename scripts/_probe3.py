import pymysql

c = pymysql.connect(host="127.0.0.1", user="root", password="123456",
                    database="hongxingshop", charset="utf8mb4")
cur = c.cursor()
for t in ("goods", "focus", "goods_image"):
    cur.execute(f"SHOW CREATE TABLE {t}")
    row = cur.fetchone()
    print(f"===== {t} =====")
    print(row[1])
    print()
c.close()
