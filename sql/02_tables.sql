-- 02_tables.sql
-- Star schema: one fact table (grain = one order line) and four dimensions,
-- plus the ETL audit table.
-- WARNING: this script DROPS and recreates the dw tables, so any loaded data is lost.
-- After running it, run 03_dim_date.sql and then reload the data with the ETL.

USE SalesDW;
GO

DROP TABLE IF EXISTS dw.fact_sales;
DROP TABLE IF EXISTS dw.dim_date;
DROP TABLE IF EXISTS dw.dim_customer;
DROP TABLE IF EXISTS dw.dim_product;
DROP TABLE IF EXISTS dw.dim_geography;
DROP TABLE IF EXISTS dw.etl_log;
GO

CREATE TABLE dw.dim_date (
    date_key     INT          NOT NULL PRIMARY KEY,   -- e.g. 20161108
    full_date    DATE         NOT NULL UNIQUE,
    day_of_month TINYINT      NOT NULL,
    day_name     NVARCHAR(10) NOT NULL,
    month_num    TINYINT      NOT NULL,
    month_name   NVARCHAR(10) NOT NULL,
    quarter_num  TINYINT      NOT NULL,
    year_num     SMALLINT     NOT NULL,
    is_weekend   BIT          NOT NULL
);

CREATE TABLE dw.dim_customer (
    customer_key  INT IDENTITY(1,1) PRIMARY KEY,
    customer_id   NVARCHAR(20)  NOT NULL UNIQUE,
    customer_name NVARCHAR(100) NOT NULL,
    segment       NVARCHAR(20)  NOT NULL
);

CREATE TABLE dw.dim_product (
    product_key  INT IDENTITY(1,1) PRIMARY KEY,
    product_id   NVARCHAR(20)  NOT NULL UNIQUE,
    product_name NVARCHAR(255) NOT NULL,
    category     NVARCHAR(30)  NOT NULL,
    sub_category NVARCHAR(30)  NOT NULL
);

CREATE TABLE dw.dim_geography (
    geography_key INT IDENTITY(1,1) PRIMARY KEY,
    country       NVARCHAR(50)  NOT NULL,
    state         NVARCHAR(50)  NOT NULL,
    city          NVARCHAR(100) NOT NULL,
    postal_code   NVARCHAR(10)  NULL,
    region        NVARCHAR(20)  NOT NULL,
    CONSTRAINT uq_geography UNIQUE (country, state, city, postal_code)
);

CREATE TABLE dw.fact_sales (
    sales_key      BIGINT IDENTITY(1,1) PRIMARY KEY,
    line_id        INT           NOT NULL UNIQUE,       -- Row ID: prevents duplicate loads
    order_id       NVARCHAR(20)  NOT NULL,              -- repeats across the lines of one order
    order_date_key INT           NOT NULL REFERENCES dw.dim_date(date_key),
    ship_date      DATE          NULL,
    ship_mode      NVARCHAR(30)  NULL,
    customer_key   INT           NOT NULL REFERENCES dw.dim_customer(customer_key),
    product_key    INT           NOT NULL REFERENCES dw.dim_product(product_key),
    geography_key  INT           NOT NULL REFERENCES dw.dim_geography(geography_key),
    quantity       INT           NOT NULL,
    sales          DECIMAL(12,4) NOT NULL,
    discount       DECIMAL(5,2)  NOT NULL,
    profit         DECIMAL(12,4) NOT NULL,
    loaded_at      DATETIME2     NOT NULL DEFAULT SYSDATETIME()
);

CREATE TABLE dw.etl_log (
    log_id      INT IDENTITY(1,1) PRIMARY KEY,
    run_time    DATETIME2     NOT NULL DEFAULT SYSDATETIME(),
    file_name   NVARCHAR(260) NULL,
    rows_read   INT           NULL,
    rows_loaded INT           NULL,
    status      NVARCHAR(20)  NOT NULL,
    message     NVARCHAR(500) NULL
);
GO
