import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord
import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool
from pydantic import Field

from agentic_discord_moderation_bot.cogs.reader import Reader
from agentic_discord_moderation_bot.graphs import help as help_module
from agentic_discord_moderation_bot.graphs import moderation as moderation_module
from agentic_discord_moderation_bot.utils.model import ModerationFlag, TriageDecision


class FakeReaderModel(FakeMessagesListChatModel):
    calls: list = Field(default_factory=list)

    def with_structured_output(self, schema, **kwargs):
        if schema is ModerationFlag:
            return RunnableLambda(lambda messages: ModerationFlag(verdict="clean", confidence=0.9))
        if schema is TriageDecision:
            return RunnableLambda(lambda messages: TriageDecision(
                path="question" if messages[-1].content.endswith("?") else "none",
                confidence=0.9,
            ))
        raise AssertionError(f"unexpected schema: {schema}")

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.calls.append(list(messages))
        return super()._generate(messages, stop, run_manager, **kwargs)


def capture_graph_results(monkeypatch, reader):
    results = []
    invoke = reader.graph.ainvoke

    async def capture(*args, **kwargs):
        result = await invoke(*args, **kwargs)
        results.append(result)
        return result

    monkeypatch.setattr(reader.graph, "ainvoke", capture)
    return results


@pytest.mark.parametrize("delivery_fails", [False, True], ids=["delivered", "delivery-failed"])
def test_reader_followup_uses_only_delivered_replies(monkeypatch, delivery_fails):
    search_queries = []

    @tool
    def search(query: str) -> str:
        """Search for public information."""
        search_queries.append(query)
        return "Museum hours: closes at 6 pm."

    monkeypatch.setattr(help_module, "TavilySearch", lambda **kwargs: search)
    model = FakeReaderModel(responses=[
        AIMessage(content="", tool_calls=[{
            "name": "search",
            "args": {"query": "museum hours"},
            "id": "call-1",
            "type": "tool_call",
        }]),
        AIMessage(content="The museum closes at 6 pm today."),
        AIMessage(content="It closes at 6 pm."),
        AIMessage(content="Sunday draft."),
        AIMessage(content="Check the museum's Sunday schedule."),
    ])
    reader = Reader(SimpleNamespace(
        user=SimpleNamespace(id=1, name="bot", display_name="Bot", bot=True),
        ai=SimpleNamespace(llm=model)
    ))
    author = SimpleNamespace(id=2, bot=False)
    channel = Mock(spec=discord.TextChannel, id=123)
    question = SimpleNamespace(
        author=author, channel=channel,
        content="What time does the museum close today?", reply=AsyncMock(),
        raw_mentions=[], raw_role_mentions=[],
    )
    chat = SimpleNamespace(
        author=author, channel=channel, content="I like museums.", reply=AsyncMock(),
        raw_mentions=[], raw_role_mentions=[],
    )
    followup = SimpleNamespace(
        author=author, channel=channel, content="What about Sundays?", reply=AsyncMock(),
        raw_mentions=[], raw_role_mentions=[],
    )
    results = capture_graph_results(monkeypatch, reader)

    async def invoke_sequence():
        if delivery_fails:
            question.reply.side_effect = RuntimeError("delivery failed")
            with pytest.raises(RuntimeError, match="delivery failed"):
                await reader.test_entrypoint_on_message(question)
        else:
            await reader.test_entrypoint_on_message(question)
        await reader.test_entrypoint_on_message(chat)
        await reader.test_entrypoint_on_message(followup)

    asyncio.run(invoke_sequence())
    first, second, third = results

    assert search_queries == ["museum hours"]
    assert len(model.calls) == 5
    assert model.calls[0][-1].content == question.content
    assert any(isinstance(message, ToolMessage) for message in model.calls[2])
    assert model.calls[2][-1].content == "The museum closes at 6 pm today."
    question.reply.assert_awaited_once_with("It closes at 6 pm.")
    chat.reply.assert_not_awaited()
    followup.reply.assert_awaited_once_with("Check the museum's Sunday schedule.")

    assert first["triage_result"].path == "question"
    assert first["response"] == "It closes at 6 pm."
    tool_call, tool_result, draft = first["agent_work"]
    assert tool_call.tool_calls[0]["id"] == "call-1"
    assert isinstance(tool_result, ToolMessage)
    assert tool_result.tool_call_id == "call-1"
    assert draft.content == "The museum closes at 6 pm today."
    assert second["moderation_flag"].verdict == "clean"
    assert second["triage_result"].path == "none"
    assert "response" not in second
    assert "agent_work" not in second
    assert first["recent_history"] == []
    assert second["current_message"] == chat.content
    expected_history = [HumanMessage(content=question.content)]
    if not delivery_fails:
        expected_history.append(AIMessage(content="It closes at 6 pm."))
    assert second["recent_history"] == expected_history
    expected_history.append(HumanMessage(content=chat.content))
    assert [(type(message), message.content) for message in third["recent_history"]] == [
        (type(message), message.content) for message in expected_history
    ]
    expected_context = [message.content for message in expected_history] + [followup.content]
    assert [message.content for message in model.calls[3][1:]] == expected_context
    assert [message.content for message in model.calls[4][1:]] == [*expected_context, "Sunday draft."]


class FakeModerationModel(FakeReaderModel):
    def with_structured_output(self, schema, **kwargs):
        if schema is ModerationFlag:
            return RunnableLambda(lambda messages: ModerationFlag(
                verdict="flagged" if messages[-1].content.startswith("Flagged") else "clean",
                reason="Harassment." if messages[-1].content.startswith("Flagged") else None,
                confidence=0.9,
            ))
        return super().with_structured_output(schema, **kwargs)


