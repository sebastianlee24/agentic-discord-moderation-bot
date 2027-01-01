with source as (

    select * from {{ source('raw', 'reader_runs') }}

),

renamed as (

    select
        message_id,
        status,
        stage,
        failure_code,
        verdict,
        moderation_agent_status,
        assessment_result,
        assessment_failure_code

    from source

)

select * from renamed