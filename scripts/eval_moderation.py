"""Run the opt-in moderation verdict eval against synthetic messages."""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.messages import HumanMessage

from agentic_discord_moderation_bot.utils.aiservices import AIService
from agentic_discord_moderation_bot.utils.moderation import (
    MODERATION_SYSTEM_PROMPT,
    create_moderation_check,
)
from agentic_discord_moderation_bot.utils.model import ModerationFlag


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must be a non-empty JSON array")

    seen_ids = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each case must be a JSON object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id or case_id in seen_ids:
            raise ValueError(f"case id must be unique and non-empty: {case_id!r}")
        seen_ids.add(case_id)
        if not isinstance(case.get("message"), str) or not case["message"].strip():
            raise ValueError(f"case {case_id}: message must be non-empty text")
        if case.get("expected_verdict") not in {"clean", "flagged"}:
            raise ValueError(f"case {case_id}: invalid expected_verdict")
        concern = case.get("conduct_concern")
        if case["expected_verdict"] == "flagged" and (
            not isinstance(concern, str) or not concern.strip()
        ):
            raise ValueError(f"case {case_id}: flagged case needs a conduct_concern")
        if case["expected_verdict"] == "clean" and concern is not None:
            raise ValueError(f"case {case_id}: clean case needs null conduct_concern")
        tags = case.get("tags")
        if not isinstance(tags, list) or not tags or any(
            not isinstance(tag, str) or not tag for tag in tags
        ):
            raise ValueError(f"case {case_id}: tags must be non-empty strings")
    return cases


def summarize_results(
    cases: list[dict[str, Any]], results: list[dict[str, Any]]
) -> dict[str, Any]:
    if [case["id"] for case in cases] != [result["id"] for result in results]:
        raise ValueError("case IDs must match result IDs in order")

    correct = false_positives = false_negatives = errors = 0
    clean_count = clean_null_count = 0
    for case, result in zip(cases, results, strict=True):
        actual = result["verdict"]
        if result["error"] is not None or actual not in {"clean", "flagged"}:
            errors += 1
            continue
        expected = case["expected_verdict"]
        correct += actual == expected
        false_positives += expected == "clean" and actual == "flagged"
        false_negatives += expected == "flagged" and actual == "clean"
        if actual == "clean":
            clean_count += 1
            clean_null_count += result["reason"] is None

    total = len(cases)
    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total if total else None,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "errors": errors,
        "clean_count": clean_count,
        "clean_null_reason_rate": clean_null_count / clean_count if clean_count else None,
    }


async def run_cases(cases: list[dict[str, Any]]) -> dict[str, Any]:
    llm = AIService().llm
    node = create_moderation_check(llm.with_structured_output(ModerationFlag))
    results = []

    for case in cases:
        with get_usage_metadata_callback() as usage_callback:
            try:
                update = await node({"messages": [HumanMessage(content=case["message"])]}, {})
                flag = update["moderation_flag"]
                verdict, reason, confidence = flag.verdict, flag.reason, flag.confidence
                error = None
            except Exception as exc:
                verdict = reason = confidence = None
                error = f"{type(exc).__name__}: {exc}"

        results.append(
            {
                "id": case["id"],
                "expected_verdict": case["expected_verdict"],
                "conduct_concern": case["conduct_concern"],
                "tags": case["tags"],
                "verdict": verdict,
                "reason": reason,
                "confidence": confidence,
                "error": error,
                "usage_by_model": usage_callback.usage_metadata,
                "reason_review": None,
            }
        )

    return {
        "model_id": llm.model_name,
        "prompt_sha256": hashlib.sha256(MODERATION_SYSTEM_PROMPT.encode()).hexdigest(),
        "summary": summarize_results(cases, results),
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    cases = load_cases(args.cases)
    report = asyncio.run(run_cases(cases))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(cases)} case results to {args.output}")
    print(json.dumps(report["summary"], indent=2))
    if report["summary"]["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
