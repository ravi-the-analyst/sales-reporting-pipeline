SELECT COUNT(*) AS fact_rows, SUM(sales) AS total_sales, SUM(profit) AS total_profit
FROM dw.fact_sales;