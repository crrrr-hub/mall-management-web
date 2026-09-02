-- 红星商城后台管理系统数据库初始化脚本（hongxingshop）
-- 字符集 utf8mb4；本脚本为幂等设计（建库+建表+种子数据）。

CREATE DATABASE IF NOT EXISTS `hongxingshop` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `hongxingshop`;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `cart`;
DROP TABLE IF EXISTS `user_coupon`;
DROP TABLE IF EXISTS `coupon`;
DROP TABLE IF EXISTS `order_log`;
DROP TABLE IF EXISTS `order_goods`;
DROP TABLE IF EXISTS `order`;
DROP TABLE IF EXISTS `goods_comment`;
DROP TABLE IF EXISTS `goods_image`;
DROP TABLE IF EXISTS `goods_attr_value`;
DROP TABLE IF EXISTS `goods_attr`;
DROP TABLE IF EXISTS `goods`;
DROP TABLE IF EXISTS `address`;
DROP TABLE IF EXISTS `user`;
DROP TABLE IF EXISTS `category`;
DROP TABLE IF EXISTS `focus`;
DROP TABLE IF EXISTS `role_access`;
DROP TABLE IF EXISTS `access`;
DROP TABLE IF EXISTS `manager`;
DROP TABLE IF EXISTS `role`;
DROP TABLE IF EXISTS `dept`;

