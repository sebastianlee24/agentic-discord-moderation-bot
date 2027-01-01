with source as (

    select * from {{ source('raw', 'tool_calls') }}

),

renamed as (

    select
        message_id,
        id,
        tool_name,
        stage,
        status,
        error_code

    from source

)

select * from renamed