import json
from typing import Literal

from pydantic import JsonValue

from agentic_discord_moderation_bot.storage.database import ReaderDatabase


async def start_tool_call(
    database: ReaderDatabase,
    message_id: int,
    *,
    stage: str,
    tool_name: str,
    arguments: dict[str, JsonValue],
    started_at: int,
    provider_call_id: str | None = None,
) -> int:
    """Save a tool start with allowlisted arguments and return its row ID."""
    message_key = str(message_id)
    arguments_json = json.dumps(arguments, ensure_ascii=False, allow_nan=False)
    async with database.write_transaction() as connection:
        [(tool_call_id,)] = await connection.execute_fetchall(
            """
            INSERT INTO tool_calls (
                message_id, provider_call_id, ordinal, stage, tool_name,
                arguments_json, started_at, status
            )
            SELECT ?, ?, COALESCE(MAX(ordinal), 0) + 1, ?, ?, ?, ?, 'started'
            FROM tool_calls
            WHERE message_id = ?
            RETURNING id
            """,
            (message_key, provider_call_id, stage, tool_name, arguments_json, started_at, message_key),
        )
    return tool_call_id


async def finish_tool_call(
    database: ReaderDatabase,
    tool_call_id: int,
    *,
    status: Literal["succeeded", "failed", "unknown"],
    ended_at: int,
    result: JsonValue = None,
    error_code: str | None = None,
) -> None:
    """Save a terminal tool outcome with sanitized result and error data."""
    result_json = json.dumps(result, ensure_ascii=False, allow_nan=False) if result is not None else None
    async with database.write_transaction() as connection:
        async with connection.execute(
            """
            UPDATE tool_calls
            SET status = ?, ended_at = ?, result_json = ?, error_code = ?
            WHERE id = ? AND status = 'started'
            """,
            (status, ended_at, result_json, error_code, tool_call_id),
        ) as cursor:
            if cursor.rowcount != 1:
                raise RuntimeError(f"Tool call {tool_call_id} is missing or already finished")
