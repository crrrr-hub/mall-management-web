import pymysql

c = pymysql.connect(host="127.0.0.1", user="root", password="123456",
                    database="hongxingshop", charset="utf8mb4")
cur = c.cursor()
for mid in (1, 2, 3, 4, 5, 6, 9, 10):
    cur.execute(
        "SELECT id,title FROM category WHERE module_id=%s AND status=1 ORDER BY sort,id",
        (mid,),
    )
    rows = cur.fetchall()
    print(f"--- module {mid} ({len(rows)}) ---")
    for r in rows:
        print(r)
c.close()
