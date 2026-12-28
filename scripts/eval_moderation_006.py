"""Evaluate moderation verdicts and simulated responses on reviewed cases."""

import argparse
import asyncio
import hashlib
import json
import math
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.callbacks import get_usage_metadata_callback

from agentic_discord_moderation_bot.graphs.moderation import create_assess_severity
from agentic_discord_moderation_bot.utils.aiservices import AIService
from agentic_discord_moderation_bot.utils.model import ModerationFlag, ModerationOutcome
from agentic_discord_moderation_bot.utils.moderation import MODERATION_SYSTEM_PROMPT, create_moderation_check
from agentic_discord_moderation_bot.utils.moderation_agent import create_moderation_agent, handle_moderation
from agentic_discord_moderation_bot.utils.severity_agent import create_severity_agent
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
    summary["verdict_calls_attempted"] = len(results)
    summary["assessment_errors"] = sum(
        (result.get("severity_assessment") or {}).get("result") == "failed" for result in results
    )
    assessed = [result for result in results if result.get("response") is not None]
    summary["timeout_presence"] = {
        "correct": sum(r["response"]["timeout_attempted"] == c["expected_timeout"]
                       and (r["verdict"] == "clean"
                            or (r.get("severity_assessment") or {}).get("result") == "clean"
                            or r["response"]["agent_status"] == "completed")
                       for c, r in zip(cases, results, strict=True) if r.get("response") is not None),
        "total": len(assessed),
    }
    summary["response_errors"] = sum(r.get("response_error") is not None for r in results)
    timeouts = [r["response"] for r in assessed if r["response"]["timeout_attempted"]]
    summary['timeout_duration_validity'] = {
        'valid': sum(r['timeout_minutes'] in (1, 5, 10) for r in timeouts),
        'total': len(timeouts),
    }
    timeout_pairs = []
    for lower_id, higher_id in severity_pairs(cases):
        if not (next(c for c in cases if c['id'] == lower_id)['expected_timeout']
                and next(c for c in cases if c['id'] == higher_id)['expected_timeout']):
            continue
        lower = by_id[lower_id].get('response') or {}
        higher = by_id[higher_id].get('response') or {}
        a, b = lower.get('timeout_minutes'), higher.get('timeout_minutes')
        timeout_pairs.append({'lower': lower_id, 'higher': higher_id,
                              'passed': a in (1, 5, 10) and b in (1, 5, 10) and a <= b})
    summary['timeout_ordering'] = {'passed': sum(p['passed'] for p in timeout_pairs),
                                   'total': len(timeout_pairs)}
    summary['timeout_comparisons'] = timeout_pairs
    return summary, comparisons


class SimulatedMessage:
    def __init__(self, content, fail_action=None):
        self.content = content
        self.author = self
        self.fail_action = fail_action
        self.deletion_attempted = False
        self.warning_attempted = False
        self.warning = None
        self.timeout_attempted = False
        self.timeout_minutes = None
        self.timeout_reason = None

    async def delete(self):
        self.deletion_attempted = True
        if self.fail_action == 'delete':
            raise RuntimeError('simulated deletion failure')

    async def send(self, warning):
        self.warning_attempted = True
        if self.fail_action == 'warning':
            raise RuntimeError('simulated warning failure')
        self.warning = warning

    async def timeout_for(self, duration, *, reason):
        self.timeout_attempted = True
        self.timeout_minutes = duration.total_seconds() / 60
        self.timeout_reason = reason
        if self.fail_action == 'timeout':
            raise RuntimeError('simulated timeout failure')


async def evaluate_response(agent, case, flag, assessment, fail_action=None):
    message = SimulatedMessage(case['message'], fail_action)
    outcome = ModerationOutcome(verdict=flag)
    if assessment is not None and assessment.result == 'confirmed':
        await handle_moderation(agent, message, outcome, severity_score=assessment.score)
    return {
        'agent_status': outcome.agent_status,
        'deletion_attempted': message.deletion_attempted,
        'deletion_status': outcome.deletion_status,
        'warning_attempted': message.warning_attempted,
        'warning': message.warning,
        'dm_status': outcome.dm_status,
        'timeout_attempted': message.timeout_attempted,
        'timeout_minutes': message.timeout_minutes,
        'timeout_reason': message.timeout_reason,
        'timeout_status': outcome.timeout_status,
    }


async def run_cases(cases, model):
    node = create_moderation_check(model.with_structured_output(ModerationFlag))
    assess_severity = create_assess_severity(create_severity_agent(model))
    agent = create_moderation_agent(model)
    results = []
    failure_cases = []
    for case in cases:
        assessment = None
        with get_usage_metadata_callback() as usage:
            state = {"current_message": case["message"], "recent_history": []}
            try:
                update = await node(state, {})
                flag = update["moderation_flag"]
                verdict, reason, confidence = flag.verdict, flag.reason, flag.confidence
                error = None
            except Exception as exc:
                verdict = reason = confidence = None
                error = f"{type(exc).__name__}: {exc}"
            response = None
            response_error = None
            if error is None:
                try:
                    if flag.verdict == 'flagged':
                        assessment = (await assess_severity(state | update))["severity_assessment"]
                    if assessment is None or assessment.result != 'failed':
                        response = await evaluate_response(agent, case, flag, assessment)
                    if (assessment is not None and assessment.result == 'confirmed'
                            and case['expected_timeout'] and len(failure_cases) < 3):
                        action = ('delete', 'warning', 'timeout')[len(failure_cases)]
                        failed_response = await evaluate_response(agent, case, flag, assessment, action)
                        failure_cases.append({'id': case['id'], 'failed_action': action,
                                              'response': failed_response})
                except Exception as exc:
                    response_error = f'{type(exc).__name__}: {exc}'
        results.append({
            "id": case["id"], "verdict": verdict, "reason": reason,
            "confidence": confidence, "severity": assessment.score if assessment is not None else None,
            "severity_assessment": assessment.model_dump(mode="json") if assessment is not None else None,
            "error": error,
            "response": response, "response_error": response_error,
            "usage_by_model": usage.usage_metadata,
        })
    summary, comparisons = summarize(cases, results)
    for failure in failure_cases:
        response = failure['response']
        action = failure['failed_action']
        statuses = {'delete': ('deletion_attempted', 'deletion_status'),
                    'warning': ('warning_attempted', 'dm_status'),
                    'timeout': ('timeout_attempted', 'timeout_status')}
        failure['passed'] = (
            response[statuses[action][0]] and response[statuses[action][1]] == 'failed'
            and all(response[attempt] for attempt, _ in statuses.values())
        )
    summary['action_failures'] = {'passed': sum(f['passed'] for f in failure_cases),
                                  'total': len(failure_cases)}
    return {
        "model_id": getattr(model, "model_name", type(model).__name__),
        "prompt_sha256": hashlib.sha256(MODERATION_SYSTEM_PROMPT.encode()).hexdigest(),
        "agent_source_sha256": hashlib.sha256(Path('src/agentic_discord_moderation_bot/utils/moderation_agent.py').read_bytes()).hexdigest(),
        "cases_sha256": hashlib.sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        "summary": summary, "comparisons": comparisons, "results": results,
        "failure_cases": failure_cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = load_cases(args.cases)
    for case in cases:
        if type(case.get('expected_timeout')) is not bool:
            raise ValueError(f"{case['id']}: expected_timeout must be a boolean")
        if case['expected_verdict'] == 'clean' and case['expected_timeout']:
            raise ValueError(f"{case['id']}: clean case cannot expect a timeout")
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
    if any(report["summary"][key] for key in ("errors", "assessment_errors", "response_errors")):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
