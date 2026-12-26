"""SQL safety validation (spec 7.6, 7.7). Fails closed: anything that is not
confidently a single, allow-listed, read-only statement is rejected, including writes
hidden inside a CTE or subquery, multiple statements, and dangerous function calls."""
import re

import sqlglot
from sqlglot import exp

READ_ONLY_ROOTS = (exp.Select, exp.Union, exp.Except, exp.Intersect)

UNSAFE_NODE_TYPES = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Alter, exp.Create,
                      exp.TruncateTable, exp.Grant, exp.Command, exp.Pragma, exp.Merge)

# Belt-and-suspenders keyword check on the raw text, in case a construct parses in a way
# the AST walk below does not expect.
DENYLIST_KEYWORDS = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|grant|revoke|call|execute|exec|"
    r"copy|vacuum|reindex|cluster|listen|notify|unlisten|do|set|refresh|lock|merge|comment|"
    r"into)\b", re.IGNORECASE)

DENYLIST_FUNCTIONS = {
    "pg_sleep", "pg_terminate_backend", "pg_cancel_backend", "dblink", "dblink_connect",
    "lo_import", "lo_export", "pg_read_file", "pg_read_binary_file", "pg_ls_dir",
    "query_to_xml", "pg_stat_file", "set_config", "current_setting",
}


class SqlValidationError(ValueError):
    pass


def validate_sql(sql: str, *, allowed_tables: list[str]) -> str:
    """Returns the normalised, validated SQL text, or raises SqlValidationError."""
    if DENYLIST_KEYWORDS.search(sql):
        raise SqlValidationError("The query contains a write or administrative keyword.")

    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
    except Exception as exc:
        raise SqlValidationError(f"The query could not be parsed safely: {exc}") from None

    if len(statements) != 1:
        raise SqlValidationError("Exactly one SQL statement is allowed.")

    parsed = statements[0]
    if not isinstance(parsed, READ_ONLY_ROOTS):
        raise SqlValidationError("Only SELECT statements are allowed.")

    allowed = {t.lower() for t in allowed_tables}
    for node in parsed.walk():
        if isinstance(node, UNSAFE_NODE_TYPES):
            raise SqlValidationError("The query contains a write or administrative operation.")
        if isinstance(node, exp.Table):
            full = f"{node.db}.{node.name}".lower() if node.db else node.name.lower()
            if full not in allowed and node.name.lower() not in allowed:
                raise SqlValidationError(f"Table '{full}' is not in the approved allow-list.")
        if isinstance(node, (exp.Func, exp.Anonymous)):
            name = (node.name or "").lower()
            if name in DENYLIST_FUNCTIONS:
                raise SqlValidationError(f"Function '{name}' is not permitted.")

    return parsed.sql(dialect="postgres")


def redact_literals(sql: str) -> str:
    """Replaces literal values with placeholders for safe display and logging (spec 7.4)."""
    try:
        parsed = sqlglot.parse_one(sql, read="postgres")
    except Exception:
        return sql
    for node in list(parsed.find_all(exp.Literal)):
        node.replace(exp.Placeholder())
    return parsed.sql(dialect="postgres")
