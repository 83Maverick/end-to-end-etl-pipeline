
from pathlib import Path

import pandas as pd

from src.logger_config import get_logger

logger = get_logger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

REQUIRED_COLUMNS = {
    "customers.csv": {
        "customer_id",
        "customer_name",
        "email",
        "city",
    },
    "orders.csv": {
        "order_id",
        "customer_id",
        "order_date",
        "amount",
        "status",
    },
}


def extract_csv(file_name: str, data_dir: Path | None = None) -> pd.DataFrame:
    """Read and validate a CSV file."""

    file_path = Path(data_dir or DATA_DIR) / file_name

    if not file_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    try:
        df = pd.read_csv(file_path)
    except pd.errors.EmptyDataError:
        raise ValueError(f"CSV file is empty: {file_name}") from None

    if df.empty:
        raise ValueError(
            f"CSV contains headers but no records: {file_name}"
        )

    required_columns = REQUIRED_COLUMNS.get(file_name)

    if required_columns:
        missing_columns = required_columns - set(df.columns)

        if missing_columns:
            raise ValueError(
                f"Missing columns in {file_name}: "
                f"{sorted(missing_columns)}"
            )

    logger.info("Extracted %s rows from %s", len(df), file_name)

    return df


if __name__ == "__main__":
    customers = extract_csv("customers.csv")
    orders = extract_csv("orders.csv")

    print("\nCustomers preview:")
    print(customers.head())

    print("\nOrders preview:")
    print(orders.head())
