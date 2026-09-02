"""AuthMiddleware（登录态 + URL 拦截 + 写操作 POST 限制 + 同源/CSRF）与渲染辅助。"""
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.responses import RedirectResponse, PlainTextResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import settings
from app.core.template import templates
from app.services.permission_service import build_menu, get_user_urls
from app.utils.pagination import build_pagination, fmt_time


# 写操作路径段：GET 访问这些路径应返回 405
WRITE_ONLY_SEGMENTS = {
    "doAdd", "doEdit", "doAuth", "delete", "status", "upload", "ship",
    "note", "close", "refund", "resetPwd", "sort", "stock", "reply",
}


def is_write_only_path(path: str) -> bool:
    norm = path.strip("/")
    segments = norm.split("/") if norm else []
    return any(seg in WRITE_ONLY_SEGMENTS for seg in segments)


def normalize_path(path: str) -> str:
    return path.strip("/")


class AuthMiddleware(BaseHTTPMiddleware):
    """登录态校验、URL 权限拦截、写操作 POST 限制、同源校验。"""

    async def dispatch(self, request, call_next):
        path = request.url.path

        # 白名单：登录页 / 验证码 / 静态资源 / 前台 API
        if (
            path in settings.WHITELIST_PATHS
            or any(path.startswith(p) for p in settings.WHITELIST_PREFIXES)
        ):
            return await call_next(request)

        session = request.session
        user_id = session.get("user_id")

        # 未登录 -> 重定向登录
        if not user_id:
            return RedirectResponse(url="/login", status_code=302)

        # 写操作 URL 使用 GET -> 405
        if request.method == "GET" and is_write_only_path(path):
            return render(request, "error/405.html", {}, status_code=405)

        # POST 同源校验（CSRF 基础防线）
        if request.method == "POST":
            same_origin = self._check_same_origin(request)
            if not same_origin:
                return PlainTextResponse("CSRF check failed: cross-origin request", status_code=403)

        # 超级管理员放行
        if session.get("is_super"):
            request.state.user_id = user_id
            request.state.username = session.get("username")
            return await call_next(request)

        # 登录即可访问路径
        norm = normalize_path(path)
        if norm in settings.LOGIN_ONLY_PATHS:
            request.state.user_id = user_id
            request.state.username = session.get("username")
            return await call_next(request)

        # 精确匹配 URL 权限（按角色动态读取，避免大 cookie）
        urls = get_user_urls(session.get("role_id"))
        if norm in urls:
            request.state.user_id = user_id
            request.state.username = session.get("username")
            return await call_next(request)

        return render(request, "error/403.html", {}, status_code=403)

    @staticmethod
    def _check_same_origin(request) -> bool:
        source = request.headers.get("origin") or request.headers.get("referer")
        if not source:
            # 无 Referer/Origin（如测试工具）不阻断
            return True
        host = request.url.netloc
        source_host = urlsplit(source).netloc
        return source_host == host


def current_user(request: Request) -> dict:
    """从会话取出当前管理员信息（已登录）。"""
    session = request.session
    is_super = session.get("is_super")
    role_id = session.get("role_id")
    if is_super:
        urls = set()
        menu = build_menu(is_super=True)
    else:
        urls = get_user_urls(role_id)
        menu = build_menu(role_id=role_id, urls=urls)
    return {
        "user_id": session.get("user_id"),
        "username": session.get("username"),
        "role_id": role_id,
        "is_super": is_super,
        "data_scope": session.get("data_scope"),
        "dept_id": session.get("dept_id"),
        "urls": urls,
        "menu": menu,
        "csrf_token": session.get("csrf_token", ""),
    }


def has_perm(user: dict, url: str) -> bool:
    """判断当前用户是否拥有某 URL 权限（超级管理员恒真）。"""
    if user.get("is_super"):
        return True
    return url in (user.get("urls") or set())


async def verify_csrf(request: Request) -> bool:
    """关键操作校验 X-CSRF-Token（header、query 或 form 字段）。"""
    token = request.headers.get("x-csrf-token")
    if token:
        return token == request.session.get("csrf_token")
    query = request.query_params.get("csrf_token")
    if query:
        return query == request.session.get("csrf_token")
    form = await request.form()
    if form.get("csrf_token"):
        return form.get("csrf_token") == request.session.get("csrf_token")
    return False


def build_context(request: Request, extra: dict = None) -> dict:
    """合并基础上下文，供模板使用。"""
    user = current_user(request)
    ctx = {
        "user": user,
        "username": user["username"],
        "menu": user["menu"],
        "csrf_token": user["csrf_token"],
        "has_perm": lambda url: has_perm(user, url),
        "perms": user["urls"],
        "app_name": settings.APP_NAME,
        "flash_msgs": request.session.pop("_flash", []),
        "current_path": request.url.path,
        "fmt_time": fmt_time,
    }
    if extra:
        ctx.update(extra)
    return ctx


def render(request: Request, template_name: str, context: dict = None, status_code: int = 200) -> Response:
    """渲染模板并合并基础上下文。"""
    ctx = build_context(request, context)
    return templates.TemplateResponse(request, template_name, ctx, status_code=status_code)


def redirect(url: str) -> Response:
    return RedirectResponse(url=url, status_code=302)


def build_page_ctx(request: Request, total: int, page: int, limit: int) -> dict:
    """构建分页上下文（含不带 page/limit 的基础 URL）。"""
    from urllib.parse import urlencode

    qs = dict(request.query_params)
    qs.pop("page", None)
    qs.pop("limit", None)
    qs_str = urlencode(qs)
    base_url = request.url.path + (("?" + qs_str) if qs_str else "")
    ctx = build_pagination(total, page, limit)
    ctx["base_url"] = base_url
    ctx["sep"] = "&" if qs_str else "?"
    ctx["page_items"] = _page_items(ctx["total_pages"], ctx["page"])
    return ctx


def _page_items(total_pages: int, current: int) -> list:
    """生成要展示的页码（含省略号占位 None）。"""
    if total_pages <= 7:
        return list(range(1, total_pages + 1))
    items = [1]
    if current > 3:
        items.append(None)
    start = max(2, current - 1)
    end = min(total_pages - 1, current + 1)
    for p in range(start, end + 1):
        items.append(p)
    if current < total_pages - 2:
        items.append(None)
    items.append(total_pages)
    return items


def flash(request: Request, msg: str, msg_type: str = "success"):
    """设置一次性 flash 消息。"""
    session = request.session
    msgs = session.get("_flash", [])
    if isinstance(msgs, dict):
        msgs = [msgs]
    msgs.append({"type": msg_type, "msg": msg})
    session["_flash"] = msgs
