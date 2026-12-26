from agentic_discord_moderation_bot.storage.database import ReaderDatabase


async def recover_interrupted_work(database: ReaderDatabase) -> None:
    """Classify unfinished work on startup without replaying it."""
    async with database.write_transaction() as connection:
        async with connection.executescript("""
            UPDATE reader_runs
            SET status = 'interrupted'
            WHERE status IN ('queued', 'running');

            UPDATE tool_calls
            SET status = 'unknown'
            WHERE status = 'started';

            UPDATE discord_actions
            SET status = CASE status WHEN 'prepared' THEN 'not_attempted' ELSE 'unknown' END
            WHERE status IN ('prepared', 'started');
        """):
            pass
