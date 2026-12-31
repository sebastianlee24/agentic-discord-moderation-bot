with all_keys as (
    select 'message' as entity, message_id, null as action_id, 'raw' as origin
    from {{ source('raw', 'messages') }}

    union all
    select 'message', message_id, null, 'fact'
    from {{ ref('fct_messages') }}

    union all
    select 'action', message_id, id, 'raw'
    from {{ source('raw', 'discord_actions') }}

    union all
    select 'action', message_id, id, 'fact'
    from {{ ref('fct_actions') }}
)

select
    entity,
    message_id,
    action_id,
    count(*) filter (where origin = 'raw') as raw_count,
    count(*) filter (where origin = 'fact') as fact_count
from all_keys
group by entity, message_id, action_id
having raw_count <> 1 or fact_count <> 1
