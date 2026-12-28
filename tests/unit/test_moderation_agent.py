import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome
from agentic_discord_moderation_bot.utils.moderation_agent import create_moderation_agent, handle_moderation, run_moderation_agent


class FakeToolModel(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def test_agent_calls_deletion_tool_and_returns_actual_outcome():
    model = FakeToolModel(responses=[
        AIMessage(content='', tool_calls=[{
            'name': 'delete_message', 'args': {}, 'id': 'delete-1', 'type': 'tool_call',
        }]),
        AIMessage(content='Done.'),
    ])
    message = SimpleNamespace(content='Offensive message', delete=AsyncMock())
    outcome = ModerationOutcome(verdict=ModerationFlag(
        verdict='flagged', reason='Harassment.', confidence=0.9,
    ))

    result = asyncio.run(run_moderation_agent(create_moderation_agent(model), message, outcome, severity_score=0.5))

    message.delete.assert_awaited_once()
    assert result is outcome
    assert result.agent_status == 'completed'
    assert result.deletion_status == 'deleted'


def test_agent_omitting_tool_is_reported_as_failed():
    model = FakeToolModel(responses=[AIMessage(content='Deleted.')])
    message = SimpleNamespace(content='Offensive message', delete=AsyncMock())
    outcome = ModerationOutcome(verdict=ModerationFlag(
        verdict='flagged', reason='Harassment.', confidence=0.9,
    ))

    result = asyncio.run(run_moderation_agent(create_moderation_agent(model), message, outcome, severity_score=0.5))

    message.delete.assert_not_awaited()
    assert result.agent_status == 'failed'
    assert result.deletion_status is None


def test_agent_timeout_preserves_unknown_in_flight_deletion():
    model = FakeToolModel(responses=[AIMessage(content='', tool_calls=[{
        'name': 'delete_message', 'args': {}, 'id': 'delete-1', 'type': 'tool_call',
    }])])

    async def wait_for_deletion():
        await asyncio.Event().wait()

    message = SimpleNamespace(content='Offensive message', delete=AsyncMock(side_effect=wait_for_deletion))
    outcome = ModerationOutcome(verdict=ModerationFlag(
        verdict='flagged', reason='Harassment.', confidence=0.9,
    ))

    result = asyncio.run(run_moderation_agent(
        create_moderation_agent(model), message, outcome, severity_score=0.5, timeout_seconds=0.1,
    ))

    message.delete.assert_awaited_once()
    assert result.agent_status == 'timed_out'
    assert result.deletion_status == 'unknown'


def test_reused_agent_keeps_concurrent_message_contexts_separate():
    class ReusableModel(FakeToolModel):
        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            reply = AIMessage(content='Done.') if isinstance(messages[-1], ToolMessage) else AIMessage(
                content='', tool_calls=[{
                    'name': 'delete_message', 'args': {}, 'id': 'delete-1', 'type': 'tool_call',
                }],
            )
            return ChatResult(generations=[ChatGeneration(message=reply)])

    async def run():
        both_started = asyncio.Event()
        started = []

        async def delete(message_id):
            started.append(message_id)
            if len(started) == 2:
                both_started.set()
            await both_started.wait()

        agent = create_moderation_agent(ReusableModel(responses=[]))
        def make_message(message_id):
            async def delete_this_message():
                await delete(message_id)

            return SimpleNamespace(content=f'Message {message_id}', delete=AsyncMock(side_effect=delete_this_message))

        messages = [make_message(i) for i in range(2)]
        outcomes = [ModerationOutcome(verdict=ModerationFlag(
            verdict='flagged', reason='Harassment.', confidence=0.9,
        )) for _ in messages]
        await asyncio.gather(*(run_moderation_agent(agent, message, outcome, severity_score=0.5)
                               for message, outcome in zip(messages, outcomes)))
        return messages, outcomes, started

    messages, outcomes, started = asyncio.run(run())

    assert set(started) == {0, 1}
    for message, outcome in zip(messages, outcomes):
        message.delete.assert_awaited_once()
        assert outcome.agent_status == 'completed'
        assert outcome.deletion_status == 'deleted'


def test_wrapper_sends_dm_and_falls_back_when_agent_skips_tool():
    model = FakeToolModel(responses=[AIMessage(content='Done.')])
    message = SimpleNamespace(
        content='Offensive message', delete=AsyncMock(),
        author=SimpleNamespace(send=AsyncMock(side_effect=RuntimeError('DM blocked'))),
    )
    outcome = ModerationOutcome(verdict=ModerationFlag(
        verdict='flagged', reason='Harassment.', confidence=0.9,
    ))

    asyncio.run(handle_moderation(create_moderation_agent(model), message, outcome, severity_score=0.5))

    message.delete.assert_awaited_once()
    message.author.send.assert_awaited_once()
    assert outcome.agent_status == 'failed'
    assert outcome.deletion_status == 'deleted'
    assert outcome.dm_status == 'failed'


def test_wrapper_does_not_retry_unknown_in_flight_deletion(monkeypatch):
    async def timed_out_agent(agent, message, outcome, *, severity_score, agent_work=None):
        outcome.agent_status = 'timed_out'
        outcome.deletion_started = True
        outcome.deletion_status = 'unknown'
        await message.delete()

    monkeypatch.setattr(
        'agentic_discord_moderation_bot.utils.moderation_agent.run_moderation_agent',
        timed_out_agent,
    )
    message = SimpleNamespace(
        content='Offensive message', delete=AsyncMock(), author=SimpleNamespace(send=AsyncMock()),
    )
    outcome = ModerationOutcome(verdict=ModerationFlag(
        verdict='flagged', reason='Harassment.', confidence=0.9,
    ))

    asyncio.run(handle_moderation(object(), message, outcome, severity_score=0.5))

    message.delete.assert_awaited_once()
    message.author.send.assert_awaited_once()
    assert outcome.deletion_status == 'unknown'
    assert outcome.dm_status == 'delivered'
