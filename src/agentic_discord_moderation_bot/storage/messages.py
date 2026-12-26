from agentic_discord_moderation_bot.storage.database import ReaderDatabase


async def record_receipt(
    database: ReaderDatabase,
    *,
    message_id: int,
    guild_id: int,
    channel_id: int,
    author_id: int,
    created_at: int,
    received_at: int,
    content: str,
) -> bool:
    """Store a receipt and its queued run. Timestamps are UTC Unix milliseconds.

    Return False if the message ID was already recorded.
    """
    message_key = str(message_id)
    async with database.write_transaction() as connection:
        async with connection.execute(
            """
            INSERT INTO messages (
                message_id, guild_id, channel_id, author_id, created_at, received_at, current_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (message_id) DO NOTHING
            """,
            (message_key, str(guild_id), str(channel_id), str(author_id), created_at, received_at, content),
        ) as cursor:
            if cursor.rowcount == 0:
                return False

        async with connection.execute(
            "INSERT INTO reader_runs (message_id, status) VALUES (?, 'queued')",
            (message_key,),
        ):
            pass

    return True
