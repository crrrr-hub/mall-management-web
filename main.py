"""红星商城后台管理系统应用入口。"""
from fastapi import FastAPI
from fastapi.requests import Request
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.api import (
    access,
    category,
    comment,
    coupon,
    focus,
    goods,
    login,
    mall,
    manager,
    order,
    portal,
    role,
    statistics,
    user,
)
from app.api.home import router as home_router
from app.core.config import settings
from app.core.deps import AuthMiddleware, render
from app.core.security import init_logging

init_logging()

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

# 静态资源
app.mount("/static", StaticFiles(directory=str(settings.BASE_DIR / "app" / "static")), name="static")

# 会话 & 鉴权中间件（后注册者在外层：先注册 Auth，再注册 Session，使 Session 先运行）
app.add_middleware(AuthMiddleware)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET_KEY,
    session_cookie=settings.SESSION_COOKIE_NAME,
    max_age=settings.SESSION_MAX_AGE,
    same_site=settings.SESSION_COOKIE_SAMESITE,
    https_only=settings.SESSION_COOKIE_HTTPS_ONLY,
)

# 路由
app.include_router(login.router)
app.include_router(home_router)
app.include_router(manager.router)
app.include_router(role.router)
app.include_router(access.router)
app.include_router(focus.router)
app.include_router(category.router)
app.include_router(goods.router)
app.include_router(comment.router)
app.include_router(user.router)
app.include_router(order.router)
app.include_router(coupon.router)
app.include_router(statistics.router)
app.include_router(portal.router)
app.include_router(mall.router)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    mapping = {403: "error/403.html", 404: "error/404.html", 405: "error/405.html"}
    template = mapping.get(exc.status_code)
    if template:
        return render(request, template, {}, status_code=exc.status_code)
    return render(request, "error/404.html", {}, status_code=exc.status_code)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
