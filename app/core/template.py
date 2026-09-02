"""Jinja2 模板单例。"""
import json

from fastapi.templating import Jinja2Templates

from app.core.config import settings


templates = Jinja2Templates(directory=str(settings.BASE_DIR / "app" / "templates"))


def _json_default(obj):
    try:
        import decimal

        if isinstance(obj, decimal.Decimal):
            return float(obj)
    except Exception:
        pass
    return str(obj)


# 对 Decimal 等类型安全的 JSON 序列化过滤器（供 <script> 初始化使用）
templates.env.filters["jsonx"] = lambda obj: json.dumps(
    obj, ensure_ascii=False, default=_json_default
)
