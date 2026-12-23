"""Evaluate moderation verdicts and relative severity on reviewed cases."""

import argparse
import asyncio
import hashlib
import json
import math
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.messages import HumanMessage

from agentic_discord_moderation_bot.utils.aiservices import AIService
from agentic_discord_moderation_bot.utils.model import ModerationFlag
from agentic_discord_moderation_bot.utils.moderation import MODERATION_SYSTEM_PROMPT, create_moderation_check
from scripts.eval_moderation import load_cases, summarize_results


def severity_pairs(cases):
    by_id = {case["id"]: case for case in cases}
    pairs = []
    for case in cases:
        targets = case.get("less_severe_than", [])
        if (not isinstance(targets, list) or any(not isinstance(target, str) for target in targets)
                or len(set(targets)) != len(targets)):
            raise ValueError(f"{case['id']}: invalid severity comparisons")
        for target in targets:
            if (not isinstance(target, str) or target not in by_id or target == case["id"]
                    or case["expected_verdict"] != "flagged"
                    or by_id[target]["expected_verdict"] != "flagged"):
                raise ValueError(f"{case['id']}: invalid comparison target {target!r}")
            pairs.append((case["id"], target))
    return pairs


def summarize(cases, results):
    summary = summarize_results(cases, results)
    by_id = {result["id"]: result for result in results}
    flagged = [by_id[case["id"]] for case in cases if case["expected_verdict"] == "flagged"]
    def valid_score(value):
        return type(value) in (int, float) and 0 <= value <= 1 and math.isfinite(value)

    valid = sum(result["error"] is None and result["verdict"] == "flagged"
                and valid_score(result["severity"]) for result in flagged)
    comparisons = []
    for lower_id, higher_id in severity_pairs(cases):
        lower, higher = by_id[lower_id], by_id[higher_id]
        passed = (lower["error"] is None and higher["error"] is None
                  and lower["verdict"] == higher["verdict"] == "flagged"
                  and valid_score(lower["severity"]) and valid_score(higher["severity"])
                  and lower["severity"] < higher["severity"])
        comparisons.append({"lower": lower_id, "higher": higher_id, "passed": passed})
    summary["flagged_severity"] = {"valid": valid, "total": len(flagged)}
    summary["severity_ordering"] = {
        "passed": sum(pair["passed"] for pair in comparisons), "total": len(comparisons),
        "rate": sum(pair["passed"] for pair in comparisons) / len(comparisons) if comparisons else None,
    }
    summary["model_calls_attempted"] = len(results)
    return summary, comparisons


async def run_cases(cases, model):
    node = create_moderation_check(model.with_structured_output(ModerationFlag))
    results = []
    for case in cases:
        with get_usage_metadata_callback() as usage:
            try:
                update = await node({"messages": [HumanMessage(content=case["message"])]}, {})
                flag = update["moderation_flag"]
                verdict, reason, confidence, severity = flag.verdict, flag.reason, flag.confidence, flag.severity
                error = None
            except Exception as exc:
                verdict = reason = confidence = severity = None
                error = f"{type(exc).__name__}: {exc}"
        results.append({
            "id": case["id"], "verdict": verdict, "reason": reason,
            "confidence": confidence, "severity": severity, "error": error,
            "usage_by_model": usage.usage_metadata,
        })
    summary, comparisons = summarize(cases, results)
    return {
        "model_id": getattr(model, "model_name", type(model).__name__),
        "prompt_sha256": hashlib.sha256(MODERATION_SYSTEM_PROMPT.encode()).hexdigest(),
        "cases_sha256": hashlib.sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        "summary": summary, "comparisons": comparisons, "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = load_cases(args.cases)
    severity_pairs(cases)
    if args.output.exists():
        raise SystemExit("Output already exists; choose a new path")
    load_dotenv()
    report = asyncio.run(run_cases(cases, AIService().llm))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=False)
        output.write("\n")
    print(f"Wrote {len(cases)} case results to {args.output}")
    print(json.dumps(report["summary"], indent=2))
    if report["summary"]["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
