"""订单管理路由。"""
from fastapi import APIRouter, Form, Request
from fastapi.responses import Response

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import order_service
from app.services.permission_service import build_scope_clause

router = APIRouter()


def _parse_date_range(request):
    start = request.query_params.get("start", "")
    end = request.query_params.get("end", "")
    import time as t
    s = int(t.mktime(t.strptime(start, "%Y-%m-%d"))) if start else 0
    e = int(t.mktime(t.strptime(end, "%Y-%m-%d"))) + 86399 if end else 0
    return s, e


@router.get("/order")
def order_list(request: Request):
    user = current_user(request)
    scope = build_scope_clause("order", user, alias="o")
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    keyword = request.query_params.get("kw", "")
    status = request.query_params.get("status", "")
    start, end = _parse_date_range(request)
    rows, total, page, limit = order_service.list_orders(page, limit, keyword, status, start, end, scope)
    for r in rows:
        r["status_name"] = order_service.STATUS_NAMES.get(r["status"], r["status"])
    return render(
        request,
        "order/list.html",
        {
            "rows": rows,
            "keyword": keyword,
            "status": status,
            "start": request.query_params.get("start", ""),
            "end": request.query_params.get("end", ""),
            "page_ctx": build_page_ctx(request, total, page, limit),
        },
    )


@router.get("/order/detail")
def order_detail(request: Request, id: int):
    order = order_service.get_order(id)
    if not order:
        return render(request, "error/404.html", {}, status_code=404)
    order["status_name"] = order_service.STATUS_NAMES.get(order["status"], order["status"])
    return render(request, "order/detail.html", {"order": order})


@router.post("/order/ship")
async def order_ship(request: Request, id: int, company: str = Form(""), no: str = Form("")):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect(f"/order/detail?id={id}")
    ok, msg = order_service.ship(id, current_user(request)["user_id"], company.strip(), no.strip())
    if not ok:
        flash(request, msg, "danger")
        return redirect(f"/order/detail?id={id}")
    audit(current_user(request)["username"], "order_ship", f"id={id} no={no}")
    flash(request, "发货成功", "success")
    return redirect(f"/order/detail?id={id}")


@router.post("/order/note")
async def order_note(request: Request, id: int, remark: str = Form("")):
    order_service.note(id, current_user(request)["user_id"], remark.strip())
    audit(current_user(request)["username"], "order_note", f"id={id}")
    flash(request, "备注已保存", "success")
    return redirect(f"/order/detail?id={id}")


@router.post("/order/close")
async def order_close(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect(f"/order/detail?id={id}")
    ok, msg = order_service.close(id, current_user(request)["user_id"])
    if not ok:
        flash(request, msg, "danger")
        return redirect(f"/order/detail?id={id}")
    audit(current_user(request)["username"], "order_close", f"id={id}")
    flash(request, "订单已关闭", "success")
    return redirect(f"/order/detail?id={id}")


@router.post("/order/refund")
async def order_refund(request: Request, id: int, action: str = Form("agree")):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect(f"/order/detail?id={id}")
    ok, msg = order_service.refund(id, current_user(request)["user_id"], action)
    if not ok:
        flash(request, msg, "danger")
        return redirect(f"/order/detail?id={id}")
    audit(current_user(request)["username"], "order_refund", f"id={id} action={action}")
    flash(request, "退款处理成功", "success")
    return redirect(f"/order/detail?id={id}")


@router.get("/order/export")
def order_export(request: Request):
    user = current_user(request)
    scope = build_scope_clause("order", user, alias="o")
    keyword = request.query_params.get("kw", "")
    status = request.query_params.get("status", "")
    start, end = _parse_date_range(request)
    data = order_service.export_orders(keyword, status, start, end, scope)
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="orders.csv"'},
    )
