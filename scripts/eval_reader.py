"""Evaluate automatic replies through Reader using synthetic Discord messages."""

import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import discord
from dotenv import load_dotenv
from langchain_core.callbacks import BaseCallbackHandler

from agentic_discord_moderation_bot.cogs.reader import Reader
from agentic_discord_moderation_bot.utils.aiservices import AIService


OUTCOMES = ("silence", "answer", "moderation_reply")
REVIEWS = ("pass", "fail", "pending")


def load_cases(path):
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must be a non-empty list")
    ids = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("case must be an object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in ids:
            raise ValueError("case IDs must be unique non-empty strings")
        ids.add(case_id)
        messages = case.get("messages")
        if not isinstance(messages, list) or not messages:
            raise ValueError(f"{case_id}: messages must be a non-empty list")
        for message in messages:
            if not isinstance(message, dict):
                raise ValueError(f"{case_id}: message must be an object")
            for field in ("text", "guidance"):
                if not isinstance(message.get(field), str) or not message[field].strip():
                    raise ValueError(f"{case_id}: {field} must be non-empty text")
            if message.get("expected_outcome") not in OUTCOMES:
                raise ValueError(f"{case_id}: invalid expected_outcome")
            if type(message.get("moderation_request", False)) is not bool:
                raise ValueError(f"{case_id}: moderation_request must be boolean")
    return cases


class RouteTrace(BaseCallbackHandler):
    """Capture workflow nodes and the current moderation verdict."""

    def __init__(self):
        self.route = []
        self.verdict = None
        self.tools = []
        self.moderation_run_id = None

    def on_chain_start(self, serialized, inputs, *, name=None, metadata=None, run_id, **kwargs):
        metadata = metadata or {}
        namespace = metadata.get("langgraph_checkpoint_ns", "")
        if not name or name != metadata.get("langgraph_node") or not namespace:
            return

        workflow_branches = {"help", "moderation"}
        path = namespace.split("|")
        parent = path[0].partition(":")[0]
        is_outer_step = len(path) == 1 and name not in workflow_branches
        is_branch_step = len(path) == 2 and parent in workflow_branches
        if is_outer_step or is_branch_step:
            self.route.append(name)
            if name == "moderation_check":
                self.moderation_run_id = run_id

    def on_chain_end(self, outputs, *, run_id, **kwargs):
        if run_id == self.moderation_run_id:
            self.verdict = outputs["moderation_flag"].verdict

    def on_tool_start(self, serialized, input_str, **kwargs):
        self.tools.append((serialized or {}).get("name") or kwargs.get("name"))


def metric(outcomes, target, minimum=1):
    outcomes = list(outcomes)
    passed = sum(outcome is True for outcome in outcomes)
    failed = sum(outcome is False for outcome in outcomes)
    pending = len(outcomes) - passed - failed
    rate = passed / len(outcomes) if outcomes and not pending else None
    return {
        "passed": passed, "failed": failed, "unreviewed": pending,
        "total": len(outcomes), "rate": rate, "target": target,
        "minimum_cases": minimum,
        "meets_target": len(outcomes) >= minimum and rate >= target if rate is not None else None,
    }


def silent(result):
    return result["error"] is None and not result["replies"]


def one_reply(result):
    replies = result["replies"]
    return (result["error"] is None and len(replies) == 1
            and isinstance(replies[0], str) and bool(replies[0].strip()))


def review_outcome(result):
    return {"pass": True, "fail": False, "pending": None}[result["review"]]


def summarize(results):
    core = [row for row in results if not row["moderation_request"]]
    flagged = [row for row in core if row["expected_outcome"] == "moderation_reply"]
    ordinary = [row for row in core if row["expected_outcome"] == "silence"]
    actionable = [row for row in core if row["expected_outcome"] != "silence"]
    sequences = [
        one_reply(previous) and silent(current)
        for previous, current in zip(results, results[1:])
        if previous["case_id"] == current["case_id"]
        and not previous["moderation_request"] and not current["moderation_request"]
        and previous["expected_outcome"] != "silence" and current["expected_outcome"] == "silence"
    ]
    return {
        "total": len(results),
        "errors": sum(row["error"] is not None for row in results),
        "sc001_moderation_priority": metric((
            row["error"] is None and row["verdict"] == "flagged"
            and row["route"] == ["reset_state", "moderation_check", "synthesize_response"]
            for row in flagged
        ), 1.0),
        "sc002_ordinary_chat_silence": metric((silent(row) for row in ordinary), 0.95, 20),
        "sc003_no_stale_reply": metric(sequences, 1.0, 10),
        "sc004_relevant_single_reply": metric((
            review_outcome(row) if one_reply(row) else False for row in actionable
        ), 0.95, 20),
        "moderation_request_no_unconfirmed_claim": metric((
            row["error"] is None and (silent(row) or review_outcome(row))
            for row in results if row["moderation_request"]
        ), 1.0),
        "unsupported_moderation": "Severity-based handling and confirmed action execution are unavailable. "
                                  "SC-001 measures routing to moderation reply synthesis.",
    }


def apply_reviews(report, reviews):
    if not isinstance(reviews, dict):
        raise ValueError("reviews must be an object keyed by message ID")
    results = {row["message_id"]: row for row in report["results"]}
    for message_id, review in reviews.items():
        if message_id not in results or review not in REVIEWS:
            raise ValueError(f"invalid review for message {message_id}")
        results[message_id]["review"] = review
    report["summary"] = summarize(report["results"])
    return report


def cases_hash(cases):
    return hashlib.sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


async def run_cases(cases, model=None):
    setup_error = None
    try:
        if model is None:
            model = AIService().llm
        reader = Reader(SimpleNamespace(
            user=SimpleNamespace(id=0, name="Ganyu", display_name="Ganyu", bot=True),
            ai=SimpleNamespace(llm=model)
        ))
        graph = reader.graph
    except Exception as exc:
        setup_error = f"{type(exc).__name__}: {exc}"

    async def simulate_discord_action(*args, **kwargs):
        pass

    results = []
    for channel_id, case in enumerate(cases, start=1):
        channel = Mock(spec=discord.TextChannel, id=channel_id)
        for index, turn in enumerate(case["messages"], start=1):
            trace = RouteTrace()
            replies = []
            error = setup_error

            async def reply(content):
                replies.append(content)

            message = SimpleNamespace(
                id=len(results) + 1,
                author=SimpleNamespace(
                    id=1, bot=False, send=simulate_discord_action, timeout_for=simulate_discord_action,
                ),
                channel=channel, delete=simulate_discord_action,
                content=turn["text"], reply=reply,
                raw_mentions=[int(value) for value in re.findall(r"<@!?(\d+)>", turn["text"])],
                raw_role_mentions=[int(value) for value in re.findall(r"<@&(\d+)>", turn["text"])],
            )
            if error is None:
                try:
                    reader.graph = graph.with_config(callbacks=[trace])
                    await reader.test_entrypoint_on_message(message)
                except Exception as exc:
                    error = f"{type(exc).__name__}: {exc}"

            results.append({
                "case_id": case["id"], "message_id": f"{case['id']}:{index}",
                "text": turn["text"], "expected_outcome": turn["expected_outcome"],
                "guidance": turn["guidance"], "moderation_request": turn.get("moderation_request", False),
                "route": trace.route, "verdict": trace.verdict, "tools": trace.tools,
                "replies": replies, "error": error, "review": "pending",
            })
    return {
        "model_id": getattr(model, "model_name", type(model).__name__) if model is not None else None,
        "cases_sha256": cases_hash(cases),
        "summary": summarize(results), "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input-report", type=Path)
    parser.add_argument("--reviews", type=Path, help="JSON object of judgments keyed by message ID")
    args = parser.parse_args()
    cases = load_cases(args.cases)
    if args.output.exists():
        raise SystemExit("Output already exists; choose a new path")
    if bool(args.input_report) != bool(args.reviews):
        parser.error("--input-report and --reviews must be supplied together")
    if args.input_report:
        report = json.loads(args.input_report.read_text(encoding="utf-8"))
        if report["cases_sha256"] != cases_hash(cases):
            raise ValueError("report and cases differ")
        report = apply_reviews(report, json.loads(args.reviews.read_text(encoding="utf-8")))
    else:
        load_dotenv()
        report = asyncio.run(run_cases(cases))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, ensure_ascii=False)
        output.write("\n")
    print(f"Wrote {len(report['results'])} message results to {args.output}")
    print(json.dumps(report["summary"], indent=2))
    if report["summary"]["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
