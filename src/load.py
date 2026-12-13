
import pandas as pd
from sqlalchemy import MetaData, Table, literal_column, or_, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from src.db import get_engine
from src.logger_config import get_logger

logger = get_logger(__name__)


def upsert_records(connection, table, records, conflict_column, update_columns):
    if not records:
        return {"inserted": 0, "updated": 0, "unchanged": 0}

    insert_stmt = pg_insert(table).values(records)
    excluded = insert_stmt.excluded

    update_values = {
        column: getattr(excluded, column)
        for column in update_columns
    }

    # Update only when at least one value has changed.
    changed_conditions = [
        getattr(table.c, column).is_distinct_from(
            getattr(excluded, column)
        )
        for column in update_columns
    ]

    stmt = (
        insert_stmt
        .on_conflict_do_update(
            index_elements=[getattr(table.c, conflict_column)],
            set_=update_values,
            where=or_(*changed_conditions),
        )
        .returning(
            getattr(table.c, conflict_column),
            literal_column("(xmax = 0)").label("inserted"),
        )
    )

    results = connection.execute(stmt).mappings().all()

    inserted = sum(1 for row in results if row["inserted"])
    updated = len(results) - inserted
    unchanged = len(records) - len(results)

    return {
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
    }


def fetch_existing_customer_ids(engine, schema: str = "public") -> set[int]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(f'SELECT customer_id FROM "{schema}".customers')
        )
        return {row[0] for row in rows}


def _records(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> plain Python dicts, with NA/NaN converted to None."""
    clean = df.astype("object").where(df.notna(), None)
    return clean.to_dict(orient="records")


def load_data(valid_customers, valid_orders, engine=None, schema: str = "public"):
    owns_engine = engine is None
    engine = engine or get_engine()

    try:
        metadata = MetaData()

        customers_table = Table(
            "customers",
            metadata,
            schema=schema,
            autoload_with=engine,
        )

        orders_table = Table(
            "orders",
            metadata,
            schema=schema,
            autoload_with=engine,
        )

        with engine.begin() as connection:
            customer_metrics = upsert_records(
                connection,
                customers_table,
                _records(valid_customers),
                "customer_id",
                ["customer_name", "email", "city"],
            )

            order_metrics = upsert_records(
                connection,
                orders_table,
                _records(valid_orders),
                "order_id",
                ["customer_id", "order_date", "amount", "status"],
            )

        logger.info("Customer load metrics: %s", customer_metrics)
        logger.info("Order load metrics: %s", order_metrics)

        return {
            "customers": customer_metrics,
            "orders": order_metrics,
        }

    except Exception:
        logger.exception("Database load failed")
        raise

    finally:
        if owns_engine:
            engine.dispose()
