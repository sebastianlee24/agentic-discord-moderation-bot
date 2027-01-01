select
    failures.message_id,
    failures.layer,
    failures.source_id,
    failures.status,
    failures.stage,
    failures.tool_name,
    failures.action_kind,
    failures.error_code,
    messages.guild_id,
    messages.channel_id,
    messages.author_id,
    messages.message_created_at
from {{ ref('int_failure_events') }} as failures
left join {{ ref('stg_messages') }} as messages
    on failures.message_id = messages.message_id
