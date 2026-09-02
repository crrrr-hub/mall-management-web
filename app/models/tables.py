"""表名常量，避免 SQL 拼接时写错字符串。"""


class T:
    MANAGER = "manager"
    ROLE = "role"
    ACCESS = "access"
    ROLE_ACCESS = "role_access"
    DEPT = "dept"
    FOCUS = "focus"
    CATEGORY = "category"
    GOODS = "goods"
    GOODS_ATTR = "goods_attr"
    GOODS_ATTR_VALUE = "goods_attr_value"
    GOODS_IMAGE = "goods_image"
    GOODS_COMMENT = "goods_comment"
    USER = "user"
    ADDRESS = "address"
    ORDER = "`order`"
    ORDER_GOODS = "order_goods"
    ORDER_LOG = "order_log"
    COUPON = "coupon"
    USER_COUPON = "user_coupon"
    CART = "cart"


# 需要参与数据权限过滤的表（配置中同步维护）
SCOPE_TABLES = (T.GOODS, T.ORDER)

# 模块层导出（供路由/服务直接引用）
MANAGER = T.MANAGER
ROLE = T.ROLE
ACCESS = T.ACCESS
ROLE_ACCESS = T.ROLE_ACCESS
DEPT = T.DEPT
FOCUS = T.FOCUS
CATEGORY = T.CATEGORY
GOODS = T.GOODS
GOODS_ATTR = T.GOODS_ATTR
GOODS_ATTR_VALUE = T.GOODS_ATTR_VALUE
GOODS_IMAGE = T.GOODS_IMAGE
GOODS_COMMENT = T.GOODS_COMMENT
USER = T.USER
ADDRESS = T.ADDRESS
ORDER = T.ORDER
ORDER_GOODS = T.ORDER_GOODS
ORDER_LOG = T.ORDER_LOG
COUPON = T.COUPON
USER_COUPON = T.USER_COUPON
CART = T.CART
