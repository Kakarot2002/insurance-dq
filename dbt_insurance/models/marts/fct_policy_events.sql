-- Gold: validated events only. Everything with a reject_reason is
-- quarantined here (it still exists in int_events_checked for review).

select * except (reject_reason)
from {{ ref('int_events_checked') }}
where reject_reason is null
