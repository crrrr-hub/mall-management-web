"""前台商城页面路由（SSR，公开访问）。"""
from fastapi import APIRouter, Request

from app.core.config import settings
from app.core.template import templates
from app.services import mall_service
from app.utils.pagination import fmt_time, mask_mobile

router = APIRouter()


def _render(request: Request, template_name: str, extra: dict = None):
    ctx = {
        "app_name": settings.APP_NAME,
        "top_cates": mall_service.top_categories(),
        "subs": mall_service.sub_map(),
        "current_path": request.url.path,
        "fmt_time": fmt_time,
        "mask_mobile": mask_mobile,
    }
    if extra:
        ctx.update(extra)
    return templates.TemplateResponse(request, template_name, ctx)


@router.get("/mall")
def mall_index(request: Request):
    return _render(request, "mall/index.html", {"banners": mall_service.banners(), "groups": mall_service.home_goods()})


@router.get("/mall/list")
def mall_list(request: Request):
    cate_id = request.query_params.get("cate", 0)
    kw = (request.query_params.get("kw") or "").strip()
    sort = request.query_params.get("sort", "default")
    page = request.query_params.get("page", 1)
    limit = request.query_params.get("limit", 24)
    rows, total, page, limit, total_pages = mall_service.goods_list(cate_id, kw, sort, page, limit)
    current = mall_service.get_current_cate(cate_id)
    start = (page - 1) * limit
    return _render(
        request,
        "mall/list.html",
        {
            "rows": rows,
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "start": start,
            "cate_id": int(cate_id or 0),
            "current_cate": current,
            "kw": kw,
            "sort": sort,
        },
    )


@router.get("/mall/goods/{goods_id}")
def mall_goods_detail(request: Request, goods_id: int):
    goods = mall_service.goods_detail(goods_id)
    if not goods:
        return templates.TemplateResponse(request, "mall/notfound.html", {}, status_code=404)
    comments, ctotal, cpage, _cpage = mall_service.goods_comments(goods_id, 1, 6)
    related = mall_service.related_goods(goods_id, goods["cate_id"], 8)
    return _render(
        request,
        "mall/detail.html",
        {"goods": goods, "comments": comments, "comment_total": ctotal, "comment_page": cpage, "related": related},
    )


@router.get("/mall/login")
def mall_login(request: Request):
    return _render(request, "mall/login.html")


@router.get("/mall/register")
def mall_register(request: Request):
    return _render(request, "mall/register.html")


@router.get("/mall/cart")
def mall_cart(request: Request):
    return _render(request, "mall/cart.html")


@router.get("/mall/checkout")
def mall_checkout(request: Request):
    return _render(request, "mall/checkout.html")


@router.get("/mall/orders")
def mall_orders(request: Request):
    return _render(request, "mall/orders.html")
