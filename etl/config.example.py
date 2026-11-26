"""Safe configuration template example.

Copy this file or refer to it when configuring your pipeline parameters.
Actual sensitive configuration must be placed in a local .env file.
"""

from pathlib import Path

# Base Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Database Connection Template (Sample values only - do not store real credentials)
DB_CONFIG_TEMPLATE = {
    "dialect": "mssql",
    "driver": "ODBC Driver 18 for SQL Server",
    "host": "localhost",
    "port": 1433,
    "database": "sales_reporting",
    "username": "your_db_username",
    "password": "your_secure_password",
    "trust_server_certificate": "yes",
}

# Runtime & Pipeline Settings
PIPELINE_SETTINGS = {
    "inbox_dir": PROJECT_ROOT / "data" / "inbox",
    "processed_dir": PROJECT_ROOT / "data" / "processed",
    "rejected_dir": PROJECT_ROOT / "data" / "rejected",
    "logs_dir": PROJECT_ROOT / "logs",
    "log_level": "INFO",
    "batch_size": 1000,
    "archive_processed_files": True,
}
