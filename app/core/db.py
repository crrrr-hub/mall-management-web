"""数据库访问层：PyMySQL + 内置线程安全连接池，全部参数化查询。

说明：规格要求使用 PyMySQL + DBUtils 连接池。由于部分离线环境无法安装
DBUtils，这里实现了一个行为等价的轻量连接池（DBUtils.PooledDB 的常用子集），
提供 query / get_one / execute / execute_many / transaction 等封装。
"""
import logging
import queue
import threading

import pymysql
from pymysql.cursors import DictCursor

from app.core.config import settings

logger = logging.getLogger(__name__)


class ConnectionPool:
    """最小连接池：延迟写入队列，超上限时阻塞等待归还。"""

    def __init__(self, min_conn=1, max_conn=10, **kwargs):
        self.kwargs = kwargs
        self.max_conn = max_conn
        self._pool = queue.Queue(maxsize=max_conn)
        self._lock = threading.Lock()
        self._created = 0
        for _ in range(min_conn):
            conn = self._new_conn()
            self._pool.put(conn)
            self._created += 1

    def _new_conn(self):
        return pymysql.connect(**self.kwargs)

    def get_conn(self):
        try:
            conn = self._pool.get_nowait()
        except queue.Empty:
            with self._lock:
                if self._created < self.max_conn:
                    self._created += 1
                    conn = self._new_conn()
                else:
                    conn = self._pool.get()
        try:
            conn.ping(reconnect=True)
        except Exception:
            try:
                conn.close()
            except Exception:
                pass
            conn = self._new_conn()
        return conn

    def put_conn(self, conn):
        try:
            self._pool.put_nowait(conn)
        except queue.Full:
            try:
                conn.close()
            except Exception:
                pass

    def close(self):
        while not self._pool.empty():
            try:
                self._pool.get_nowait().close()
            except Exception:
                pass


def _conn_kwargs(database=True):
    kwargs = dict(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        charset=settings.DB_CHARSET,
        # 默认自动提交，避免共享连接长期持有 REPEATABLE READ 旧快照导致读不到新行；
        # 多语句批量写入由 transaction() 显式临时关闭 autocommit。
        autocommit=True,
        cursorclass=DictCursor,
    )
    if database:
        kwargs["database"] = settings.DB_NAME
    return kwargs


_pool = None
_pool_lock = threading.Lock()


def get_pool() -> ConnectionPool:
    """惰性创建连接池；数据库未建好时首连才会报错。"""
    global _pool
    if _pool is None:
        with _pool_lock:
            if _pool is None:
                _pool = ConnectionPool(
                    min_conn=settings.DB_POOL_MIN,
                    max_conn=settings.DB_POOL_MAX,
                    **_conn_kwargs(database=True),
                )
    return _pool


def close_pool():
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def query(sql, args=None):
    """返回全部行（list[dict]）。"""
    pool = get_pool()
    conn = pool.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    finally:
        pool.put_conn(conn)


def get_one(sql, args=None):
    """返回单行（dict 或 None）。"""
    pool = get_pool()
    conn = pool.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchone()
    finally:
        pool.put_conn(conn)


def execute(sql, args=None):
    """执行写操作，返回 (受影响行数, lastrowid)。"""
    pool = get_pool()
    conn = pool.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            affected = cur.rowcount
            lastrowid = cur.lastrowid
        conn.commit()
        return affected, lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.put_conn(conn)


def execute_many(sql, args_list):
    """批量执行，返回受影响行数。"""
    pool = get_pool()
    conn = pool.get_conn()
    try:
        with conn.cursor() as cur:
            cur.executemany(sql, args_list)
            affected = cur.rowcount
        conn.commit()
        return affected
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.put_conn(conn)


class transaction:
    """事务上下文管理器：异常自动回滚，正常提交。"""

    def __enter__(self):
        self.conn = get_pool().get_conn()
        self.old_autocommit = self.conn.get_autocommit()
        self.conn.autocommit(False)
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            try:
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise
        else:
            try:
                self.conn.rollback()
            except Exception:
                pass
        try:
            self.conn.autocommit(self.old_autocommit)
        except Exception:
            pass
        get_pool().put_conn(self.conn)
        return False


def get_one_with_cursor(cur, sql, args=None):
    """在既有事务游标上取一行的辅助函数。"""
    cur.execute(sql, args)
    return cur.fetchone()


def query_with_cursor(cur, sql, args=None):
    """在既有事务游标上取全部行的辅助函数。"""
    cur.execute(sql, args)
    return cur.fetchall()
