-- Gold: vendor dimension, deduplicated, PII masked.

select
    vendor_id,
    vendor_name_masked,
    vendor_address_masked,
    city,
    state
from {{ ref('stg_vendors') }}
qualify row_number() over (partition by vendor_id order by vendor_name_masked) = 1
