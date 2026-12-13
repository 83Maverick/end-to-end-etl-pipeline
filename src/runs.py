"""Audit trail: one row per pipeline run in the etl_runs table."""

from sqlalchemy import text

COUNT_COLUMNS = (
    "customers_source", "customers_valid", "customers_rejected",
    "orders_source", "orders_valid", "orders_rejected",
)


def start_run(engine, schema: str = "public") -> int:
    with engine.begin() as connection:
        return connection.execute(
            text(f'INSERT INTO "{schema}".etl_runs DEFAULT VALUES RETURNING run_id')
        ).scalar_one()


def finish_run(engine, run_id: int, status: str, counts: dict | None = None,
               error: str | None = None, schema: str = "public") -> None:
    counts = counts or {}
    values = {col: counts.get(col) for col in COUNT_COLUMNS}
    assignments = ", ".join(f"{col} = :{col}" for col in COUNT_COLUMNS)
    with engine.begin() as connection:
        connection.execute(
            text(
                f'UPDATE "{schema}".etl_runs SET finished_at = now(), '
                f"status = :status, error_message = :error, {assignments} "
                "WHERE run_id = :run_id"
            ),
            {"status": status, "error": error, "run_id": run_id, **values},
        )
