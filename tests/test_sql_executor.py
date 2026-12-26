from app.sql.executor import SQLiteSqlExecutor


def test_executes_select_and_returns_columns_and_rows():
    ex = SQLiteSqlExecutor()
    result = ex.execute("SELECT customer_id, name FROM sales.customers ORDER BY customer_id")
    assert result.columns == ["customer_id", "name"]
    assert result.row_count == 6
    assert result.rows[0][1] == "Acme Corp"
    assert not result.truncated


def test_row_cap_truncates_and_flags_result():
    ex = SQLiteSqlExecutor(row_limit=2)
    result = ex.execute("SELECT order_id FROM sales.orders ORDER BY order_id")
    assert result.row_count == 2
    assert result.truncated


def test_date_trunc_month_matches_postgres_semantics():
    ex = SQLiteSqlExecutor()
    result = ex.execute(
        "SELECT date_trunc('month', order_date) AS month, COUNT(*) FROM sales.orders "
        "GROUP BY 1 ORDER BY 1")
    assert result.rows[0][0] == "2026-07-01 00:00:00"
