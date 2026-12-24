import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from langchain_core.messages import AIMessage, HumanMessage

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


def make_message(content, channel_id):
    return SimpleNamespace(
        id=456,
        author=SimpleNamespace(id=2, bot=False),
        channel=SimpleNamespace(id=channel_id),
        guild=SimpleNamespace(id=789),
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        content=content,
        reply=AsyncMock(),
    )


@pytest.fixture
def message():
    return make_message("Hello!", 123)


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

    trace = reader.graph.ainvoke.await_args.kwargs["context"]
    reader.graph.ainvoke.assert_awaited_once_with(
        {"current_message": message.content, "recent_history": []},
        config={
            "run_id": trace.run_id,
            "configurable": {
                "message_ctx": message,
                "bot_identity": {"id": 1, "name": "bot", "display_name": "Bot"},
            }
        },
        context=trace,
    )
    assert trace.message_id == message.id
    assert trace.author_id == message.author.id
    assert trace.channel_id == message.channel.id
    assert trace.guild_id == message.guild.id
    assert trace.message_timestamp == message.created_at
    assert trace.status == "completed"
    message.reply.assert_not_awaited()


def test_reader_keeps_last_twenty_prior_messages_per_channel(reader):
    async def run():
        await reader.on_message(make_message("Other channel", 456))
        for index in range(41):
            await reader.on_message(make_message(f"Message {index}", 123))
        await reader.on_message(make_message("Other channel follow-up", 456))

    asyncio.run(run())

    inputs = [call.args[0] for call in reader.graph.ainvoke.await_args_list]
    other_first, *turns, other_followup = inputs
    assert len(turns) == 41
    assert other_first["recent_history"] == []
    for index, turn in enumerate(turns):
        assert turn["current_message"] == f"Message {index}"
        assert turn["recent_history"] == [
            HumanMessage(content=f"Message {prior}") for prior in range(max(0, index - 20), index)
        ]
    assert other_followup["recent_history"] == [HumanMessage(content="Other channel")]


def test_same_channel_turn_waits_for_reply_delivery(reader):
    first = make_message("First", 123)
    second = make_message("Second", 123)
    other = make_message("Other channel", 456)
    reader.graph.ainvoke.side_effect = [{"response": "First reply"}, {}, {}]

    async def run():
        delivery_started = asyncio.Event()
        release_delivery = asyncio.Event()
        second_started = asyncio.Event()

        async def deliver(content):
            delivery_started.set()
            await release_delivery.wait()

        async def process_second():
            second_started.set()
            await reader.on_message(second)

        first.reply.side_effect = deliver
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(reader.on_message(first))
            await delivery_started.wait()
            tasks.create_task(process_second())
            await second_started.wait()
            await reader.on_message(other)
            assert reader.graph.ainvoke.await_count == 2
            assert reader.graph.ainvoke.await_args.args[0] == {
                "current_message": other.content, "recent_history": [],
            }
            release_delivery.set()

    asyncio.run(asyncio.wait_for(run(), timeout=5))

    assert reader.graph.ainvoke.await_args.args[0] == {
        "current_message": second.content,
        "recent_history": [HumanMessage(content=first.content), AIMessage(content="First reply")],
    }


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

    assert reader.graph.ainvoke.await_args.kwargs["context"].status == "failed"
    message.reply.assert_not_awaited()


def test_reply_delivery_failure_propagates(reader, message):
    reader.graph.ainvoke.return_value = {"response": "Hello there!"}
    message.reply.side_effect = RuntimeError("delivery failed")

    with pytest.raises(RuntimeError, match="delivery failed"):
        asyncio.run(reader.on_message(message))

    assert reader.graph.ainvoke.await_args.kwargs["context"].status == "failed"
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
