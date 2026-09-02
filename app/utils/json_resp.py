"""统一 JSON 响应：对 Decimal 等做安全序列化。"""
import decimal

from fastapi.responses import JSONResponse


def _convert(obj):
    if isinstance(obj, decimal.Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {k: _convert(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_convert(v) for v in obj]
    return obj


def ok(data=None, msg="ok"):
    return JSONResponse(_convert({"code": 0, "msg": msg, "data": data}))


def fail(msg, data=None):
    return JSONResponse(_convert({"code": 1, "msg": msg, "data": data}))
