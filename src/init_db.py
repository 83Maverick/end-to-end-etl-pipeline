"""Create the pipeline tables from sql/schema.sql."""

from pathlib import Path

from src.db import get_engine
from src.logger_config import get_logger

logger = get_logger(__name__)

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "sql" / "schema.sql"


def init_db(engine=None, schema: str = "public") -> None:
    owns_engine = engine is None
    engine = engine or get_engine()
    sql = SCHEMA_FILE.read_text(encoding="utf-8")

    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            connection.exec_driver_sql(f'SET LOCAL search_path TO "{schema}"')
            connection.exec_driver_sql(sql)
        logger.info("Database schema ready (%s)", schema)
    finally:
        if owns_engine:
            engine.dispose()


if __name__ == "__main__":
    init_db()
