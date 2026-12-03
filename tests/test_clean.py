"""Unit tests for the validation and cleaning rules in etl/run_etl.py.

These tests need no database: clean() only works on a pandas DataFrame.
Run from the project root with:  pytest -v
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "etl"))
from run_etl import clean  # noqa: E402


def make_row(**overrides):
    row = {
        "Row ID": 1, "Order ID": "CA-2017-000001", "Order Date": "12/1/2017",
        "Ship Date": "12/5/2017", "Ship Mode": "Standard Class",
        "Customer ID": "AB-10000", "Customer Name": "Test Customer",
        "Segment": "Consumer", "Country": "United States", "City": "Henderson",
        "State": "Kentucky", "Postal Code": 2108, "Region": "South",
        "Product ID": "FUR-BO-10000001", "Category": "Furniture",
        "Sub-Category": "Bookcases", "Product Name": "Test Bookcase",
        "Sales": 100.0, "Quantity": 2, "Discount": 0.1, "Profit": 20.0,
    }
    row.update(overrides)
    return row


def frame(*rows):
    return pd.DataFrame(list(rows))


def test_valid_row_passes_and_postal_code_is_padded():
    good, bad = clean(frame(make_row()))
    assert len(good) == 1 and len(bad) == 0
    assert good.iloc[0]["postal_code"] == "02108"


def test_negative_profit_is_kept():
    good, bad = clean(frame(make_row(Profit=-50.0)))
    assert len(good) == 1 and len(bad) == 0


def test_zero_quantity_is_rejected():
    good, bad = clean(frame(make_row(Quantity=0)))
    assert len(good) == 0
    assert bad.iloc[0]["reject_reason"] == "bad quantity"


def test_invalid_date_is_rejected():
    good, bad = clean(frame(make_row(**{"Order Date": "13/45/2017"})))
    assert len(good) == 0
    assert bad.iloc[0]["reject_reason"] == "bad order_date"


def test_discount_above_one_is_rejected():
    good, bad = clean(frame(make_row(Discount=1.5)))
    assert len(good) == 0
    assert bad.iloc[0]["reject_reason"] == "bad discount"


def test_duplicate_line_id_keeps_first_and_rejects_second():
    good, bad = clean(frame(make_row(), make_row(**{"Product Name": "Other"})))
    assert len(good) == 1 and len(bad) == 1
    assert bad.iloc[0]["reject_reason"] == "duplicate line_id"


def test_missing_required_column_raises():
    df = frame(make_row()).drop(columns=["Sales"])
    with pytest.raises(ValueError):
        clean(df)