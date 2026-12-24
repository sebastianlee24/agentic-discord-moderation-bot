import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from agentic_discord_moderation_bot.cogs import reader as reader_module
from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome


@pytest.fixture
def reader(monkeypatch):
    graph = Mock(ainvoke=AsyncMock(return_value={}))
    monkeypatch.setattr(reader_module, "create_graph", lambda llm: graph)
    bot = SimpleNamespace(
        user=SimpleNamespace(id=1, name="bot", display_name="Bot", bot=True),
        ai=SimpleNamespace(llm=object()),
    )
    return reader_module.Reader(bot)


@pytest.fixture
def message():
    return SimpleNamespace(
        id=456,
        author=SimpleNamespace(id=2, bot=False),
        channel=SimpleNamespace(id=123),
        content="Hello!",
        reply=AsyncMock(),
    )


@pytest.mark.parametrize("self_authored", [True, False], ids=["self", "other-bot"])
def test_bot_messages_are_ignored(reader, message, self_authored):
    message.author = (
        reader.bot.user if self_authored else SimpleNamespace(id=3, bot=True)
    )

    asyncio.run(reader.on_message(message))

    reader.graph.ainvoke.assert_not_awaited()
    message.reply.assert_not_awaited()


def test_human_message_invokes_graph_once(reader, message):
    asyncio.run(reader.on_message(message))

    reader.graph.ainvoke.assert_awaited_once_with(
        {"current_message": message.content, "recent_history": [], "messages": [message.content]},
        config={
            "configurable": {
                "message_ctx": message,
                "bot_identity": {"id": 1, "name": "bot", "display_name": "Bot"},
                "thread_id": message.channel.id,
            }
        },
    )
    message.reply.assert_not_awaited()


def test_reader_sends_one_reply(reader, message):
    reader.graph.ainvoke.return_value = {"response": "Hello there!"}

    asyncio.run(reader.on_message(message))

    message.reply.assert_awaited_once_with("Hello there!")


@pytest.mark.parametrize("response", [None, ""])
def test_reader_stays_silent_without_response(reader, message, response):
    reader.graph.ainvoke.return_value = {"response": response}

    asyncio.run(reader.on_message(message))

    message.reply.assert_not_awaited()


def test_graph_failure_propagates_without_reply(reader, message):
    reader.graph.ainvoke.side_effect = RuntimeError("graph failed")

    with pytest.raises(RuntimeError, match="graph failed"):
        asyncio.run(reader.on_message(message))

    message.reply.assert_not_awaited()


def test_reply_delivery_failure_propagates(reader, message):
    reader.graph.ainvoke.return_value = {"response": "Hello there!"}
    message.reply.side_effect = RuntimeError("delivery failed")

    with pytest.raises(RuntimeError, match="delivery failed"):
        asyncio.run(reader.on_message(message))

    message.reply.assert_awaited_once_with("Hello there!")


def test_flagged_outcome_never_posts_a_public_reply(reader, message):
    reader.graph.ainvoke.return_value = {
        "response": "This is a private warning.",
        "moderation_outcome": ModerationOutcome(
            verdict=ModerationFlag(verdict="flagged", reason="Harassment.", confidence=0.9, severity=0.5),
            agent_status="completed", deletion_started=True,
            deletion_status="deleted", dm_status="delivered",
        ),
    }

    asyncio.run(reader.on_message(message))

    message.reply.assert_not_awaited()


def test_reader_reports_moderation_failures(reader, message, caplog):
    reader.graph.ainvoke.return_value = {
        "moderation_outcome": ModerationOutcome(
            verdict=ModerationFlag(verdict="flagged", reason="Harassment.", confidence=0.9, severity=0.5),
            agent_status="timed_out", deletion_started=True,
            deletion_status="unknown", dm_status="failed",
        ),
    }

    asyncio.run(reader.on_message(message))

    assert "message 456: agent=timed_out deletion=unknown dm=failed" in caplog.text
    message.reply.assert_not_awaited()
