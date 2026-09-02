"""优惠券管理路由。"""
from fastapi import APIRouter, Request

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import coupon_service

router = APIRouter()


@router.get("/coupon")
def coupon_list(request: Request):
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    rows, total, page, limit = coupon_service.list_coupons(page, limit)
    return render(request, "coupon/list.html", {"rows": rows, "page_ctx": build_page_ctx(request, total, page, limit)})


@router.get("/coupon/add")
def coupon_add_page(request: Request):
    return render(request, "coupon/add.html", {"form": {}, "errors": {}})


@router.post("/coupon/doAdd")
async def coupon_do_add(request: Request):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "coupon_type", "amount", "discount", "min_amount", "total", "start_time", "end_time", "status")}
    errors, cleaned = coupon_service.validate(data)
    if errors:
        return render(request, "coupon/add.html", {"form": data, "errors": errors})
    coupon_service.create(cleaned)
    audit(current_user(request)["username"], "coupon_add", f"title={cleaned['title']}")
    flash(request, "新增优惠券成功", "success")
    return redirect("/coupon")


@router.get("/coupon/edit")
def coupon_edit_page(request: Request, id: int):
    row = coupon_service.get_coupon(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    return render(request, "coupon/edit.html", {"form": row, "errors": {}})


@router.post("/coupon/doEdit")
async def coupon_do_edit(request: Request, id: int):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "coupon_type", "amount", "discount", "min_amount", "total", "start_time", "end_time", "status")}
    errors, cleaned = coupon_service.validate(data)
    row = coupon_service.get_coupon(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    if errors:
        return render(request, "coupon/edit.html", {"form": {**row, **data}, "errors": errors})
    coupon_service.update(id, cleaned)
    audit(current_user(request)["username"], "coupon_edit", f"id={id}")
    flash(request, "修改优惠券成功", "success")
    return redirect("/coupon")


@router.post("/coupon/delete")
async def coupon_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/coupon")
    if coupon_service.has_records(id):
        flash(request, "该优惠券已有领取记录，无法删除", "danger")
        return redirect("/coupon")
    coupon_service.delete(id)
    audit(current_user(request)["username"], "coupon_delete", f"id={id}")
    flash(request, "删除优惠券成功", "success")
    return redirect("/coupon")


@router.get("/coupon/records")
def coupon_records(request: Request, id: int):
    coupon = coupon_service.get_coupon(id)
    if not coupon:
        return render(request, "error/404.html", {}, status_code=404)
    records = coupon_service.get_records(id)
    return render(request, "coupon/records.html", {"coupon": coupon, "records": records})
