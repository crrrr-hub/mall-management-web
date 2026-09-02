"""角色管理服务。"""
import time

from app.core.db import execute, get_one, query, transaction
from app.models.tables import ACCESS, MANAGER, ROLE, ROLE_ACCESS
from app.utils.pagination import normalize_page_limit


def list_roles(page, limit):
    page, limit = normalize_page_limit(page, limit)
    total = query(f"SELECT COUNT(*) n FROM {ROLE}")[0]["n"]
    rows = query(f"SELECT * FROM {ROLE} ORDER BY id LIMIT %s OFFSET %s", (limit, (page - 1) * limit))
    for r in rows:
        r["manager_count"] = query(
            f"SELECT COUNT(*) n FROM {MANAGER} WHERE role_id=%s", (r["id"],)
        )[0]["n"]
    return rows, total, page, limit


def get_role(role_id):
    return get_one(f"SELECT * FROM {ROLE} WHERE id=%s", (role_id,))


def validate(data, role_id=None):
    errors = {}
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    status = int(data.get("status") or 1)
    data_scope = int(data.get("data_scope") or 2)
    if data_scope not in (1, 2):
        data_scope = 2
    if not title:
        errors["title"] = "角色名称不能为空"
    else:
        row = get_one(f"SELECT id FROM {ROLE} WHERE title=%s", (title,))
        if row and (not role_id or row["id"] != role_id):
            errors["title"] = "角色名称已存在"
    return errors, {
        "title": title,
        "description": description,
        "status": status,
        "data_scope": data_scope,
    }


def create(data):
    _, lastid = execute(
        f"INSERT INTO {ROLE} (title,description,status,add_time,data_scope) VALUES (%s,%s,%s,%s,%s)",
        (data["title"], data["description"], data["status"], int(time.time()), data["data_scope"]),
    )
    return lastid


def update(role_id, data):
    execute(
        f"UPDATE {ROLE} SET title=%s,description=%s,status=%s,data_scope=%s WHERE id=%s",
        (data["title"], data["description"], data["status"], data["data_scope"], role_id),
    )


def delete(role_id):
    execute(f"DELETE FROM {ROLE} WHERE id=%s", (role_id,))


def is_referenced(role_id):
    return query(f"SELECT COUNT(*) n FROM {MANAGER} WHERE role_id=%s", (role_id,))[0]["n"] > 0


def get_access_tree():
    """返回模块 -> 菜单 -> 操作 的权限树。"""
    rows = query(f"SELECT * FROM {ACCESS} WHERE status=1 ORDER BY type, module_id, sort, id")
    modules = []
    by_id = {}
    for r in rows:
        r["children"] = []
        if r["type"] == 1:
            modules.append(r)
            by_id[r["id"]] = r
    for r in rows:
        if r["type"] in (2, 3):
            parent = by_id.get(r["module_id"])
            if parent:
                parent["children"].append(r)
    return modules


def get_role_access_ids(role_id):
    rows = query(f"SELECT access_id FROM {ROLE_ACCESS} WHERE role_id=%s", (role_id,))
    return {r["access_id"] for r in rows}


def save_auth(role_id, access_ids):
    with transaction() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM role_access WHERE role_id=%s", (role_id,))
        for aid in access_ids or []:
            cur.execute(
                "INSERT INTO role_access (role_id, access_id) VALUES (%s,%s)",
                (role_id, aid),
            )
