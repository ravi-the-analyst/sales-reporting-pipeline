# Sales Reporting Pipeline

An automated, production-ready ETL and reporting pipeline designed to ingest, validate, transform, and report on sales transaction data. The architecture supports automated workflows, SQL data warehousing (Staging, Core, Reporting), and Power BI dashboard integration.

---

## 📁 Repository Structure

```
sales-reporting-pipeline/
│
├── data/
│   ├── inbox/              # Drop folder for incoming raw sales batches (.csv, .xlsx)
│   ├── processed/          # Archived successfully ingested raw files
│   └── rejected/           # Invalid records quarantined with detailed error reasons
│
├── etl/
│   ├── run_etl.py          # Main orchestration script: discovery, validation, load, archive
│   ├── validate.py         # Schema, data type, and business rule validation engine
│   ├── config.py           # Environment-based pipeline configuration loader
│   └── config.example.py   # Safe configuration reference template
│
├── sql/
│   ├── 01_schemas.sql      # Database schemas: stg, core, and rpt
│   ├── 02_tables.sql       # Staging, Dimension (Customer, Product, Date), and Fact tables
│   ├── 03_load_proc.sql    # Stored procedure to merge staging into core dimensions & fact
│   └── 04_views.sql        # Analytical views consumed directly by Power BI
│
├── powerbi/
│   ├── sales_dashboard.pbix # Power BI report file (add your local report here)
│   └── screenshots/        # Visual snapshots of dashboard views and KPI visuals
│
├── automation/
│   ├── flow_design.md      # Architecture documentation for scheduled/event-driven automation
│   └── screenshots/        # Evidence captures of automated run history and flow designers
│
├── tests/
│   └── test_validate.py    # Unit tests for schema validation and business rules
│
├── logs/                   # Pipeline execution logs (ignored by Git)
│
├── README.md               # Project guide and documentation
├── requirements.txt        # Python package dependencies
├── .env.example            # Safe template for environment variables and DB credentials
└── .gitignore              # Git ignore rules protecting logs, secrets, and temp data
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.10+
- Database access (SQL Server, Azure SQL, or SQLite for local development)
- (Optional) Power BI Desktop for editing `.pbix` reports

### 2. Environment Setup
Clone the repository and create an isolated virtual environment:

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (CMD):
.\venv\Scripts\activate.bat
# On macOS/Linux:
source venv/bin/activate

# Install required packages
pip install -r requirements.txt
```

### 3. Configure Credentials & Settings
Create your local `.env` file using the provided `.env.example` template:

```bash
cp .env.example .env
```

Open `.env` and configure your database connection parameters:
```ini
DB_DIALECT=mssql
DB_DRIVER=ODBC+Driver+18+for+SQL+Server
DB_HOST=localhost
DB_PORT=1433
DB_NAME=sales_reporting
DB_USER=your_db_username
DB_PASSWORD=your_secure_password
```

> [!IMPORTANT]
> Never commit `.env` or files containing plain-text credentials to version control. The `.gitignore` is already pre-configured to exclude sensitive configuration files and runtime logs.

---

## 🗄️ Database Initialization

Execute the SQL scripts in numerical sequence within your target database:

1. `sql/01_schemas.sql` — Initializes `stg`, `core`, and `rpt` schemas.
2. `sql/02_tables.sql` — Creates `stg.sales_raw`, dimensions (`dim_customer`, `dim_product`, `dim_date`), and `core.fact_sales`.
3. `sql/03_load_proc.sql` — Deploys `core.usp_process_sales_staging` stored procedure.
4. `sql/04_views.sql` — Deploys reporting views (`vw_daily_sales_performance`, `vw_product_sales_analysis`, etc.).

---

## ⚙️ Running the ETL Pipeline

1. Place incoming sales batch files (`.csv` or `.xlsx`) into the `data/inbox/` directory.
2. Execute the ETL runner:

```bash
python etl/run_etl.py
```

### Pipeline Flow:
1. **Extraction**: Detects pending files in `data/inbox/`.
2. **Validation**: Checks required columns, mandatory keys, date bounds, and positive values.
3. **Rejection Routing**: Any rows with failed rules are routed to `data/rejected/rejected_<source>_<timestamp>.csv` with explicit reasons.
4. **Staging Load**: Clean records are loaded into the staging table.
5. **Archival**: Raw inbox files are safely archived to `data/processed/`.
6. **Logging**: All execution progress is recorded in `logs/etl_YYYYMMDD.log` and standard output.

---

## 🧪 Running Automated Tests

Run the test suite using `pytest`:

```bash
pytest tests/ -v
```

---

## 📊 Power BI & Automation Integration

- **Power BI Dashboard**: Connects to the database using views in the `rpt` schema. Place your working `.pbix` file in the `powerbi/` directory and save dashboard snapshots under `powerbi/screenshots/`.
- **Workflow Automation**: Detailed integration patterns (event triggers, Power Automate, and scheduled Task Scheduler jobs) are documented in [`automation/flow_design.md`](automation/flow_design.md).
