-- 03_dim_date.sql
-- Fills the calendar table (2014-01-01 to 2027-12-31). Run once after 02_tables.sql.

USE SalesDW;
GO
SET DATEFIRST 7;   -- Sunday = 1, Saturday = 7

IF NOT EXISTS (SELECT 1 FROM dw.dim_date)
BEGIN
    WITH d AS (
        SELECT CAST('2014-01-01' AS DATE) AS dt
        UNION ALL
        SELECT DATEADD(DAY, 1, dt) FROM d WHERE dt < '2027-12-31'
    )
    INSERT INTO dw.dim_date
           (date_key, full_date, day_of_month, day_name, month_num,
            month_name, quarter_num, year_num, is_weekend)
    SELECT YEAR(dt) * 10000 + MONTH(dt) * 100 + DAY(dt),
           dt, DAY(dt), DATENAME(WEEKDAY, dt), MONTH(dt),
           DATENAME(MONTH, dt), DATEPART(QUARTER, dt), YEAR(dt),
           CASE WHEN DATEPART(WEEKDAY, dt) IN (1, 7) THEN 1 ELSE 0 END
    FROM d
    OPTION (MAXRECURSION 0);
END
GO

-- Check: expect 5113 days from 2014-01-01 to 2027-12-31
SELECT COUNT(*) AS total_days, MIN(full_date) AS first_day, MAX(full_date) AS last_day
FROM dw.dim_date;
GO
