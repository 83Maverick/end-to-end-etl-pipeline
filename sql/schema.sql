-- Tables are unqualified: they are created in the current search_path
-- (public by default; see src/init_db.py).

CREATE TABLE IF NOT EXISTS customers (
    customer_id   INTEGER PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    email         VARCHAR(255) NOT NULL,
    city          VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id    INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    order_date  DATE NOT NULL,
    amount      NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    status      VARCHAR(30) NOT NULL
);

CREATE TABLE IF NOT EXISTS etl_runs (
    run_id             SERIAL PRIMARY KEY,
    started_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at        TIMESTAMPTZ,
    status             VARCHAR(20) NOT NULL DEFAULT 'RUNNING',
    customers_source   INTEGER,
    customers_valid    INTEGER,
    customers_rejected INTEGER,
    orders_source      INTEGER,
    orders_valid       INTEGER,
    orders_rejected    INTEGER,
    error_message      TEXT
);
