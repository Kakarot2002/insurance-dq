-- FALLBACK batch load - use only if we skip Informatica (e.g. it refuses
-- personal emails, or the Secure Agent is too heavy for the laptop).
--
-- 1. Upload the 3 Kaggle CSVs first:
--    Catalog > workspace > bronze > landing > "Upload to this volume"
--    Put them in a folder called batch/ (create it first).
-- 2. Run blocks 1-3 one at a time in the SQL editor, then block 4.
--
-- NOTE: use EITHER Informatica OR this file for bronze.claims/agents/vendors,
-- never both, or rows get double-loaded.

-- 1) Claims ------------------------------------------------------------
CREATE OR REPLACE TABLE workspace.bronze.claims AS
SELECT *, current_timestamp() AS _loaded_at
FROM read_files(
  '/Volumes/workspace/bronze/landing/batch/insurance_data.csv',
  format => 'csv', header => true, inferSchema => true
);

-- 2) Agents (employees) -------------------------------------------------
CREATE OR REPLACE TABLE workspace.bronze.agents AS
SELECT *, current_timestamp() AS _loaded_at
FROM read_files(
  '/Volumes/workspace/bronze/landing/batch/employee_data.csv',
  format => 'csv', header => true, inferSchema => true
);

-- 3) Vendors ------------------------------------------------------------
CREATE OR REPLACE TABLE workspace.bronze.vendors AS
SELECT *, current_timestamp() AS _loaded_at
FROM read_files(
  '/Volumes/workspace/bronze/landing/batch/vendor_data.csv',
  format => 'csv', header => true, inferSchema => true
);

-- 4) Verify - counts must match the CSV row counts ----------------------
SELECT 'claims' AS tbl, count(*) AS row_cnt FROM workspace.bronze.claims
UNION ALL SELECT 'agents', count(*) FROM workspace.bronze.agents
UNION ALL SELECT 'vendors', count(*) FROM workspace.bronze.vendors;

-- If read_files is not available on your warehouse, the older syntax is:
--   FROM '/Volumes/workspace/bronze/landing/batch/insurance_data.csv'
--   USING CSV FORMAT_OPTIONS ('header' = 'true', 'inferSchema' = 'true')
