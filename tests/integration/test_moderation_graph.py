import asyncio
import json
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from agentic_discord_moderation_bot.utils import graph as graph_module
from agentic_discord_moderation_bot.utils.model import ModerationFlag, TriageDecision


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
        self.moderation = MappingStructuredModel(
            {
                case["flagged_message"]: ModerationFlag(
                    verdict="flagged", reason="Conduct violation.", confidence=0.9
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
        return AIMessage(content="Please be respectful.")


def test_sequence_cases_cover_ten_distinct_threads() -> None:
    assert len(CASES) >= 10
    assert len({case["thread_id"] for case in CASES}) == len(CASES)


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_flagged_then_clean_uses_current_message(case: dict, monkeypatch) -> None:
    async def unused_question_agent(state: dict) -> dict:
        raise AssertionError("question agent should not run")

    monkeypatch.setattr(graph_module, "TavilySearch", lambda **kwargs: object())
    monkeypatch.setattr(graph_module, "create_agent", lambda *args, **kwargs: unused_question_agent)
    llm = FakeGraphModel(case)
    app = graph_module.create_graph(llm)
    config = {"configurable": {"thread_id": case["thread_id"]}}

    async def invoke_sequence() -> tuple[dict, dict]:
        first = await app.ainvoke(
            {"messages": [HumanMessage(content=case["flagged_message"])]}, config
        )
        second = await app.ainvoke(
            {"messages": [HumanMessage(content=case["clean_message"])]}, config
        )
        return first, second

    first, second = asyncio.run(invoke_sequence())

    assert first["moderation_flag"].verdict == case["expected_first_verdict"]
    assert second["moderation_flag"].verdict == case["expected_later_verdict"]
    assert second["triage_result"].path == "none"
    assert [messages[-1].content for messages in llm.moderation.calls] == [
        case["flagged_message"],
        case["clean_message"],
    ]
    assert all(len(messages) == 2 for messages in llm.moderation.calls)
