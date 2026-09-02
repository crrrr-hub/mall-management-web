"""订单号生成：时间戳（秒）+ 4 位随机数。"""
import random
import time


def gen_order_no():
    return f"{int(time.time())}{random.randint(0, 9999):04d}"
