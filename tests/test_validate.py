"""Unit tests for the sales data validation module (etl/validate.py)."""

from datetime import datetime, timedelta
import pandas as pd
import pytest

from etl.validate import validate_sales_data, validate_schema, REQUIRED_COLUMNS


@pytest.fixture
def sample_valid_sales_df() -> pd.DataFrame:
    """Fixture providing a standard valid sales dataset."""
    today = datetime.now().strftime("%Y-%m-%d")
    return pd.DataFrame([
        {
            "order_id": "ORD-1001",
            "customer_id": "CUST-001",
            "product_id": "PROD-A",
            "order_date": today,
            "quantity": 5,
            "unit_price": 29.99,
            "region": "North America",
        },
        {
            "order_id": "ORD-1002",
            "customer_id": "CUST-002",
            "product_id": "PROD-B",
            "order_date": today,
            "quantity": 2,
            "unit_price": 149.50,
            "region": "EMEA",
        },
    ])


def test_validate_schema_success(sample_valid_sales_df):
    """Ensure valid dataframe passes schema verification."""
    errors = validate_schema(sample_valid_sales_df)
    assert len(errors) == 0


def test_validate_schema_missing_column():
    """Ensure missing required column is caught."""
    incomplete_df = pd.DataFrame([{"order_id": "ORD-1", "customer_id": "CUST-1"}])
    errors = validate_schema(incomplete_df)
    assert len(errors) > 0
    assert "Missing required columns" in errors[0]


def test_valid_dataset_passes(sample_valid_sales_df):
    """Ensure clean records are all marked valid."""
    result = validate_sales_data(sample_valid_sales_df)
    assert result.is_valid is True
    assert result.total_records == 2
    assert result.valid_count == 2
    assert result.rejected_count == 0
    assert result.rejected_df.empty


def test_mandatory_fields_null_or_empty():
    """Ensure empty or null mandatory IDs are rejected."""
    today = datetime.now().strftime("%Y-%m-%d")
    df = pd.DataFrame([
        {
            "order_id": "",  # Empty
            "customer_id": "CUST-001",
            "product_id": "PROD-A",
            "order_date": today,
            "quantity": 1,
            "unit_price": 10.0,
        },
        {
            "order_id": "ORD-1002",
            "customer_id": None,  # Null
            "product_id": "PROD-B",
            "order_date": today,
            "quantity": 1,
            "unit_price": 10.0,
        },
    ])

    result = validate_sales_data(df)
    assert result.valid_count == 0
    assert result.rejected_count == 2
    assert "Missing or empty order_id" in result.rejected_df.iloc[0]["rejection_reason"]
    assert "Missing or empty customer_id" in result.rejected_df.iloc[1]["rejection_reason"]


def test_invalid_and_future_dates():
    """Ensure malformed dates and future dates are rejected."""
    future_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    df = pd.DataFrame([
        {
            "order_id": "ORD-1003",
            "customer_id": "CUST-003",
            "product_id": "PROD-C",
            "order_date": "not-a-valid-date",
            "quantity": 2,
            "unit_price": 15.0,
        },
        {
            "order_id": "ORD-1004",
            "customer_id": "CUST-004",
            "product_id": "PROD-D",
            "order_date": future_date,
            "quantity": 2,
            "unit_price": 15.0,
        },
    ])

    result = validate_sales_data(df)
    assert result.valid_count == 0
    assert result.rejected_count == 2
    assert "Invalid order_date format" in result.rejected_df.iloc[0]["rejection_reason"]
    assert "order_date is in the future" in result.rejected_df.iloc[1]["rejection_reason"]


def test_invalid_quantity_and_price():
    """Ensure negative/zero quantities and negative prices are rejected."""
    today = datetime.now().strftime("%Y-%m-%d")
    df = pd.DataFrame([
        {
            "order_id": "ORD-1005",
            "customer_id": "CUST-005",
            "product_id": "PROD-E",
            "order_date": today,
            "quantity": 0,  # Invalid <= 0
            "unit_price": 50.0,
        },
        {
            "order_id": "ORD-1006",
            "customer_id": "CUST-006",
            "product_id": "PROD-F",
            "order_date": today,
            "quantity": 5,
            "unit_price": -10.0,  # Invalid < 0
        },
    ])

    result = validate_sales_data(df)
    assert result.valid_count == 0
    assert result.rejected_count == 2
    assert "Quantity must be an integer > 0" in result.rejected_df.iloc[0]["rejection_reason"]
    assert "Unit price must be numeric and >= 0" in result.rejected_df.iloc[1]["rejection_reason"]


def test_mixed_dataset_partitioning(sample_valid_sales_df):
    """Ensure dataset with both valid and invalid records partitions correctly."""
    invalid_row = pd.DataFrame([{
        "order_id": "ORD-9999",
        "customer_id": "CUST-999",
        "product_id": "PROD-Z",
        "order_date": "invalid-date",
        "quantity": -5,
        "unit_price": 20.0,
    }])
    mixed_df = pd.concat([sample_valid_sales_df, invalid_row], ignore_index=True)

    result = validate_sales_data(mixed_df)
    assert result.total_records == 3
    assert result.valid_count == 2
    assert result.rejected_count == 1
    assert result.is_valid is False
    assert len(result.valid_df) == 2
    assert len(result.rejected_df) == 1
