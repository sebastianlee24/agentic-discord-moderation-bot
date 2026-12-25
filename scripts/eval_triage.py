"""Run the opt-in triage evaluation with synthetic identity and mention context."""

import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any, NotRequired, TypedDict

from langchain_core.callbacks import get_usage_metadata_callback
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime

from agentic_discord_moderation_bot.utils.aiservices import AIService
from agentic_discord_moderation_bot.utils.model import TriageDecision
from agentic_discord_moderation_bot.utils.state import ReaderContext
from agentic_discord_moderation_bot.utils.triage import create_triage


PATHS = {"question", "moderation_command", "none"}
DEFAULT_IDENTITY = {"id": None, "name": "Ganyu", "display_name": "Ganyu"}


def load_cases(path: Path) -> list[dict[str, Any]]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must be a non-empty JSON array")
    seen = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each case must be a JSON object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in seen:
            raise ValueError("case IDs must be unique non-empty strings")
        seen.add(case_id)
        if not isinstance(case.get("message"), str) or not case["message"].strip():
            raise ValueError(f"case {case_id}: message must be non-empty text")
        if case.get("expected_path") not in PATHS:
            raise ValueError(f"case {case_id}: invalid expected_path")
        identity = case.get("bot_identity", DEFAULT_IDENTITY)
        if (not isinstance(identity, dict) or set(identity) != {"id", "name", "display_name"}
                or (identity["id"] is not None and type(identity["id"]) is not int)
                or any(identity[field] is not None and not isinstance(identity[field], str)
                       for field in ("name", "display_name"))):
            raise ValueError(f"case {case_id}: invalid bot_identity")
        sequence_id = case.get("sequence_id")
        if sequence_id is not None and (not isinstance(sequence_id, str) or not sequence_id.strip()):
            raise ValueError(f"case {case_id}: invalid sequence_id")
        tags = case.get("tags")
        if not isinstance(tags, list) or not tags or any(
            not isinstance(tag, str) or not tag.strip() for tag in tags
        ):
            raise ValueError(f"case {case_id}: tags must be non-empty strings")
    return cases


def summarize_results(cases: list[dict[str, Any]], results: list[dict[str, Any]]) -> dict:
    if [case["id"] for case in cases] != [result["id"] for result in results]:
        raise ValueError("case IDs must match result IDs in order")
    correct = errors = chat_count = chat_silent = 0
    mention_count = mention_correct = 0
    for case, result in zip(cases, results, strict=True):
        failed = result["error"] is not None or result["path"] not in PATHS
        errors += failed
        correct += not failed and result["path"] == case["expected_path"]
        if "mention" in case["tags"]:
            mention_count += 1
            mention_correct += not failed and result["path"] == case["expected_path"]
        if "ordinary_chat" in case["tags"]:
            chat_count += 1
            chat_silent += not failed and result["effective_path"] == "none"
    return {
        "total": len(cases),
        "correct": correct,
        "accuracy": correct / len(cases) if cases else None,
        "errors": errors,
        "ordinary_chat_count": chat_count,
        "ordinary_chat_no_action_rate": chat_silent / chat_count if chat_count else None,
        "mention_count": mention_count,
        "mention_correct": mention_correct,
        "mention_accuracy": mention_correct / mention_count if mention_count else None,
    }


class PromptCapture:
    def __init__(self, model):
        self.model = model
        self.prompt = None

    async def ainvoke(self, messages):
        self.prompt = messages[0].content
        return await self.model.ainvoke(messages)


class TriageSequenceState(TypedDict):
    current_message: str
    triage_result: NotRequired[TriageDecision]


async def run_cases(cases: list[dict[str, Any]]) -> dict:
    llm = AIService().llm
    model = PromptCapture(llm.with_structured_output(TriageDecision))
    node = create_triage(model)
    builder = StateGraph(TriageSequenceState, context_schema=ReaderContext)
    builder.add_node("triage", node)
    builder.add_edge(START, "triage")
    builder.add_edge("triage", END)
    serializer = JsonPlusSerializer(allowed_msgpack_modules=[
        ("agentic_discord_moderation_bot.utils.model", "TriageDecision"),
    ])
    sequence_graph = builder.compile(checkpointer=MemorySaver(serde=serializer))
    results = []
    for case in cases:
        model.prompt = None
        with get_usage_metadata_callback() as usage:
            try:
                message = case["message"]
                context = ReaderContext(
                    message=SimpleNamespace(
                        raw_mentions=[int(value) for value in re.findall(r"<@!?(\d+)>", message)],
                        raw_role_mentions=[int(value) for value in re.findall(r"<@&(\d+)>", message)],
                    ),
                    bot_user=SimpleNamespace(**case.get("bot_identity", DEFAULT_IDENTITY)),
                )
                state = {"current_message": message}
                if "sequence_id" in case:
                    config = {"configurable": {"thread_id": case["sequence_id"]}}
                    update = await sequence_graph.ainvoke(state, config, context=context)
                else:
                    update = await node(state, Runtime(context=context))
                decision = update["triage_result"]
                path, confidence = decision.path, decision.confidence
                # Mirrors the help graph's gate; compiled-graph tests check routing separately.
                effective_path = path if path != "none" and confidence >= 0.75 else "none"
                error = None
            except Exception as exc:
                path = confidence = effective_path = None
                error = f"{type(exc).__name__}: {exc}"
        results.append({
            "id": case["id"], "expected_path": case["expected_path"], "tags": case["tags"],
            "path": path, "confidence": confidence, "effective_path": effective_path,
            "error": error, "usage_by_model": usage.usage_metadata,
            "prompt_sha256": hashlib.sha256(model.prompt.encode()).hexdigest() if model.prompt else None,
        })
    return {
        "model_id": llm.model_name,
        "prompt_sha256": hashlib.sha256(model.prompt.encode()).hexdigest() if model.prompt else None,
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
