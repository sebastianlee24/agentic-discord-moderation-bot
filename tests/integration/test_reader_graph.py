import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool
from pydantic import Field

from agentic_discord_moderation_bot.cogs.reader import Reader
from agentic_discord_moderation_bot.utils import graph as graph_module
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


def test_reader_answers_question_then_stays_silent(monkeypatch):
    search_queries = []

    @tool
    def search(query: str) -> str:
        """Search for public information."""
        search_queries.append(query)
        return "Museum hours: closes at 6 pm."

    monkeypatch.setattr(graph_module, "TavilySearch", lambda **kwargs: search)
    model = FakeReaderModel(responses=[
        AIMessage(content="", tool_calls=[{
            "name": "search",
            "args": {"query": "museum hours"},
            "id": "call-1",
            "type": "tool_call",
        }]),
        AIMessage(content="The museum closes at 6 pm today."),
        AIMessage(content="It closes at 6 pm."),
    ])
    reader = Reader(SimpleNamespace(
        user=SimpleNamespace(id=1, name="bot", display_name="Bot", bot=True),
        ai=SimpleNamespace(llm=model)
    ))
    author = SimpleNamespace(id=2, bot=False)
    channel = SimpleNamespace(id=123)
    question = SimpleNamespace(
        author=author, channel=channel,
        content="What time does the museum close today?", reply=AsyncMock(),
        raw_mentions=[], raw_role_mentions=[],
    )
    chat = SimpleNamespace(
        author=author, channel=channel, content="I like museums.", reply=AsyncMock(),
        raw_mentions=[], raw_role_mentions=[],
    )
    config = {"configurable": {"thread_id": channel.id}}

    async def invoke_sequence():
        await reader.on_message(question)
        first = await reader.graph.aget_state(config)
        await reader.on_message(chat)
        second = await reader.graph.aget_state(config)
        return first.values, second.values

    first, second = asyncio.run(invoke_sequence())

    assert search_queries == ["museum hours"]
    assert len(model.calls) == 3
    assert model.calls[0][-1].content == question.content
    assert any(isinstance(message, ToolMessage) for message in model.calls[-1])
    assert model.calls[-1][-1].content == "The museum closes at 6 pm today."
    question.reply.assert_awaited_once_with("It closes at 6 pm.")
    chat.reply.assert_not_awaited()

    assert first["triage_result"].path == "question"
    assert first["response"] == "It closes at 6 pm."
    assert second["moderation_flag"].verdict == "clean"
    assert second["triage_result"].path == "none"
    assert second["response"] is None
    assert second["messages"][:-1] == first["messages"]
    assert isinstance(second["messages"][-1], HumanMessage)
    assert second["messages"][-1].content == chat.content
