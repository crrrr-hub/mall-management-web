"""端到端冒烟测试（只读，不写数据）。

前置：已初始化数据库并启动服务，且设置环境变量 SHOP_FIXED_CAPTCHA=test。
    python scripts/init_db.py --reset
    $env:SHOP_FIXED_CAPTCHA='test'; python -m uvicorn main:app --host 127.0.0.1 --port 8000
    python scripts/test_smoke.py
"""
import sys
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

BASE = "http://127.0.0.1:8000"
PASS = []
FAIL = []


def check(name, ok, detail=""):
    if ok:
        PASS.append(name)
        print(f"[PASS] {name}")
    else:
        FAIL.append(name)
        print(f"[FAIL] {name} {detail}")


def opener():
    jar = CookieJar()
    return build_opener(HTTPCookieProcessor(jar)), jar


def send(op, path, method="GET", data=None, headers=None):
    headers = headers or {}
    req = Request(BASE + path, data=data, method=method, headers=headers)
    try:
        r = op.open(req)
        return r.status, r.read(), r.geturl()
    except HTTPError as e:
        return e.code, e.read(), e.geturl()


def get(op, path):
    return send(op, path)


def login(op, username="admin", password="123456"):
    data = urlencode({"username": username, "password": password, "captcha": "test"}).encode()
    return send(op, "/login", method="POST", data=data, headers={"Referer": BASE + "/login"})


def test_login():
    op, _ = opener()
    code, _, _ = get(op, "/login")
    check("AC 登录页可访问", code == 200)
    code, _, url = get(op, "/")
    check("AC 未登录重定向登录页", code == 200 and "/login" in url)
    status, _, url = login(op)
    check("AC 登录成功重定向首页", status == 200 and url.rstrip("/").endswith(BASE))
    code, _, _ = get(op, "/")
    check("AC 登录后访问首页成功", code == 200)
    return op


def test_pages(op):
    pages = [
        "/manager", "/role", "/access", "/focus", "/category", "/goods",
        "/comment", "/user", "/order", "/coupon", "/statistics",
    ]
    for p in pages:
        code, _, _ = get(op, p)
        check(f"AC 页面可访问 {p}", code == 200)


def test_permission():
    op, _ = opener()
    login(op, "lisi")
    code, _, _ = get(op, "/goods")
    check("AC 越权拦截（lisi 访问 goods 403）", code == 403)
    code, _, _ = get(op, "/manager")
    check("AC 越权拦截（lisi 访问 manager 403）", code == 403)
    code, _, _ = get(op, "/user")
    check("AC 客服可访问用户页", code == 200)


def test_write_405(op):
    for path in ["/manager/doAdd", "/role/doAuth", "/goods/delete", "/order/refund"]:
        code, _, _ = get(op, path)
        check(f"AC 写操作 GET 返回 405 {path}", code == 405)


def test_pagination(op):
    code, _, _ = get(op, "/goods?limit=9999")
    check("AC 分页上限截断（limit=9999 仍可访问）", code == 200)
    code, _, _ = get(op, "/manager?page=1&limit=100")
    check("AC 分页 100 条正常", code == 200)


def test_statistics(op):
    for path in ["/statistics/sales?days=7", "/statistics/goods", "/statistics/order", "/statistics/user"]:
        code, body, _ = get(op, path)
        check(f"AC 统计接口 JSON {path}", code == 200 and b'"code":0' in body)


def test_logout(op):
    code, _, url = get(op, "/logout")
    check("AC 退出重定向登录", code == 200 and "/login" in url)


def main():
    op = test_login()
    test_pages(op)
    test_permission()
    test_write_405(op)
    test_pagination(op)
    test_statistics(op)
    test_logout(op)
    print(f"\n结果：通过 {len(PASS)}，失败 {len(FAIL)}")
    if FAIL:
        sys.exit(1)


if __name__ == "__main__":
    main()
