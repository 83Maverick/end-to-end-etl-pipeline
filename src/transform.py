"""Validation and cleaning rules for customers and orders."""

from collections.abc import Iterable

import pandas as pd

EMAIL_PATTERN = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

VALID_STATUSES = {
    "completed": "Completed",
    "pending": "Pending",
    "shipped": "Shipped",
    "cancelled": "Cancelled",
    "refunded": "Refunded",
}


def _clean_text(series: pd.Series) -> pd.Series:
    """Trim whitespace; missing values become empty strings."""
    return series.astype("object").where(series.notna(), "").astype(str).str.strip()


def _to_int_id(series: pd.Series) -> pd.Series:
    """Coerce to nullable integers; non-numeric or fractional ids become <NA>."""
    numeric = pd.to_numeric(series, errors="coerce")
    numeric = numeric.where(numeric.isna() | (numeric % 1 == 0))
    return numeric.astype("Int64")


def _add_reason(df: pd.DataFrame, mask: pd.Series, reason: str) -> None:
    df.loc[mask, "rejection_reason"] += reason + "; "


def _split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    ok = df["rejection_reason"].eq("")
    valid = df[ok].drop(columns=["rejection_reason"]).reset_index(drop=True)
    rejected = df[~ok].copy()
    return valid, rejected


def _flag_duplicates(df: pd.DataFrame, column: str, reason: str) -> None:
    """Flag repeated ids, but only among rows that are otherwise valid.

    This stops an invalid first occurrence from causing a later, valid
    row with the same id to be rejected as a duplicate.
    """
    candidates = df["rejection_reason"].eq("") & df[column].notna()
    duplicate = candidates & df[column].where(candidates).duplicated(keep="first")
    _add_reason(df, duplicate, reason)


def transform_customers(
    customers: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = customers.copy()

    df["customer_id"] = _to_int_id(df["customer_id"])
    df["customer_name"] = _clean_text(df["customer_name"])
    df["email"] = _clean_text(df["email"]).str.lower()
    city = _clean_text(df["city"])
    df["city"] = city.where(city.ne(""), None)

    df["rejection_reason"] = ""

    _add_reason(df, df["customer_id"].isna(), "Missing customer_id")
    _add_reason(df, df["customer_name"].eq(""), "Missing customer_name")
    _add_reason(df, df["email"].eq(""), "Missing email")
    _add_reason(
        df,
        df["email"].ne("") & ~df["email"].str.match(EMAIL_PATTERN, na=False),
        "Invalid email",
    )
    _flag_duplicates(df, "customer_id", "Duplicate customer_id")

    return _split(df)


def transform_orders(
    orders: pd.DataFrame,
    valid_customers: pd.DataFrame,
    known_customer_ids: Iterable[int] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate orders.

    ``known_customer_ids`` are customers that already exist in the
    database, so orders can reference customers outside the current batch.
    """
    df = orders.copy()

    df["order_id"] = _to_int_id(df["order_id"])
    df["customer_id"] = _to_int_id(df["customer_id"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").round(2)
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    status = _clean_text(df["status"])
    df["status"] = status.str.lower().map(VALID_STATUSES)

    known = set(valid_customers["customer_id"].dropna())
    known |= set(known_customer_ids or [])

    df["rejection_reason"] = ""

    missing_customer = df["customer_id"].isna()

    _add_reason(df, df["order_id"].isna(), "Missing order_id")
    _add_reason(df, df["amount"].isna() | (df["amount"] <= 0), "Invalid amount")
    _add_reason(df, df["order_date"].isna(), "Invalid order_date")
    _add_reason(df, df["status"].isna(), "Invalid status")
    _add_reason(df, missing_customer, "Missing customer_id")
    _add_reason(
        df,
        ~missing_customer & ~df["customer_id"].isin(known),
        "Unknown customer_id",
    )
    _flag_duplicates(df, "order_id", "Duplicate order_id")

    # Keep the original text for rejected rows so reports show what was received.
    rejected_mask = df["rejection_reason"].ne("")
    df["status"] = df["status"].where(~rejected_mask | df["status"].notna(), status)

    valid, rejected = _split(df)
    valid["order_date"] = valid["order_date"].dt.date
    return valid, rejected