-- ================= 部门 =================
CREATE TABLE `dept` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(64) NOT NULL DEFAULT '',
  `parent_id` INT NOT NULL DEFAULT 0,
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= RBAC：角色 =================
CREATE TABLE `role` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(64) NOT NULL DEFAULT '',
  `description` VARCHAR(255) NOT NULL DEFAULT '',
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  `add_time` INT NOT NULL DEFAULT 0,
  `data_scope` TINYINT(1) NOT NULL DEFAULT 2 COMMENT '1本部门 2全部 0预留',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_role_title` (`title`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= RBAC：管理员 =================
CREATE TABLE `manager` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64) NOT NULL DEFAULT '',
  `password` VARCHAR(255) NOT NULL DEFAULT '',
  `mobile` VARCHAR(20) NOT NULL DEFAULT '',
  `email` VARCHAR(255) NOT NULL DEFAULT '',
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  `role_id` INT NOT NULL DEFAULT 0,
  `add_time` INT NOT NULL DEFAULT 0,
  `is_super` TINYINT(1) NOT NULL DEFAULT 0,
  `dept_id` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_manager_username` (`username`),
  KEY `idx_manager_role` (`role_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= RBAC：权限 =================
CREATE TABLE `access` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `module_name` VARCHAR(64) NOT NULL DEFAULT '0',
  `type` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '1模块 2菜单 3操作',
  `action_name` VARCHAR(64) NOT NULL DEFAULT '',
  `url` VARCHAR(255) NOT NULL DEFAULT '',
  `module_id` INT NOT NULL DEFAULT 0,
  `sort` INT NOT NULL DEFAULT 100,
  `description` VARCHAR(255) NOT NULL DEFAULT '',
  `add_time` INT NOT NULL DEFAULT 0,
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= RBAC：角色-权限 =================
CREATE TABLE `role_access` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `role_id` INT NOT NULL DEFAULT 0,
  `access_id` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_ra_role` (`role_id`),
  KEY `idx_ra_access` (`access_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= 轮播图 =================
CREATE TABLE `focus` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(255) NOT NULL DEFAULT '',
  `focus_type` TINYINT(1) NOT NULL DEFAULT 1,
  `focus_img` VARCHAR(255) NOT NULL DEFAULT '',
  `link` VARCHAR(255) NOT NULL DEFAULT '',
  `sort` INT NOT NULL DEFAULT 100,
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  `add_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= 商品分类 =================
CREATE TABLE `category` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(64) NOT NULL DEFAULT '',
  `module_id` INT NOT NULL DEFAULT 0 COMMENT '父分类id，0为一级',
  `icon` VARCHAR(255) NOT NULL DEFAULT '',
  `image` VARCHAR(255) NOT NULL DEFAULT '',
  `sort` INT NOT NULL DEFAULT 100,
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  `add_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_cat_module` (`module_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= 商品 =================
CREATE TABLE `goods` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(255) NOT NULL DEFAULT '',
  `subtitle` VARCHAR(255) NOT NULL DEFAULT '',
  `cate_id` INT NOT NULL DEFAULT 0,
  `goods_type` TINYINT(1) NOT NULL DEFAULT 1,
  `goods_img` VARCHAR(255) NOT NULL DEFAULT '',
  `price` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `original_price` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `stock` INT NOT NULL DEFAULT 0,
  `sales` INT NOT NULL DEFAULT 0,
  `status` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1上架 0下架',
  `is_new` TINYINT(1) NOT NULL DEFAULT 0,
  `is_recommend` TINYINT(1) NOT NULL DEFAULT 0,
  `sort` INT NOT NULL DEFAULT 100,
  `content` LONGTEXT,
  `params` TEXT,
  `add_time` INT NOT NULL DEFAULT 0,
  `update_time` INT NOT NULL DEFAULT 0,
  `is_delete` TINYINT(1) NOT NULL DEFAULT 0,
  `dept_id` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_goods_cate` (`cate_id`),
  KEY `idx_goods_status` (`status`),
  KEY `idx_goods_isdelete` (`is_delete`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `goods_attr` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `goods_id` INT NOT NULL DEFAULT 0,
  `attr_name` VARCHAR(64) NOT NULL DEFAULT '',
  `sort` INT NOT NULL DEFAULT 100,
  PRIMARY KEY (`id`),
  KEY `idx_ga_goods` (`goods_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `goods_attr_value` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `attr_id` INT NOT NULL DEFAULT 0,
  `goods_id` INT NOT NULL DEFAULT 0,
  `attr_value` VARCHAR(64) NOT NULL DEFAULT '',
  `price_diff` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `image` VARCHAR(255) NOT NULL DEFAULT '',
  `stock` INT NOT NULL DEFAULT 0,
  `sort` INT NOT NULL DEFAULT 100,
  PRIMARY KEY (`id`),
  KEY `idx_gav_attr` (`attr_id`),
  KEY `idx_gav_goods` (`goods_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `goods_image` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `goods_id` INT NOT NULL DEFAULT 0,
  `image_url` VARCHAR(255) NOT NULL DEFAULT '',
  `sort` INT NOT NULL DEFAULT 100,
  PRIMARY KEY (`id`),
  KEY `idx_gi_goods` (`goods_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= 前台用户 =================
CREATE TABLE `user` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `phone` VARCHAR(20) NOT NULL DEFAULT '',
  `password` VARCHAR(255) NOT NULL DEFAULT '',
  `nickname` VARCHAR(64) NOT NULL DEFAULT '',
  `avatar` VARCHAR(255) NOT NULL DEFAULT '',
  `email` VARCHAR(255) NOT NULL DEFAULT '',
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  `reg_time` INT NOT NULL DEFAULT 0,
  `last_login_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_phone` (`phone`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `address` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL DEFAULT 0,
  `name` VARCHAR(64) NOT NULL DEFAULT '',
  `phone` VARCHAR(20) NOT NULL DEFAULT '',
  `region` VARCHAR(128) NOT NULL DEFAULT '',
  `detail` VARCHAR(255) NOT NULL DEFAULT '',
  `tag` VARCHAR(32) NOT NULL DEFAULT '',
  `is_default` TINYINT(1) NOT NULL DEFAULT 0,
  `add_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_addr_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= 订单 =================
CREATE TABLE `order` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `order_sn` VARCHAR(32) NOT NULL DEFAULT '',
  `user_id` INT NOT NULL DEFAULT 0,
  `address_snapshot` TEXT,
  `goods_amount` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `freight` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `coupon_amount` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `pay_amount` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `pay_type` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '1微信 2支付宝',
  `pay_time` INT NOT NULL DEFAULT 0,
  `status` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1待支付 2已支付 3已发货 4已完成 5已取消 6退款中 7已退款',
  `shipping_company` VARCHAR(64) NOT NULL DEFAULT '',
  `shipping_no` VARCHAR(64) NOT NULL DEFAULT '',
  `ship_time` INT NOT NULL DEFAULT 0,
  `finish_time` INT NOT NULL DEFAULT 0,
  `remark` VARCHAR(255) NOT NULL DEFAULT '',
  `add_time` INT NOT NULL DEFAULT 0,
  `update_time` INT NOT NULL DEFAULT 0,
  `dept_id` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_order_sn` (`order_sn`),
  KEY `idx_order_user` (`user_id`),
  KEY `idx_order_status` (`status`),
  KEY `idx_order_addtime` (`add_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `order_goods` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `order_id` INT NOT NULL DEFAULT 0,
  `goods_id` INT NOT NULL DEFAULT 0,
  `goods_title` VARCHAR(255) NOT NULL DEFAULT '',
  `goods_img` VARCHAR(255) NOT NULL DEFAULT '',
  `goods_attr` VARCHAR(255) NOT NULL DEFAULT '',
  `goods_price` DECIMAL(10,2) NOT NULL DEFAULT 0,
  `goods_num` INT NOT NULL DEFAULT 0,
  `subtotal` DECIMAL(10,2) NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_og_order` (`order_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `order_log` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `order_id` INT NOT NULL DEFAULT 0,
  `manager_id` INT NOT NULL DEFAULT 0,
  `action` VARCHAR(64) NOT NULL DEFAULT '',
  `remark` VARCHAR(255) NOT NULL DEFAULT '',
  `add_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_ol_order` (`order_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= 商品评价 =================
CREATE TABLE `goods_comment` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `goods_id` INT NOT NULL DEFAULT 0,
  `user_id` INT NOT NULL DEFAULT 0,
  `order_id` INT NOT NULL DEFAULT 0,
  `content` VARCHAR(1000) NOT NULL DEFAULT '',
  `score` TINYINT(1) NOT NULL DEFAULT 5,
  `images` TEXT,
  `reply` VARCHAR(1000) NOT NULL DEFAULT '',
  `status` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1显示 0隐藏',
  `add_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_gc_goods` (`goods_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ================= 优惠券 =================
CREATE TABLE `coupon` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(64) NOT NULL DEFAULT '',
  `coupon_type` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1满减 2折扣',
  `amount` DECIMAL(10,2) NOT NULL DEFAULT 0 COMMENT '满减面额',
  `discount` DECIMAL(10,2) NOT NULL DEFAULT 0 COMMENT '折扣率',
  `min_amount` DECIMAL(10,2) NOT NULL DEFAULT 0 COMMENT '使用门槛',
  `total` INT NOT NULL DEFAULT 0 COMMENT '发放总量',
  `used` INT NOT NULL DEFAULT 0 COMMENT '已使用',
  `start_time` INT NOT NULL DEFAULT 0,
  `end_time` INT NOT NULL DEFAULT 0,
  `status` TINYINT(1) NOT NULL DEFAULT 1,
  `add_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `user_coupon` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL DEFAULT 0,
  `coupon_id` INT NOT NULL DEFAULT 0,
  `status` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '0未使用 1已使用 2过期',
  `get_time` INT NOT NULL DEFAULT 0,
  `use_time` INT NOT NULL DEFAULT 0,
  `order_id` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_uc_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `cart` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL DEFAULT 0,
  `goods_id` INT NOT NULL DEFAULT 0,
  `goods_attr` VARCHAR(255) NOT NULL DEFAULT '',
  `num` INT NOT NULL DEFAULT 1,
  `selected` TINYINT(1) NOT NULL DEFAULT 1,
  `add_time` INT NOT NULL DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `idx_cart_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ===================== 种子数据 =====================

-- 部门
INSERT INTO `dept` (`id`,`title`,`parent_id`,`status`) VALUES
(1,'总部',0,1),(2,'运营部',1,1),(3,'客服部',1,1);

-- 角色（id 固定，权限数据 id 52~89 沿用参考库；新增角色 17/18）
INSERT INTO `role` (`id`,`title`,`description`,`status`,`add_time`,`data_scope`) VALUES
(9,'超级管理员','我是一个超级管理员',1,1631072961,2),
(14,'软件部门','软件部门',1,1631075350,2),
(16,'销售部门','销售部门',1,1631589828,2),
(17,'运营部门','运营部门',1,1640000000,1),
(18,'客服部门','客服部门',1,1640000000,2);

-- 管理员（密码均为 MD5('123456')=e10adc3949ba59abbe56e057f20f883e）
INSERT INTO `manager` (`id`,`username`,`password`,`mobile`,`email`,`status`,`role_id`,`add_time`,`is_super`,`dept_id`) VALUES
(1,'admin','e10adc3949ba59abbe56e057f20f883e','152016111','5188611114@qq.com',1,9,1771238408,1,1),
(2,'zhangsan','e10adc3949ba59abbe56e057f20f883e','1520111122','342338691122@qq.com',1,17,1771338208,0,2),
(6,'lisi','e10adc3949ba59abbe56e057f20f883e','1520171111','11114292@qq.com',1,18,1771433401,0,3);

-- 权限（52~89 沿用参考库实现版；90 起为新增商城权限）
SET @pts = UNIX_TIMESTAMP();
INSERT INTO `access` (`id`,`module_name`,`type`,`action_name`,`url`,`module_id`,`sort`,`description`,`add_time`,`status`) VALUES
-- 参考库实现版（52~89，不得修改）
(52,'管理员管理',1,'','',0,100,'管理员管理',@pts,1),
(53,'角色管理',1,'','',0,100,'角色管理',@pts,1),
(54,'管理员管理',2,'管理员列表','manager',52,100,'管理员列表',@pts,1),
(55,'管理员管理',2,'增加管理员','manager/add',52,100,'管理员列表',@pts,1),
(56,'管理员管理',3,'编辑管理员','manager/edit',52,100,'编辑管理员',@pts,1),
(57,'管理员管理',3,'删除管理员','manager/delete',52,100,'删除管理员',@pts,1),
(59,'角色管理',2,'角色列表','role',53,100,'角色列表',@pts,1),
(60,'角色管理',2,'增加角色','role/add',53,100,'增加角色',@pts,1),
(61,'角色管理',3,'编辑角色','role/edit',53,100,'编辑角色',@pts,1),
(62,'角色管理',3,'删除角色','role/delete',53,100,'删除角色',@pts,1),
(63,'权限管理',1,'','',0,100,'权限管理',@pts,1),
(64,'权限管理',2,'权限列表','access',63,100,'',@pts,1),
(67,'权限管理',2,'增加权限','access/add',63,100,'',@pts,1),
(68,'轮播图管理',1,'','',0,100,'',@pts,1),
(69,'轮播图管理',2,'轮播图列表','focus',68,101,'',@pts,1),
(70,'轮播图管理',2,'增加轮播图','focus/add',68,100,'增加轮播图',@pts,1),
(71,'轮播图管理',3,'编辑轮播图','focus/edit',68,100,'',@pts,1),
(75,'轮播图管理',3,'删除轮播图','focus/delete',68,100,'',@pts,1),
(76,'管理员管理',3,'执行增加管理员','manager/doAdd',52,100,'执行增加',@pts,1),
(77,'管理员管理',3,'执行修改管理员','manager/doEdit',52,100,'执行修改',@pts,1),
(78,'角色管理',3,'执行增加角色','role/doAdd',53,100,'执行增加',@pts,1),
(79,'角色管理',3,'执行修改角色','role/doEdit',53,100,'执行修改',@pts,1),
(80,'角色管理',3,'角色授权','role/auth',53,100,'',@pts,1),
(81,'角色管理',3,'执行角色授权','role/doAuth',53,100,'执行授权',@pts,1),
(82,'权限管理',3,'修改权限','access/edit',63,100,'执行修改',@pts,1),
(83,'权限管理',3,'删除权限','access/delete',63,100,'',@pts,1),
(84,'权限管理',3,'执行增加权限','access/doAdd',63,100,'',@pts,1),
(85,'权限管理',3,'执行修改权限','access/doEdit',63,100,'执行修改',@pts,1),
(86,'轮播图管理',3,'执行增加','focus/doAdd',68,100,'',@pts,1),
-- 轮播图补充（id 90 起）
(90,'轮播图管理',3,'编辑提交','focus/doEdit',68,100,'',@pts,1),
(91,'轮播图管理',3,'轮播图状态','focus/status',68,100,'',@pts,1),
(92,'轮播图管理',3,'轮播图上传','focus/upload',68,100,'',@pts,1),
-- 商品分类（模块 93）
(93,'商品分类管理',1,'','',0,100,'商品分类管理',@pts,1),
(94,'商品分类管理',2,'分类列表','category',93,100,'',@pts,1),
(95,'商品分类管理',2,'增加分类','category/add',93,100,'',@pts,1),
(96,'商品分类管理',3,'编辑分类','category/edit',93,100,'',@pts,1),
(97,'商品分类管理',3,'删除分类','category/delete',93,100,'',@pts,1),
(98,'商品分类管理',3,'执行增加分类','category/doAdd',93,100,'',@pts,1),
(99,'商品分类管理',3,'执行修改分类','category/doEdit',93,100,'',@pts,1),
(100,'商品分类管理',3,'分类排序','category/sort',93,100,'',@pts,1),
-- 商品管理（模块 101）
(101,'商品管理',1,'','',0,100,'商品管理',@pts,1),
(102,'商品管理',2,'商品列表','goods',101,100,'',@pts,1),
(103,'商品管理',2,'增加商品','goods/add',101,100,'',@pts,1),
(104,'商品管理',3,'编辑商品','goods/edit',101,100,'',@pts,1),
(105,'商品管理',3,'删除商品','goods/delete',101,100,'',@pts,1),
(106,'商品管理',3,'商品上下架','goods/status',101,100,'',@pts,1),
(107,'商品管理',3,'库存调整','goods/stock',101,100,'',@pts,1),
(108,'商品管理',3,'执行增加商品','goods/doAdd',101,100,'',@pts,1),
(109,'商品管理',3,'执行修改商品','goods/doEdit',101,100,'',@pts,1),
(110,'商品管理',3,'商品图片上传','goods/upload',101,100,'',@pts,1),
-- 商品评价（模块 111）
(111,'商品评价管理',1,'','',0,100,'商品评价管理',@pts,1),
(112,'商品评价管理',2,'评价列表','comment',111,100,'',@pts,1),
(113,'商品评价管理',3,'评价详情','comment/detail',111,100,'',@pts,1),
(114,'商品评价管理',3,'评价显示隐藏','comment/status',111,100,'',@pts,1),
(115,'商品评价管理',3,'删除评价','comment/delete',111,100,'',@pts,1),
(116,'商品评价管理',3,'回复评价','comment/reply',111,100,'',@pts,1),
-- 前台用户（模块 117）
(117,'前台用户管理',1,'','',0,100,'前台用户管理',@pts,1),
(118,'前台用户管理',2,'用户列表','user',117,100,'',@pts,1),
(119,'前台用户管理',3,'用户详情','user/detail',117,100,'',@pts,1),
(120,'前台用户管理',3,'启用禁用','user/status',117,100,'',@pts,1),
(121,'前台用户管理',3,'重置密码','user/resetPwd',117,100,'',@pts,1),
(122,'前台用户管理',3,'删除用户','user/delete',117,100,'',@pts,1),
-- 订单管理（模块 123）
(123,'订单管理',1,'','',0,100,'订单管理',@pts,1),
(124,'订单管理',2,'订单列表','order',123,100,'',@pts,1),
(125,'订单管理',3,'订单详情','order/detail',123,100,'',@pts,1),
(126,'订单管理',3,'订单发货','order/ship',123,100,'',@pts,1),
(127,'订单管理',3,'订单备注','order/note',123,100,'',@pts,1),
(128,'订单管理',3,'关闭订单','order/close',123,100,'',@pts,1),
(129,'订单管理',3,'退款处理','order/refund',123,100,'',@pts,1),
(130,'订单管理',3,'订单导出','order/export',123,100,'',@pts,1),
-- 优惠券（模块 131）
(131,'优惠券管理',1,'','',0,100,'优惠券管理',@pts,1),
(132,'优惠券管理',2,'优惠券列表','coupon',131,100,'',@pts,1),
(133,'优惠券管理',2,'增加优惠券','coupon/add',131,100,'',@pts,1),
(134,'优惠券管理',3,'编辑优惠券','coupon/edit',131,100,'',@pts,1),
(135,'优惠券管理',3,'删除优惠券','coupon/delete',131,100,'',@pts,1),
(136,'优惠券管理',3,'发放记录','coupon/records',131,100,'',@pts,1),
(137,'优惠券管理',3,'执行增加优惠券','coupon/doAdd',131,100,'',@pts,1),
(138,'优惠券管理',3,'执行修改优惠券','coupon/doEdit',131,100,'',@pts,1),
-- 数据统计（模块 139）
(139,'数据统计',1,'','',0,100,'数据统计',@pts,1),
(140,'数据统计',2,'统计总览','statistics',139,100,'',@pts,1),
(141,'数据统计',3,'销售趋势','statistics/sales',139,100,'',@pts,1),
(142,'数据统计',3,'商品统计','statistics/goods',139,100,'',@pts,1),
(143,'数据统计',3,'订单统计','statistics/order',139,100,'',@pts,1),
(144,'数据统计',3,'用户统计','statistics/user',139,100,'',@pts,1);

-- 角色-权限（超级管理员全量）
INSERT INTO `role_access` (`role_id`,`access_id`) SELECT 9, id FROM `access`;
-- 角色 14：软件部门（管理员 + 角色）
INSERT INTO `role_access` (`role_id`,`access_id`)
SELECT 14, id FROM `access`
WHERE (type=1 AND module_name IN ('管理员管理','角色管理'))
   OR url IN ('manager','manager/add','manager/edit','manager/delete','manager/doAdd','manager/doEdit',
              'role','role/add','role/edit','role/delete','role/doAdd','role/doEdit','role/auth','role/doAuth');
-- 角色 16：销售部门（角色 + 权限）
INSERT INTO `role_access` (`role_id`,`access_id`)
SELECT 16, id FROM `access`
WHERE (type=1 AND module_name IN ('角色管理','权限管理'))
   OR url IN ('role','role/add','role/edit','role/delete','role/doAdd','role/doEdit','role/auth','role/doAuth',
              'access','access/add','access/edit','access/delete','access/doAdd','access/doEdit');
-- 角色 17：运营部门（轮播 / 分类 / 商品 / 订单 / 优惠券 / 统计）
INSERT INTO `role_access` (`role_id`,`access_id`)
SELECT 17, id FROM `access`
WHERE (type=1 AND module_name IN ('轮播图管理','商品分类管理','商品管理','订单管理','优惠券管理','数据统计'))
   OR url IN ('focus','focus/add','focus/edit','focus/delete','focus/doAdd','focus/doEdit','focus/status','focus/upload',
              'category','category/add','category/edit','category/delete','category/doAdd','category/doEdit','category/sort',
              'goods','goods/add','goods/edit','goods/delete','goods/status','goods/stock','goods/doAdd','goods/doEdit','goods/upload',
              'order','order/detail','order/ship','order/note','order/close','order/refund','order/export',
              'coupon','coupon/add','coupon/edit','coupon/delete','coupon/records','coupon/doAdd','coupon/doEdit',
              'statistics','statistics/sales','statistics/goods','statistics/order','statistics/user');
-- 角色 18：客服部门（订单 / 前台用户 / 评价）
INSERT INTO `role_access` (`role_id`,`access_id`)
SELECT 18, id FROM `access`
WHERE (type=1 AND module_name IN ('订单管理','前台用户管理','商品评价管理'))
   OR url IN ('order','order/detail','order/ship','order/note','order/close','order/refund','order/export',
              'user','user/detail','user/status','user/resetPwd','user/delete',
              'comment','comment/detail','comment/status','comment/delete','comment/reply');

-- ============ 商城演示数据 ============
-- 分类（两级）
INSERT INTO `category` (`id`,`title`,`module_id`,`icon`,`image`,`sort`,`status`,`add_time`) VALUES
(1,'手机数码',0,'','',100,1,@pts),
(2,'家用电器',0,'','',100,1,@pts),
(3,'小米手机',1,'','',100,1,@pts),
(4,'智能家电',2,'','',100,1,@pts);

-- 轮播图
INSERT INTO `focus` (`id`,`title`,`focus_type`,`focus_img`,`link`,`sort`,`status`,`add_time`) VALUES
(1,'新品首发',1,'/static/img/banners/banner1.png','#',100,1,@pts),
(2,'年中狂欢',1,'/static/img/banners/banner2.png','#',90,1,@pts);

-- 前台用户 + 地址
INSERT INTO `user` (`id`,`phone`,`password`,`nickname`,`avatar`,`email`,`status`,`reg_time`,`last_login_time`) VALUES
(1,'13800000001','e10adc3949ba59abbe56e057f20f883e','小明','','xiaoming@qq.com',1,@pts-86400*30,@pts),
(2,'13800000002','e10adc3949ba59abbe56e057f20f883e','小红','','xiaohong@qq.com',1,@pts-86400*10,@pts),
(3,'13800000003','e10adc3949ba59abbe56e057f20f883e','小刚','','xiaogang@qq.com',1,@pts-86400*3,@pts);

INSERT INTO `address` (`user_id`,`name`,`phone`,`region`,`detail`,`tag`,`is_default`,`add_time`) VALUES
(1,'张小明','13800000001','广东省 深圳市 南山区','科技园路 1 号 101 室','家',1,@pts),
(1,'张小明','13800000001','广东省 深圳市 福田区','华强北路 2 号 202 室','公司',0,@pts),
(2,'李小红','13800000002','上海市 上海市 浦东新区','张江路 3 号 303 室','家',1,@pts);

-- 商品（归属不同部门，演示数据权限）
INSERT INTO `goods` (`id`,`title`,`subtitle`,`cate_id`,`goods_type`,`goods_img`,`price`,`original_price`,`stock`,`sales`,`status`,`is_new`,`is_recommend`,`sort`,`content`,`params`,`add_time`,`update_time`,`is_delete`,`dept_id`) VALUES
(1,'小米 14','徕卡光学镜头',3,1,'/static/img/products/phone_01.png',4299,4599,100,80,1,1,1,100,'<p>小米 14，全等深微曲屏。</p>','{"品牌":"小米","电池":"4610mAh"}',@pts,@pts,0,2),
(2,'小米智能门锁','指纹/密码/钥匙',4,1,'/static/img/products/mi_doorlock.png',1299,1499,200,30,1,0,1,90,'<p>智能门锁，守护家门。</p>','{"品牌":"小米","颜色":"黑色"}',@pts,@pts,0,2),
(3,'小米空气净化器','除醛除菌',4,1,'/static/img/products/mi_purifier.png',899,1099,50,10,1,1,0,80,'<p>三重复合滤芯。</p>','{"品牌":"小米","适用面积":"60㎡"}',@pts,@pts,0,3),
(4,'小米电视 75','4K 超高清',3,1,'/static/img/goods/tv.png',3999,4599,60,5,0,0,0,70,'<p>大屏娱乐。</p>','{"品牌":"小米","尺寸":"75寸"}',@pts,@pts,0,3);

-- 属性组
INSERT INTO `goods_attr` (`goods_id`,`attr_name`,`sort`) VALUES
(1,'颜色',1),(1,'版本',2),(2,'颜色',1);
INSERT INTO `goods_attr_value` (`attr_id`,`goods_id`,`attr_value`,`price_diff`,`image`,`stock`,`sort`) VALUES
(1,1,'黑色',0,'',100,1),(1,1,'白色',0,'',100,2),(2,1,'12GB+256GB',0,'',100,1),(2,1,'16GB+512GB',300,'',100,2),(3,2,'黑色',0,'',200,1);
-- 商品图库
INSERT INTO `goods_image` (`goods_id`,`image_url`,`sort`) VALUES
(1,'/static/img/products/phone_01.png',1),(1,'/static/img/products/phone_01.png',2),(2,'/static/img/products/mi_doorlock.png',1);

-- 订单（部分为今日/本月，演示统计；归属部门 2/3）
INSERT INTO `order` (`id`,`order_sn`,`user_id`,`address_snapshot`,`goods_amount`,`freight`,`coupon_amount`,`pay_amount`,`pay_type`,`pay_time`,`status`,`shipping_company`,`shipping_no`,`ship_time`,`finish_time`,`remark`,`add_time`,`update_time`,`dept_id`) VALUES
(1,'17520000010001',1,'张小明 13800000001 广东省深圳市南山区科技园路1号101室',4299,10,0,4309,1,@pts,3,'顺丰速运','SF123456',@pts+3600,0,'请尽快发货',@pts-86400,@pts,2),
(2,'17520000010002',2,'李小红 13800000002 上海市上海市浦东新区张江路3号303室',1299,10,0,1309,2,@pts,2,'','',0,0,'',@pts-3600,@pts,2),
(3,'17520000010003',3,'小刚 13800000003 广东省广州市天河区体育西路5号',899,0,50,849,1,@pts,6,'','',0,0,'申请退款',@pts-7200,@pts,3),
(4,'17520000010004',1,'张小明 13800000001 广东省深圳市南山区科技园路1号101室',3999,0,0,3999,1,0,1,'','',0,0,'待支付',@pts,@pts,3);

INSERT INTO `order_goods` (`order_id`,`goods_id`,`goods_title`,`goods_img`,`goods_attr`,`goods_price`,`goods_num`,`subtotal`) VALUES
(1,1,'小米 14','https://static.example.com/g1.jpg','黑色/12GB+256GB',4299,1,4299),
(2,2,'小米智能门锁','https://static.example.com/g2.jpg','黑色',1299,1,1299),
(3,3,'小米空气净化器','https://static.example.com/g3.jpg','',899,1,899),
(4,4,'小米电视 75','https://static.example.com/g4.jpg','',3999,1,3999);

INSERT INTO `order_log` (`order_id`,`manager_id`,`action`,`remark`,`add_time`) VALUES
(1,1,'create','订单创建',@pts-86400),
(1,1,'pay','订单支付',@pts-86000),
(1,1,'ship','订单发货',@pts-80000);

-- 评价
INSERT INTO `goods_comment` (`goods_id`,`user_id`,`order_id`,`content`,`score`,`images`,`reply`,`status`,`add_time`) VALUES
(1,1,1,'手机很流畅，拍照清晰。',5,'','感谢支持！',1,@pts-80000),
(2,2,2,'门锁安装简单。',4,'','',1,@pts-10000);

-- 优惠券
INSERT INTO `coupon` (`id`,`title`,`coupon_type`,`amount`,`discount`,`min_amount`,`total`,`used`,`start_time`,`end_time`,`status`,`add_time`) VALUES
(1,'新人满减券',1,50,0,500,1000,30,@pts,@pts+86400*30,1,@pts),
(2,'全场折扣券',2,0,0.90,100,500,10,@pts,@pts+86400*15,1,@pts);

INSERT INTO `user_coupon` (`user_id`,`coupon_id`,`status`,`get_time`,`use_time`,`order_id`) VALUES
(1,1,1,@pts-86400,@pts-3600,2),
(2,2,0,@pts-7200,0,0);

SET FOREIGN_KEY_CHECKS = 1;
