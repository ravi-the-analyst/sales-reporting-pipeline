# Automated Sales Reporting Pipeline

An end-to-end analytics pipeline built with **SQL Server, Python and Power BI**. A new daily sales file is validated and loaded into a star-schema warehouse, a daily KPI report with alert rules is generated, and the whole job is scheduled with Windows Task Scheduler.

> Data: the public **Superstore** sample dataset (9,994 order lines, 2014-2017). The last month of orders (462 lines in 29 files) is held back and replayed one file per run to **simulate a live daily feed**.

![Architecture](docs/images/architecture.png)

## The problem it solves

A manual reporting routine means downloading a file, cleaning it in Excel, pasting it into a report and emailing it every day. That is slow, error-prone and easy to skip. This project replaces it with a pipeline that validates the data, keeps one source of truth, logs every run and produces the report without a person.

## What it does

- **Validates and cleans** each daily CSV (required columns, date parsing, positive quantity, non-negative sales, valid discount, duplicate lines).
- **Quarantines bad rows** to `data/rejected` and bad files to `data/failed`, and archives loaded files to `data/processed`.
- **Loads idempotently**: a stored procedure adds new customers, products and locations, then inserts only fact rows whose `line_id` does not exist yet. Re-running a file loads 0 rows.
- **Audits every run** in `dw.etl_log` (file, rows read, rows loaded, status, message).
- **Builds a daily KPI report** (HTML) for the latest order date with top sub-categories, the last 7 order days and **alert rules** (sales far below the recent average, negative profit).
- **Runs on a schedule** with Windows Task Scheduler (daily at 07:10) and emails the report when Gmail settings are provided.
- **Reports in Power BI**: three pages (Sales Overview, Products, Data Refresh Status).

## Tech stack

| Layer | Tools |
|---|---|
| Database | SQL Server Express, T-SQL (stored procedure, views), SSMS |
| ETL and reporting | Python, pandas, SQLAlchemy, pyodbc, python-dotenv, smtplib |
| BI | Power BI Desktop, DAX |
| Scheduling | Windows Task Scheduler, batch file |
| Tooling | Git and GitHub, Google Antigravity (AI-assisted coding) |

## Data model

One fact table at the grain of **one order line**, four dimensions and an audit table.

| Table | Purpose |
|---|---|
| `dw.fact_sales` | Sales, quantity, discount, profit per order line (`line_id` unique) |
| `dw.dim_date` | Calendar 2014-2027 |
| `dw.dim_customer` | Customer ID, name, segment |
| `dw.dim_product` | Product ID, name, category, sub-category |
| `dw.dim_geography` | Country, state, city, postal code, region |
| `dw.etl_log` | One row per ETL run |

### Data-quality decisions

- **Order ID is not unique** (5,009 orders across 9,994 lines), so `Row ID` is the unique key (`line_id`).
- **32 Product IDs have more than one name**; the most recent name wins.
- **780 customers ship to more than one city**, so geography is its own dimension.
- **Postal codes** are stored as text and zero-padded to 5 digits (leading zeros are lost when read as numbers).
- **Negative profit is kept**: it is a valid business loss, not bad data.

## Dashboard

| Sales Overview | Products |
|---|---|
| ![Overview](powerbi/screenshots/dashboard_overview.png) | ![Products](powerbi/screenshots/dashboard_products.png) |

![Data refresh status](powerbi/screenshots/dashboard_status.png)

### Example finding

Heavily discounted sub-categories earn thin or negative margins. Bookcases (21% average discount) run at about -3% margin and Machines (31%) at about 2%, while Labels, Paper and Envelopes (7-8% discount) earn margins above 40%. The ten least profitable products are mostly tables and printers or other office machines. This compares sub-category averages, so it shows a pattern, not proof that discounts alone cause the lower margins.

## Project structure

```
sales-reporting-pipeline/
  etl/        run_etl.py  daily_job.py  drop_next_file.py  split_data.py
              profile_data.py  test_connection.py  check_history.py
  sql/        01_schemas.sql  02_tables.sql  03_dim_date.sql
              04_load_proc.sql  05_views.sql
  tests/      test_clean.py
  powerbi/    sales_dashboard.pbix
  docs/images/  architecture.png and screenshots
  run_daily.bat   requirements.txt   .env.example   README.md
  (not committed) data/  logs/  reports/  .env  .venv/
```

## How to run it

**Prerequisites:** Windows 10/11, SQL Server Express and SSMS, ODBC Driver 18 for SQL Server, Python 3.10 or newer, Power BI Desktop.

1. Create a virtual environment and install packages:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. In SSMS, create the database `SalesDW` and run the scripts in `sql/` in order (01 to 05).
3. Download the Superstore dataset from Kaggle (`vivek468/superstore-dataset-final`) and save the CSV as `data/raw/Sample - Superstore.csv`.
4. Split it into history and a daily feed, then load the history:
   ```
   python etl/split_data.py
   python etl/run_etl.py
   ```
5. Run one "day" of the pipeline (drops the next feed file, loads it, builds the report):
   ```
   python etl/daily_job.py
   ```
   The report is saved in `reports/`.
6. Optional email: copy `.env.example` to `.env` and fill in a Gmail address and an app password.
7. Open the `.pbix` in Power BI Desktop, point the data source to your server if needed, and click **Home > Refresh**.
8. Run the unit tests for the validation rules (no database needed):
   ```
   pytest -v
   ```

### Scheduling

`run_daily.bat` starts the job. In Task Scheduler create a daily task (07:10) that runs the batch file by its full path with **Start in** set to the project folder. Untick "Start the task only if the computer is on AC power" and tick "Run task as soon as possible after a scheduled start is missed". Check success with the return code (0), `logs/etl.log`, `reports/` and `dw.etl_log`.

## Limitations and next steps

- Power BI Desktop does not refresh by itself: click Refresh after each run. Scheduled refresh needs the Power BI Service.
- The daily feed is simulated from a public dataset, not a live source.
- The job runs only while the computer is on, and SQL Server Express must be running.
- Alert thresholds are simple (sales more than 40% below the previous 7 order days, or negative profit) and should be tuned from historical variability.
- Next steps: dimension updates for changed attributes (SCD Type 2), Power BI Service scheduled refresh, and orchestration with a workflow tool.

## Skills demonstrated

SQL data modelling (star schema), T-SQL stored procedures and views, Python ETL with pandas, data validation and quarantine with pytest unit tests, idempotent loading, audit logging, DAX measures, dashboard design, task scheduling and reconciliation of totals across source, database and report.
