-- Event validation layer: attach a reject_reason to every event.
-- null reason = valid and flows to gold; anything else is quarantined.
-- The reasons map 1:1 to what the DQ agent will later propose as dbt tests.

with policies as (
    select distinct policy_number
    from {{ ref('stg_claims') }}
)

select
    e.*,
    case
        when e.policy_number is null                                then 'missing_policy'
        when p.policy_number is null                                then 'unknown_policy'
        when e.amount < 0                                           then 'negative_amount'
        when e.event_type not in ('claim_reported', 'premium_paid',
                                  'policy_change')                  then 'bad_event_type'
    end as reject_reason
from {{ ref('stg_events') }} e
left join policies p
    on e.policy_number = p.policy_number
