import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text, NVARCHAR, Date, Integer, Numeric

engine = create_engine(
    "mssql+pyodbc://@localhost\\SQLEXPRESS/SalesDW"
    "?driver=ODBC+Driver+18+for+SQL+Server"
    "&trusted_connection=yes&TrustServerCertificate=yes",
    fast_executemany=True,
)

INBOX, PROCESSED = Path("data/inbox"), Path("data/processed")
REJECTED, FAILED = Path("data/rejected"), Path("data/failed")

COLUMN_MAP = {
    "Row ID": "line_id", "Order ID": "order_id", "Order Date": "order_date",
    "Ship Date": "ship_date", "Ship Mode": "ship_mode", "Customer ID": "customer_id",
    "Customer Name": "customer_name", "Segment": "segment", "Country": "country",
    "City": "city", "State": "state", "Postal Code": "postal_code", "Region": "region",
    "Product ID": "product_id", "Category": "category", "Sub-Category": "sub_category",
    "Product Name": "product_name", "Sales": "sales", "Quantity": "quantity",
    "Discount": "discount", "Profit": "profit",
}

STAGING_TYPES = {
    "line_id": Integer(), "order_id": NVARCHAR(20), "order_date": Date(),
    "ship_date": Date(), "ship_mode": NVARCHAR(30), "customer_id": NVARCHAR(20),
    "customer_name": NVARCHAR(100), "segment": NVARCHAR(20), "country": NVARCHAR(50),
    "city": NVARCHAR(100), "state": NVARCHAR(50), "postal_code": NVARCHAR(10),
    "region": NVARCHAR(20), "product_id": NVARCHAR(20), "category": NVARCHAR(30),
    "sub_category": NVARCHAR(30), "product_name": NVARCHAR(255),
    "sales": Numeric(12, 4), "quantity": Integer(), "discount": Numeric(5, 2),
    "profit": Numeric(12, 4),
}


def read_csv_safely(path):
    try:
        return pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1")


def clean(df):
    """Return (good_rows, rejected_rows). Raises if required columns are missing."""
    missing = [c for c in COLUMN_MAP if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = df[list(COLUMN_MAP)].rename(columns=COLUMN_MAP)

    df["order_date"] = pd.to_datetime(df["order_date"], format="%m/%d/%Y", errors="coerce")
    df["ship_date"] = pd.to_datetime(df["ship_date"], format="%m/%d/%Y", errors="coerce")
    df["postal_code"] = (pd.to_numeric(df["postal_code"], errors="coerce")
                         .astype("Int64").astype("string").str.zfill(5))

    checks = {
        "missing key": df[["line_id", "order_id", "customer_id", "product_id"]].isna().any(axis=1),
        "bad order_date": df["order_date"].isna(),
        "bad quantity": ~(df["quantity"] > 0),
        "negative sales": ~(df["sales"] >= 0),
        "bad discount": ~df["discount"].between(0, 1),
        "duplicate line_id": df.duplicated(subset="line_id", keep="first"),
    }
    reason = pd.Series("", index=df.index)
    for name, mask in checks.items():
        reason[mask & (reason == "")] = name

    bad = df[reason != ""].assign(reject_reason=reason[reason != ""])
    good = df[reason == ""].astype({"line_id": "int64", "quantity": "int64"})
    return good, bad


def log(con, file_name, rows_read, rows_loaded, status, message=""):
    con.execute(
        text("INSERT INTO dw.etl_log (file_name, rows_read, rows_loaded, status, message) "
             "VALUES (:f, :r, :l, :s, :m)"),
        {"f": file_name, "r": rows_read, "l": rows_loaded, "s": status, "m": message[:500]},
    )


def process_file(path):
    rows_read = 0
    try:
        raw = read_csv_safely(path)
        rows_read = len(raw)
        good, bad = clean(raw)

        if not bad.empty:
            REJECTED.mkdir(parents=True, exist_ok=True)
            bad.to_csv(REJECTED / f"rejected_{path.name}", index=False)

        good.to_sql("stg_sales", engine, schema="stg", if_exists="replace",
                    index=False, dtype=STAGING_TYPES)

        with engine.begin() as con:
            before = con.execute(text("SELECT COUNT(*) FROM dw.fact_sales")).scalar()
            con.execute(text("EXEC dw.usp_load_sales"))
            after = con.execute(text("SELECT COUNT(*) FROM dw.fact_sales")).scalar()
            note = f"{len(bad)} rows rejected" if len(bad) else ""
            log(con, path.name, rows_read, after - before, "SUCCESS", note)

        PROCESSED.mkdir(parents=True, exist_ok=True)
        path.replace(PROCESSED / path.name)
        logging.info("%s: read %d, loaded %d, rejected %d",
                     path.name, rows_read, after - before, len(bad))

    except Exception as exc:
        logging.exception("Failed on %s", path.name)
        with engine.begin() as con:
            log(con, path.name, rows_read, 0, "FAILED", str(exc))
        FAILED.mkdir(parents=True, exist_ok=True)
        path.replace(FAILED / path.name)


def main():
    Path("logs").mkdir(exist_ok=True)
    INBOX.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler("logs/etl.log"), logging.StreamHandler()])
    files = sorted(INBOX.glob("*.csv"))
    if not files:
        logging.info("No files in inbox")
    for f in files:
        process_file(f)


if __name__ == "__main__":
    main()
