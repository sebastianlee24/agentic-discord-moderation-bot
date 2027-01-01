select actions.message_id, actions.id, actions.tool_call_id
from {{ ref('stg_discord_actions') }} as actions
left join {{ ref('stg_tool_calls') }} as tools
    on actions.message_id = tools.message_id
    and actions.tool_call_id = tools.id
where actions.tool_call_id is not null
    and tools.id is null
