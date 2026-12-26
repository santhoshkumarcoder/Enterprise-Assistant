"""Executes validated, read-only SQL (spec 7.7, 7.8). psycopg2 failures are translated to
builtin TimeoutError/ConnectionError at this boundary so graph.py's existing TRANSIENT
retry tuple applies to the SQL agent without any change to graph.py."""
import datetime
import sqlite3
import time
from typing import Protocol

from .models import QueryResult


class SqlExecutor(Protocol):
    def execute(self, sql: str) -> QueryResult: ...


class PostgresSqlExecutor:
    """Real executor. Connects as the least-privilege assistant_readonly account, forces
    a read-only session, and caps both statement duration and rows fetched."""

    def __init__(self, database_url: str, *, row_limit: int, timeout_seconds: int):
        self.database_url = database_url
        self.row_limit = row_limit
        self.timeout_seconds = timeout_seconds

    def execute(self, sql: str) -> QueryResult:
        import psycopg2
        import psycopg2.errors

        options = f"-c statement_timeout={self.timeout_seconds * 1000}"
        try:
            conn = psycopg2.connect(self.database_url, options=options)
        except psycopg2.OperationalError as exc:
            raise ConnectionError(str(exc)) from exc

        try:
            conn.set_session(readonly=True, autocommit=True)
            start = time.monotonic()
            try:
                with conn.cursor() as cur:
                    cur.execute(sql)
                    columns = [col.name for col in cur.description] if cur.description else []
                    rows = cur.fetchmany(self.row_limit + 1)
            except psycopg2.errors.QueryCanceled as exc:
                raise TimeoutError(str(exc)) from exc
            except psycopg2.OperationalError as exc:
                raise ConnectionError(str(exc)) from exc
            duration_ms = int((time.monotonic() - start) * 1000)
        finally:
            conn.close()

        return _to_result(columns, rows, self.row_limit, duration_ms)


class SQLiteSqlExecutor:
    """Offline fake for tests: an in-memory SQLite database attached under the name
    'sales', seeded with the same schema and data as db/init/01_sales_schema.sql, so
    schema-qualified table references (e.g. sales.customers) resolve identically to the
    Postgres allow-list format used by app/sql/validator.py."""

    def __init__(self, *, row_limit: int = 500, seed: bool = True):
        self.row_limit = row_limit
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("ATTACH DATABASE ':memory:' AS sales")
        self.conn.create_function("date_trunc", 2, _date_trunc)
        if seed:
            self.conn.executescript(_SQLITE_SEED)
            self.conn.commit()

    def execute(self, sql: str) -> QueryResult:
        start = time.monotonic()
        cur = self.conn.cursor()
        cur.execute(sql)
        columns = [desc[0] for desc in cur.description] if cur.description else []
        rows = cur.fetchmany(self.row_limit + 1)
        duration_ms = int((time.monotonic() - start) * 1000)
        return _to_result(columns, rows, self.row_limit, duration_ms)


def _date_trunc(unit: str, value: str | None) -> str | None:
    """Minimal stand-in for Postgres' date_trunc, covering the units the sales glossary
    actually uses (year/month/day), so draft queries run unmodified against the fake."""
    if value is None:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(value[:19], fmt)
            break
        except ValueError:
            continue
    else:
        return value
    unit = unit.lower()
    if unit == "year":
        dt = dt.replace(month=1, day=1, hour=0, minute=0, second=0)
    elif unit == "month":
        dt = dt.replace(day=1, hour=0, minute=0, second=0)
    elif unit == "day":
        dt = dt.replace(hour=0, minute=0, second=0)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _to_result(columns: list[str], rows: list, row_limit: int, duration_ms: int) -> QueryResult:
    truncated = len(rows) > row_limit
    if truncated:
        rows = rows[:row_limit]
    return QueryResult(columns=columns, rows=[list(row) for row in rows],
                        row_count=len(rows), truncated=truncated, duration_ms=duration_ms)


_SQLITE_SEED = """
CREATE TABLE sales.customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    segment     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE sales.products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    category   TEXT NOT NULL
);

CREATE TABLE sales.orders (
    order_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    order_date  TEXT NOT NULL,
    status      TEXT NOT NULL
);

CREATE TABLE sales.order_items (
    order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL,
    product_id     INTEGER NOT NULL,
    quantity       INTEGER NOT NULL,
    unit_price     NUMERIC NOT NULL
);

INSERT INTO sales.customers (name, segment, created_at) VALUES
    ('Acme Corp',       'enterprise', '2023-02-01T00:00:00Z'),
    ('Globex Inc',      'enterprise', '2023-05-15T00:00:00Z'),
    ('Initech',         'smb',        '2024-01-10T00:00:00Z'),
    ('Umbrella LLC',    'smb',        '2024-06-20T00:00:00Z'),
    ('Jane Doe',        'consumer',   '2025-01-05T00:00:00Z'),
    ('John Smith',      'consumer',   '2025-03-18T00:00:00Z');

INSERT INTO sales.products (name, category) VALUES
    ('Pro Plan',        'subscription'),
    ('Team Plan',       'subscription'),
    ('Onboarding',      'services'),
    ('Support Package', 'services');

INSERT INTO sales.orders (customer_id, order_date, status) VALUES
    (1, '2026-07-03', 'completed'),
    (2, '2026-07-12', 'completed'),
    (3, '2026-07-20', 'cancelled'),
    (5, '2026-07-25', 'completed'),
    (1, '2026-08-02', 'completed'),
    (4, '2026-08-09', 'completed'),
    (6, '2026-08-15', 'pending'),
    (2, '2026-08-28', 'completed'),
    (1, '2026-09-04', 'completed'),
    (3, '2026-09-11', 'completed'),
    (5, '2026-09-19', 'cancelled'),
    (4, '2026-09-26', 'completed'),
    (2, '2026-10-01', 'completed'),
    (6, '2026-10-10', 'completed'),
    (1, '2026-10-17', 'completed'),
    (3, '2026-10-23', 'completed'),
    (4, '2026-11-02', 'completed'),
    (5, '2026-11-08', 'completed'),
    (2, '2026-11-15', 'cancelled'),
    (6, '2026-11-21', 'completed'),
    (1, '2026-12-01', 'completed'),
    (3, '2026-12-07', 'completed'),
    (5, '2026-12-14', 'completed'),
    (4, '2026-12-20', 'pending');

INSERT INTO sales.order_items (order_id, product_id, quantity, unit_price) VALUES
    (1, 1, 2, 199.00), (1, 3, 1, 500.00),
    (2, 2, 1, 499.00),
    (3, 1, 1, 199.00),
    (4, 4, 1, 99.00),
    (5, 1, 3, 199.00),
    (6, 2, 2, 499.00),
    (7, 1, 1, 199.00),
    (8, 2, 1, 499.00), (8, 4, 2, 99.00),
    (9, 1, 2, 199.00),
    (10, 3, 1, 500.00),
    (11, 4, 1, 99.00),
    (12, 2, 1, 499.00),
    (13, 1, 1, 199.00),
    (14, 2, 2, 499.00),
    (15, 1, 2, 199.00), (15, 4, 1, 99.00),
    (16, 3, 1, 500.00),
    (17, 2, 1, 499.00),
    (18, 1, 3, 199.00),
    (19, 4, 1, 99.00),
    (20, 2, 1, 499.00),
    (21, 1, 2, 199.00),
    (22, 3, 1, 500.00),
    (23, 1, 1, 199.00),
    (24, 2, 1, 499.00);
"""
