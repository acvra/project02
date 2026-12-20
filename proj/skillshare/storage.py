"""Слой хранения SqliteStorage: единственное место, где открывается база."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


class SqliteStorage:
    def __init__(self, db_path):
        self.conn = sqlite3.connect(db_path, timeout=5)   # ожидание блокировки 5 секунд
        self.conn.row_factory = sqlite3.Row               # строки доступны по имени колонки
        self.conn.execute("PRAGMA foreign_keys = ON")     # включаем внешние ключи
        self._depth = 0                                   # глубина вложенных транзакций

    def init_schema(self):
        self.conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))

    @contextmanager
    def transaction(self):
        """Всё внутри блока либо сохраняется целиком, либо откатывается."""
        self._depth += 1
        try:
            yield
        except Exception:
            if self._depth == 1:
                self.conn.rollback()
            raise
        else:
            if self._depth == 1:
                self.conn.commit()
        finally:
            self._depth -= 1

    def execute(self, sql, params=()):
        return self.conn.execute(sql, params)

    def query_one(self, sql, params=()):
        row = self.conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def query_all(self, sql, params=()):
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def close(self):
        self.conn.close()
