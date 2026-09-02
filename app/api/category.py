"""商品分类管理路由。"""
from fastapi import APIRouter, Form, Request

from app.core.deps import current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import category_service

router = APIRouter()


@router.get("/category")
def category_list(request: Request):
    tree = category_service.get_tree()
    return render(request, "category/list.html", {"tree": tree})


@router.get("/category/add")
def category_add_page(request: Request):
    return render(request, "category/add.html", {"form": {}, "errors": {}, "parents": category_service.parent_options()})


@router.post("/category/doAdd")
async def category_do_add(request: Request):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "module_id", "icon", "image", "sort", "status")}
    errors, cleaned = category_service.validate(data)
    if errors:
        return render(request, "category/add.html", {"form": data, "errors": errors, "parents": category_service.parent_options()})
    category_service.create(cleaned)
    audit(current_user(request)["username"], "category_add", f"title={cleaned['title']}")
    flash(request, "新增分类成功", "success")
    return redirect("/category")


@router.get("/category/edit")
def category_edit_page(request: Request, id: int):
    row = category_service.get_category(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    return render(request, "category/edit.html", {"form": row, "errors": {}, "parents": category_service.parent_options()})


@router.post("/category/doEdit")
async def category_do_edit(request: Request, id: int):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "module_id", "icon", "image", "sort", "status")}
    errors, cleaned = category_service.validate(data, cid=id)
    row = category_service.get_category(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    if errors:
        return render(request, "category/edit.html", {"form": {**row, **data}, "errors": errors, "parents": category_service.parent_options()})
    category_service.update(id, cleaned)
    audit(current_user(request)["username"], "category_edit", f"id={id}")
    flash(request, "修改分类成功", "success")
    return redirect("/category")


@router.post("/category/delete")
async def category_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/category")
    ok, msg = category_service.safe_delete(id)
    if not ok:
        flash(request, msg, "danger")
        return redirect("/category")
    audit(current_user(request)["username"], "category_delete", f"id={id}")
    flash(request, "删除分类成功", "success")
    return redirect("/category")


@router.post("/category/sort")
async def category_sort(request: Request, id: int, sort: int = Form(...)):
    category_service.update_sort(id, sort)
    return redirect("/category")
