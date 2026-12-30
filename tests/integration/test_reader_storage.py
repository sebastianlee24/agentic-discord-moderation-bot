import asyncio
import json
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from agentic_discord_moderation_bot.cogs.reader import Reader
from agentic_discord_moderation_bot.graphs import moderation as moderation_module
from agentic_discord_moderation_bot.storage.database import open_database
from agentic_discord_moderation_bot.storage.retention import RETENTION_MS
from agentic_discord_moderation_bot.utils.AgentBot import AgentBot
from agentic_discord_moderation_bot.utils.model import ModerationFlag, TriageDecision


def test_startup_recovers_interrupted_work_and_expires_messages(tmp_path, monkeypatch):
    monkeypatch.setattr(AgentBot, "load_warehouse", Mock())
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


def test_reader_updates_uncached_edits_and_marks_deletions(tmp_path, monkeypatch):
    graph = Mock(ainvoke=AsyncMock())
    monkeypatch.setattr("agentic_discord_moderation_bot.cogs.reader.create_graph", lambda _: graph)
    clock = Mock(side_effect=[3_000_000, 4_000_000])
    monkeypatch.setattr("agentic_discord_moderation_bot.cogs.reader.time_ns", clock)

    async def run():
        async with open_database(tmp_path / "reader.sqlite3") as database:
            async with database.write_transaction() as db:
                async with db.executescript("""
                    INSERT INTO messages (message_id, guild_id, channel_id, author_id, created_at, current_text)
                    VALUES ('1', '10', '20', '30', 1, 'original'),
                           ('2', '10', '20', '30', 1, 'another message');
                    INSERT INTO reader_runs (message_id, status, input_text)
                    VALUES ('1', 'completed', 'original'), ('2', 'completed', 'another message');
                """):
                    pass

            reader = Reader(SimpleNamespace(ai=SimpleNamespace(llm=object()), reader_database=database))
            listeners = dict(reader.get_listeners())
            event_data = {"id": "1", "guild_id": "10", "channel_id": "20"}
            edit = discord.RawMessageUpdateEvent({
                **event_data, "content": "edited", "edited_timestamp": "1970-01-01T00:00:00.002Z",
            }, Mock())
            delete = discord.RawMessageDeleteEvent(event_data)
            bulk_delete = discord.RawBulkMessageDeleteEvent({
                "ids": ["2", "99"], "guild_id": "10", "channel_id": "20",
            })

            await listeners["on_raw_message_edit"](edit)
            await listeners["on_raw_message_delete"](delete)
            await listeners["on_raw_bulk_message_delete"](bulk_delete)

            async with database.write_transaction() as db:
                assert await db.execute_fetchall("""
                    SELECT message_id, current_text, edited_at, deleted_at, input_text
                    FROM messages JOIN reader_runs USING (message_id) ORDER BY message_id
                """) == [("1", "edited", 2, 3, "original"), ("2", "another message", None, 4, "another message")]
            graph.ainvoke.assert_not_awaited()

    asyncio.run(run())


