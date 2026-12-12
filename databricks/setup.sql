-- Session 1: run once in the Databricks SQL editor.
-- Creates the three medallion schemas and the landing volume that
-- Informatica (batch) and the event generator (streaming) write into.

CREATE SCHEMA IF NOT EXISTS workspace.bronze;
CREATE SCHEMA IF NOT EXISTS workspace.silver;
CREATE SCHEMA IF NOT EXISTS workspace.gold;

CREATE VOLUME IF NOT EXISTS workspace.bronze.landing;

-- Quick checks - each should return rows:
SHOW SCHEMAS IN workspace;   -- bronze, silver, gold must be listed
SELECT current_catalog();     -- should return 'workspace'
SELECT current_user();        -- your email
