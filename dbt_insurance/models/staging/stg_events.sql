-- Staged streaming events.
-- Deduplicate on event_id (the generator writes one duplicate per file on
-- purpose), trim/lower the type, cast amounts and timestamps. Bad rows are
-- NOT filtered here - they get a reject_reason one layer later, so the
-- pipeline never breaks because of one bad event.

with ranked as (
    select *,
           row_number() over (partition by event_id order by _ingested_at desc) as rn
    from {{ source('bronze', 'policy_events') }}
)

select
    event_id,
    lower(trim(event_type))                 as event_type,
    policy_number,
    cast(amount as decimal(12, 2))          as amount,
    cast(event_ts as timestamp)             as event_ts,
    _ingested_at
from ranked
where rn = 1
