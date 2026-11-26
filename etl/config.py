"""Configuration management for the Sales Reporting Pipeline.

All sensitive credentials and environment-specific settings are loaded from
environment variables or a local .env file. No secrets are hardcoded.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve project root directory (one level up from etl/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env file from project root if it exists
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")


class Config:
    """Application and Pipeline Configuration."""

    # Project directories
    ROOT_DIR: Path = PROJECT_ROOT
    DATA_DIR: Path = PROJECT_ROOT / "data"
    INBOX_DIR: Path = Path(os.getenv("DATA_INBOX_DIR", PROJECT_ROOT / "data" / "inbox"))
    PROCESSED_DIR: Path = Path(os.getenv("DATA_PROCESSED_DIR", PROJECT_ROOT / "data" / "processed"))
    REJECTED_DIR: Path = Path(os.getenv("DATA_REJECTED_DIR", PROJECT_ROOT / "data" / "rejected"))
    LOGS_DIR: Path = Path(os.getenv("LOGS_DIR", PROJECT_ROOT / "logs"))

    # Database configuration loaded from environment variables
    DB_DIALECT: str = os.getenv("DB_DIALECT", "mssql")
    DB_DRIVER: str = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: str = os.getenv("DB_PORT", "1433")
    DB_NAME: str = os.getenv("DB_NAME", "sales_reporting")
    DB_USER: str = os.getenv("DB_USER", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_TRUST_SERVER_CERTIFICATE: str = os.getenv("DB_TRUST_SERVER_CERTIFICATE", "yes")

    # Pipeline parameters
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    BATCH_SIZE: int = int(os.getenv("BATCH_SIZE", "1000"))
    ARCHIVE_PROCESSED_FILES: bool = os.getenv("ARCHIVE_PROCESSED_FILES", "True").lower() in ("true", "1", "yes")

    @classmethod
    def get_db_connection_url(cls) -> str:
        """Constructs a database connection URL for SQLAlchemy.
        
        Credentials are read directly from the loaded environment variables.
        """
        if cls.DB_USER and cls.DB_PASSWORD:
            auth_part = f"{cls.DB_USER}:{cls.DB_PASSWORD}@"
        else:
            auth_part = ""

        if "sqlite" in cls.DB_DIALECT.lower():
            db_path = cls.DATA_DIR / f"{cls.DB_NAME}.db"
            return f"sqlite:///{db_path}"

        # Standard connection string for SQL Server / ODBC or Postgres / MySQL
        driver_param = f"?driver={cls.DB_DRIVER.replace(' ', '+')}&TrustServerCertificate={cls.DB_TRUST_SERVER_CERTIFICATE}"
        return f"{cls.DB_DIALECT}+pyodbc://{auth_part}{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}{driver_param}"

    @classmethod
    def ensure_directories_exist(cls) -> None:
        """Ensure all required pipeline directories exist on disk."""
        for path in [cls.INBOX_DIR, cls.PROCESSED_DIR, cls.REJECTED_DIR, cls.LOGS_DIR]:
            path.mkdir(parents=True, exist_ok=True)


config = Config()
