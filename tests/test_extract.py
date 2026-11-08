
import pandas as pd
import pytest

from src.extract import extract_csv


def test_extract_csv_reads_valid_file(tmp_path, monkeypatch):
    csv_file = tmp_path / "customers.csv"

    csv_file.write_text(
        "customer_id,customer_name,email,city\n"
        "101,Amit,amit@example.com,Mumbai\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "src.extract.DATA_DIR",
        tmp_path,
    )

    result = extract_csv("customers.csv")

    assert len(result) == 1
    assert result.iloc[0]["customer_id"] == 101


def test_extract_csv_raises_error_for_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "src.extract.DATA_DIR",
        tmp_path,
    )

    with pytest.raises(FileNotFoundError):
        extract_csv("customers.csv")


def test_extract_csv_rejects_empty_file(tmp_path, monkeypatch):
    (tmp_path / "customers.csv").write_text("", encoding="utf-8")

    monkeypatch.setattr(
        "src.extract.DATA_DIR",
        tmp_path,
    )

    with pytest.raises(ValueError, match="CSV file is empty"):
        extract_csv("customers.csv")


def test_extract_csv_rejects_headers_only_file(tmp_path, monkeypatch):
    (tmp_path / "customers.csv").write_text(
        "customer_id,customer_name,email,city\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "src.extract.DATA_DIR",
        tmp_path,
    )

    with pytest.raises(ValueError, match="no records"):
        extract_csv("customers.csv")


def test_extract_csv_rejects_missing_columns(tmp_path, monkeypatch):
    (tmp_path / "customers.csv").write_text(
        "customer_id,customer_name\n"
        "101,Amit\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "src.extract.DATA_DIR",
        tmp_path,
    )

    with pytest.raises(ValueError, match="Missing columns"):
        extract_csv("customers.csv")
