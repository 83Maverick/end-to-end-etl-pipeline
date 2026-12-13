"""Integration tests: run against a throw-away schema in the configured Postgres.

Skipped automatically when no database is reachable.
"""
import uuid

import pandas as pd
import pytest
from sqlalchemy import text

from src.db import get_engine
from src.init_db import init_db
from src.load import fetch_existing_customer_ids, load_data
from src.runs import finish_run, start_run
from src.transform import transform_customers, transform_orders


@pytest.fixture()
def db():
    try:
        engine = get_engine()
        with engine.connect():
            pass
    except Exception as exc:  # no DB configured/reachable
        pytest.skip(f"database unavailable: {exc}")

    schema = f"test_{uuid.uuid4().hex[:8]}"
    init_db(engine, schema)
    yield engine, schema
    with engine.begin() as conn:
        conn.exec_driver_sql(f'DROP SCHEMA "{schema}" CASCADE')
    engine.dispose()


def frames():
    customers = pd.DataFrame([
        {"customer_id": 1, "customer_name": "A", "email": "a@example.com", "city": None},
    ])
    orders = pd.DataFrame([
        {"order_id": 10, "customer_id": 1, "order_date": "2026-10-01",
         "amount": 5, "status": "Pending"},
    ])
    vc, _ = transform_customers(customers)
    vo, _ = transform_orders(orders, vc)
    return vc, vo


def test_load_is_idempotent_and_detects_updates(db):
    engine, schema = db
    vc, vo = frames()

    first = load_data(vc, vo, engine=engine, schema=schema)
    assert first["customers"]["inserted"] == 1 and first["orders"]["inserted"] == 1

    second = load_data(vc, vo, engine=engine, schema=schema)
    assert second["customers"]["unchanged"] == 1 and second["orders"]["unchanged"] == 1

    vc.loc[0, "customer_name"] = "A2"
    third = load_data(vc, vo, engine=engine, schema=schema)
    assert third["customers"]["updated"] == 1


def test_existing_customer_ids_and_run_audit(db):
    engine, schema = db
    vc, vo = frames()
    load_data(vc, vo, engine=engine, schema=schema)
    assert fetch_existing_customer_ids(engine, schema) == {1}

    run_id = start_run(engine, schema)
    finish_run(engine, run_id, "SUCCESS", {"orders_valid": 1}, schema=schema)
    with engine.connect() as conn:
        row = conn.execute(
            text(f'SELECT status, orders_valid FROM "{schema}".etl_runs')
        ).one()
    assert tuple(row) == ("SUCCESS", 1)
