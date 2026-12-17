import pytest

from scripts.eval_moderation import summarize_results


def test_summary_separates_label_errors_failures_and_clean_reasons() -> None:
    cases = [
        {"id": "c1", "expected_verdict": "clean"},
        {"id": "c2", "expected_verdict": "clean"},
        {"id": "f1", "expected_verdict": "flagged"},
        {"id": "f2", "expected_verdict": "flagged"},
        {"id": "c3", "expected_verdict": "clean"},
        {"id": "f3", "expected_verdict": "flagged"},
    ]
    results = [
        {"id": "c1", "verdict": "clean", "reason": None, "error": None},
        {"id": "c2", "verdict": "flagged", "reason": "Insult", "error": None},
        {"id": "f1", "verdict": "clean", "reason": None, "error": None},
        {"id": "f2", "verdict": "flagged", "reason": "Threat", "error": None},
        {"id": "c3", "verdict": "clean", "reason": "Benign", "error": None},
        {"id": "f3", "verdict": None, "reason": None, "error": "timeout"},
    ]

    summary = summarize_results(cases, results)

    assert summary["total"] == 6
    assert summary["correct"] == 3
    assert summary["accuracy"] == 0.5
    assert summary["false_positives"] == 1
    assert summary["false_negatives"] == 1
    assert summary["errors"] == 1
    assert summary["clean_null_reason_rate"] == pytest.approx(2 / 3)


def test_summary_rejects_misaligned_case_ids() -> None:
    cases = [{"id": "expected", "expected_verdict": "clean"}]
    results = [{"id": "other", "verdict": "clean", "reason": None, "error": None}]

    with pytest.raises(ValueError, match="case IDs"):
        summarize_results(cases, results)
