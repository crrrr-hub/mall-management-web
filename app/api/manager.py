"""后台用户（管理员）管理路由。"""
from fastapi import APIRouter, Form, Request

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.models.tables import ROLE
from app.services import manager_service
from app.core.db import query

router = APIRouter()


@router.get("/manager")
def manager_list(request: Request):
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    keyword = request.query_params.get("kw", "")
    rows, total, page, limit = manager_service.list_managers(page, limit, keyword)
    return render(
        request,
        "manager/list.html",
        {
            "rows": rows,
            "keyword": keyword,
            "page_ctx": build_page_ctx(request, total, page, limit),
        },
    )


@router.get("/manager/add")
def manager_add_page(request: Request):
    roles = query(f"SELECT id,title FROM {ROLE} WHERE status=1 ORDER BY id")
    return render(request, "manager/add.html", {"form": {}, "errors": {}, "roles": roles, "editing": False})


@router.post("/manager/doAdd")
async def manager_do_add(request: Request):
    form = await request.form()
    data = {k: form.get(k) for k in ("username", "password", "mobile", "email", "role_id", "status")}
    errors, cleaned = manager_service.validate_manager(data)
    roles = query(f"SELECT id,title FROM {ROLE} WHERE status=1 ORDER BY id")
    if errors:
        return render(
            request,
            "manager/add.html",
            {"form": cleaned, "errors": errors, "roles": roles, "editing": False},
        )
    manager_service.create_manager(cleaned)
    audit(current_user(request)["username"], "manager_add", f"username={cleaned['username']}")
    flash(request, "新增管理员成功", "success")
    return redirect("/manager")


@router.get("/manager/edit")
def manager_edit_page(request: Request, id: int):
    row = manager_service.get_manager(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    roles = query(f"SELECT id,title FROM {ROLE} WHERE status=1 ORDER BY id")
    return render(
        request,
        "manager/edit.html",
        {"form": row, "errors": {}, "roles": roles, "editing": row["is_super"]},
    )


@router.post("/manager/doEdit")
async def manager_do_edit(request: Request, id: int):
    form = await request.form()
    data = {k: form.get(k) for k in ("username", "password", "mobile", "email", "role_id", "status")}
    errors, cleaned = manager_service.validate_manager(data, manager_id=id, check_password=False)
    row = manager_service.get_manager(id)
    roles = query(f"SELECT id,title FROM {ROLE} WHERE status=1 ORDER BY id")
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    if errors:
        return render(
            request,
            "manager/edit.html",
            {"form": {**row, **cleaned}, "errors": errors, "roles": roles, "editing": row["is_super"]},
        )
    manager_service.update_manager(id, cleaned)
    audit(current_user(request)["username"], "manager_edit", f"id={id}")
    flash(request, "修改管理员成功", "success")
    return redirect("/manager")


@router.post("/manager/delete")
async def manager_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/manager")
    me = current_user(request)
    row = manager_service.get_manager(id)
    if not row:
        return redirect("/manager")
    if row["is_super"] or id == me["user_id"]:
        flash(request, "禁止删除当前登录账号或超级管理员", "danger")
        return redirect("/manager")
    manager_service.delete_manager(id)
    audit(me["username"], "manager_delete", f"id={id}")
    flash(request, "删除管理员成功", "success")
    return redirect("/manager")


@router.post("/manager/status")
async def manager_status(request: Request, id: int):
    me = current_user(request)
    row = manager_service.get_manager(id)
    if row:
        if row["is_super"]:
            flash(request, "不能修改超级管理员状态", "danger")
            return redirect("/manager")
        manager_service.toggle_status(id)
        audit(me["username"], "manager_status", f"id={id}")
    return redirect("/manager")
