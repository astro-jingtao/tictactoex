import sqlite3
import threading
import ast
from collections import OrderedDict


class GlobalTranspositionTable:
    """
    Persistent Global Transposition Table

    - 内存 LRU cache
    - SQLite 持久化
    - 线程安全（未来可扩展）
    """

    def __init__(self, path="global_tt.sqlite", max_items=50_000):
        self.path = path
        self.max_items = max_items
        self._lock = threading.Lock()

        # 内存 LRU
        self._cache = OrderedDict()

        self._init_db()

    # --------------------------------------------------
    # SQLite
    # --------------------------------------------------
    def _init_db(self):
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        cur = self.conn.cursor()

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tt (
                key TEXT PRIMARY KEY,
                value REAL,
                depth INTEGER,
                flag TEXT,
                best_move TEXT
            )
            """
        )
        self.conn.commit()

    # --------------------------------------------------
    # Public API
    # --------------------------------------------------
    def get(self, key):
        with self._lock:
            # 1️⃣ 内存命中
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]

            # 2️⃣ 磁盘查询
            cur = self.conn.cursor()
            cur.execute(
                "SELECT value, depth, flag, best_move FROM tt WHERE key=?",
                (str(key),),
            )
            row = cur.fetchone()
            if row is None:
                return None

            entry = {
                "value": row[0],
                "depth": row[1],
                "flag": row[2],
                "best_move": ast.literal_eval(row[3])
                if row[3] is not None
                else None,
            }

            self._insert_lru(key, entry)
            return entry

    def put(self, key, entry):
        """
        写入策略应由调用者控制（例如只写 EXACT + depth>=2）
        """
        with self._lock:
            self._insert_lru(key, entry)

            cur = self.conn.cursor()
            cur.execute(
                """
                INSERT OR REPLACE INTO tt
                (key, value, depth, flag, best_move)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    str(key),
                    entry["value"],
                    entry["depth"],
                    entry["flag"],
                    repr(entry.get("best_move")),
                ),
            )
            self.conn.commit()

    def clear(self):
        with self._lock:
            self._cache.clear()
            cur = self.conn.cursor()
            cur.execute("DELETE FROM tt")
            self.conn.commit()

    # --------------------------------------------------
    # LRU helpers
    # --------------------------------------------------
    def _insert_lru(self, key, entry):
        self._cache[key] = entry
        self._cache.move_to_end(key)

        if len(self._cache) > self.max_items:
            self._cache.popitem(last=False)
