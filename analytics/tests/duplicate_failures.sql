select
    message_id,
    layer,
    source_id,
    count(*) as failure_count
from {{ ref('fct_failures') }}
group by message_id, layer, source_id
having count(*) > 1