def test_reader_stores_receipts_and_moderation_outcomes(tmp_path, monkeypatch):
    def check_moderation(messages):
        text = messages[-1].content
        if text in ("flagged message", "quoted insult"):
            return ModerationFlag(verdict="flagged", reason="Harassment", confidence=0.9)
        return ModerationFlag(verdict="clean", confidence=0.9)

    def triage(messages):
        if messages[-1].content == "quoted insult":
            raise RuntimeError("triage failed")
        return TriageDecision(path="none", confidence=0.9)

    confirmed = {"result": "confirmed", "score": 0.5, "rationale": "A targeted insult."}
    cleared = {"result": "clean", "score": None, "rationale": "Quoted to report abuse."}

    class OfflineModel(FakeMessagesListChatModel):
        model_name: str = "offline"

        def with_structured_output(self, schema, **kwargs):
            if schema is ModerationFlag:
                return RunnableLambda(check_moderation)
            return RunnableLambda(triage)

        def bind_tools(self, tools, **kwargs):
            return self

    def message(message_id, content):
        return SimpleNamespace(
            id=message_id, content=content, guild=SimpleNamespace(id=10),
            channel=Mock(spec=discord.TextChannel, id=20),
            created_at=datetime(2026, 1, 1, tzinfo=UTC), raw_mentions=[], raw_role_mentions=[],
            author=SimpleNamespace(
                id=30, bot=False, send=AsyncMock(),
                timeout_for=AsyncMock(side_effect=RuntimeError("Discord refused timeout")),
            ),
            reply=AsyncMock(), delete=AsyncMock(),
        )

    async def run():
        monkeypatch.setenv("TAVILY_API_KEY", "offline")
        assessments = iter([cleared, confirmed])
        monkeypatch.setattr(moderation_module, "create_severity_agent", lambda _: RunnableLambda(
            lambda _: {"structured_response": next(assessments)},
        ))
        model = OfflineModel(responses=[
            AIMessage(content="", tool_calls=[
                {"name": "delete_message", "args": {}, "id": "delete-1", "type": "tool_call"},
                {"name": "timeout_member", "args": {"minutes": 5, "reason": "Harassment"},
                 "id": "timeout-1", "type": "tool_call"},
            ]),
            AIMessage(content="Done."),
        ])
        path = tmp_path / "reader.sqlite3"
        async with open_database(path) as database:
            async with database.write_transaction() as db:
                # Reverse the additive schema change to seed a v2 run.
                async with db.executescript("""
                    ALTER TABLE reader_runs DROP COLUMN graph_outputs_json;
                    PRAGMA user_version = 2;
                    INSERT INTO messages (message_id, guild_id, channel_id, author_id, created_at, current_text)
                    VALUES ('0', '10', '20', '30', 0, 'historical message');
                    INSERT INTO reader_runs (message_id, status, verdict, moderation_severity)
                    VALUES ('0', 'completed', 'flagged', 0.7);
                """):
                    pass

        async with open_database(path) as database:
            reader = Reader(SimpleNamespace(
                ai=SimpleNamespace(llm=model), reader_database=database,
                user=SimpleNamespace(id=1, name="bot", display_name="Bot"),
            ))
            invoked = []
            invoke = reader.graph.ainvoke

            async def check_receipt(inputs, *, context, **kwargs):
                message_id = context.message.id
                async with database.write_transaction() as db:
                    assert await db.execute_fetchall(
                        "SELECT current_text FROM messages WHERE message_id = ?", (str(message_id),),
                    ) == [(inputs["current_message"],)]
                invoked.append(message_id)
                return await invoke(inputs, context=context, **kwargs)

            monkeypatch.setattr(reader.graph, "ainvoke", check_receipt)
            silent = message(1, "ordinary chat")
            await reader.on_message(silent)
            await reader.on_message(silent)
            silent.reply.assert_not_awaited()
            quoted = message(2, "quoted insult")
            with pytest.raises(RuntimeError, match="triage failed"):
                await reader.on_message(quoted)
            quoted.delete.assert_not_awaited()
            quoted.author.send.assert_not_awaited()
            flagged = message(3, "flagged message")
            await reader.on_message(flagged)
            flagged.author.send.assert_awaited_once()
            flagged.author.timeout_for.assert_awaited_once()
            assert invoked == [1, 2, 3]

            async with database.write_transaction() as db:
                rows = await db.execute_fetchall("""
                    SELECT message_id, status, verdict, moderation_severity, graph_outputs_json FROM reader_runs
                    ORDER BY message_id
                """)
                assert rows[:2] == [
                    ("0", "completed", "flagged", 0.7, None),
                    ("1", "completed", "clean", None, None),
                ]
                override_row, confirmed_row = rows[2:]
                assert override_row[:4] == ("2", "failed", "flagged", None)
                assert confirmed_row[:4] == ("3", "completed", "flagged", 0.5)
                assert json.loads(override_row[4]) == {"severity_assessment": cleared | {"failure_code": None}}
                assert json.loads(confirmed_row[4]) == {"severity_assessment": confirmed | {"failure_code": None}}
                assert await db.execute_fetchall("""
                    SELECT message_id, kind, status FROM discord_actions ORDER BY kind
                """) == [
                    ("3", "delete", "succeeded"), ("3", "timeout", "failed"), ("3", "warning_dm", "succeeded"),
                ]

    asyncio.run(run())
