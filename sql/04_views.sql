-- ==============================================================================
-- 04_views.sql
-- Analytical and Reporting Views for Power BI consumption.
-- ==============================================================================

-- 1. Daily Sales Summary View
CREATE OR ALTER VIEW rpt.vw_daily_sales_performance
AS
SELECT
    d.full_date                     AS sales_date,
    d.calendar_year                 AS sales_year,
    d.month_name                    AS sales_month,
    d.calendar_quarter              AS sales_quarter,
    d.is_weekend                    AS is_weekend,
    COUNT(DISTINCT f.order_id)      AS total_orders,
    SUM(f.quantity)                 AS total_units_sold,
    SUM(f.discount_amount)          AS total_discounts,
    SUM(f.net_sales_amount)         AS total_revenue,
    AVG(f.net_sales_amount)         AS avg_order_line_value
FROM core.fact_sales f
INNER JOIN core.dim_date d ON f.date_key = d.date_key
GROUP BY
    d.full_date,
    d.calendar_year,
    d.month_name,
    d.calendar_quarter,
    d.is_weekend;
GO

-- 2. Product Category Performance View
CREATE OR ALTER VIEW rpt.vw_product_sales_analysis
AS
SELECT
    p.product_id,
    p.product_name,
    ISNULL(p.category, 'Uncategorized') AS product_category,
    COUNT(DISTINCT f.order_id)          AS orders_count,
    SUM(f.quantity)                     AS units_sold,
    SUM(f.net_sales_amount)             AS gross_revenue,
    AVG(f.unit_price)                   AS average_selling_price
FROM core.fact_sales f
INNER JOIN core.dim_product p ON f.product_key = p.product_key
GROUP BY
    p.product_id,
    p.product_name,
    p.category;
GO

-- 3. Customer Segment and Regional Summary View
CREATE OR ALTER VIEW rpt.vw_customer_sales_summary
AS
SELECT
    c.customer_id,
    c.customer_segment,
    c.region,
    MIN(d.full_date)                    AS first_purchase_date,
    MAX(d.full_date)                    AS latest_purchase_date,
    COUNT(DISTINCT f.order_id)          AS total_orders,
    SUM(f.net_sales_amount)             AS lifetime_spend,
    AVG(f.net_sales_amount)             AS average_order_value
FROM core.fact_sales f
INNER JOIN core.dim_customer c ON f.customer_key = c.customer_key
INNER JOIN core.dim_date d ON f.date_key = d.date_key
GROUP BY
    c.customer_id,
    c.customer_segment,
    c.region;
GO

-- 4. Monthly Executive Trend View
CREATE OR ALTER VIEW rpt.vw_monthly_sales_trend
AS
SELECT
    d.calendar_year,
    d.month_number,
    d.month_name,
    COUNT(DISTINCT f.order_id)          AS total_orders,
    SUM(f.quantity)                     AS total_units,
    SUM(f.net_sales_amount)             AS monthly_revenue
FROM core.fact_sales f
INNER JOIN core.dim_date d ON f.date_key = d.date_key
GROUP BY
    d.calendar_year,
    d.month_number,
    d.month_name;
GO
