"""登录认证路由：登录页、验证码、登录提交、退出。"""
from fastapi import APIRouter, Form, Request
from fastapi.responses import Response

from app.core.deps import flash, redirect, render
from app.services import auth_service
from app.utils import captcha

router = APIRouter()


@router.get("/login")
def login_page(request: Request):
    return render(request, "login.html", {"login_error": None, "username": ""})


@router.get("/captcha")
def captcha_image():
    code = captcha.make_code()
    captcha.gc()
    img = captcha.generate_image(code)
    return Response(content=img, media_type="image/png")


@router.post("/login")
async def do_login(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    captcha_code: str = Form(""),
):
    ip = request.client.host if request.client else "0.0.0.0"
    # 兼容表单字段名 captcha / captcha_code
    if not captcha_code:
        form = await request.form()
        captcha_code = form.get("captcha", "")
        username = username or form.get("username", "")
        password = password or form.get("password", "")

    user = auth_service.authenticate(username, password, captcha_code, ip)
    if isinstance(user, str):
        auth_service.record_login_fail(username, ip, user)
        return render(request, "login.html", {"login_error": user, "username": username})

    auth_service.record_login_success(user, ip)
    session_data = auth_service.build_session(user)
    import secrets

    session_data["csrf_token"] = secrets.token_hex(16)
    request.session.update(session_data)
    flash(request, "登录成功", "success")
    return redirect("/")


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return redirect("/login")
