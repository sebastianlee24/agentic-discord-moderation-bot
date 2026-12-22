# Implementation Plan: Moderation Response

**Branch**: `006-moderation-response` | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md)
**Status**: Draft for review

## Summary

Add severity to the existing moderation model call. Route flagged messages to a ReAct moderation agent in the graph; its first punishment tool deletes the current message. Independently send the author a direct-message warning. The reader receives the resulting statuses and continues to handle ordinary public replies. [Research](research.md) compares the alternatives.

## Technical Context

- Python 3.12; existing LangGraph, py-cord, Pydantic, pytest and in-memory graph checkpointer. No new dependencies or persistent storage.
- Priority: minimize elapsed time to deletion, then model calls and tokens; retain the spec's verdict and severity quality goals. Measure before claiming an improvement.
- `ModerationFlag` validates the verdict and severity together. A flagged verdict requires both a reason and valid severity.
- DMs may be blocked and persist outside the bot. No public fallback. Model outage or an invalid verdict remains a failed assessment, not a clean or flagged result.

## Constitution Check

- **Autonomous moderation**: act only on a valid flagged verdict; expose actual outcomes.
- **Measurable AI**: compare verdict accuracy and severity ordering using reviewed examples; measure timings and usage where available.
- **Privacy**: message and assessment support moderation; no new persistent storage. The existing checkpoint stores conversation state; the DM is retained by Discord according to its behavior.
- **Simplicity and cost**: reuse the existing verdict call and LangChain agent support. The requested ReAct agent adds model calls and latency; bound its execution and measure both. No new dependency or history store.
- **Review**: spec and plan are drafts for human review before implementation.

## Proposed Flow

1. Request severity in the existing moderation call, distinct from confidence. A flagged verdict requires a nonblank reason and valid severity; an invalid verdict does not enter moderation.
2. Route a valid flagged verdict to a dedicated ReAct moderation-agent node with the current message, reason, and severity. Its instructions require deletion for every flagged message in this feature; no other punishment tools or severity thresholds exist yet. Bound agent iterations and elapsed time, and isolate its scratch messages from shared conversation history.
3. Implement an async deletion tool in a dedicated moderation tools module. Bind it to the actual current Discord message through trusted runtime context (`message_ctx`), not a model-supplied message ID or user-supplied target. The tool verifies the valid flagged verdict and attempts `message.delete()` once, returning deleted, already absent, or failed. Record actual tool results separately from the agent's text; do not claim success based on the model response.
4. A graph-level wrapper runs the agent and a brief DM built from the verdict reason independently, preferably concurrently. Capture both outcomes even when either fails. If the agent ends, errors, or times out **before invoking** deletion, attempt the same tool once as a deterministic fallback and record the agent failure. If invocation started but its outcome is unknown, report it as unknown; do not blindly retry.
5. Return per-action statuses to the reader for operational reporting, with no public warning. Do not pass the flagged path through `synthesize_response`, which mixes conversation history into a public response. Reset per-message fields on every invocation. Clean paths retain existing behavior. Future punishment tools can be added to the agent with explicit rules, permissions and outcome handling; history requires a separate data design.

## Project Structure

- `src/agentic_discord_moderation_bot/utils/moderation.py`, `model.py`, `state.py`, `graph.py`: verdict, severity, flagged agent route and per-message reset.
- A dedicated module under `utils/`: ReAct agent setup and the current-message deletion tool, with trusted runtime context.
- `src/agentic_discord_moderation_bot/cogs/reader.py`: pass existing Discord context, report results, and retain ordinary public replies.
- `tests/unit/` and `tests/integration/`: output, reader, and compiled-graph tests. Extend the existing synthetic evaluation approach for verdict and severity.

## Reviewable Implementation Steps

1. Review spec, proposed output contract, and architecture; agree on changes to the existing verdict contract before coding.
2. Implement and review verdict severity validation and prompting, including malformed severity and provider-response failures.
3. Implement and review the scoped deletion tool and its actual outcome reporting.
4. Implement and review the ReAct agent, flagged routing, bounded execution, fallback and per-message reset; check clean paths and flagged questions.
5. Implement and review independent DM delivery and outcome reporting.
6. Run targeted offline tests and reviewed synthetic evaluations, including agent tool choice and failure cases. Compare model calls, tokens, and elapsed time to a recorded baseline, including time from message receipt to confirmed deletion; record p50/p95, sample size, failures and environment. If suitable credentials and permissions exist, perform a controlled live Discord smoke test.

## Post-design Constitution Check

Pass for the proposed design, subject to human review and the evaluation targets; no performance or accuracy improvement has yet been measured.
