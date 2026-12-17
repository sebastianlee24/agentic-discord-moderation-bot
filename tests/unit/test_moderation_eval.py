import json
import sys

import pytest

from scripts import eval_moderation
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


def test_runner_records_failures_and_exits_nonzero(tmp_path, monkeypatch) -> None:
    cases_path = tmp_path / "cases.json"
    output_path = tmp_path / "results.json"
    cases_path.write_text(
        json.dumps(
            [
                {
                    "id": "case_1",
                    "message": "Hello",
                    "expected_verdict": "clean",
                    "conduct_concern": None,
                    "tags": ["ordinary_chat"],
                }
            ]
        ),
        encoding="utf-8",
    )

    async def failed_run(cases: list[dict]) -> dict:
        return {"summary": {"errors": 1}, "results": [{"id": cases[0]["id"]}]}

    monkeypatch.setattr(eval_moderation, "run_cases", failed_run)
    monkeypatch.setattr(
        sys,
        "argv",
        ["eval_moderation.py", "--cases", str(cases_path), "--output", str(output_path)],
    )

    with pytest.raises(SystemExit) as exc_info:
        eval_moderation.main()

    assert exc_info.value.code == 1
    assert json.loads(output_path.read_text(encoding="utf-8"))["summary"]["errors"] == 1
