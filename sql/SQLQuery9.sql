USE SalesDW;
SELECT COUNT(*) AS fact_rows, SUM(sales) AS total_sales, SUM(profit) AS total_profit
FROM dw.fact_sales;

SELECT (SELECT COUNT(*) FROM dw.dim_customer)  AS customers,
       (SELECT COUNT(*) FROM dw.dim_product)   AS products,
       (SELECT COUNT(*) FROM dw.dim_geography) AS geographies;

SELECT log_id, run_time, file_name, rows_read, rows_loaded, status
FROM dw.etl_log ORDER BY log_id;