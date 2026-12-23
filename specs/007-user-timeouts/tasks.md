# Tasks: Proportional User Timeouts

**Input**: [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md)

## Phase 1: Setup

Existing project and environment; no setup tasks.

## Phase 2: Foundational

Existing moderation workflow provides the foundation; no separate prerequisite tasks.

## Phase 3: User Story 1 — Higher-severity response (P1)

**Goal**: Delete and privately warn as before, and timeout the current author when the offense warrants it.

**Independent validation**: Unit-test the timeout tool, then use higher-severity cases in the existing evaluation to inspect all three actions, duration, reason, and failure handling.

- [x] T001 [P] [US1] Add focused timeout-tool unit tests in `tests/unit/test_moderation_tools.py` for current-author targeting, valid and invalid inputs, failed Discord calls, and cancellation without duplicate attempts; confirm they fail before implementation.
- [ ] T002 [US1] Extend `src/agentic_discord_moderation_bot/utils/model.py` with timeout state as specified by [data-model.md](data-model.md) `ModerationOutcome.timeout state`, retaining existing outcomes and distinguishing unselected, unknown, success, and failure.
- [ ] T003 [US1] Implement the timeout tool in `src/agentic_discord_moderation_bot/utils/moderation_tools.py`, using [data-model.md](data-model.md) `ModerationFlag.verdict`, `ModerationFlag.severity`, `Timeout request.minutes`, `Timeout request.reason`, and `Timeout request.target`: validate before calling the current author's `timeout_for` with a minute-based `timedelta`; record failures and avoid duplicate in-flight attempts. Run the timeout unit tests from T001.

**Review checkpoint**: Review the tool and its unit tests before agent integration.

- [ ] T004 [US1] Register the tool and update `src/agentic_discord_moderation_bot/utils/moderation_agent.py` to select higher-severity timeouts and generate duration and reason, preserving deletion fallback and independent private warnings even when actions fail.

**Review checkpoint**: Review the agent response before evaluation changes.

## Phase 4: User Story 2 — Lower-severity handling (P2)

**Goal**: Preserve deletion and private warnings without a timeout for less serious offenses; clean or invalid verdicts receive no action.

**Independent validation**: Run low-severity and clean cases through the existing evaluation and inspect the simulated actions.

- [ ] T005 [P] [US2] Adjust and add low-severity, higher-severity, and clean examples in `evals/moderation_006.json`, including at least 20 higher-severity examples, expected timeout presence, and clear severity comparison pairs; follow [data-model.md](data-model.md) `Evaluation case/result.expected timeout presence` and `Evaluation case/result.severity comparisons`.

## Phase 5: Cross-Cutting Evaluation

- [ ] T006 Extend `scripts/eval_moderation_006.py` to run the existing moderation response with simulated message and member actions, including representative individual action failures; capture deletion, private warning, timeout presence, duration, reason, and errors, while preserving verdict and severity results. Compare expected action presence, allowed durations, and higher-severity pair ordering; do not create a new evaluation suite.
- [ ] T007 Run the extended evaluation using `specs/007-user-timeouts/quickstart.md` and review the resulting `evals/results/` report for both stories, action failures, warning and reason quality, and the success criteria in `specs/007-user-timeouts/spec.md`; record outcomes and any limitations for review.

## Dependencies & Execution Order

T001–T003 deliver the tool; T004 integrates it; T005 and T006 extend the existing evaluation; T007 validates both stories. US2 preserves behavior alongside the US1 agent integration, so its evaluation depends on T004. Review at both checkpoints and after T007.

**Parallel opportunities**: T001 and T002 touch separate files and can proceed in parallel. T005 can be prepared independently of T001–T004; T006 follows T004 and T005 so it can use the final action and case formats. No parallel implementation is required.

## Implementation Strategy

Start with US1 as the MVP, including the tool and agent integration, then verify US1 and the preserved US2 behavior together through the extended evaluation. Unit tests are limited to the new timeout tool.
