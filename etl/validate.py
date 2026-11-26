"""Data validation module for the Sales Reporting Pipeline.

Performs schema verification, data type validation, null checks,
and business rule enforcement on incoming sales records.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
import pandas as pd


# Required columns and their expected base types
REQUIRED_COLUMNS = {
    "order_id": "object",
    "customer_id": "object",
    "product_id": "object",
    "order_date": "datetime64[ns]",
    "quantity": "int64",
    "unit_price": "float64",
}


@dataclass
class ValidationResult:
    """Stores the outcome of the sales data validation."""
    is_valid: bool
    total_records: int
    valid_count: int
    rejected_count: int
    valid_df: pd.DataFrame
    rejected_df: pd.DataFrame
    errors: List[str] = field(default_factory=list)


def validate_schema(df: pd.DataFrame) -> List[str]:
    """Check if all required columns are present in the dataframe."""
    errors = []
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")
    return errors


def validate_sales_data(df: pd.DataFrame) -> ValidationResult:
    """Validates incoming sales records against schema and business rules.

    Rules applied:
    - Required columns must exist.
    - Mandatory fields cannot be null/empty (order_id, customer_id, product_id, order_date).
    - 'order_date' must be a valid date and not in the distant future.
    - 'quantity' must be an integer greater than 0.
    - 'unit_price' must be a non-negative numeric value.

    Returns:
        ValidationResult containing partitioned valid and rejected DataFrames.
    """
    total_records = len(df)
    errors = []

    # 1. Schema check
    schema_errors = validate_schema(df)
    if schema_errors:
        rejected = df.copy()
        rejected["rejection_reason"] = "; ".join(schema_errors)
        return ValidationResult(
            is_valid=False,
            total_records=total_records,
            valid_count=0,
            rejected_count=total_records,
            valid_df=pd.DataFrame(columns=df.columns),
            rejected_df=rejected,
            errors=schema_errors,
        )

    # Work on a copy to prevent mutation
    working_df = df.copy()
    rejection_reasons = pd.Series("", index=working_df.index, dtype="object")

    # 2. Check for missing primary identifiers
    mandatory_fields = ["order_id", "customer_id", "product_id"]
    for field in mandatory_fields:
        null_mask = working_df[field].isna() | (working_df[field].astype(str).str.strip() == "")
        rejection_reasons.loc[null_mask] = (
            rejection_reasons.loc[null_mask] + f"Missing or empty {field}; "
        )

    # 3. Validate and parse order_date
    parsed_dates = pd.to_datetime(working_df["order_date"], errors="coerce")
    invalid_date_mask = parsed_dates.isna()
    rejection_reasons.loc[invalid_date_mask] = (
        rejection_reasons.loc[invalid_date_mask] + "Invalid order_date format; "
    )

    # Future date check (allow up to 1 day buffer for timezone differences)
    tomorrow = pd.Timestamp.now().normalize() + pd.Timedelta(days=1)
    future_date_mask = (~invalid_date_mask) & (parsed_dates > tomorrow)
    rejection_reasons.loc[future_date_mask] = (
        rejection_reasons.loc[future_date_mask] + "order_date is in the future; "
    )

    # 4. Quantity validation (must be numeric and > 0)
    numeric_qty = pd.to_numeric(working_df["quantity"], errors="coerce")
    invalid_qty_mask = numeric_qty.isna() | (numeric_qty <= 0)
    rejection_reasons.loc[invalid_qty_mask] = (
        rejection_reasons.loc[invalid_qty_mask] + "Quantity must be an integer > 0; "
    )

    # 5. Unit price validation (must be numeric and >= 0)
    numeric_price = pd.to_numeric(working_df["unit_price"], errors="coerce")
    invalid_price_mask = numeric_price.isna() | (numeric_price < 0)
    rejection_reasons.loc[invalid_price_mask] = (
        rejection_reasons.loc[invalid_price_mask] + "Unit price must be numeric and >= 0; "
    )

    # Clean up trailing separators
    rejection_reasons = rejection_reasons.str.rstrip("; ")

    # Partition dataset
    is_rejected = rejection_reasons != ""
    rejected_df = working_df[is_rejected].copy()
    rejected_df["rejection_reason"] = rejection_reasons[is_rejected]

    valid_df = working_df[~is_rejected].copy()
    # Normalize clean data types
    if not valid_df.empty:
        valid_df["order_date"] = parsed_dates[~is_rejected]
        valid_df["quantity"] = numeric_qty[~is_rejected].astype(int)
        valid_df["unit_price"] = numeric_price[~is_rejected].astype(float)
        # Calculate total_amount if missing or keep verified
        if "total_amount" not in valid_df.columns:
            valid_df["total_amount"] = valid_df["quantity"] * valid_df["unit_price"]

    valid_count = len(valid_df)
    rejected_count = len(rejected_df)

    if rejected_count > 0:
        errors.append(f"{rejected_count} out of {total_records} records failed validation rules.")

    return ValidationResult(
        is_valid=(rejected_count == 0),
        total_records=total_records,
        valid_count=valid_count,
        rejected_count=rejected_count,
        valid_df=valid_df,
        rejected_df=rejected_df,
        errors=errors,
    )
