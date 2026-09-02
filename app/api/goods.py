"""商品管理路由。"""
from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from app.core.deps import build_page_ctx, current_user, flash, redirect, render, verify_csrf
from app.core.security import audit
from app.services import goods_service
from app.services.permission_service import build_scope_clause
from app.utils.upload import save_image

router = APIRouter()


def _base_form():
    return {
        "title": "", "subtitle": "", "cate_id": 0, "goods_type": 1, "goods_img": "",
        "price": 0, "original_price": 0, "stock": 0, "sort": 100, "status": 1,
        "is_new": 0, "is_recommend": 0, "content": "", "params": "",
    }


@router.get("/goods")
def goods_list(request: Request):
    user = current_user(request)
    scope = build_scope_clause("goods", user)
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 10)
    keyword = request.query_params.get("kw", "")
    cate_id = request.query_params.get("cate_id", 0)
    status = request.query_params.get("status", "")
    rows, total, page, limit = goods_service.list_goods(page, limit, keyword, cate_id, status, scope)
    cat_path = goods_service.category_path_map()
    return render(
        request,
        "goods/list.html",
        {
            "rows": rows,
            "keyword": keyword,
            "cate_id": cate_id,
            "status": status,
            "cats": goods_service.category_options(),
            "cat_tree": goods_service.category_tree(),
            "cat_path": cat_path,
            "selected_path": cat_path.get(int(cate_id) if str(cate_id).isdigit() else 0, ""),
            "page_ctx": build_page_ctx(request, total, page, limit),
        },
    )


@router.get("/goods/add")
def goods_add_page(request: Request):
    return render(
        request,
        "goods/form.html",
        {"form": _base_form(), "errors": {}, "cats": goods_service.category_options(), "goods": None},
    )


@router.post("/goods/doAdd")
async def goods_do_add(request: Request):
    form = await request.form()
    data = {k: form.get(k) for k in (
        "title", "subtitle", "cate_id", "goods_type", "goods_img", "price",
        "original_price", "stock", "sort", "status", "is_new", "is_recommend", "content", "params",
    )}
    data["dept_id"] = current_user(request)["dept_id"]
    attrs = goods_service.parse_attrs(form.get("attrs_json"))
    images = goods_service.parse_images(form.get("images_json"))
    errors = _validate(data)
    if errors:
        return render(request, "goods/form.html", {"form": data, "errors": errors, "cats": goods_service.category_options(), "goods": None})
    gid = goods_service.save_goods(data, attrs, images)
    audit(current_user(request)["username"], "goods_add", f"id={gid}")
    flash(request, "新增商品成功", "success")
    return redirect("/goods")


@router.get("/goods/edit")
def goods_edit_page(request: Request, id: int):
    goods = goods_service.get_goods(id)
    if not goods:
        return render(request, "error/404.html", {}, status_code=404)
    return render(request, "goods/form.html", {"form": goods, "errors": {}, "cats": goods_service.category_options(), "goods": goods})


@router.post("/goods/doEdit")
async def goods_do_edit(request: Request, id: int):
    form = await request.form()
    data = {k: form.get(k) for k in (
        "title", "subtitle", "cate_id", "goods_type", "goods_img", "price",
        "original_price", "stock", "sort", "status", "is_new", "is_recommend", "content", "params",
    )}
    goods = goods_service.get_goods(id)
    if not goods:
        return render(request, "error/404.html", {}, status_code=404)
    data["dept_id"] = goods["dept_id"]
    attrs = goods_service.parse_attrs(form.get("attrs_json"))
    images = goods_service.parse_images(form.get("images_json"))
    errors = _validate(data)
    if errors:
        return render(request, "goods/form.html", {"form": {**goods, **data}, "errors": errors, "cats": goods_service.category_options(), "goods": goods})
    goods_service.save_goods(data, attrs, images, goods_id=id)
    audit(current_user(request)["username"], "goods_edit", f"id={id}")
    flash(request, "修改商品成功", "success")
    return redirect("/goods")


def _validate(data):
    errors = {}
    if not (data.get("title") or "").strip():
        errors["title"] = "商品名称不能为空"
    if not data.get("cate_id"):
        errors["cate_id"] = "请选择分类"
    try:
        price = float(data.get("price") or 0)
        if price < 0:
            errors["price"] = "价格不能为负"
    except (TypeError, ValueError):
        errors["price"] = "价格格式不正确"
    try:
        if int(data.get("stock") or 0) < 0:
            errors["stock"] = "库存不能为负"
    except (TypeError, ValueError):
        errors["stock"] = "库存格式不正确"
    return errors


@router.post("/goods/delete")
async def goods_delete(request: Request, id: int):
    if not await verify_csrf(request):
        flash(request, "CSRF 校验失败", "danger")
        return redirect("/goods")
    goods_service.soft_delete(id)
    audit(current_user(request)["username"], "goods_delete", f"id={id}")
    flash(request, "商品已删除", "success")
    return redirect("/goods")


@router.post("/goods/status")
async def goods_status(request: Request, id: int):
    goods_service.toggle_status(id)
    return redirect("/goods")


@router.post("/goods/stock")
async def goods_stock(request: Request, id: int, delta: int = Form(...)):
    ok, msg = goods_service.adjust_stock(id, delta)
    if not ok:
        flash(request, msg, "danger")
    return redirect("/goods")


@router.post("/goods/upload")
async def goods_upload(request: Request, file: UploadFile = File(...)):
    try:
        url = save_image(file)
        return JSONResponse({"code": 0, "msg": "ok", "data": {"url": url}})
    except ValueError as e:
        return JSONResponse({"code": 1, "msg": str(e), "data": None})
