import pymysql

c = pymysql.connect(host="127.0.0.1", user="root", password="123456",
                    database="hongxingshop", charset="utf8mb4")
cur = c.cursor()
cur.execute(
    "SELECT TABLE_NAME,COLUMN_NAME,CONSTRAINT_NAME FROM information_schema.KEY_COLUMN_USAGE "
    "WHERE TABLE_SCHEMA='hongxingshop' AND REFERENCED_TABLE_NAME='goods'"
)
print("FK-ref-goods:", cur.fetchall())
cur.execute("SELECT id,title FROM category WHERE module_id=0 AND status=1 ORDER BY sort,id")
print("top:", cur.fetchall())
cur.execute(
    "SELECT id,module_id,title FROM category WHERE status=1 AND "
    "(title LIKE '%手机%' OR title LIKE '%耳机%' OR title LIKE '%穿戴%' OR title LIKE '%手环%' "
    "OR title LIKE '%配件%' OR title LIKE '%家电%' OR title LIKE '%路由%' OR title LIKE '%智能%' "
    "OR title LIKE '%清洁%' OR title LIKE '%生活%') ORDER BY module_id,id"
)
print("hits:", cur.fetchall())
cur.execute("SELECT id,module_id,title FROM category WHERE id IN (1,5,6)")
print("cates123:", cur.fetchall())
c.close()
