-- ==============================================================================
-- 01_schemas.sql
-- Create layered architecture schemas for the Sales Reporting Pipeline:
-- 1. stg  - Staging layer for landing raw ingested data
-- 2. core - Normalized dimension and fact storage
-- 3. rpt  - Reporting and analytics layer for Power BI consumption
-- ==============================================================================

-- Staging Schema
IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'stg')
BEGIN
    EXEC('CREATE SCHEMA stg;');
END
GO

-- Core Dimension & Fact Layer
IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'core')
BEGIN
    EXEC('CREATE SCHEMA core;');
END
GO

-- Reporting Layer for Views & BI
IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'rpt')
BEGIN
    EXEC('CREATE SCHEMA rpt;');
END
GO
