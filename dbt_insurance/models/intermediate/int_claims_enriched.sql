-- Claims enriched with masked agent/vendor names and the reporting lag.

select
    c.claim_id,
    c.policy_number,
    c.claim_amount,
    c.insurance_type,
    c.policy_eff_date,
    c.loss_date,
    c.report_date,
    datediff(c.report_date, c.loss_date) as days_to_report,
    c.agent_id,
    a.agent_name_masked                  as agent_name,
    c.vendor_id,
    v.vendor_name_masked                 as vendor_name
from {{ ref('stg_claims') }} c
left join {{ ref('stg_agents') }} a
    on c.agent_id = a.agent_id
left join {{ ref('stg_vendors') }} v
    on c.vendor_id = v.vendor_id
