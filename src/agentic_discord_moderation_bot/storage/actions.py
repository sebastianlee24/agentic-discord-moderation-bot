from typing import Literal

from agentic_discord_moderation_bot.storage.database import ReaderDatabase


async def prepare_action(
    database: ReaderDatabase,
    message_id: int,
    *,
    kind: Literal["delete", "timeout", "warning_dm", "public_reply"],
    tool_call_id: int | None = None,
    timeout_minutes: int | None = None,
    timeout_reason: str | None = None,
    reply_text: str | None = None,
) -> int:
    """Save a requested Discord action and return its row ID."""
    async with database.write_transaction() as connection:
        [(action_id,)] = await connection.execute_fetchall(
            """
            INSERT INTO discord_actions (
                message_id, kind, tool_call_id, timeout_minutes, timeout_reason, reply_text, status
            ) VALUES (?, ?, ?, ?, ?, ?, 'prepared')
            RETURNING id
            """,
            (str(message_id), kind, tool_call_id, timeout_minutes, timeout_reason, reply_text),
        )
    return action_id


async def start_action(database: ReaderDatabase, action_id: int, *, started_at: int) -> None:
    """Mark a prepared action as attempted. Timestamps are UTC Unix milliseconds."""
    async with database.write_transaction() as connection:
        async with connection.execute(
            """
            UPDATE discord_actions
            SET status = 'started', started_at = ?
            WHERE id = ? AND status = 'prepared'
            """,
            (started_at, action_id),
        ) as cursor:
            if cursor.rowcount != 1:
                raise RuntimeError(f"Discord action {action_id} is missing or not prepared")


async def finish_action(
    database: ReaderDatabase,
    action_id: int,
    *,
    status: Literal["succeeded", "failed", "already_absent", "rejected", "not_attempted", "unknown"],
    ended_at: int,
    error_code: str | None = None,
    delivered_reply_id: int | None = None,
) -> None:
    """Save a terminal outcome, including rejections before a request was sent."""
    async with database.write_transaction() as connection:
        async with connection.execute(
            """
            UPDATE discord_actions
            SET status = :status, ended_at = :ended_at, error_code = :error_code,
                delivered_reply_id = :delivered_reply_id
            WHERE id = :id AND (
                (status = 'prepared' AND :status IN ('rejected', 'not_attempted')) OR
                (status = 'started' AND :status IN ('succeeded', 'failed', 'already_absent', 'unknown'))
            )
            """,
            {
                "id": action_id,
                "status": status,
                "ended_at": ended_at,
                "error_code": error_code,
                "delivered_reply_id": str(delivered_reply_id) if delivered_reply_id is not None else None,
            },
        ) as cursor:
            if cursor.rowcount != 1:
                raise RuntimeError(f"Discord action {action_id} is missing or in an unexpected state")
