# 商城后台管理系统（hongxingshop）

为“小米商城”风格前台提供完整后台能力的服务端渲染（SSR）管理系统，
覆盖商品 / 分类 / 订单 / 轮播图 / 用户 / 优惠券 / 评价 / 统计等业务，
并实现基于“用户-角色-权限”（RBAC）的四级权限体系：菜单权限、按钮权限、
接口权限、数据权限。

## 技术栈
| 层次 | 技术 |
| --- | --- |
| 后端 | FastAPI |
| 模板 | Jinja2（SSR） |
| 数据库 | MySQL 5.7+ / 8.0（utf8mb4） |
| DB 驱动 | PyMySQL + 内置线程安全连接池（离线环境等价替代 DBUtils） |
| 表单 | python-multipart |
| 密码 | bcrypt（新密码），兼容 MD5（存量） |
| 验证码 | Pillow |
| 会话 | Starlette SessionMiddleware（签名 Cookie，HttpOnly，2 小时） |
| 前端 | 自研 admin.css + common.js（不引入 Bootstrap / jQuery / ECharts） |

> 说明：规格要求使用 PyMySQL + DBUtils 连接池。由于部分离线环境无法安装
> `DBUtils`，本项目在 `app/core/db.py` 实现了一个行为等价的轻量连接池
> （最小 1 / 最大 10，惰性创建、健康检查、事务封装）。如需在线安装，
> `requirements.txt` 已包含 `DBUtils>=3.0`。

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 初始化数据库
```bash
python scripts/init_db.py            # 幂等初始化（建库+建表+种子数据）
python scripts/init_db.py --reset    # 丢弃并重建
```
默认连接：`127.0.0.1:3306`，用户 `root`，密码 `123456`，库名 `hongxingshop`。
如需修改，编辑 `app/core/config.py` 中的 `Settings`。

### 3. 启动服务
```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```
浏览器访问 http://127.0.0.1:8000

### 4. 预置账号
| 账号 | 密码 | 角色 | 备注 |
| --- | --- | --- | --- |
| admin | 123456 | 超级管理员（is_super=1） | 全部权限 |
| zhangsan | 123456 | 运营部门（role_id=17） | 轮播/分类/商品/订单/优惠券/统计（数据权限=本部门） |
| lisi | 123456 | 客服部门（role_id=18） | 订单/前台用户/评价 |

## 演示数据规模
`python scripts/init_db.py` 会依次执行：初始化 → 扩展商品（12 件 + 本地图） →
应用 92.商城 设计图 → 大数据种子。最终数据库为：
- 两级商品分类 24 个（手机数码 / 家用电器 / 电脑办公 / 穿戴数码 / 数码配件，各含二级分类）。
- 商品 140 件（含真实设计图与本地生成图），每件含规格值与图库；已依据 92.商城 产品图
  为每张可用的产品图补齐对应商品，并清理缺失图片的商品。
- 前台用户 15 个、收货地址 15 条、商品评价 55 条、订单 55 笔（含明细与操作日志，状态分布均匀）。

可选：`python scripts/seed_big_data.py` 追加分类/商品/评价/订单，
`python scripts/generate_products_from_images.py` 依据产品图补齐商品，
`python scripts/init_db.py --reset` 重置全量演示数据。

## 目录结构
```
shop_project_manager/             # 即本项目根目录
├── app/
│   ├── api/                      # 路由层（login/manager/role/access/focus/category/goods/
│   │                             #   comment/user/order/coupon/statistics/portal）
│   ├── core/                     # config/db/security/template/deps
│   ├── models/                   # 表结构常量
│   ├── services/                 # 业务逻辑层
│   ├── templates/                # Jinja2 模板（layout/components 等）
│   ├── static/                   # admin.css / common.js / upload
│   └── utils/                    # captcha/crypto/pagination/upload/order_no/export/json_resp
├── db/init.sql                   # 建库+建表+全部种子数据
├── logs/app.log                  # 关键操作+异常日志
├── scripts/
│   ├── init_db.py                # 一键初始化（含 --reset）
│   └── test_smoke.py             # 端到端冒烟测试
├── main.py                       # 应用入口
├── requirements.txt
└── README.md
```

## 功能清单
- 登录认证：验证码、bcrypt/MD5 兼容、防爆破（5 次失败锁 60 秒）、会话记忆菜单权限。
- 主界面：顶栏 + 左侧动态菜单 + 仪表盘统计（管理员数/角色数/权限数/商品数/订单数/用户数/总销售额）。
- RBAC：管理员、角色（CRUD + 数据权限档位 1/2）、权限（树形表格 + CRUD + 级联清理）、
  角色授权（模块→菜单→操作权限树，先删后插事务）。
- 轮播图、分类（两级）、商品（基础 + 规格分组 + 图库，事务保存）、评价、前台用户、地址只读。
- 订单（列表/详情/操作记录；状态机 待支付→已支付→已发货→已完成，取消/退款中→退款完成/拒绝；发货/备注/关闭/退款/导出 CSV）。
- 优惠券（满减/折扣、发放记录、删除约束）。
- 数据统计：卡片总览 + 服务端渲染 CSS 条形图 + SVG 折线，全部无 JS 图表库。
- 前台 JSON API（预留）：`/api/index`、`/api/goods`、`/api/goods/{id}`、`/api/cart`、
  `/api/order`、`/api/pay`、`/api/register`、`/api/login`、`/api/address`、
  `/api/goods/{id}/comments`；`POST /api/order` 事务 + 条件更新扣库存防超卖。

## 权限控制
- 白名单：`/login`、`/captcha`、`/static/*`、`/api/*`。
- 未登录跳转 `/login`；超级管理员跳过权限校验；否则按 Session 角色动态重建 URL 集合精确匹配。
- 数据权限：`data_scope=1`（本部门）追加 `AND <表>.dept_id=<部门>`；`=2`（全部）不过滤；
  `=0`（预留）按 2 处理并记录告警日志。
- 写操作一律 POST，GET 访问写操作 URL 返回 405；POST 校验同源（Referer/Origin），
  关键操作（授权/删除/退款）校验 `X-CSRF-Token`。

## 测试
```bash
$env:SHOP_FIXED_CAPTCHA='test'
python scripts/init_db.py --reset
python -m uvicorn main:app --host 127.0.0.1 --port 8000
python scripts/test_smoke.py
```
冒烟测试为只读：登录（固定验证码）→ 各列表页 → 越权检测 → 写操作 405 检测 →
分页上限截断 → 统计接口 → 退出。当前用例全部通过。

## 后续迭代
- E-01 待支付订单后台改价、E-02 售后/退货、E-07 SKU 组合、E-08 前台 API 鉴权、
  E-09 订单定时关闭、E-10 操作日志查询页等按边界说明留待后续。
