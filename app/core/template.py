"""Jinja2 模板单例。"""
import decimal
import json

from fastapi.templating import Jinja2Templates

from app.core.config import settings


templates = Jinja2Templates(directory=str(settings.BASE_DIR / "app" / "templates"))


def _json_default(obj):
    try:
        if isinstance(obj, decimal.Decimal):
            return float(obj)
    except Exception:
        pass
    return str(obj)


# 对 Decimal 等类型安全的 JSON 序列化过滤器（供 <script> 初始化使用）
templates.env.filters["jsonx"] = lambda obj: json.dumps(
    obj, ensure_ascii=False, default=_json_default
)


def _fmt_money(value) -> str:
    """金额格式化：Decimal/float -> 千分位两位小数，如 6,999.00。"""
    try:
        num = decimal.Decimal(str(value))
        return f"{num:,.2f}"
    except Exception:
        return str(value)


# 前台/后台统一金额展示
templates.env.filters["money"] = _fmt_money
