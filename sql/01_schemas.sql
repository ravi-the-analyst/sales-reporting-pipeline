-- 01_schemas.sql
-- Creates the SalesDW database and the two schemas used by the pipeline.
--   stg = staging (raw landing table, replaced on every ETL run)
--   dw  = warehouse (star schema + audit log)
-- Safe to run more than once.

IF DB_ID('SalesDW') IS NULL
    CREATE DATABASE SalesDW;
GO

USE SalesDW;
GO

IF SCHEMA_ID('stg') IS NULL EXEC('CREATE SCHEMA stg');
IF SCHEMA_ID('dw')  IS NULL EXEC('CREATE SCHEMA dw');
GO
