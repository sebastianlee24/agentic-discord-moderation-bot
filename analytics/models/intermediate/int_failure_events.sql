select
    message_id,
    'run' as layer,
    status,
    stage,
    failure_code as error_code
from {{ ref('stg_reader_runs') }}
where status in ('failed', 'interrupted')

union all by name

select
    message_id,
    'assessment' as layer,
    assessment_result as status,
    assessment_failure_code as error_code
from {{ ref('stg_reader_runs') }}
where assessment_result = 'failed'

union all by name

select
    message_id,
    'moderation_agent' as layer,
    moderation_agent_status as status
from {{ ref('stg_reader_runs') }}
where moderation_agent_status in ('failed', 'timed_out')

union all by name

select
    message_id,
    'tool' as layer,
    id as source_id,
    status,
    stage,
    tool_name,
    error_code
from {{ ref('stg_tool_calls') }}
where status = 'failed'

union all by name

select
    message_id,
    'action' as layer,
    id as source_id,
    status,
    kind as action_kind,
    error_code
from {{ ref('stg_discord_actions') }}
where status in ('failed', 'rejected')
