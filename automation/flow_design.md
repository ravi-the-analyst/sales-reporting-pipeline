# Automation Workflow Design: Sales Reporting Pipeline

This document describes the end-to-end automated orchestration for the Sales Reporting Pipeline, detailing triggers, execution stages, error handling, Power BI refresh integration, and monitoring.

---

## 1. High-Level Architecture Overview

```
[Sales Data Source / CSV Drop]
               │
               ▼
   [data/inbox/ Directory]
               │
               ▼ (Event or Scheduled Trigger)
   [Automation Orchestrator] ─── (Power Automate / Task Scheduler / Cron)
               │
               ▼
      [etl/run_etl.py]
         ├─── Validation & Rejection Routing (data/rejected/)
         ├─── Staging Ingestion (stg.sales_raw)
         └─── File Archival (data/processed/)
               │
               ▼
   [SQL Stored Procedure] ─── core.usp_process_sales_staging
         ├─── Sync Dimensions (Date, Customer, Product)
         └─── Load Fact (core.fact_sales)
               │
               ▼
   [Power BI Dataset Refresh] ─── Power BI REST API / Scheduled Refresh
               │
               ▼
   [Alerting & Notification] ─── Email / MS Teams Webhook Notification
```

---

## 2. Trigger Strategy

| Mode | Mechanism | Frequency | Trigger Condition |
| :--- | :--- | :--- | :--- |
| **Scheduled Batch** | Windows Task Scheduler / Cron / Airflow | Daily at 02:00 AM | Time-based trigger to batch process yesterday's files |
| **Event-Driven** | Power Automate Desktop / File System Watcher | Real-time | Fires when new `.csv` or `.xlsx` is placed in `data/inbox/` |

---

## 3. Workflow Steps & State Machine

### Step 1: File Ingestion Check
- Verify that `data/inbox/` contains pending files matching `*.csv` or `*.xlsx`.
- If no files exist, log informational heartbeat and exit gracefully.

### Step 2: Validation & Execution (`etl/run_etl.py`)
- Python pipeline parses data and executes `validate_sales_data()`.
- **Valid Rows**: Written to staging database (`stg.sales_raw`).
- **Invalid Rows**: Filtered out, enriched with `rejection_reason`, and written to `data/rejected/rejected_<source>_<timestamp>.csv`.
- Processed inbox files are moved to `data/processed/` with timestamp suffixes.

### Step 3: Warehouse Dimension & Fact Update
- Execute stored procedure:
  ```sql
  EXEC core.usp_process_sales_staging;
  ```
- Ensures idempotent updates to `dim_date`, `dim_customer`, `dim_product`, and `fact_sales`.
- Staging table is purged upon verified commit.

### Step 4: Power BI Semantic Model Refresh
- Invoke Power BI Service REST API or local Power BI Gateway refresh:
  ```http
  POST https://api.powerbi.com/v1.0/myorg/groups/{groupId}/datasets/{datasetId}/refreshes
  ```
- Dashboard consumes views from `rpt` schema:
  - `rpt.vw_daily_sales_performance`
  - `rpt.vw_product_sales_analysis`
  - `rpt.vw_customer_sales_summary`
  - `rpt.vw_monthly_sales_trend`

### Step 5: Notifications & Logging
- **Success**: Log summary metrics (records loaded, throughput, execution duration).
- **Partial Failure / Rejections**: Trigger email alert to operations team with attached rejection summary.
- **Critical Failure**: Send high-priority incident alert with error traceback.

---

## 4. Screenshot Evidence Storage

Visual verification screenshots for Power Automate flow runs and Power BI report captures are maintained under:
- `automation/screenshots/`: Execution logs, workflow designer screenshots, run histories.
- `powerbi/screenshots/`: Visual captures of the published dashboard pages and KPI cards.
