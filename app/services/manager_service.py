"""后台用户（管理员）管理服务。"""
import re
import time

from app.core.db import execute, get_one, query
from app.core.security import hash_password
from app.models.tables import MANAGER, ROLE
from app.utils.pagination import normalize_page_limit


def list_managers(page, limit, keyword=""):
    page, limit = normalize_page_limit(page, limit)
    where = "WHERE 1=1 "
    args = []
    if keyword:
        where += "AND (m.username LIKE %s OR m.mobile LIKE %s) "
        args += [f"%{keyword}%", f"%{keyword}%"]
    total = query(
        f"SELECT COUNT(*) n FROM {MANAGER} m {where}", tuple(args)
    )[0]["n"]
    rows = query(
        f"""SELECT m.*, r.title AS role_title FROM {MANAGER} m
            LEFT JOIN {ROLE} r ON r.id = m.role_id
            {where} ORDER BY m.id DESC LIMIT %s OFFSET %s""",
        tuple(args) + (limit, (page - 1) * limit),
    )
    return rows, total, page, limit


def get_manager(manager_id):
    return get_one(f"SELECT * FROM {MANAGER} WHERE id=%s", (manager_id,))


def validate_manager(data, manager_id=None, check_password=True):
    """返回 (errors, cleaned)。"""
    errors = {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    mobile = (data.get("mobile") or "").strip()
    email = (data.get("email") or "").strip()
    role_id = (data.get("role_id") or "").strip()
    status = int(data.get("status") or 1)

    if not username:
        errors["username"] = "用户名不能为空"
    else:
        row = get_one(f"SELECT id FROM {MANAGER} WHERE username=%s", (username,))
        if row and (not manager_id or row["id"] != manager_id):
            errors["username"] = "用户名已存在"

    if check_password and (not password or len(password) < 6):
        errors["password"] = "密码至少 6 位"
    if check_password is False and password and len(password) < 6:
        errors["password"] = "密码至少 6 位"

    if not re.fullmatch(r"\d{11}", mobile):
        errors["mobile"] = "手机号必须为 11 位数字"
    if not re.fullmatch(r"[^@]+@[^@]+\.[^@]+", email):
        errors["email"] = "邮箱格式不正确"
    if not role_id:
        errors["role_id"] = "请选择角色"
    return errors, {
        "username": username,
        "password": password,
        "mobile": mobile,
        "email": email,
        "role_id": int(role_id) if role_id else 0,
        "status": status,
    }


def create_manager(data):
    aff, lastid = execute(
        f"""INSERT INTO {MANAGER}
            (username,password,mobile,email,status,role_id,add_time,is_super,dept_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,0,0)""",
        (
            data["username"],
            hash_password(data["password"]),
            data["mobile"],
            data["email"],
            data["status"],
            data["role_id"],
            int(time.time()),
        ),
    )
    return lastid


def update_manager(manager_id, data):
    fields = ["mobile=%s", "email=%s", "status=%s", "role_id=%s"]
    args = [data["mobile"], data["email"], data["status"], data["role_id"]]
    if data.get("password"):
        fields.append("password=%s")
        args.append(hash_password(data["password"]))
    args.append(manager_id)
    execute(f"UPDATE {MANAGER} SET {', '.join(fields)} WHERE id=%s", tuple(args))


def delete_manager(manager_id):
    execute(f"DELETE FROM {MANAGER} WHERE id=%s", (manager_id,))


def toggle_status(manager_id):
    row = get_one(f"SELECT status FROM {MANAGER} WHERE id=%s", (manager_id,))
    if row:
        execute(
            f"UPDATE {MANAGER} SET status=%s WHERE id=%s",
            (0 if row["status"] else 1, manager_id),
        )
