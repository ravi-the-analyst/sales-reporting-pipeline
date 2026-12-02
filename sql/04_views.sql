USE SalesDW;
GO
CREATE OR ALTER VIEW dw.vw_daily_kpis AS
SELECT d.full_date,
       SUM(f.sales)  AS total_sales,
       SUM(f.profit) AS total_profit,
       COUNT(DISTINCT f.order_id) AS orders,
       SUM(f.quantity) AS units,
       SUM(f.sales) / NULLIF(COUNT(DISTINCT f.order_id), 0) AS avg_order_value
FROM dw.fact_sales f
JOIN dw.dim_date d ON d.date_key = f.order_date_key
GROUP BY d.full_date;
GO

SELECT TOP 5 * FROM dw.vw_daily_kpis ORDER BY full_date DESC;