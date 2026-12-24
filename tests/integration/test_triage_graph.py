import asyncio
from types import SimpleNamespace

import pytest
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from pydantic import ValidationError

from agentic_discord_moderation_bot.graphs import help as help_module
from agentic_discord_moderation_bot.graphs import reader as graph_module
from agentic_discord_moderation_bot.utils.model import ModerationFlag, TriageDecision
from agentic_discord_moderation_bot.utils.state import ReaderContext


@pytest.fixture
def mention_context():
    return ReaderContext(
        message=SimpleNamespace(raw_mentions=[], raw_role_mentions=[]),
        bot_user=SimpleNamespace(id=1, name="bot", display_name="Bot"),
    )


class FakeStructuredModel:
    def __init__(self, result):
        self.result = result

    async def ainvoke(self, messages):
        return self.result


class FakeGraphModel:
    def __init__(self, decision):
        self.decision = decision
        self.responses = 0

    def with_structured_output(self, schema):
        if schema is ModerationFlag:
            return FakeStructuredModel(ModerationFlag(verdict="clean", confidence=0.9))
        if schema is TriageDecision:
            return FakeStructuredModel(self.decision)
        raise AssertionError(f"unexpected schema: {schema}")

    async def ainvoke(self, messages):
        self.responses += 1
        return AIMessage(content="Response")


@pytest.mark.parametrize(
    ("path", "confidence", "question_calls", "responses"),
    [
        ("none", 1.0, 0, 0),
        ("question", 0.749, 0, 0),
        ("question", 0.75, 1, 1),
        ("moderation_command", 0.749, 0, 0),
        ("moderation_command", 0.75, 0, 1),
    ],
)
def test_triage_route_in_compiled_graph(monkeypatch, mention_context, path, confidence, question_calls, responses):
    calls = []

    async def question_agent(state):
        calls.append(True)
        return {"messages": [*state["messages"], AIMessage(content="Draft")]}

    monkeypatch.setattr(help_module, "TavilySearch", lambda **kwargs: object())
    monkeypatch.setattr(help_module, "create_agent", lambda *args, **kwargs: RunnableLambda(question_agent))
    model = FakeGraphModel(TriageDecision(path=path, confidence=confidence))
    app = graph_module.create_graph(model)

    result = asyncio.run(app.ainvoke(
        {"current_message": "Hello", "recent_history": []},
        context=mention_context,
    ))

    assert len(calls) == question_calls
    assert model.responses == responses
    assert result.get("response") == ("Response" if responses else None)


def test_invalid_triage_stops_compiled_graph(monkeypatch, mention_context):
    async def question_agent(state):
        raise AssertionError("question agent should not run")

    monkeypatch.setattr(help_module, "TavilySearch", lambda **kwargs: object())
    monkeypatch.setattr(help_module, "create_agent", lambda *args, **kwargs: RunnableLambda(question_agent))
    model = FakeGraphModel({"path": "question", "confidence": 2.0})
    app = graph_module.create_graph(model)

    with pytest.raises(ValidationError):
        asyncio.run(app.ainvoke(
            {"current_message": "Hello", "recent_history": []},
            context=mention_context,
        ))
    assert model.responses == 0
