# Implementation Plan: Proportional User Timeouts

**Branch**: `007-proportional-user-timeouts` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

## Summary

Extend the existing moderation agent with a timeout tool and assess its choices using the existing Spec 006 evaluation. Keep implementation steps small and review each before continuing.

## Technical Context

Python 3.12, py-cord, LangChain and existing LangGraph workflow; no new dependencies or storage. Use pytest only for the new timeout tool and extend the current model-backed evaluation with simulated Discord actions. Model calls may increase evaluation cost.

## Constitution Check

Before and after design: PASS. Scoped autonomous moderation, synthetic evaluation, no new storage, existing secret configuration, and a small implementation with targeted tests. The timeout integration changes external behavior; a live smoke test is optional under Principle VI and outside the requested test scope. Feature remains on its own branch and requires specification and plan review before implementation.

## Project Structure

- `src/agentic_discord_moderation_bot/utils/moderation_tools.py`, `moderation_agent.py`, and `model.py`: tool, agent behavior, outcome.
- `tests/unit/test_moderation_tools.py`: focused timeout tool tests.
- `evals/moderation_006.json` and `scripts/eval_moderation_006.py`: extend existing cases and runner.
- [research.md](research.md), [data-model.md](data-model.md), [quickstart.md](quickstart.md): concise design and validation details. No new external interface contract is needed.

## Implementation Steps

1. **Timeout tool and outcome:** Add a current-author-only timeout tool accepting agent-generated minutes and reason. Validate the flagged verdict, severity, allowed durations and reason; call `message.author.timeout_for(timedelta(minutes=minutes), reason=reason)`. Record success, failure, or an unknown in-flight result without duplicate attempts. Add focused unit tests for this tool, including invalid inputs and Discord errors. Review.
2. **Agent response:** Register the tool and update the agent instructions to choose whether to timeout based on severity and select 1, 5, or 10 minutes with a reason. Preserve deletion fallback and the existing independent DM; ensure a failed action does not block the others and report timeout outcomes. Review.
3. **Existing evaluation:** Adjust and add low-, high-, and clean-severity cases in `evals/moderation_006.json`, including at least 20 higher-severity examples and representative action failures. Extend its existing runner to execute the response with simulated message/member methods and record warning, deletion, timeout duration, reason, errors, and severity ordering. Check expected timeout presence and valid durations, compare clearly ordered pairs, and review reasons and warnings. Preserve verdict and severity results. Run the extended evaluation and review the report; do not create a new suite. Review.
