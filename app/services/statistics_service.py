"""数据统计服务：聚合查询，输出图表数据。"""
import time

from app.core.db import query
from app.models.tables import GOODS, ORDER, USER


def _today_range():
    now = time.localtime()
    today0 = int(time.mktime(time.strptime(time.strftime("%Y-%m-%d", now), "%Y-%m-%d")))
    today1 = today0 + 86399
    month0 = int(time.mktime(time.strptime(time.strftime("%Y-%m-01", now), "%Y-%m-%d")))
    return today0, today1, month0


def overview():
    today0, today1, month0 = _today_range()
    today_orders = query(f"SELECT COUNT(*) n FROM {ORDER} WHERE add_time BETWEEN %s AND %s", (today0, today1))[0]["n"]
    today_sales = query(f"SELECT COALESCE(SUM(pay_amount),0) s FROM {ORDER} WHERE add_time BETWEEN %s AND %s AND status NOT IN (5,7)", (today0, today1))[0]["s"]
    month_orders = query(f"SELECT COUNT(*) n FROM {ORDER} WHERE add_time >= %s", (month0,))[0]["n"]
    month_sales = query(f"SELECT COALESCE(SUM(pay_amount),0) s FROM {ORDER} WHERE add_time >= %s AND status NOT IN (5,7)", (month0,))[0]["s"]
    total_orders = query(f"SELECT COUNT(*) n FROM {ORDER}")[0]["n"]
    total_sales = query(f"SELECT COALESCE(SUM(pay_amount),0) s FROM {ORDER} WHERE status NOT IN (5,7)")[0]["s"]
    today_users = query(f"SELECT COUNT(*) n FROM {USER} WHERE reg_time BETWEEN %s AND %s", (today0, today1))[0]["n"]
    month_users = query(f"SELECT COUNT(*) n FROM {USER} WHERE reg_time >= %s", (month0,))[0]["n"]
    total_users = query(f"SELECT COUNT(*) n FROM {USER}")[0]["n"]
    return {
        "today_orders": today_orders,
        "today_sales": today_sales,
        "month_orders": month_orders,
        "month_sales": month_sales,
        "total_orders": total_orders,
        "total_sales": total_sales,
        "today_users": today_users,
        "month_users": month_users,
        "total_users": total_users,
    }


def sales_trend(days=7):
    days = min(max(int(days), 1), 90)
    today0, today1, _ = _today_range()
    start = today0 - (days - 1) * 86400
    rows = query(
        f"""SELECT FROM_UNIXTIME(add_time,'%%Y-%%m-%%d') ds, COALESCE(SUM(pay_amount),0) s
            FROM {ORDER}
            WHERE add_time BETWEEN %s AND %s AND status NOT IN (5,7)
            GROUP BY ds ORDER BY ds""",
        (start, today1),
    )
    by_date = {r["ds"]: float(r["s"] or 0) for r in rows}
    data = []
    cur = start
    while cur <= today0:
        ds = time.strftime("%Y-%m-%d", time.localtime(cur))
        data.append({"date": ds, "amount": round(by_date.get(ds, 0), 2)})
        cur += 86400
    return data


def goods_stats():
    on = query(f"SELECT COUNT(*) n FROM {GOODS} WHERE is_delete=0 AND status=1")[0]["n"]
    off = query(f"SELECT COUNT(*) n FROM {GOODS} WHERE is_delete=0 AND status=0")[0]["n"]
    low = query(f"SELECT id,title,stock FROM {GOODS} WHERE is_delete=0 AND stock < 10 ORDER BY stock")
    return {"on": on, "off": off, "low_stock": low, "low_stock_count": len(low)}


def order_stats():
    dist = query(f"SELECT status,COUNT(*) n FROM {ORDER} GROUP BY status")
    trend = sales_trend(7)
    return {"status_dist": dist, "sales_trend": trend}


def user_stats():
    today0, _, month0 = _today_range()
    from app.models.tables import ORDER as O
    dist = query(
        f"""SELECT FROM_UNIXTIME(reg_time,'%%Y-%%m-%%d') ds, COUNT(*) n
            FROM {USER} WHERE reg_time >= %s GROUP BY ds ORDER BY ds""",
        (month0,),
    )
    top = query(
        f"""SELECT u.id,u.phone,u.nickname,COALESCE(SUM(o.pay_amount),0) spend
            FROM {USER} u LEFT JOIN {O} o ON o.user_id=u.id AND o.status NOT IN (5,7)
            GROUP BY u.id ORDER BY spend DESC LIMIT 10""",
    )
    return {"new_user_dist": dist, "top_users": top}
