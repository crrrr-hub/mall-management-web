"""登录认证服务：验证码、账号校验、防爆破、会话数据构建。"""
import time

from app.core.config import settings
from app.core.db import get_one, query
from app.core.security import audit, verify_password
from app.models.tables import MANAGER, ROLE
from app.services.permission_service import get_role_data_scope
from app.utils import captcha


# 防爆破计数：key -> {"count": n, "lock_until": ts}
_fail_counter = {}


def _fail_key(username, ip):
    return f"{ip}:{username}"


def is_locked(username, ip) -> int:
    """返回剩余锁定秒数（0 表示未锁定）。"""
    key = _fail_key(username, ip)
    info = _fail_counter.get(key)
    if info and info["lock_until"] > time.time():
        return int(info["lock_until"] - time.time())
    return 0


def _register_fail(username, ip):
    key = _fail_key(username, ip)
    info = _fail_counter.get(key, {"count": 0, "lock_until": 0})
    info["count"] += 1
    if info["count"] >= settings.LOGIN_MAX_FAIL:
        info["lock_until"] = time.time() + settings.LOGIN_LOCK_SECONDS
        info["count"] = 0
    _fail_counter[key] = info


def _clear_fail(username, ip):
    _fail_counter.pop(_fail_key(username, ip), None)


def authenticate(username, password, captcha_input, ip) -> dict or str:
    """校验验证码 -> 账号 -> 密码 -> 状态。

    成功返回用户 dict；失败返回错误字符串。
    """
    # 1. 验证码
    if not captcha.check_code(captcha_input):
        return "验证码错误"

    # 2. 防爆破
    remain = is_locked(username, ip)
    if remain > 0:
        return f"账号已被锁定，请 {remain} 秒后重试"

    # 3. 用户名存在
    manager = get_one(
        f"SELECT * FROM {MANAGER} WHERE username = %s LIMIT 1", (username,)
    )
    if not manager:
        _register_fail(username, ip)
        return "用户名或密码错误"

    # 4. 密码
    if not verify_password(password, manager["password"]):
        _register_fail(username, ip)
        return "用户名或密码错误"

    # 5. 状态
    if not manager["status"]:
        return "账号已被禁用"
    role = get_one(f"SELECT * FROM {ROLE} WHERE id = %s", (manager["role_id"],))
    if not role or not role["status"]:
        return "账号已被禁用"

    _clear_fail(username, ip)
    manager["_role"] = role
    return manager


def build_session(user: dict) -> dict:
    """根据登录用户构建最小会话内容（权限/菜单按每次请求动态重建）。"""
    role = user["_role"]
    is_super = int(user.get("is_super") or 0)
    data_scope = get_role_data_scope(user["role_id"])
    return {
        "user_id": user["id"],
        "username": user["username"],
        "role_id": user["role_id"],
        "is_super": is_super,
        "data_scope": data_scope,
        "dept_id": int(user.get("dept_id") or 0),
    }


def record_login_success(user: dict, ip: str):
    audit(user["username"], "login", f"ip={ip}")


def record_login_fail(username: str, ip: str, reason: str):
    audit(username, "login_fail", f"ip={ip} reason={reason}")
