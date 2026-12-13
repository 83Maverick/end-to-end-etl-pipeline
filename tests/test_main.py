from main import run_pipeline


def test_dry_run_end_to_end(tmp_path):
    (tmp_path / "customers.csv").write_text(
        "customer_id,customer_name,email,city\n"
        "1,A,a@example.com,X\n2,,b@example.com,Y\n"
    )
    (tmp_path / "orders.csv").write_text(
        "order_id,customer_id,order_date,amount,status\n"
        "10,1,2026-10-01,5,Completed\n11,9,2026-10-01,5,Completed\n"
    )
    counts = run_pipeline(tmp_path, dry_run=True, reports_dir=tmp_path / "reports")

    assert counts["customers_valid"] == 1 and counts["customers_rejected"] == 1
    assert counts["orders_valid"] == 1 and counts["orders_rejected"] == 1
    assert (tmp_path / "reports" / "rejected_orders.csv").exists()
