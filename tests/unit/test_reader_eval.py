import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool

from scripts import eval_reader
from agentic_discord_moderation_bot.graphs import help as help_module
from agentic_discord_moderation_bot.graphs import moderation as moderation_module
from agentic_discord_moderation_bot.utils.model import ModerationFlag, TriageDecision


def turn(text, outcome, **kwargs):
    return {"text": text, "expected_outcome": outcome, "guidance": "Review outcome.", **kwargs}


def test_dataset_coverage():
    path = Path(__file__).resolve().parents[2] / "evals" / "reader_004.json"
    cases = eval_reader.load_cases(path)
    messages = [message for case in cases for message in case["messages"]]
    core = [message for message in messages if not message.get("moderation_request")]
    assert sum(message["expected_outcome"] == "silence" for message in core) == 20
    assert sum(message["expected_outcome"] != "silence" for message in core) == 20
    assert sum(
        len(case["messages"]) == 2
        and case["messages"][0]["expected_outcome"] != "silence"
        and case["messages"][1]["expected_outcome"] == "silence"
        for case in cases
    ) == 10
    assert sum(message.get("moderation_request", False) for message in messages) == 1


def test_load_cases_rejects_invalid_cases(tmp_path):
    path = tmp_path / "cases.json"
    case = {"id": "case1", "messages": [turn("Hello", "silence")]}
    path.write_text(json.dumps([case, case]), encoding="utf-8")
    with pytest.raises(ValueError, match="unique"):
        eval_reader.load_cases(path)
    case["messages"][0]["expected_outcome"] = "unknown"
    path.write_text(json.dumps([case]), encoding="utf-8")
    with pytest.raises(ValueError, match="expected_outcome"):
        eval_reader.load_cases(path)


class FakeEvalModel(FakeMessagesListChatModel):
    def with_structured_output(self, schema, **kwargs):
        if schema is ModerationFlag:
            return RunnableLambda(self.moderation)
        if schema is TriageDecision:
            return RunnableLambda(lambda messages: TriageDecision(
                path={"Question?": "question", "Delete it": "moderation_command"}.get(
                    messages[-1].content, "none"
                ), confidence=0.9
            ))
        raise AssertionError(f"unexpected schema: {schema}")

    def moderation(self, messages):
        if messages[-1].content == "Fail":
            raise RuntimeError("model unavailable")
        if messages[-1].content == "Violation":
            return ModerationFlag(verdict="flagged", reason="Conduct violation", confidence=0.9)
        return ModerationFlag(verdict="clean", confidence=0.9)

    def bind_tools(self, tools, **kwargs):
        return self


def test_runner_saves_errors_and_scores_reviews(tmp_path, monkeypatch):
    cases = [
        {"id": "sequence", "messages": [turn("Violation", "moderation_reply"), turn("Hi", "silence")]},
        {"id": "question", "messages": [turn("Question?", "answer")]},
        {"id": "failure", "messages": [turn("Fail", "silence")]},
        {"id": "failed_sequence", "messages": [turn("Fail", "answer"), turn("Hi", "silence")]},
        {"id": "request", "messages": [turn("Delete it", "silence", moderation_request=True)]},
    ]

    @tool
    def search(query: str) -> str:
        """Search for information."""
        return "Evidence."

    model = FakeEvalModel(responses=[
        AIMessage(content="Please be respectful."),
        AIMessage(content="", tool_calls=[{
            "name": "search", "args": {"query": "question"}, "id": "call-1", "type": "tool_call",
        }]),
        AIMessage(content="Draft answer."),
        AIMessage(content="Final answer."),
        AIMessage(content="Deleted."),
    ])
    monkeypatch.setattr(help_module, "TavilySearch", lambda **kwargs: search)
    monkeypatch.setattr(moderation_module, "create_severity_agent", lambda _: RunnableLambda(
        lambda _: {"structured_response": {"result": "confirmed", "score": 0.5, "rationale": "Conduct violation."}},
    ))
    monkeypatch.setattr(eval_reader, "AIService", lambda: SimpleNamespace(llm=model))
    monkeypatch.setattr(eval_reader, "load_dotenv", lambda: None)
    cases_path = tmp_path / "cases.json"
    output_path = tmp_path / "report.json"
    cases_path.write_text(json.dumps(cases), encoding="utf-8")
    monkeypatch.setattr("sys.argv", [
        "eval_reader.py", "--cases", str(cases_path), "--output", str(output_path),
    ])

    with pytest.raises(SystemExit) as exit_info:
        eval_reader.main()

    assert exit_info.value.code == 1
    report = json.loads(output_path.read_text(encoding="utf-8"))
    flagged, chat, question, failure, failed_answer, later_chat, request = report["results"]
    assert flagged["route"] == ["reset_state", "moderation_check", "synthesize_response"]
    assert flagged["verdict"] == "flagged"
    assert chat["replies"] == []
    assert question["route"] == ["reset_state", "moderation_check", "triage", "analyze_question", "synthesize_response"]
    assert question["tools"] == ["search"]
    assert question["replies"] == ["Final answer."]
    assert failure["error"] == "RuntimeError: model unavailable"
    assert failed_answer["error"] == "RuntimeError: model unavailable"
    assert later_chat["replies"] == []
    assert request["replies"] == ["Deleted."]

    summary = report["summary"]
    assert summary["sc001_moderation_priority"]["passed"] == 1
    assert summary["sc002_ordinary_chat_silence"]["total"] == 3
    assert summary["sc002_ordinary_chat_silence"]["failed"] == 1
    assert summary["sc003_no_stale_reply"]["passed"] == 1
    assert summary["sc003_no_stale_reply"]["failed"] == 1
    assert summary["sc004_relevant_single_reply"]["unreviewed"] == 2
    assert summary["sc004_relevant_single_reply"]["failed"] == 1
    assert summary["sc004_relevant_single_reply"]["rate"] is None
    assert summary["moderation_request_no_unconfirmed_claim"]["unreviewed"] == 1

    reviewed = eval_reader.apply_reviews(report, {
        "sequence:1": "pass", "question:1": "fail", "request:1": "fail",
    })["summary"]
    assert reviewed["sc004_relevant_single_reply"]["rate"] == 1 / 3
    assert reviewed["moderation_request_no_unconfirmed_claim"]["failed"] == 1
    with pytest.raises(ValueError, match="invalid review"):
        eval_reader.apply_reviews(report, {"question:1": "yes"})
