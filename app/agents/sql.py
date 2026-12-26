"""Real SQL Agent (spec section 7): drafts SQL, validates it, executes it read-only, and
explains the result. TimeoutError/ConnectionError from the executor are deliberately left
to propagate out of `run` uncaught -- graph.py's TRANSIENT retry tuple catches them around
the whole task (re-draft, re-validate, re-execute), so this module must not swallow them."""
from ..config import Settings
from ..models import AgentInput, AgentResult, ErrorRecord
from ..sql.drafter import SqlDrafter
from ..sql.executor import SqlExecutor
from ..sql.models import QueryResult, SqlDraft
from ..sql.schema import ALLOWED_TABLES
from ..sql.validator import SqlValidationError, redact_literals, validate_sql

SOURCE_DATABASE = "sales"


def _summarize(result: QueryResult, draft: SqlDraft) -> str:
    cols = ", ".join(result.columns)
    summary = f"Returned {result.row_count} row(s) ({cols}) in {result.duration_ms} ms."
    if result.truncated:
        summary += " Results were truncated by the row limit."
    if draft.assumptions:
        summary += " Assumptions: " + "; ".join(draft.assumptions)
    return summary


def build_sql_agent(*, drafter: SqlDrafter, executor: SqlExecutor, settings: Settings):
    def run(data: AgentInput) -> AgentResult:
        try:
            draft, used = drafter.draft(data.task_description)
        except Exception:
            err = ErrorRecord(code="draft_failed", agent="sql",
                               message="The SQL draft could not be generated.",
                               task_id=data.task_id)
            return AgentResult(agent_name="sql", task_id=data.task_id, status="failed",
                                summary="The question could not be turned into a query.",
                                error=err)

        try:
            validated_sql = validate_sql(draft.sql, allowed_tables=ALLOWED_TABLES)
        except SqlValidationError as exc:
            err = ErrorRecord(code="validation_failed", agent="sql", message=str(exc),
                               task_id=data.task_id)
            return AgentResult(agent_name="sql", task_id=data.task_id, status="failed",
                                summary=f"The generated query was rejected: {exc}",
                                error=err)

        result = executor.execute(validated_sql)

        warnings = []
        if result.truncated:
            warnings.append(f"Results were truncated to {settings.sql_row_limit} rows.")
        return AgentResult(
            agent_name="sql", task_id=data.task_id, status="success",
            summary=_summarize(result, draft),
            result={"sql": redact_literals(validated_sql), "columns": result.columns,
                    "rows": result.rows, "row_count": result.row_count,
                    "truncated": result.truncated, "duration_ms": result.duration_ms,
                    "source_database": SOURCE_DATABASE, "assumptions": draft.assumptions,
                    "token_usage": used},
            warnings=warnings)

    return run
