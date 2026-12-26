"""Integration test against a real Postgres (docker compose up -d db), using the actual
least-privilege assistant_readonly account created by db/init/01_sales_schema.sql.
Auto-skips when the database is unreachable, so the rest of the suite stays offline."""
import pytest

from app.sql.executor import PostgresSqlExecutor

READONLY_URL = ("postgresql://assistant_readonly:assistant_readonly_local_only@localhost:5432/"
                "assistant?connect_timeout=2")


@pytest.fixture
def executor():
    ex = PostgresSqlExecutor(READONLY_URL, row_limit=500, timeout_seconds=15)
    try:
        ex.execute("SELECT 1")
    except Exception:
        pytest.skip("Postgres is not reachable at localhost:5432 (run: docker compose up -d db)")
    return ex


def test_reads_sales_schema(executor):
    result = executor.execute("SELECT customer_id, name FROM sales.customers ORDER BY customer_id")
    assert result.row_count == 6
    assert result.columns == ["customer_id", "name"]


def test_row_limit_truncates(executor):
    ex = PostgresSqlExecutor(READONLY_URL, row_limit=2, timeout_seconds=15)
    result = ex.execute("SELECT order_id FROM sales.orders ORDER BY order_id")
    assert result.row_count == 2
    assert result.truncated


def test_readonly_account_cannot_see_document_tables(executor):
    with pytest.raises(Exception):
        executor.execute("SELECT * FROM public.documents")


def test_readonly_account_cannot_write(executor):
    with pytest.raises(Exception):
        executor.execute("DELETE FROM sales.orders WHERE order_id = 1")


def test_statement_timeout_raises_timeout_error():
    ex = PostgresSqlExecutor(READONLY_URL, row_limit=500, timeout_seconds=1)
    try:
        ex.execute("SELECT 1")
    except Exception:
        pytest.skip("Postgres is not reachable at localhost:5432 (run: docker compose up -d db)")
    with pytest.raises(TimeoutError):
        ex.execute("SELECT pg_sleep(5)")
