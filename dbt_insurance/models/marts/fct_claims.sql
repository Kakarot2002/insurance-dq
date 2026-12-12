-- Gold: one row per claim, enriched and analysis-ready.

select *
from {{ ref('int_claims_enriched') }}
