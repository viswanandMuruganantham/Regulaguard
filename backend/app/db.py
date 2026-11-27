"""
Thin database layer.

* Local development: SQLite file (default backend/regulaguard.db).
* Production: set DATABASE_URL=postgresql://... (e.g. a free Neon/Supabase
  Postgres) so data survives restarts and redeploys on free hosting tiers,
  whose local disks are wiped on every deploy.

All SQL in this project is written with `?` placeholders and portable types;
for Postgres they are translated to `%s`.
"""
import os
import sqlite3
import json
from contextlib import contextmanager
from pathlib import Path

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
IS_PG = DATABASE_URL.startswith("postgres")
DEFAULT_SQLITE = str(Path(__file__).resolve().parent.parent / "regulaguard.db")
SQLITE_PATH = os.getenv("SQLITE_PATH", DEFAULT_SQLITE)


class DB:
    def __init__(self, conn):
        self.conn = conn

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if IS_PG else sql

    def execute(self, sql, params=()):
        cur = self.conn.cursor()
        cur.execute(self._sql(sql), tuple(params))
        return cur

    def all(self, sql, params=()):
        cur = self.execute(sql, params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]

    def one(self, sql, params=()):
        cur = self.execute(sql, params)
        r = cur.fetchone()
        return dict(r) if r else None

    def scalar(self, sql, params=()):
        r = self.one(sql, params)
        if not r:
            return None
        return list(r.values())[0]

    def insert(self, table, data: dict):
        cols = list(data.keys())
        vals = [json.dumps(v) if isinstance(v, (list, dict)) else v for v in data.values()]
        sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})"
        self.execute(sql, vals)

    def update(self, table, key_col, key, data: dict):
        if not data:
            return
        sets = ", ".join(f"{c} = ?" for c in data.keys())
        vals = [json.dumps(v) if isinstance(v, (list, dict)) else v for v in data.values()]
        self.execute(f"UPDATE {table} SET {sets} WHERE {key_col} = ?", vals + [key])

    def next_id(self, prefix: str, width: int = 4) -> str:
        """Sequential, human-readable IDs (OBL-0001) using a counters table."""
        row = self.one("SELECT value FROM counters WHERE name = ?", (prefix,))
        if row is None:
            self.execute("INSERT INTO counters (name, value) VALUES (?, ?)", (prefix, 1))
            n = 1
        else:
            n = int(row["value"]) + 1
            self.execute("UPDATE counters SET value = ? WHERE name = ?", (n, prefix))
        return f"{prefix}-{str(n).zfill(width)}"


def _connect():
    if IS_PG:
        import psycopg
        from psycopg.rows import dict_row
        url = DATABASE_URL.replace("postgres://", "postgresql://", 1)
        return psycopg.connect(url, row_factory=dict_row)
    conn = sqlite3.connect(SQLITE_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_db():
    conn = _connect()
    try:
        yield DB(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def jload(value, default=None):
    if value is None or value == "":
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default
