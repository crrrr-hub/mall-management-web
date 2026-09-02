"""前台用户管理路由。"""
from fastapi import APIRouter, Request

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import user_service
from app.utils.pagination import mask_mobile

router = APIRouter()


@router.get("/user")
def user_list(request: Request):
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    keyword = request.query_params.get("kw", "")
    rows, total, page, limit = user_service.list_users(page, limit, keyword)
    for r in rows:
        r["phone_masked"] = mask_mobile(r["phone"])
    return render(request, "user/list.html", {"rows": rows, "keyword": keyword, "page_ctx": build_page_ctx(request, total, page, limit)})


@router.get("/user/detail")
def user_detail(request: Request, id: int):
    user = user_service.get_user(id)
    if not user:
        return render(request, "error/404.html", {}, status_code=404)
    user["phone_masked"] = mask_mobile(user["phone"])
    return render(request, "user/detail.html", {"u": user})


@router.post("/user/status")
async def user_status(request: Request, id: int):
    user_service.toggle_status(id)
    return redirect("/user")


@router.post("/user/resetPwd")
async def user_reset_pwd(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/user")
    user_service.reset_password(id)
    audit(current_user(request)["username"], "user_reset", f"id={id}")
    flash(request, "密码已重置为 123456", "success")
    return redirect("/user")


@router.post("/user/delete")
async def user_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/user")
    if user_service.has_order(id):
        flash(request, "该用户存在订单，无法删除", "danger")
        return redirect("/user")
    user_service.delete(id)
    audit(current_user(request)["username"], "user_delete", f"id={id}")
    flash(request, "删除用户成功", "success")
    return redirect("/user")
