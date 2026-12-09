"""Database layer.

Production: PostgreSQL, selected by setting DATABASE_URL (postgresql://...).
Local development and tests: SQLite file, used when DATABASE_URL is not set.
The same SQL runs on both; placeholders are written as %s everywhere.
"""
import datetime
import os
import sqlite3

from flask import g

from schema import TABLES, sql_type

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
IS_PG = DATABASE_URL.startswith(("postgres://", "postgresql://"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(BASE_DIR, "instance", "onoboddo.sqlite3"))


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def today():
    return datetime.date.today().isoformat()


def _connect():
    if IS_PG:
        import psycopg  # installed from requirements.txt on the server
        from psycopg.rows import dict_row

        # prepare_threshold=None: no server-side prepared statements, so pooled
        # connection strings (Neon "-pooler", Supabase pooler) work.
        return psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None, connect_timeout=15)
    os.makedirs(os.path.dirname(SQLITE_PATH), exist_ok=True)
    con = sqlite3.connect(SQLITE_PATH)
    con.row_factory = sqlite3.Row
    return con


def conn():
    if "db" not in g:
        g.db = _connect()
    return g.db


def close(exc=None):
    con = g.pop("db", None)
    if con is None:
        return
    try:
        if exc is None:
            con.commit()
        else:
            con.rollback()
    finally:
        con.close()


def _sql(sql):
    return sql if IS_PG else sql.replace("%s", "?")


def query(sql, params=()):
    cur = conn().cursor()
    cur.execute(_sql(sql), tuple(params))
    rows = [dict(r) for r in cur.fetchall()]
    cur.close()
    return rows


def one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None


def scalar(sql, params=()):
    row = one(sql, params)
    return list(row.values())[0] if row else None


def execute(sql, params=()):
    cur = conn().cursor()
    cur.execute(_sql(sql), tuple(params))
    n = cur.rowcount
    cur.close()
    return n


def _check(table, cols=()):
    """Table and column names never come from user input unchecked."""
    spec = TABLES[table]  # KeyError for unknown tables
    allowed = {f["name"] for f in spec["fields"]} | {"id", "created_at", "updated_at"}
    for c in cols:
        if c not in allowed:
            raise ValueError(f"Unknown column {table}.{c}")


def insert(table, data):
    data = dict(data)
    data.setdefault("created_at", now_iso())
    data.setdefault("updated_at", data["created_at"])
    cols = list(data)
    _check(table, cols)
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))}) RETURNING id"
    cur = conn().cursor()
    cur.execute(_sql(sql), tuple(data[c] for c in cols))
    new_id = cur.fetchone()["id"]
    cur.close()
    return new_id


def update(table, row_id, data):
    data = dict(data)
    data["updated_at"] = now_iso()
    cols = list(data)
    _check(table, cols)
    sql = f"UPDATE {table} SET {', '.join(c + ' = %s' for c in cols)} WHERE id = %s"
    return execute(sql, [data[c] for c in cols] + [row_id])


def delete(table, row_id):
    _check(table)
    return execute(f"DELETE FROM {table} WHERE id = %s", [row_id])


def get(table, row_id):
    _check(table)
    return one(f"SELECT * FROM {table} WHERE id = %s", [row_id])


def by_slug(table, slug):
    _check(table, ["slug"])
    return one(f"SELECT * FROM {table} WHERE slug = %s", [slug])


def _existing_columns(cur, table):
    if IS_PG:
        cur.execute("SELECT column_name AS name FROM information_schema.columns WHERE table_name = %s", (table,))
        return {r["name"] for r in cur.fetchall()}
    cur.execute(f"PRAGMA table_info({table})")
    return {r["name"] for r in cur.fetchall()}


def init_db():
    """Create missing tables and columns. Safe to run on every start."""
    con = _connect()
    cur = con.cursor()
    pk = "BIGSERIAL PRIMARY KEY" if IS_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
    for table, spec in TABLES.items():
        cur.execute(f"CREATE TABLE IF NOT EXISTS {table} (id {pk}, created_at TEXT, updated_at TEXT)")
        have = _existing_columns(cur, table)
        for f in spec["fields"]:
            if f["name"] not in have:
                ctype = sql_type(f["kind"])
                if ctype == "BLOB" and IS_PG:
                    ctype = "BYTEA"
                cur.execute(f"ALTER TABLE {table} ADD COLUMN {f['name']} {ctype}")
        names = {f["name"] for f in spec["fields"]}
        if "slug" in names:
            cur.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS {table}_slug_uq ON {table} (slug)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_uq ON users (email)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS enquiries_tracking_uq ON enquiries (tracking)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS settings_key_uq ON settings (key)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS subscribers_email_uq ON subscribers (email)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS texts_key_uq ON texts (key)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS files_name_uq ON files (name)")
    con.commit()
    cur.close()
    con.close()
