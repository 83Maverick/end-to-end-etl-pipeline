import pandas as pd

from src.report import save_rejected_records


def test_reports_are_written_latest_and_history(tmp_path):
    cust = pd.DataFrame([{"customer_id": 1, "rejection_reason": "x; "}])
    orders = pd.DataFrame([{"order_id": 1, "rejection_reason": "y; "}])

    paths = save_rejected_records(cust, orders, tmp_path, timestamp="20260101_000000")

    assert paths["rejected_customers"].exists()
    assert (tmp_path / "history" / "rejected_orders_20260101_000000.csv").exists()
