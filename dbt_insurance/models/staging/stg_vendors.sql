-- Staged vendors, from vendor_data.csv.
-- The vendor file mirrors the employee file (same address/bank pattern);
-- verify the exact names with databricks/check_headers.py output before
-- first run and adjust here only if needed.
select
    cast(VENDOR_ID as string)  as vendor_id,
    sha2(VENDOR_NAME, 256)     as vendor_name_masked,
    sha2(ADDRESS_LINE1, 256)   as vendor_address_masked,
    CITY                      as city,
    STATE                     as state
from {{ source('bronze', 'vendors') }}
