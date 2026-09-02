"""商品评价管理路由。"""
from fastapi import APIRouter, Form, Request

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.models.tables import GOODS
from app.services import comment_service
from app.core.db import query
from app.utils.pagination import mask_mobile

router = APIRouter()


@router.get("/comment")
def comment_list(request: Request):
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    goods_id = request.query_params.get("goods_id", 0)
    status = request.query_params.get("status", "")
    rows, total, page, limit = comment_service.list_comments(page, limit, goods_id, status)
    for r in rows:
        r["phone_masked"] = mask_mobile(r.get("phone"))
    goods = query(f"SELECT id,title FROM {GOODS} WHERE is_delete=0")
    return render(
        request,
        "comment/list.html",
        {"rows": rows, "goods_id": goods_id, "status": status, "goods": goods, "page_ctx": build_page_ctx(request, total, page, limit)},
    )


@router.get("/comment/detail")
def comment_detail(request: Request, id: int):
    row = comment_service.get_comment(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    row["phone_masked"] = mask_mobile(row.get("phone"))
    return render(request, "comment/detail.html", {"row": row})


@router.post("/comment/status")
async def comment_status(request: Request, id: int):
    comment_service.toggle_status(id)
    return redirect("/comment")


@router.post("/comment/delete")
async def comment_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/comment")
    comment_service.delete_comment(id)
    audit(current_user(request)["username"], "comment_delete", f"id={id}")
    flash(request, "删除评价成功", "success")
    return redirect("/comment")


@router.post("/comment/reply")
async def comment_reply(request: Request, id: int, content: str = Form("")):
    comment_service.reply(id, content.strip())
    audit(current_user(request)["username"], "comment_reply", f"id={id}")
    flash(request, "回复成功", "success")
    return redirect(f"/comment/detail?id={id}")
