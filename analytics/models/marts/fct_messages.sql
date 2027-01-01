with tool_calls_by_message as (
    select
        message_id,
        count(*) as total_tool_calls,
        count(*) filter (where status = 'succeeded') as successful_tool_calls
    from {{ ref('stg_tool_calls') }}
    group by message_id
)

select
    messages.message_id,
    messages.guild_id,
    messages.channel_id,
    messages.author_id,
    messages.message_created_at,
    runs.status as run_status,
    runs.stage as run_stage,
    runs.failure_code as run_failure_code,
    runs.verdict,
    runs.moderation_agent_status,
    runs.assessment_result,
    runs.assessment_failure_code,
    coalesce(tools.total_tool_calls, 0) as total_tool_calls,
    coalesce(tools.successful_tool_calls, 0) as successful_tool_calls,
    coalesce(actions.successful_moderation_actions, 0) as successful_moderation_actions,
    coalesce(actions.successful_public_replies, 0) as successful_public_replies
from {{ ref('stg_messages') }} as messages
left join {{ ref('stg_reader_runs') }} as runs
    on messages.message_id = runs.message_id
left join tool_calls_by_message as tools
    on messages.message_id = tools.message_id
left join {{ ref('int_actions_by_message') }} as actions
    on messages.message_id = actions.message_id
