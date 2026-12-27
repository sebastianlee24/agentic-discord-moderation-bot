from collections.abc import Iterable

from agentic_discord_moderation_bot.storage.database import ReaderDatabase


async def record_receipt(
    database: ReaderDatabase,
    *,
    message_id: int,
    guild_id: int,
    channel_id: int,
    author_id: int,
    created_at: int,
    content: str,
) -> bool:
    """Store a receipt and its queued run. Creation time is UTC Unix milliseconds.

    Return False if the message ID was already recorded.
    """
    message_key = str(message_id)
    async with database.write_transaction() as connection:
        async with connection.execute(
            """
            INSERT INTO messages (
                message_id, guild_id, channel_id, author_id, created_at, current_text
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (message_id) DO NOTHING
            """,
            (message_key, str(guild_id), str(channel_id), str(author_id), created_at, content),
        ) as cursor:
            if cursor.rowcount == 0:
                return False

        async with connection.execute(
            "INSERT INTO reader_runs (message_id, status) VALUES (?, 'queued')",
            (message_key,),
        ):
            pass

    return True


async def update_message_text(
    database: ReaderDatabase,
    *,
    message_id: int,
    guild_id: int,
    edited_at: int,
    content: str,
) -> None:
    """Update a tracked message with newer text. Edit time is UTC Unix milliseconds."""
    async with database.write_transaction() as connection:
        async with connection.execute(
            """
            UPDATE messages
            SET current_text = ?, edited_at = ?
            WHERE message_id = ? AND guild_id = ?
              AND (edited_at IS NULL OR edited_at < ?)
            """,
            (content, edited_at, str(message_id), str(guild_id), edited_at),
        ):
            pass


async def mark_messages_deleted(
    database: ReaderDatabase,
    *,
    message_ids: Iterable[int],
    guild_id: int,
    deleted_at: int,
) -> None:
    """Mark tracked guild messages deleted, preserving the first deletion timestamp."""
    guild_key = str(guild_id)
    rows = [(deleted_at, str(message_id), guild_key) for message_id in message_ids]
    if not rows:
        return

    async with database.write_transaction() as connection:
        async with connection.executemany(
            """
            UPDATE messages SET deleted_at = ?
            WHERE message_id = ? AND guild_id = ? AND deleted_at IS NULL
            """,
            rows,
        ):
            pass
