import asyncio
import json
import sys

import pytest

from scripts import eval_triage


def test_summary_counts_errors_and_uses_gated_outcome_for_chat():
    cases = [
        {"id": "a", "expected_path": "none", "tags": ["ordinary_chat"]},
        {"id": "b", "expected_path": "question", "tags": ["information_request"]},
        {"id": "c", "expected_path": "none", "tags": ["ordinary_chat"]},
    ]
    results = [
        {"id": "a", "path": "question", "effective_path": "none", "error": None},
        {"id": "b", "path": "question", "effective_path": "question", "error": None},
        {"id": "c", "path": None, "effective_path": None, "error": "timeout"},
    ]
    summary = eval_triage.summarize_results(cases, results)
    assert summary["accuracy"] == pytest.approx(1 / 3)
    assert summary["errors"] == 1
    assert summary["ordinary_chat_no_action_rate"] == 0.5
    with pytest.raises(ValueError, match="case IDs"):
        eval_triage.summarize_results(cases, results[::-1])


@pytest.mark.parametrize("sequence_id", [None, "same-channel"])
def test_run_cases_records_gate_and_model_errors(monkeypatch, sequence_id):
    class FakeModel:
        model_name = "fake"

        def with_structured_output(self, schema):
            return self

        async def ainvoke(self, messages):
            if messages[-1].content == "failure":
                raise RuntimeError("unavailable")
            return {"path": "question", "confidence": 0.74}

    monkeypatch.setattr(eval_triage, "AIService", lambda: type("Service", (), {"llm": FakeModel()})())
    cases = [
        {"id": "a", "message": "Hello", "expected_path": "none", "tags": ["ordinary_chat"]},
        {"id": "b", "message": "failure", "expected_path": "question", "tags": ["question"]},
    ]
    if sequence_id is not None:
        for case in cases:
            case["sequence_id"] = sequence_id

    report = asyncio.run(eval_triage.run_cases(cases))
    assert report["results"][0]["effective_path"] == "none"
    assert report["results"][1]["error"] == "RuntimeError: unavailable"
    assert report["summary"]["errors"] == 1
    assert report["prompt_sha256"]


def test_runner_writes_failures_before_exiting(tmp_path, monkeypatch):
    cases_path = tmp_path / "cases.json"
    output_path = tmp_path / "results.json"
    cases_path.write_text(json.dumps([
        {"id": "a", "message": "Hello", "expected_path": "none", "tags": ["ordinary_chat"]}
    ]), encoding="utf-8")

    async def failed_run(cases):
        return {"summary": {"errors": 1}, "results": [{"id": cases[0]["id"]}]}

    monkeypatch.setattr(eval_triage, "run_cases", failed_run)
    monkeypatch.setattr(sys, "argv", ["eval_triage.py", "--cases", str(cases_path), "--output", str(output_path)])
    with pytest.raises(SystemExit) as exc:
        eval_triage.main()
    assert exc.value.code == 1
    assert json.loads(output_path.read_text(encoding="utf-8"))["summary"]["errors"] == 1


def test_load_cases_rejects_duplicate_ids(tmp_path):
    path = tmp_path / "cases.json"
    case = {"id": "a", "message": "Hi", "expected_path": "none", "tags": ["ordinary_chat"]}
    path.write_text(json.dumps([case, case]), encoding="utf-8")
    with pytest.raises(ValueError, match="unique"):
        eval_triage.load_cases(path)
