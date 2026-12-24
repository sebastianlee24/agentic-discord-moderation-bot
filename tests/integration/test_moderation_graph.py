import asyncio
from types import SimpleNamespace
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from agentic_discord_moderation_bot.graphs import help as help_module
from agentic_discord_moderation_bot.graphs import moderation as moderation_module
from agentic_discord_moderation_bot.graphs import reader as graph_module
from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome, TriageDecision


CASES_PATH = Path(__file__).resolve().parents[2] / "evals" / "moderation_001_sequences.json"
CASES = json.loads(CASES_PATH.read_text(encoding="utf-8"))


class MappingStructuredModel:
    def __init__(self, results: dict[str, object]) -> None:
        self.results = results
        self.calls: list[list] = []

    async def ainvoke(self, messages: list) -> object:
        self.calls.append(messages)
        return self.results[messages[-1].content]


class FakeGraphModel:
    def __init__(self, case: dict) -> None:
        self.responses = 0
        self.moderation = MappingStructuredModel(
            {
                case["flagged_message"]: ModerationFlag(
                    verdict="flagged", reason="Conduct violation.", confidence=0.9, severity=0.5
                ),
                case["clean_message"]: ModerationFlag(verdict="clean", confidence=0.9),
            }
        )
        self.triage = MappingStructuredModel(
            {case["clean_message"]: TriageDecision(path="none", confidence=0.9)}
        )

    def with_structured_output(self, schema: type) -> MappingStructuredModel:
        if schema is ModerationFlag:
            return self.moderation
        if schema is TriageDecision:
            return self.triage
        raise AssertionError(f"unexpected schema: {schema}")

    async def ainvoke(self, messages: list) -> AIMessage:
        self.responses += 1
        return AIMessage(content="Please be respectful.")


def test_sequence_cases_cover_ten_distinct_threads() -> None:
    assert len(CASES) >= 10
    assert len({case["thread_id"] for case in CASES}) == len(CASES)


@pytest.fixture
def disable_question_agent(monkeypatch):
    async def unused_question_agent(state: dict) -> dict:
        raise AssertionError("question agent should not run")

    async def fake_moderation(agent, message, outcome):
        outcome.agent_status = "completed"
        outcome.deletion_started = True
        outcome.deletion_status = "deleted"
        outcome.dm_status = "delivered"
        return outcome

    monkeypatch.setattr(help_module, "TavilySearch", lambda **kwargs: object())
    monkeypatch.setattr(help_module, "create_agent", lambda *args, **kwargs: unused_question_agent)
    monkeypatch.setattr(moderation_module, "handle_moderation", fake_moderation)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_flagged_then_clean_uses_current_message(case: dict, disable_question_agent) -> None:
    llm = FakeGraphModel(case)
    app = graph_module.create_graph(llm)
    config = {"configurable": {
        "thread_id": case["thread_id"],
        "bot_identity": {"id": 1, "name": "bot", "display_name": "Bot"},
        "message_ctx": SimpleNamespace(raw_mentions=[], raw_role_mentions=[]),
    }}

    async def invoke_sequence() -> tuple[dict, dict]:
        first = await app.ainvoke(
            {
                "current_message": case["flagged_message"],
                "recent_history": [],
                "messages": [HumanMessage(content=case["flagged_message"])],
            },
            config,
        )
        second = await app.ainvoke(
            {
                "current_message": case["clean_message"],
                "recent_history": [],
                "messages": [HumanMessage(content=case["clean_message"])],
            },
            config,
        )
        return first, second

    first, second = asyncio.run(invoke_sequence())

    assert first["moderation_flag"].verdict == case["expected_first_verdict"]
    assert first["triage_result"] is None
    assert first["response"] is None
    assert first["moderation_outcome"].deletion_status == "deleted"
    assert first["moderation_outcome"].dm_status == "delivered"
    assert second["moderation_flag"].verdict == case["expected_later_verdict"]
    assert second["triage_result"].path == "none"
    assert second["response"] is None
    assert second["moderation_outcome"] is None
    assert [messages[-1].content for messages in llm.triage.calls] == [case["clean_message"]]
    assert llm.responses == 0
    assert [messages[-1].content for messages in llm.moderation.calls] == [
        case["flagged_message"],
        case["clean_message"],
    ]
    assert all(len(messages) == 2 for messages in llm.moderation.calls)


def test_moderation_failure_stops_compiled_graph(disable_question_agent, fake_structured_model):
    llm = FakeGraphModel(CASES[0])
    fake_structured_model.error = RuntimeError("moderation unavailable")
    llm.moderation = fake_structured_model
    app = graph_module.create_graph(llm)

    with pytest.raises(RuntimeError, match="moderation unavailable"):
        asyncio.run(app.ainvoke(
            {"current_message": "Hello", "recent_history": [], "messages": [HumanMessage(content="Hello")]},
            {"configurable": {"thread_id": "moderation-failure"}},
        ))

    assert llm.triage.calls == []
    assert llm.responses == 0


def test_moderation_outcome_is_reset_for_new_message(disable_question_agent):
    case = CASES[0]
    app = graph_module.create_graph(FakeGraphModel(case))
    outcome = ModerationOutcome(
        verdict=ModerationFlag(verdict="flagged", reason="Conduct violation.", confidence=0.9, severity=0.5),
        deletion_started=True,
        deletion_status="deleted",
        dm_status="delivered",
    )
    config = {"configurable": {
        "thread_id": "outcome-reset",
        "bot_identity": {"id": 1, "name": "bot", "display_name": "Bot"},
        "message_ctx": SimpleNamespace(raw_mentions=[], raw_role_mentions=[]),
    }}

    result = asyncio.run(app.ainvoke(
        {
            "current_message": case["clean_message"],
            "recent_history": [],
            "messages": [HumanMessage(content=case["clean_message"])],
            "moderation_outcome": outcome,
        },
        config,
    ))

    assert result["moderation_outcome"] is None


def test_severity_reaches_agent_and_flagged_message_is_handled(monkeypatch):
    case = CASES[0]
    llm = FakeGraphModel(case)
    llm.moderation.results[case["flagged_message"]] = {
        "verdict": "flagged", "reason": "Harassment.", "confidence": 0.9,
        "severity": 0.7,
    }
    agent = SimpleNamespace(ainvoke=AsyncMock(return_value={}))
    monkeypatch.setattr(moderation_module, "create_moderation_agent", lambda model: agent)
    monkeypatch.setattr(help_module, "TavilySearch", lambda **kwargs: object())
    monkeypatch.setattr(help_module, "create_agent", lambda *args, **kwargs: lambda state: {})
    message = SimpleNamespace(
        content=case["flagged_message"], delete=AsyncMock(),
        author=SimpleNamespace(send=AsyncMock()),
    )
    app = graph_module.create_graph(llm)
    result = asyncio.run(app.ainvoke(
        {"current_message": message.content, "recent_history": [], "messages": [HumanMessage(content=message.content)]},
        {"configurable": {"thread_id": "severity-test", "message_ctx": message}},
    ))
    message.delete.assert_awaited_once()
    message.author.send.assert_awaited_once()
    agent_input = json.loads(agent.ainvoke.await_args.args[0]["messages"][0].content)
    assert agent_input["verdict"]["severity"] == 0.7
    assert result["moderation_outcome"].verdict.severity == 0.7
