-- Gold: agent dimension, deduplicated (source may list an agent more than
-- once), PII masked.

select
    agent_id,
    agent_name_masked,
    agent_address_masked,
    city,
    state,
    hire_date
from {{ ref('stg_agents') }}
qualify row_number() over (partition by agent_id order by hire_date) = 1
