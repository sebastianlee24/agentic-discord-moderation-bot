import asyncio
import pytest

from scripts import eval_moderation_006


def test_severity_summary_counts_failed_pairs_and_errors():
    cases = [
        {"id": "low", "expected_verdict": "flagged", "less_severe_than": ["high"]},
        {"id": "high", "expected_verdict": "flagged"},
        {"id": "clean", "expected_verdict": "clean"},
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
        {"id": "low", "expected_verdict": "flagged", "less_severe_than": ["high"]},
        {"id": "high", "expected_verdict": "flagged"},
    ]
    results = [
        {"id": "low", "verdict": "flagged", "severity": 0.2, "reason": "insult", "error": None},
        {"id": "high", "verdict": "flagged", "severity": 0.8, "reason": "threat", "error": None},
    ]
    summary, _ = eval_moderation_006.summarize(cases, results)
    assert summary["severity_ordering"] == {"passed": 1, "total": 1, "rate": 1.0}


def test_runner_records_severity_without_network():
    class Model:
        model_name = "fake"

        def with_structured_output(self, schema):
            return self

        async def ainvoke(self, messages):
            return {"verdict": "flagged", "reason": "Insult", "confidence": 0.9, "severity": 0.2}

    cases = [{"id": "low", "expected_verdict": "flagged", "message": "example"}]
    report = asyncio.run(eval_moderation_006.run_cases(cases, Model()))
    assert report["results"][0]["severity"] == 0.2
    assert report["summary"]["model_calls_attempted"] == 1


def test_invalid_comparison_is_rejected():
    with pytest.raises(ValueError):
        eval_moderation_006.severity_pairs([
            {"id": "a", "expected_verdict": "flagged", "less_severe_than": ["missing"]},
        ])
