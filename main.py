import argparse
from pathlib import Path

from src.db import get_engine
from src.extract import extract_csv
from src.init_db import init_db
from src.load import fetch_existing_customer_ids, load_data
from src.logger_config import get_logger
from src.report import save_rejected_records
from src.runs import finish_run, start_run
from src.transform import transform_customers, transform_orders

logger = get_logger(__name__)


def run_pipeline(input_dir: Path | None = None, dry_run: bool = False,
                 reports_dir: Path | None = None) -> dict:
    """Run extract -> transform -> report -> load and return the run counts."""
    logger.info("=" * 20 + " ETL PIPELINE STARTED " + "=" * 20)

    engine = None if dry_run else get_engine()
    run_id = None
    counts: dict = {}

    try:
        if engine is not None:
            init_db(engine)
            run_id = start_run(engine)

        logger.info("Step 1: Extracting CSV files")
        customers = extract_csv("customers.csv", input_dir)
        orders = extract_csv("orders.csv", input_dir)

        logger.info("Step 2: Transforming data")
        known_ids = fetch_existing_customer_ids(engine) if engine else set()
        valid_customers, rejected_customers = transform_customers(customers)
        valid_orders, rejected_orders = transform_orders(
            orders, valid_customers, known_ids
        )

        counts = {
            "customers_source": len(customers),
            "customers_valid": len(valid_customers),
            "customers_rejected": len(rejected_customers),
            "orders_source": len(orders),
            "orders_valid": len(valid_orders),
            "orders_rejected": len(rejected_orders),
        }
        logger.info("Run counts: %s", counts)

        logger.info("Step 3: Generating rejection reports")
        save_rejected_records(rejected_customers, rejected_orders, reports_dir)

        if dry_run:
            logger.info("Dry run: skipping database load")
        else:
            logger.info("Step 4: Loading data into PostgreSQL")
            metrics = load_data(valid_customers, valid_orders, engine=engine)
            logger.info("Final load summary: %s", metrics)
            finish_run(engine, run_id, "SUCCESS", counts)

        logger.info("ETL PIPELINE COMPLETED SUCCESSFULLY")
        return counts

    except Exception as exc:
        logger.exception("ETL PIPELINE FAILED")
        if engine is not None and run_id is not None:
            try:
                finish_run(engine, run_id, "FAILED", counts, error=str(exc)[:1000])
            except Exception:
                logger.exception("Could not record failed run")
        raise
    finally:
        if engine is not None:
            engine.dispose()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Customer/order ETL pipeline")
    parser.add_argument("--input-dir", type=Path, help="folder with customers.csv and orders.csv")
    parser.add_argument("--reports-dir", type=Path, help="folder for rejection reports")
    parser.add_argument("--dry-run", action="store_true",
                        help="extract, transform and report without touching the database")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    run_pipeline(args.input_dir, args.dry_run, args.reports_dir)
