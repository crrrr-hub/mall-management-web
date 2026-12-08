import pymysql

c = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456",
                    database="hongxingshop", charset="utf8mb4")
cur = c.cursor()

print("== goods all ==")
cur.execute("SELECT id,title,cate_id,price,original_price,stock,status,is_delete,goods_img,is_recommend,is_new,sales FROM goods ORDER BY id")
for r in cur.fetchall():
    print(r)

print("== focus ==")
cur.execute("SELECT id,title,focus_img,link,status,sort FROM focus ORDER BY id")
for r in cur.fetchall():
    print(r)

print("== top categories ==")
cur.execute("SELECT id,title,icon,sort FROM category WHERE module_id=0 AND status=1 ORDER BY sort,id")
for r in cur.fetchall():
    print(r)

print("== sub categories (module->count, sample) ==")
cur.execute("""SELECT module_id, COUNT(*) n, GROUP_CONCAT(title ORDER BY sort SEPARATOR '|') FROM category
               WHERE module_id>0 AND status=1 GROUP BY module_id ORDER BY module_id""")
for r in cur.fetchall():
    print(r)

c.close()
