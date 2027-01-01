select
    message_id,
    count(*) filter (
        where status = 'succeeded' and kind in ('delete', 'warning_dm', 'timeout')
    ) as successful_moderation_actions,
    count(*) filter (
        where status = 'succeeded' and kind = 'public_reply'
    ) as successful_public_replies
from {{ ref('stg_discord_actions') }}
group by message_id
