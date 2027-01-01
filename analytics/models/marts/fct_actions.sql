select
    actions.message_id,
    actions.id,
    actions.tool_call_id,
    actions.kind,
    actions.status,
    actions.timeout_minutes,
    actions.error_code,
    messages.guild_id,
    messages.channel_id,
    messages.author_id,
    messages.message_created_at
from {{ ref('stg_discord_actions') }} as actions
left join {{ ref('stg_messages') }} as messages
    on actions.message_id = messages.message_id
