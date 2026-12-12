-- Staged agents, from employee_data.csv (confirmed columns).
-- PII policy in action:
--   - name and address are HASHED (sha2) so analytics still has a joinable
--     identifier without exposing values
--   - bank routing/account columns are NEVER selected at all
select
    cast(AGENT_ID as string)      as agent_id,
    sha2(AGENT_NAME, 256)         as agent_name_masked,
    sha2(ADDRESS_LINE1, 256)      as agent_address_masked,
    CITY                          as city,
    STATE                         as state,
    cast(DATE_OF_JOINING as date) as hire_date
from {{ source('bronze', 'agents') }}
