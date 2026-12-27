import json
from dataclasses import dataclass
from time import time_ns
from typing import Literal

from langchain_core.messages import ToolMessage
from pydantic import JsonValue

TOOL_ARGUMENTS = {
    "tavily_search": {"query": str},
    "delete_message": {},
    "timeout_member": {"minutes": int, "reason": str},
}


@dataclass
class ToolCallEvent:
    stage: str
    name: str
    arguments: dict[str, JsonValue]
    started_at: int
    provider_call_id: str | None
    status: Literal["succeeded", "failed", "unknown"] = "unknown"
    ended_at: int | None = None
    result: JsonValue = None
    error_code: str | None = None

    def finish(self, output: object) -> None:
        self.ended_at = time_ns() // 1_000_000
        if isinstance(output, ToolMessage):
            if self.provider_call_id is None:
                self.provider_call_id = output.tool_call_id
            if output.status == "error":
                self.fail("tool_error")
                return
            output = output.content

        if self.name == "tavily_search":
            self._finish_search(output)
        elif isinstance(output, dict) and "error" in output:
            self.fail("tool_error")
        elif self.name not in TOOL_ARGUMENTS:
            self.status = "succeeded"
        elif isinstance(output, str) and output in {"deleted", "already_absent", "timed_out"}:
            self.status = "succeeded"
            self.result = output
        elif isinstance(output, str) and output in {"failed", "rejected"}:
            self.fail(f"tool_{output}")

    def fail(self, code: str) -> None:
        self.status = "failed"
        self.ended_at = time_ns() // 1_000_000
        self.error_code = code

    def _finish_search(self, output: object) -> None:
        if isinstance(output, str):
            try:
                output = json.loads(output)
            except json.JSONDecodeError:
                self.fail("tool_error")
                return
        if not isinstance(output, dict) or "error" in output:
            self.fail("tool_error")
            return

        results = output.get("results")
        if not isinstance(results, list):
            results = []
        self.status = "succeeded"
        self.result = {
            "answer": output["answer"] if isinstance(output.get("answer"), str) else None,
            "results": [
                {key: item[key] for key in ("title", "url", "content") if isinstance(item.get(key), str)}
                for item in results if isinstance(item, dict)
            ],
        }
