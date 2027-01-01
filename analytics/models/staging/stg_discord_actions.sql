with source as (

    select * from {{ source('raw', 'discord_actions') }}

),

renamed as (

    select
        message_id,
        id,
        tool_call_id,
        kind,
        status,
        timeout_minutes,
        error_code

    from source

)

select * from renamed