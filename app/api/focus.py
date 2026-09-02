"""轮播图管理路由。"""
from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import focus_service
from app.utils.upload import save_image

router = APIRouter()


@router.get("/focus")
def focus_list(request: Request):
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    rows, total, page, limit = focus_service.list_focus(page, limit)
    return render(request, "focus/list.html", {"rows": rows, "page_ctx": build_page_ctx(request, total, page, limit)})


@router.get("/focus/add")
def focus_add_page(request: Request):
    return render(request, "focus/add.html", {"form": {}, "errors": {}})


@router.post("/focus/doAdd")
async def focus_do_add(request: Request):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "focus_type", "focus_img", "link", "sort", "status")}
    errors, cleaned = focus_service.validate(data)
    if errors:
        return render(request, "focus/add.html", {"form": data, "errors": errors})
    focus_service.create(cleaned)
    audit(current_user(request)["username"], "focus_add", f"title={cleaned['title']}")
    flash(request, "新增轮播图成功", "success")
    return redirect("/focus")


@router.get("/focus/edit")
def focus_edit_page(request: Request, id: int):
    row = focus_service.get_focus(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    return render(request, "focus/edit.html", {"form": row, "errors": {}})


@router.post("/focus/doEdit")
async def focus_do_edit(request: Request, id: int):
    form = await request.form()
    data = {k: form.get(k) for k in ("title", "focus_type", "focus_img", "link", "sort", "status")}
    errors, cleaned = focus_service.validate(data)
    row = focus_service.get_focus(id)
    if not row:
        return render(request, "error/404.html", {}, status_code=404)
    if errors:
        return render(request, "focus/edit.html", {"form": {**row, **data}, "errors": errors})
    focus_service.update(id, cleaned)
    audit(current_user(request)["username"], "focus_edit", f"id={id}")
    flash(request, "修改轮播图成功", "success")
    return redirect("/focus")


@router.post("/focus/delete")
async def focus_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/focus")
    focus_service.delete(id)
    audit(current_user(request)["username"], "focus_delete", f"id={id}")
    flash(request, "删除轮播图成功", "success")
    return redirect("/focus")


@router.post("/focus/status")
async def focus_status(request: Request, id: int):
    focus_service.toggle_status(id)
    return redirect("/focus")


@router.post("/focus/upload")
async def focus_upload(request: Request, file: UploadFile = File(...)):
    try:
        url = save_image(file)
        return JSONResponse({"code": 0, "msg": "ok", "data": {"url": url}})
    except ValueError as e:
        return JSONResponse({"code": 1, "msg": str(e), "data": None})
