import asyncio

import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import Field

from agentic_discord_moderation_bot.graphs.reader import create_questions_agent


class RecordingChatModel(FakeMessagesListChatModel):
    calls: list = Field(default_factory=list)
    error: str | None = None

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.calls.append(list(messages))
        if self.error:
            raise RuntimeError(self.error)
        return super()._generate(messages, stop, run_manager, **kwargs)


@tool
def search(query: str) -> str:
    """Search for public information."""
    return f"Result for {query}: example.com"


def run_agent(model, search_tool=search):
    agent = create_questions_agent(model, search_tool)
    return asyncio.run(agent.ainvoke({"messages": [HumanMessage(content="What is Python?")]}))


def test_question_and_direct_answer():
    model = RecordingChatModel(responses=[AIMessage(content="A programming language.")])

    result = run_agent(model)

    assert any(isinstance(message, HumanMessage) and message.content == "What is Python?"
               for message in model.calls[0])
    assert result["messages"][-1].content == "A programming language."
    assert not any(isinstance(message, ToolMessage) for message in result["messages"])


def test_model_failure_propagates():
    model = RecordingChatModel(responses=[AIMessage(content="unused")], error="model unavailable")

    with pytest.raises(RuntimeError, match="model unavailable"):
        run_agent(model)


def test_search_call_and_tool_result_reach_model():
    model = RecordingChatModel(responses=[
        AIMessage(content="", tool_calls=[{"name": "search", "args": {"query": "Python"},
                                          "id": "call-1", "type": "tool_call"}]),
        AIMessage(content="A programming language."),
    ])

    result = run_agent(model)

    tool_message = next(message for message in result["messages"] if isinstance(message, ToolMessage))
    assert tool_message.tool_call_id == "call-1"
    assert tool_message.content == "Result for Python: example.com"
    assert any(isinstance(message, ToolMessage) and message.content == tool_message.content
               for message in model.calls[1])
    assert result["messages"][-1].content == "A programming language."


def test_search_failure_propagates():
    @tool
    def search(query: str) -> str:
        """Search for public information."""
        raise RuntimeError("search unavailable")

    model = RecordingChatModel(responses=[
        AIMessage(content="", tool_calls=[{"name": "search", "args": {"query": "Python"},
                                          "id": "call-1", "type": "tool_call"}]),
    ])

    with pytest.raises(RuntimeError, match="search unavailable"):
        run_agent(model, search)