def make_moderation_reader(monkeypatch, responses, assessor=None):
    @tool
    def search(query: str) -> str:
        """Search for public information."""
        return "No results."

    monkeypatch.setattr(help_module, "TavilySearch", lambda **kwargs: search)
    if assessor is None:
        assessor = RunnableLambda(
            lambda _: {"structured_response": {"result": "confirmed", "score": 0.5, "rationale": "Harassment."}},
        )
    monkeypatch.setattr(moderation_module, "create_severity_agent", lambda _: assessor)
    model = FakeModerationModel(responses=responses)
    reader = Reader(SimpleNamespace(
        user=SimpleNamespace(id=1, name="bot", display_name="Bot", bot=True),
        ai=SimpleNamespace(llm=model),
    ))
    author = SimpleNamespace(id=2, bot=False, send=AsyncMock())
    channel = Mock(spec=discord.TextChannel, id=123)
    message = SimpleNamespace(
        id=456, author=author, channel=channel, content="Flagged question?",
        reply=AsyncMock(), delete=AsyncMock(), raw_mentions=[], raw_role_mentions=[],
    )
    return reader, message


def delete_call():
    return AIMessage(content="", tool_calls=[{
        "name": "delete_message", "args": {}, "id": "delete-1", "type": "tool_call",
    }])


@pytest.mark.parametrize("failure", [None, "delete", "dm"])
def test_flagged_message_actions_are_independent_and_private(monkeypatch, failure):
    reader, message = make_moderation_reader(monkeypatch, [delete_call(), AIMessage(content="Done.")])
    if failure == "delete":
        message.delete.side_effect = RuntimeError("delete failed")
    if failure == "dm":
        message.author.send.side_effect = RuntimeError("DM failed")

    results = capture_graph_results(monkeypatch, reader)
    asyncio.run(reader.test_entrypoint_on_message(message))
    result, = results

    message.delete.assert_awaited_once()
    message.author.send.assert_awaited_once()
    assert "Harassment" in message.author.send.await_args.args[0]
    message.reply.assert_not_awaited()
    assert result["moderation_outcome"].deletion_status == ("failed" if failure == "delete" else "deleted")
    assert result["moderation_outcome"].dm_status == ("failed" if failure == "dm" else "delivered")
    tool_call, tool_result, summary = result["agent_work"]
    assert tool_call.tool_calls[0]["name"] == "delete_message"
    assert isinstance(tool_result, ToolMessage)
    assert tool_result.tool_call_id == tool_call.tool_calls[0]["id"]
    assert tool_result.content == result["moderation_outcome"].deletion_status
    assert summary.content == "Done."
    assert "response" not in result
    assert "messages" not in result


def test_agent_omitting_tool_uses_fallback_and_next_clean_message_is_silent(monkeypatch):
    reader, message = make_moderation_reader(monkeypatch, [AIMessage(content="Done.")])
    clean = SimpleNamespace(
        author=message.author, channel=message.channel, content="Hello.",
        reply=AsyncMock(), delete=AsyncMock(), raw_mentions=[], raw_role_mentions=[],
    )
    results = capture_graph_results(monkeypatch, reader)

    async def run():
        await reader.test_entrypoint_on_message(message)
        await reader.test_entrypoint_on_message(clean)

    asyncio.run(run())
    first, second = results

    message.delete.assert_awaited_once()
    message.author.send.assert_awaited_once()
    clean.delete.assert_not_awaited()
    clean.reply.assert_not_awaited()
    assert first["moderation_outcome"].agent_status == "failed"
    assert first["moderation_outcome"].deletion_status == "deleted"
    assert "moderation_outcome" not in second
    assert "severity_assessment" not in second
    assert "agent_work" not in second
    assert second["recent_history"] == [HumanMessage(content=message.content)]


def test_in_flight_deletion_timeout_is_not_retried(monkeypatch):
    reader, message = make_moderation_reader(monkeypatch, [delete_call(), AIMessage(content="Done.")])

    async def never_finishes():
        await asyncio.Event().wait()

    message.delete.side_effect = never_finishes
    results = capture_graph_results(monkeypatch, reader)

    async def run():
        await asyncio.wait_for(reader.test_entrypoint_on_message(message), timeout=5)

    asyncio.run(run())
    result, = results

    message.delete.assert_awaited_once()
    message.author.send.assert_awaited_once()
    assert result["moderation_outcome"].deletion_status == "unknown"
    assert result["moderation_outcome"].agent_status == "timed_out"
    assert "agent_work" not in result


@pytest.mark.parametrize(("assessment", "question"), [("clean", True), ("clean", False), ("failed", True)])
def test_reader_bypasses_enforcement_after_clean_or_failed_assessment(
    monkeypatch, fake_structured_model, assessment, question,
):
    if assessment == "clean":
        fake_structured_model.result = {
            "structured_response": {"result": "clean", "score": None, "rationale": "Quoted to report abuse."},
        }
    else:
        fake_structured_model.result = {}
    expects_reply = assessment == "clean" and question
    responses = [AIMessage(content="Draft."), AIMessage(content="Answer.")] if expects_reply else []
    reader, message = make_moderation_reader(monkeypatch, responses, assessor=fake_structured_model)
    if not question:
        message.content = "Flagged remark."

    results = capture_graph_results(monkeypatch, reader)
    asyncio.run(reader.test_entrypoint_on_message(message))

    result, = results
    assert result["moderation_flag"].verdict == "flagged"
    assert result["severity_assessment"].result == assessment
    assert ("triage_result" in result) == (assessment == "clean")
    assert "moderation_outcome" not in result
    assert len(fake_structured_model.calls) == 1
    message.delete.assert_not_awaited()
    message.author.send.assert_not_awaited()
    if expects_reply:
        message.reply.assert_awaited_once_with("Answer.")
    else:
        message.reply.assert_not_awaited()
