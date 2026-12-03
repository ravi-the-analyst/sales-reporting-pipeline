-- 04_load_proc.sql
-- Moves clean rows from stg.stg_sales into the star schema.
-- Idempotent: dimension rows are added only if missing, fact rows only if line_id is new,
-- so loading the same file twice adds 0 rows.

USE SalesDW;
GO
CREATE OR ALTER PROCEDURE dw.usp_load_sales
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;   -- any error rolls back everything
    BEGIN TRANSACTION;

    -- 1. New customers
    INSERT INTO dw.dim_customer (customer_id, customer_name, segment)
    SELECT s.customer_id, s.customer_name, s.segment
    FROM (SELECT customer_id, customer_name, segment,
                 ROW_NUMBER() OVER (PARTITION BY customer_id
                                    ORDER BY order_date DESC, line_id DESC) AS rn
          FROM stg.stg_sales) s
    WHERE s.rn = 1
      AND NOT EXISTS (SELECT 1 FROM dw.dim_customer c
                      WHERE c.customer_id = s.customer_id);

    -- 2. New products (latest name wins when one product_id has several names)
    INSERT INTO dw.dim_product (product_id, product_name, category, sub_category)
    SELECT s.product_id, s.product_name, s.category, s.sub_category
    FROM (SELECT product_id, product_name, category, sub_category,
                 ROW_NUMBER() OVER (PARTITION BY product_id
                                    ORDER BY order_date DESC, line_id DESC) AS rn
          FROM stg.stg_sales) s
    WHERE s.rn = 1
      AND NOT EXISTS (SELECT 1 FROM dw.dim_product p
                      WHERE p.product_id = s.product_id);

    -- 3. New geographies
    INSERT INTO dw.dim_geography (country, state, city, postal_code, region)
    SELECT DISTINCT s.country, s.state, s.city, s.postal_code, s.region
    FROM stg.stg_sales s
    WHERE NOT EXISTS (SELECT 1 FROM dw.dim_geography g
                      WHERE g.country = s.country AND g.state = s.state
                        AND g.city = s.city
                        AND ISNULL(g.postal_code, '') = ISNULL(s.postal_code, ''));

    -- 4. New fact rows only
    INSERT INTO dw.fact_sales
           (line_id, order_id, order_date_key, ship_date, ship_mode,
            customer_key, product_key, geography_key,
            quantity, sales, discount, profit)
    SELECT s.line_id, s.order_id,
           YEAR(s.order_date) * 10000 + MONTH(s.order_date) * 100 + DAY(s.order_date),
           s.ship_date, s.ship_mode,
           c.customer_key, p.product_key, g.geography_key,
           s.quantity, s.sales, s.discount, s.profit
    FROM stg.stg_sales s
    JOIN dw.dim_customer  c ON c.customer_id = s.customer_id
    JOIN dw.dim_product   p ON p.product_id  = s.product_id
    JOIN dw.dim_geography g ON g.country = s.country AND g.state = s.state
                           AND g.city = s.city
                           AND ISNULL(g.postal_code, '') = ISNULL(s.postal_code, '')
    WHERE NOT EXISTS (SELECT 1 FROM dw.fact_sales f WHERE f.line_id = s.line_id);

    COMMIT TRANSACTION;
END;
GO
