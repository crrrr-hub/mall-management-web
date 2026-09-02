"""数据统计路由。"""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.core.deps import render
from app.services import statistics_service
from app.utils.json_resp import ok

router = APIRouter()


def _json(data):
    return ok(data)


@router.get("/statistics")
def statistics_page(request: Request):
    overview = statistics_service.overview()
    trend = statistics_service.sales_trend(7)
    chart = build_line_chart(trend)
    return render(request, "statistics/index.html", {"overview": overview, "sales_trend": trend, "chart": chart})


def build_line_chart(trend, width=640, height=240, pad=36):
    if not trend:
        return {"points": "", "labels": [], "max_amount": 0}
    amounts = [d["amount"] for d in trend]
    max_amt = max(amounts) or 1
    n = len(trend)
    pts = []
    for i, d in enumerate(trend):
        x = pad + i * (width - 2 * pad) / (n - 1 if n > 1 else 1)
        y = height - pad - (d["amount"] / max_amt) * (height - 2 * pad)
        pts.append(f"{x:.1f},{y:.1f}")
    return {
        "points": " ".join(pts),
        "labels": [d["date"][5:] for d in trend],
        "max_amount": max_amt,
        "width": width,
        "height": height,
        "pad": pad,
    }


@router.get("/statistics/sales")
def statistics_sales(request: Request, days: int = 7):
    return _json(statistics_service.sales_trend(days))


@router.get("/statistics/goods")
def statistics_goods():
    return _json(statistics_service.goods_stats())


@router.get("/statistics/order")
def statistics_order():
    return _json(statistics_service.order_stats())


@router.get("/statistics/user")
def statistics_user():
    return _json(statistics_service.user_stats())
