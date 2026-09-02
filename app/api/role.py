"""角色管理路由（CRUD + 授权）。"""
from fastapi import APIRouter, Form, Request

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import role_service

router = APIRouter()


@router.get("/role")
def role_list(request: Request):
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    rows, total, page, limit = role_service.list_roles(page, limit)
    return render(
        request,
        "role/list.html",
        {"rows": rows, "page_ctx": build_page_ctx(request, total, page, limit)},
    )


@router.get("/role/add")
def role_add_page(request: Request):
    return render(request, "role/add.html", {"form": {}, "errors": {}, "editing": False})


@router.post("/role/doAdd")
async def role_do_add(request: Request):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "description", "status", "data_scope")}
    errors, cleaned = role_service.validate(data)
    if errors:
        return render(request, "role/add.html", {"form": cleaned, "errors": errors, "editing": False})
    rid = role_service.create(cleaned)
    audit(current_user(request)["username"], "role_add", f"id={rid}")
    flash(request, "新增角色成功", "success")
    return redirect("/role")


@router.get("/role/edit")
def role_edit_page(request: Request, id: int):
    row = role_service.get_role(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    return render(request, "role/edit.html", {"form": row, "errors": {}, "editing": id == 9})


@router.post("/role/doEdit")
async def role_do_edit(request: Request, id: int):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "description", "status", "data_scope")}
    errors, cleaned = role_service.validate(data, role_id=id)
    row = role_service.get_role(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    if errors:
        return render(request, "role/edit.html", {"form": {**row, **cleaned}, "errors": errors, "editing": id == 9})
    role_service.update(id, cleaned)
    audit(current_user(request)["username"], "role_edit", f"id={id}")
    flash(request, "修改角色成功", "success")
    return redirect("/role")


@router.post("/role/delete")
async def role_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/role")
    me = current_user(request)
    if id == 9:
        flash(request, "超级管理员角色不能删除", "danger")
        return redirect("/role")
    if role_service.is_referenced(id):
        flash(request, "该角色已被管理员引用，无法删除", "danger")
        return redirect("/role")
    role_service.delete(id)
    audit(me["username"], "role_delete", f"id={id}")
    flash(request, "删除角色成功", "success")
    return redirect("/role")


@router.get("/role/auth")
def role_auth_page(request: Request, id: int):
    row = role_service.get_role(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    tree = role_service.get_access_tree()
    checked = role_service.get_role_access_ids(id)
    return render(request, "role/auth.html", {"role": row, "tree": tree, "checked": checked})


@router.post("/role/doAuth")
async def role_do_auth(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect(f"/role/auth?id={id}")
    form = await request.form()
    access_ids = [int(v) for v in form.getlist("access_id")]
    role_service.save_auth(id, access_ids)
    audit(current_user(request)["username"], "role_auth", f"role_id={id} count={len(access_ids)}")
    flash(request, "角色授权成功", "success")
    return redirect(f"/role/auth?id={id}")
