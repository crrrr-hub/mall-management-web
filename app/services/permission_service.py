"""权限服务：获取 URL 集合、构建菜单、数据权限过滤子句。"""
import logging
import time

from app.core.config import settings
from app.core.db import get_one, query
from app.core.security import audit
from app.models.tables import ACCESS, ROLE, ROLE_ACCESS, SCOPE_TABLES

logger = logging.getLogger(__name__)

# 轻量 TTL 缓存（避免每个请求重复查询权限数据）
_URLS_CACHE = {}
_TREE_CACHE = {}
_CACHE_TTL = 60


def _cache_get(cache, key, ttl):
    item = cache.get(key)
    if item and item[0] > time.time():
        return item[1]
    return None


def get_user_urls(role_id: int) -> dict:
    """返回某角色有权访问的 URL 集合。"""
    cached = _cache_get(_URLS_CACHE, role_id, _CACHE_TTL)
    if cached is not None:
        return cached
    rows = query(
        f"""SELECT a.url FROM {ACCESS} a
            INNER JOIN {ROLE_ACCESS} ra ON ra.access_id = a.id
            WHERE ra.role_id = %s AND a.status = 1 AND a.url != '' """,
        (role_id,),
    )
    urls = {r["url"].strip("/") for r in rows if r.get("url")}
    urls.discard("")
    _URLS_CACHE[role_id] = (time.time() + _CACHE_TTL, urls)
    return urls


def get_role_data_scope(role_id: int) -> int:
    row = get_one(f"SELECT data_scope FROM {ROLE} WHERE id = %s", (role_id,))
    return int(row["data_scope"]) if row else settings.DATA_SCOPE_ALL


def get_all_access(status_only=True):
    where = "WHERE status = 1 " if status_only else ""
    return query(f"SELECT * FROM {ACCESS} {where} ORDER BY sort, id")


def build_menu(role_id=None, is_super=False, urls=None) -> list:
    """构建左侧菜单树：模块（type=1）-> 菜单（type=2）。

    超级管理员返回全部启用模块；普通管理员根据 urls 过滤。
    """
    rows = _cache_get(_TREE_CACHE, "tree", _CACHE_TTL)
    if rows is None:
        rows = query(
            f"SELECT * FROM {ACCESS} WHERE type IN (1,2) AND status = 1 ORDER BY sort, id"
        )
        _TREE_CACHE["tree"] = (time.time() + _CACHE_TTL, rows)
    if is_super:
        urls = None  # 全部
    modules = []
    by_id = {}
    for r in rows:
        r["children"] = []
        by_id[r["id"]] = r
        if r["type"] == 1:
            modules.append(r)

    for r in rows:
        if r["type"] == 2:
            # 权限过滤：普通管理员需要 URL 在权限集合内
            if urls is not None:
                url = r.get("url") or ""
                if url.strip("/") not in urls:
                    continue
            parent = by_id.get(r["module_id"])
            if parent:
                parent["children"].append(r)

    # 仅保留有子菜单的模块（超级管理员全部保留）
    if urls is not None:
        modules = [m for m in modules if m["children"]]
    return modules


def build_scope_clause(table_name: str, user: dict, alias: str = None) -> str:
    """数据权限子句。

    data_scope=1（本部门）：AND <table>.dept_id = <当前管理员 dept_id>
    data_scope=2（全部）：不加过滤
    data_scope=0（预留）：按 2 处理并记录告警日志
    """
    if table_name not in SCOPE_TABLES:
        return ""
    col = f"{alias or table_name}.dept_id"
    data_scope = int(user.get("data_scope") or settings.DATA_SCOPE_ALL)
    if data_scope == settings.DATA_SCOPE_ALL:
        return ""
    if data_scope == settings.DATA_SCOPE_DEPT:
        dept_id = int(user.get("dept_id") or 0)
        return f" AND {col} = {dept_id} "
    if data_scope == settings.DATA_SCOPE_SELF:
        logger.warning(
            "data_scope=0 尚未启用，按 data_scope=2（全部）处理。table=%s operator=%s",
            table_name,
            user.get("username"),
        )
        audit(user.get("username", ""), "data_scope_warning", f"table={table_name}")
        return ""
    return ""
