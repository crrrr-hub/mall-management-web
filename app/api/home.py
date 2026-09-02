"""后台主界面与仪表盘。"""
from fastapi import APIRouter, Request

from app.core.db import query
from app.core.deps import render
from app.models.tables import MANAGER, ROLE, ACCESS, GOODS, ORDER, USER

router = APIRouter()


def _dashboard_stats():
    stats = {
        "manager_count": query(f"SELECT COUNT(*) n FROM {MANAGER}")[0]["n"],
        "role_count": query(f"SELECT COUNT(*) n FROM {ROLE}")[0]["n"],
        "access_count": query(f"SELECT COUNT(*) n FROM {ACCESS}")[0]["n"],
        "goods_count": query(f"SELECT COUNT(*) n FROM {GOODS} WHERE is_delete=0")[0]["n"],
        "order_count": query(f"SELECT COUNT(*) n FROM {ORDER}")[0]["n"],
        "user_count": query(f"SELECT COUNT(*) n FROM {USER}")[0]["n"],
        "sales_amount": query(
            f"SELECT COALESCE(SUM(pay_amount),0) s FROM {ORDER} WHERE status NOT IN (5,7)"
        )[0]["s"] or 0,
    }
    status_rows = query(
        f"SELECT status, COUNT(*) n FROM {ORDER} GROUP BY status"
    )
    max_n = max([r["n"] for r in status_rows] or [1]) or 1
    dist = []
    for r in status_rows:
        name = {1: "待支付", 2: "已支付", 3: "已发货", 4: "已完成", 5: "已取消", 6: "退款中", 7: "已退款"}.get(
            r["status"], f"状态{r['status']}"
        )
        dist.append(
            {
                "status": name,
                "num": r["n"],
                "pct": round(r["n"] * 100 / max_n),
            }
        )
    stats["status_dist"] = dist
    return stats


@router.get("/")
def index(request: Request):
    return render(request, "index.html", {"stats": _dashboard_stats()})
