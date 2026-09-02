"""权限（access）管理服务。"""
import time

from app.core.db import execute, get_one, query
from app.models.tables import ACCESS, ROLE, ROLE_ACCESS


def get_tree_flat():
    """返回带深度的权限树形数据（模块->菜单/操作）。"""
    rows = query(f"SELECT * FROM {ACCESS} ORDER BY type, module_id, sort, id")
    modules = []
    by_id = {}
    for r in rows:
        r["children"] = []
        if r["type"] == 1:
            modules.append(r)
            by_id[r["id"]] = r
    flat = []
    for mod in modules:
        mod["depth"] = 0
        flat.append(mod)
        for child in mod["children"]:
            child["depth"] = 1
            flat.append(child)
    # 补充未挂在模块下的孤儿节点（type=2/3 但找不到父模块）
    seen = {r["id"] for r in flat}
    for r in rows:
        if r["type"] != 1 and r["id"] not in seen:
            r["depth"] = 1
            flat.append(r)
    return flat


def get_access(access_id):
    return get_one(f"SELECT * FROM {ACCESS} WHERE id=%s", (access_id,))


def get_children(access_id):
    return query(f"SELECT COUNT(*) n FROM {ACCESS} WHERE module_id=%s", (access_id,))[0]["n"]


def get_affected_roles(access_id):
    rows = query(
        f"""SELECT r.title FROM {ROLE} r
            INNER JOIN {ROLE_ACCESS} ra ON ra.role_id = r.id
            WHERE ra.access_id = %s""",
        (access_id,),
    )
    return [r["title"] for r in rows]


def validate(data, access_id=None):
    errors = {}
    module_name = (data.get("module_name") or "").strip()
    action_name = (data.get("action_name") or "").strip()
    url = (data.get("url") or "").strip()
    try:
        atype = int(data.get("type") or 1)
    except (TypeError, ValueError):
        atype = 1
    try:
        module_id = int(data.get("module_id") or 0)
    except (TypeError, ValueError):
        module_id = 0
    try:
        sort = int(data.get("sort") or 100)
    except (TypeError, ValueError):
        sort = 100
    status = int(data.get("status") or 1)

    if atype not in (1, 2, 3):
        errors["type"] = "类型不正确"
    if not module_name:
        errors["module_name"] = "模块名称不能为空"
    if atype == 1:
        module_id = 0
    if atype == 3 and not url:
        errors["url"] = "操作类型必须填写 URL"
    if not action_name:
        action_name = module_name
    if errors:
        return errors, None
    return errors, {
        "module_name": module_name,
        "action_name": action_name,
        "url": url,
        "type": atype,
        "module_id": module_id,
        "sort": sort,
        "status": status,
    }


def create(data):
    _, lastid = execute(
        f"""INSERT INTO {ACCESS} (module_name,type,action_name,url,module_id,sort,description,add_time,status)
            VALUES (%s,%s,%s,%s,%s,%s,'',%s,%s)""",
        (
            data["module_name"],
            data["type"],
            data["action_name"],
            data["url"],
            data["module_id"],
            data["sort"],
            int(time.time()),
            data["status"],
        ),
    )
    return lastid


def update(access_id, data):
    execute(
        f"""UPDATE {ACCESS} SET module_name=%s,type=%s,action_name=%s,url=%s,module_id=%s,sort=%s,status=%s
            WHERE id=%s""",
        (
            data["module_name"],
            data["type"],
            data["action_name"],
            data["url"],
            data["module_id"],
            data["sort"],
            data["status"],
            access_id,
        ),
    )


def delete(access_id):
    execute(f"DELETE FROM {ACCESS} WHERE id=%s", (access_id,))


def delete_role_access(access_id):
    execute(f"DELETE FROM {ROLE_ACCESS} WHERE access_id=%s", (access_id,))
