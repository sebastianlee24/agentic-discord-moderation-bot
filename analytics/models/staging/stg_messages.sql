with source as (

    select * from {{ source('raw', 'messages') }}

),

renamed as (

    select
        message_id,
        guild_id,
        channel_id,
        author_id,
        epoch_ms(created_at) as message_created_at

    from source

)

select * from renamed

