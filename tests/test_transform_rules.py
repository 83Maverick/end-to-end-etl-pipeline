import pandas as pd

from src.transform import transform_customers, transform_orders


def cust(**kw):
    row = {"customer_id": 101, "customer_name": "Amit", "email": "a@example.com", "city": "Mumbai"}
    row.update(kw)
    return row


def order(**kw):
    row = {"order_id": 1, "customer_id": 101, "order_date": "2026-10-01",
           "amount": 10, "status": "Completed"}
    row.update(kw)
    return row


def test_missing_email_is_rejected():
    for email in (None, "", "   "):
        valid, rejected = transform_customers(pd.DataFrame([cust(email=email)]))
        assert valid.empty
        assert "Missing email" in rejected.iloc[0]["rejection_reason"]


def test_customer_text_is_normalised():
    valid, _ = transform_customers(
        pd.DataFrame([cust(email="  A@Example.COM ", city="  Pune ")])
    )
    assert valid.iloc[0]["email"] == "a@example.com"
    assert valid.iloc[0]["city"] == "Pune"


def test_blank_city_becomes_null():
    valid, _ = transform_customers(pd.DataFrame([cust(city="  ")]))
    assert pd.isna(valid.iloc[0]["city"])


def test_invalid_first_row_does_not_block_valid_duplicate_id():
    df = pd.DataFrame([cust(customer_name=None), cust(customer_name="Real")])
    valid, rejected = transform_customers(df)
    assert list(valid["customer_name"]) == ["Real"]
    assert len(rejected) == 1


def test_ids_are_integers_even_with_missing_values():
    valid, _ = transform_customers(pd.DataFrame([cust(), cust(customer_id=None)]))
    assert str(valid["customer_id"].dtype) == "Int64"
    assert valid.iloc[0]["customer_id"] == 101


def test_fractional_or_text_ids_are_rejected():
    _, rejected = transform_customers(
        pd.DataFrame([cust(customer_id=1.5), cust(customer_id="abc")])
    )
    assert len(rejected) == 2


def test_orders_may_reference_customers_already_in_database():
    valid_customers, _ = transform_customers(pd.DataFrame([cust()]))
    orders = pd.DataFrame([order(customer_id=555)])
    valid, rejected = transform_orders(orders, valid_customers)
    assert valid.empty
    valid, rejected = transform_orders(orders, valid_customers, known_customer_ids={555})
    assert len(valid) == 1 and rejected.empty


def test_status_is_validated_and_normalised():
    valid_customers, _ = transform_customers(pd.DataFrame([cust()]))
    orders = pd.DataFrame([
        order(order_id=1, status=" completed "),
        order(order_id=2, status="bogus"),
        order(order_id=3, status=None),
    ])
    valid, rejected = transform_orders(orders, valid_customers)
    assert list(valid["status"]) == ["Completed"]
    assert set(rejected["order_id"]) == {2, 3}
    assert rejected.set_index("order_id").loc[2, "status"] == "bogus"


def test_valid_orders_have_python_dates_and_rounded_amounts():
    valid_customers, _ = transform_customers(pd.DataFrame([cust()]))
    valid, _ = transform_orders(pd.DataFrame([order(amount=10.456)]), valid_customers)
    assert str(valid.iloc[0]["order_date"]) == "2026-10-01"
    assert valid.iloc[0]["amount"] == 10.46


def test_duplicate_order_ids_rejected_after_first_valid():
    valid_customers, _ = transform_customers(pd.DataFrame([cust()]))
    orders = pd.DataFrame([order(amount=-1), order(amount=5), order(amount=6)])
    valid, rejected = transform_orders(orders, valid_customers)
    assert list(valid["amount"]) == [5]
    assert "Duplicate order_id" in rejected.iloc[1]["rejection_reason"]
