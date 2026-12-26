import pytest

from app.sql.validator import SqlValidationError, redact_literals, validate_sql

ALLOWED = ["sales.customers", "sales.products", "sales.orders", "sales.order_items"]


def test_plain_select_passes():
    sql = validate_sql("SELECT customer_id, name FROM sales.customers", allowed_tables=ALLOWED)
    assert "customer_id" in sql


def test_join_select_passes():
    sql = validate_sql(
        "SELECT c.name, o.order_date FROM sales.customers c "
        "JOIN sales.orders o ON o.customer_id = c.customer_id",
        allowed_tables=ALLOWED)
    assert "JOIN" in sql.upper()


@pytest.mark.parametrize("sql", [
    "INSERT INTO sales.customers (name, segment, created_at) VALUES ('x', 'smb', now())",
    "UPDATE sales.orders SET status = 'completed'",
    "DELETE FROM sales.orders WHERE order_id = 1",
    "DROP TABLE sales.orders",
    "TRUNCATE sales.orders",
    "ALTER TABLE sales.orders ADD COLUMN note TEXT",
    "CREATE TABLE evil (id INT)",
    "GRANT SELECT ON sales.orders TO PUBLIC",
    "SET statement_timeout = 0",
])
def test_write_and_admin_statements_are_rejected(sql):
    with pytest.raises(SqlValidationError):
        validate_sql(sql, allowed_tables=ALLOWED)


def test_write_hidden_inside_cte_is_rejected():
    sql = ("WITH deleted AS (DELETE FROM sales.orders WHERE order_id = 1 RETURNING order_id) "
           "SELECT * FROM deleted")
    with pytest.raises(SqlValidationError):
        validate_sql(sql, allowed_tables=ALLOWED)


def test_write_hidden_inside_subquery_is_rejected():
    sql = "SELECT * FROM (DELETE FROM sales.orders RETURNING order_id) AS x"
    with pytest.raises(SqlValidationError):
        validate_sql(sql, allowed_tables=ALLOWED)


def test_multiple_statements_are_rejected():
    sql = "SELECT 1; SELECT 2"
    with pytest.raises(SqlValidationError):
        validate_sql(sql, allowed_tables=ALLOWED)


def test_disallowed_table_is_rejected():
    with pytest.raises(SqlValidationError):
        validate_sql("SELECT * FROM public.documents", allowed_tables=ALLOWED)


def test_system_catalog_is_rejected():
    with pytest.raises(SqlValidationError):
        validate_sql("SELECT * FROM pg_catalog.pg_user", allowed_tables=ALLOWED)


def test_denylisted_function_is_rejected():
    with pytest.raises(SqlValidationError):
        validate_sql("SELECT pg_sleep(5)", allowed_tables=ALLOWED)


def test_redact_literals_hides_sensitive_values():
    redacted = redact_literals(
        "SELECT * FROM sales.orders WHERE status = 'completed' AND order_date > '2026-01-01'")
    assert "completed" not in redacted
    assert "2026-01-01" not in redacted
