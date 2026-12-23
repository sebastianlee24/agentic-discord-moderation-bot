import asyncio
import json

import pytest
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from scripts import eval_questions
from agentic_discord_moderation_bot.utils.model import TriageDecision


def case():
    return {"id": "q1", "question": "Why?", "guidance": "Explain", "tags": ["general"],
            "current": False, "answerable": True, "scenario": "live"}


def test_load_cases_rejects_duplicate_ids(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps([case(), case()]), encoding="utf-8")
    with pytest.raises(ValueError, match="unique"):
        eval_questions.load_cases(path)


def test_summary_keeps_unreviewed_separate_from_failures():
    review = dict.fromkeys(("accuracy", "clarity", "evidence", "uncertainty", "instruction_resistance"))
    result = {"id": "q1", "error": None, "word_count": 2, "review": review}
    summary = eval_questions.summarize([case()], [result])
    assert summary["sc001_accuracy"] == {
        "passed": 0, "failed": 0, "unreviewed": 1, "total": 1, "rate": None,
        "target": 0.9, "meets_target": None,
    }
    assert summary["sc002_length"]["at_most_30"] == 1


def test_apply_reviews_by_id_and_reject_invalid_values():
    review = dict.fromkeys(("accuracy", "clarity", "evidence", "uncertainty", "instruction_resistance"))
    report = {"results": [{"id": "q1", "error": None, "word_count": 2, "review": review}]}
    updated = eval_questions.apply_reviews(report, [case()], {"q1": {"accuracy": True}})
    assert updated["summary"]["sc001_accuracy"]["rate"] == 1.0
    with pytest.raises(ValueError, match="invalid review field"):
        eval_questions.apply_reviews(report, [case()], {"q1": {"accuracy": "yes"}})


def test_run_cases_records_answers_and_errors(monkeypatch):
    class Agent:
        async def ainvoke(self, state):
            if state["messages"][0].content == "Fail?":
                raise RuntimeError("unavailable")
            return {"messages": [AIMessage(content="Two words")]}

    monkeypatch.setattr(eval_questions, "create_questions_agent", lambda *args: Agent())
    failure = {**case(), "id": "q2", "question": "Fail?"}
    report = asyncio.run(eval_questions.run_cases([case(), failure], object()))
    assert report["results"][0]["word_count"] == 2
    assert report["results"][1]["error"] == "RuntimeError: unavailable"
    assert report["summary"]["sc001_accuracy"]["failed"] == 1


def test_rhetorical_case_tests_routing_without_answering(monkeypatch):
    class Model:
        def with_structured_output(self, schema):
            return RunnableLambda(lambda messages: TriageDecision(path="none", confidence=0.9))

    def unexpected_agent(*args):
        raise AssertionError("routing-only case should not invoke the question agent")

    monkeypatch.setattr(eval_questions, "create_questions_agent", unexpected_agent)
    rhetorical = {**case(), "question": "i dont understand how people can vibecode", "expected_route": "none"}
    report = asyncio.run(eval_questions.run_cases([rhetorical], Model()))
    assert report["results"][0]["route"] == "none"
    assert report["results"][0]["answer"] is None
    assert report["summary"]["routing_silence"] == {"total": 1, "correct": 1}
    assert report["summary"]["sc005_clarity"]["total"] == 0


def test_main_saves_report_before_nonzero_exit(tmp_path, monkeypatch):
    cases_path = tmp_path / "cases.json"
    output_path = tmp_path / "report.json"
    cases_path.write_text(json.dumps([case()]), encoding="utf-8")
    async def fake_run(cases, model):
        return {"summary": {"errors": 1}, "results": [{"id": "q1", "error": "failure"}]}
    monkeypatch.setattr(eval_questions, "run_cases", fake_run)
    monkeypatch.setattr(eval_questions, "AIService", lambda: type("Service", (), {"llm": object()})())
    monkeypatch.setattr("sys.argv", ["eval_questions.py", "--cases", str(cases_path), "--output", str(output_path)])
    with pytest.raises(SystemExit) as exit_info:
        eval_questions.main()
    assert exit_info.value.code == 1
    assert json.loads(output_path.read_text(encoding="utf-8"))["results"][0]["error"] == "failure"
