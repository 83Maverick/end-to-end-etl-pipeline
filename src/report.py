from datetime import datetime
from pathlib import Path

import pandas as pd

from src.logger_config import get_logger

logger = get_logger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"


def save_rejected_records(
    rejected_customers: pd.DataFrame,
    rejected_orders: pd.DataFrame,
    reports_dir: Path | None = None,
    timestamp: str | None = None,
) -> dict[str, Path]:
    """Write rejection reports.

    Each run writes timestamped files (history is kept) and refreshes
    ``rejected_*.csv`` as the latest copy.
    """
    reports_dir = Path(reports_dir or REPORTS_DIR)
    reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")

    paths = {}
    for name, frame in (
        ("rejected_customers", rejected_customers),
        ("rejected_orders", rejected_orders),
    ):
        latest = reports_dir / f"{name}.csv"
        archived = reports_dir / "history" / f"{name}_{timestamp}.csv"
        archived.parent.mkdir(exist_ok=True)
        frame.to_csv(latest, index=False)
        frame.to_csv(archived, index=False)
        paths[name] = latest
        logger.info("Saved %s (%s rows): %s", name, len(frame), latest)

    return paths
