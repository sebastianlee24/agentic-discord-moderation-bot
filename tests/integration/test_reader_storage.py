import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock

import discord

from agentic_discord_moderation_bot.storage.retention import RETENTION_MS
from agentic_discord_moderation_bot.utils.AgentBot import AgentBot


def test_startup_recovers_interrupted_work_and_expires_messages(tmp_path, monkeypatch):
    path = tmp_path / "reader.sqlite3"
    clock = Mock(return_value=(RETENTION_MS + 999) * 1_000_000)
    monkeypatch.setattr("agentic_discord_moderation_bot.utils.AgentBot.time_ns", clock)

    async def first_launch(bot, token, *, reconnect):
        assert path.is_file()
        async with bot.reader_database.write_transaction() as db:
            async with db.executescript("""
                INSERT INTO messages (message_id, guild_id, channel_id, author_id, created_at, current_text)
                VALUES ('1', '10', '20', '30', 1000, 'expired'),
                       ('2', '10', '20', '30', 1001, 'retained'),
                       ('3', '10', '20', '30', 1002, 'queued');
                INSERT INTO reader_runs (message_id, status, stage, verdict, context_json)
                VALUES ('1', 'completed', 'graph', 'clean', NULL),
                       ('2', 'running', 'reply', 'clean',
                        '{"history":[{"text":"expired","source_created_at":1000}]}'),
                       ('3', 'queued', NULL, NULL, NULL);
                INSERT INTO tool_calls (message_id, ordinal, stage, tool_name, arguments_json, started_at, status)
                VALUES ('1', 1, 'help', 'search', '{}', 1000, 'succeeded'),
                       ('2', 1, 'help', 'search', '{}', 1001, 'started');
                INSERT INTO discord_actions (message_id, kind, status, tool_call_id)
                VALUES ('1', 'delete', 'succeeded', 1),
                       ('2', 'public_reply', 'prepared', NULL),
                       ('2', 'delete', 'started', NULL),
                       ('2', 'warning_dm', 'succeeded', NULL);
            """):
                pass

        clock.return_value = (RETENTION_MS + 1000) * 1_000_000
        await bot.on_ready()
        async with bot.reader_database.write_transaction() as db:
            assert await db.execute_fetchall("SELECT message_id FROM messages ORDER BY message_id") == [
                ("1",), ("2",), ("3",),
            ]

    async def second_launch(bot, token, *, reconnect):
        async with bot.reader_database.write_transaction() as db:
            assert await db.execute_fetchall("SELECT message_id FROM messages ORDER BY message_id") == [
                ("2",), ("3",),
            ]
            assert await db.execute_fetchall("""
                SELECT message_id, status, stage, verdict FROM reader_runs ORDER BY message_id
            """) == [("2", "interrupted", "reply", "clean"), ("3", "interrupted", None, None)]
            assert await db.execute_fetchall("SELECT message_id, status FROM tool_calls") == [("2", "unknown")]
            assert await db.execute_fetchall("""
                SELECT message_id, kind, status FROM discord_actions ORDER BY id
            """) == [
                ("2", "public_reply", "not_attempted"),
                ("2", "delete", "unknown"),
                ("2", "warning_dm", "succeeded"),
            ]
            [(context_json,)] = await db.execute_fetchall(
                "SELECT context_json FROM reader_runs WHERE message_id = '2'"
            )
            assert json.loads(context_json)["history"] == [
                {"text": None, "source_created_at": 1000, "expired": True},
            ]

    async def run():
        monkeypatch.setattr(discord.Bot, "start", first_launch)
        await AgentBot(ai=SimpleNamespace(), reader_db_path=path).start("offline")
        monkeypatch.setattr(discord.Bot, "start", second_launch)
        await AgentBot(ai=SimpleNamespace(), reader_db_path=path).start("offline")

    asyncio.run(run())
    assert clock.call_count == 2
