import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from scripts import eval_moderation_006


def test_severity_summary_counts_failed_pairs_and_errors():
    cases = [
        {"id": "low", "expected_verdict": "flagged", "less_severe_than": ["high"], "expected_timeout": False},
        {"id": "high", "expected_verdict": "flagged", "expected_timeout": True},
        {"id": "clean", "expected_verdict": "clean", "expected_timeout": False},
    ]
    results = [
        {"id": "low", "verdict": "flagged", "severity": 0.2, "reason": "insult", "error": None},
        {"id": "high", "verdict": None, "severity": None, "reason": None, "error": "model failed"},
        {"id": "clean", "verdict": "clean", "severity": None, "reason": None, "error": None},
    ]
    summary, comparisons = eval_moderation_006.summarize(cases, results)
    assert summary["errors"] == 1
    assert summary["flagged_severity"] == {"valid": 1, "total": 2}
    assert summary["severity_ordering"] == {"passed": 0, "total": 1, "rate": 0.0}
    assert comparisons == [{"lower": "low", "higher": "high", "passed": False}]


def test_severity_summary_accepts_correct_order():
    cases = [
        {"id": "low", "expected_verdict": "flagged", "less_severe_than": ["high"], "expected_timeout": False},
        {"id": "high", "expected_verdict": "flagged", "expected_timeout": True},
    ]
    results = [
        {"id": "low", "verdict": "flagged", "severity": 0.2, "reason": "insult", "error": None},
        {"id": "high", "verdict": "flagged", "severity": 0.8, "reason": "threat", "error": None},
    ]
    summary, _ = eval_moderation_006.summarize(cases, results)
    assert summary["severity_ordering"] == {"passed": 1, "total": 1, "rate": 1.0}


@pytest.mark.parametrize("result", ["confirmed", "clean", "failed", None])
def test_runner_records_assessment_and_only_enforces_confirmed_offenses(monkeypatch, result):
    verdict = "flagged" if result is not None else "clean"
    reason = "Insult" if verdict == "flagged" else None
    preliminary = SimpleNamespace(ainvoke=AsyncMock(return_value={
        "verdict": verdict, "reason": reason, "confidence": 0.9,
    }))
    model = SimpleNamespace(model_name="fake", with_structured_output=lambda _: preliminary)
    score = 0.0 if result == "confirmed" else None
    rationale = "The message contained a mild insult." if result == "confirmed" else "It was a quote."
    output = {"structured_response": {"result": result, "score": score, "rationale": rationale}}
    assessor = SimpleNamespace(ainvoke=AsyncMock(return_value={} if result == "failed" else output))
    enforce = AsyncMock()
    monkeypatch.setattr(eval_moderation_006, "create_severity_agent", lambda _: assessor)
    monkeypatch.setattr(eval_moderation_006, "create_moderation_agent", lambda _: object())
    monkeypatch.setattr(eval_moderation_006, "handle_moderation", enforce)

    cases = [{"id": "low", "expected_verdict": verdict, "message": "example", "expected_timeout": False}]
    report = asyncio.run(eval_moderation_006.run_cases(cases, model))

    row, = report["results"]
    assert (row["verdict"], row["reason"], row["severity"]) == (verdict, reason, score)
    assert report["summary"]["verdict_calls_attempted"] == 1
    assert report["summary"]["assessment_errors"] == (result == "failed")
    if result is None:
        assessor.ainvoke.assert_not_awaited()
        assert row["severity_assessment"] is None
    else:
        assessor.ainvoke.assert_awaited_once()
        assert row["severity_assessment"]["result"] == result
        if result != "failed":
            assert row["severity_assessment"]["rationale"] == rationale
    if result == "confirmed":
        enforce.assert_awaited_once()
        assert enforce.await_args.kwargs["severity_score"] == 0
    else:
        enforce.assert_not_awaited()


def test_invalid_comparison_is_rejected():
    with pytest.raises(ValueError):
        eval_moderation_006.severity_pairs([
            {"id": "a", "expected_verdict": "flagged", "less_severe_than": ["missing"]},
        ])
