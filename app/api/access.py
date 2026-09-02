"""权限管理路由。"""
from fastapi import APIRouter, Request

from app.core.deps import current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import access_service

router = APIRouter()


@router.get("/access")
def access_list(request: Request):
    rows = access_service.get_tree_flat()
    return render(request, "access/list.html", {"rows": rows})


@router.get("/access/add")
def access_add_page(request: Request):
    modules = [r for r in access_service.get_tree_flat() if r["type"] == 1]
    return render(request, "access/add.html", {"form": {}, "errors": {}, "modules": modules})


@router.post("/access/doAdd")
async def access_do_add(request: Request):
    form = await request.form()
    data = {k: form.get(k) for k in ("module_name", "action_name", "url", "type", "module_id", "sort", "status")}
    errors, cleaned = access_service.validate(data)
    modules = [r for r in access_service.get_tree_flat() if r["type"] == 1]
    if errors:
        return render(request, "access/add.html", {"form": data, "errors": errors, "modules": modules})
    aid = access_service.create(cleaned)
    audit(current_user(request)["username"], "access_add", f"id={aid}")
    flash(request, "新增权限成功", "success")
    return redirect("/access")


@router.get("/access/edit")
def access_edit_page(request: Request, id: int):
    row = access_service.get_access(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    modules = [r for r in access_service.get_tree_flat() if r["type"] == 1]
    affected = access_service.get_affected_roles(id)
    return render(request, "access/edit.html", {"form": row, "errors": {}, "modules": modules, "affected": affected})


@router.post("/access/doEdit")
async def access_do_edit(request: Request, id: int):
    form = await request.form()
    data = {k: form.get(k) for k in ("module_name", "action_name", "url", "type", "module_id", "sort", "status")}
    errors, cleaned = access_service.validate(data, access_id=id)
    row = access_service.get_access(id)
    modules = [r for r in access_service.get_tree_flat() if r["type"] == 1]
    affected = access_service.get_affected_roles(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    if errors:
        return render(request, "access/edit.html", {"form": {**row, **data}, "errors": errors, "modules": modules, "affected": affected})
    access_service.update(id, cleaned)
    audit(current_user(request)["username"], "access_edit", f"id={id}")
    flash(request, "修改权限成功", "success")
    return redirect("/access")


@router.post("/access/delete")
async def access_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/access")
    me = current_user(request)
    if access_service.get_children(id) > 0:
        flash(request, "存在子级权限，无法删除", "danger")
        return redirect("/access")
    access_service.delete_role_access(id)
    access_service.delete(id)
    audit(me["username"], "access_delete", f"id={id}")
    flash(request, "删除权限成功", "success")
    return redirect("/access")
