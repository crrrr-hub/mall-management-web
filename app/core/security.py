"""密码工具（bcrypt + MD5 兼容）与关键操作审计日志。"""
import hashlib
import logging
import time

import bcrypt

from app.core.config import settings


def hash_password(plain: str) -> str:
    """新密码一律使用 bcrypt 存储。"""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def _md5(plain: str) -> str:
    return hashlib.md5(plain.encode("utf-8")).hexdigest()


def verify_password(plain: str, stored: str) -> bool:
    """先尝试 bcrypt，失败则用 MD5 兜底（兼容存量账号）。"""
    if not plain or not stored:
        return False
    try:
        if bcrypt.checkpw(plain.encode("utf-8"), stored.encode("utf-8")):
            return True
    except ValueError:
        pass
    return _md5(plain) == stored.lower()


def md5(plain: str) -> str:
    return _md5(plain)


_audit_logger = None


def get_audit_logger() -> logging.Logger:
    """关键操作日志记录器（logs/app.log）。"""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = logging.getLogger("hongxing.audit")
        if not _audit_logger.handlers:
            settings.LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            handler = logging.FileHandler(settings.LOG_PATH, encoding="utf-8")
            handler.setFormatter(
                logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
            )
            _audit_logger.addHandler(handler)
            _audit_logger.setLevel(logging.INFO)
            _audit_logger.propagate = False
    return _audit_logger


def audit(operator: str, action: str, remark: str = ""):
    """记录关键操作日志。"""
    get_audit_logger().info(
        "operator=%s action=%s remark=%s ts=%s", operator, action, remark, int(time.time())
    )


def init_logging():
    """初始化基础日志。"""
    root = logging.getLogger()
    if not root.handlers:
        settings.LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=settings.LOG_PATH,
            level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            encoding="utf-8",
        )
