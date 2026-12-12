-- Staged claims.
-- Column names follow the Kaggle CSV headers (confirmed for POLICY_NUMBER,
-- CLAIM_AMOUNT, POLICY_EFF_DT, LOSS_DT, REPORT_DT, INSURANCE_TYPE; the rest
-- verified with databricks/check_headers.py). If a cast returns NULLs on a
-- date column, tell me the date format you saw and we add a format string.
--
-- PII (customer name, address, DOB) is deliberately NOT selected - that is
-- this project's masking point.

select
    cast(TRANSACTION_ID as string)        as claim_id,
    POLICY_NUMBER                          as policy_number,
    cast(AGENT_ID as string)               as agent_id,
    cast(VENDOR_ID as string)              as vendor_id,
    cast(CLAIM_AMOUNT as decimal(12, 2))   as claim_amount,
    INSURANCE_TYPE                         as insurance_type,
    cast(POLICY_EFF_DT as date)            as policy_eff_date,
    cast(LOSS_DT as date)                  as loss_date,
    cast(REPORT_DT as date)                as report_date
from {{ source('bronze', 'claims') }}
