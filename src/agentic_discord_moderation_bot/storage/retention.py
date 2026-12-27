import json

from agentic_discord_moderation_bot.storage.database import ReaderDatabase

RETENTION_MS = 90 * 24 * 60 * 60 * 1_000


async def expire_old_messages(database: ReaderDatabase, *, now_ms: int) -> None:
    """Expire old messages and redact their text from surviving history snapshots."""
    cutoff = now_ms - RETENTION_MS
    async with database.write_transaction() as connection:
        async with connection.execute("DELETE FROM messages WHERE created_at <= ?", (cutoff,)):
            pass

        snapshots = await connection.execute_fetchall(
            "SELECT message_id, context_json FROM reader_runs WHERE context_json IS NOT NULL"
        )
        for message_id, context_json in snapshots:
            context = json.loads(context_json)
            changed = False
            for entry in context.get("history", []):
                source_created_at = entry.get("source_created_at")
                if (
                    isinstance(source_created_at, int)
                    and source_created_at <= cutoff
                    and not entry.get("expired")
                ):
                    entry["text"] = None
                    entry["expired"] = True
                    changed = True

            if changed:
                async with connection.execute(
                    "UPDATE reader_runs SET context_json = ? WHERE message_id = ?",
                    (json.dumps(context, ensure_ascii=False), message_id),
                ):
                    pass
