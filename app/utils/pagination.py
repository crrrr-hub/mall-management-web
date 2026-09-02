"""分页辅助与时间格式化。"""
import time

from app.core.config import settings


def normalize_page_limit(page, limit):
    """规范化分页参数：page>=1，limit 限制在 [1, MAX_LIMIT]。"""
    try:
        page = int(page)
    except (TypeError, ValueError):
        page = settings.DEFAULT_PAGE
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = settings.DEFAULT_LIMIT
    page = max(1, page)
    limit = min(max(1, limit), settings.MAX_LIMIT)
    return page, limit


def build_pagination(total, page, limit):
    """构建分页上下文。"""
    total_pages = max(1, (total + limit - 1) // limit)
    if page > total_pages:
        page = total_pages
    start = (page - 1) * limit
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "start": start,
        "has_prev": page > 1,
        "has_next": page < total_pages,
    }


def fmt_time(ts):
    """时间戳 -> 'YYYY-MM-DD HH:MM:SS'。"""
    if not ts:
        return ""
    try:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(ts)))
    except Exception:
        return str(ts)


def mask_mobile(phone):
    """手机号脱敏：138****5678。"""
    if not phone:
        return ""
    phone = str(phone)
    if len(phone) >= 7:
        return phone[:3] + "****" + phone[-4:]
    return phone
