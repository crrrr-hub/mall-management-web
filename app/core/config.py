"""全局配置（数据库 / 会话 / 验证码 / 防爆破 / 上传 / 分页 / 路径白名单）。"""
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings:
    """集中管理所有配置项。"""

    # ---- 应用 ----
    APP_NAME = "红星商城后台管理系统"
    DEBUG = True
    BASE_DIR = BASE_DIR

    # ---- 数据库 ----
    DB_HOST = "127.0.0.1"
    DB_PORT = 3306
    DB_USER = "root"
    DB_PASSWORD = "123456"
    DB_NAME = "hongxingshop"
    DB_CHARSET = "utf8mb4"
    DB_POOL_MIN = 1
    DB_POOL_MAX = 10

    # ---- 会话 ----
    SESSION_SECRET_KEY = "hongxingshop-2f8c4a1e9b7d-session-secret"
    SESSION_MAX_AGE = 7200
    SESSION_COOKIE_NAME = "hxsession"
    SESSION_COOKIE_HTTPS_ONLY = False
    SESSION_COOKIE_SAMESITE = "lax"

    # ---- 验证码 ----
    CAPTCHA_LENGTH = 4
    CAPTCHA_EXPIRE_SECONDS = 300  # 5 分钟
    CAPTCHA_WIDTH = 120
    CAPTCHA_HEIGHT = 40
    # 测试环境固定验证码：设置环境变量 SHOP_FIXED_CAPTCHA=test 时固定为 test
    FIXED_CAPTCHA = None

    # ---- 防爆破 ----
    LOGIN_MAX_FAIL = 5
    LOGIN_LOCK_SECONDS = 60

    # ---- 上传 ----
    UPLOAD_DIR = BASE_DIR / "app" / "static" / "upload"
    UPLOAD_ALLOWED_EXTS = ("jpg", "jpeg", "png", "webp")
    UPLOAD_MAX_SIZE = 2 * 1024 * 1024  # 2MB

    # ---- 分页 ----
    DEFAULT_PAGE = 1
    DEFAULT_LIMIT = 10
    MAX_LIMIT = 100

    # ---- 路径 ----
    # 免登录态校验白名单
    WHITELIST_PATHS = ("/login", "/captcha")
    WHITELIST_PREFIXES = ("/static/", "/api/", "/mall")
    # 登录即可访问（无需权限点）
    LOGIN_ONLY_PATHS = ("", "index", "logout")

    # ---- 日志 ----
    LOG_PATH = BASE_DIR / "logs" / "app.log"
    LOG_LEVEL = "INFO"

    # ---- 数据权限档位 ----
    DATA_SCOPE_SELF = 0
    DATA_SCOPE_DEPT = 1
    DATA_SCOPE_ALL = 2

    # 带有部门字段、参与数据权限过滤的业务表
    SCOPE_TABLES = ("goods", "order")

    # ---- 订单状态 ----
    ORDER_STATUS = {
        "待支付": 1,
        "已支付": 2,
        "已发货": 3,
        "已完成": 4,
        "已取消": 5,
        "退款中": 6,
        "已退款": 7,
    }

    # 关键操作（需要校验 X-CSRF-Token）
    CSRF_CRITICAL_OPERATIONS = ("doauth", "delete", "refund")


settings = Settings()


def load_settings_env():
    """从环境变量装载可选配置（例如固定验证码）。"""
    import os

    fixed = os.environ.get("SHOP_FIXED_CAPTCHA")
    if fixed:
        settings.FIXED_CAPTCHA = fixed


load_settings_env()
