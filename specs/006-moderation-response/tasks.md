---
description: "Implementation tasks for moderation response"
---

# Tasks: Moderation Response

**Input**: [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [contract](contracts/discord-moderation.md), [research.md](research.md), and [quickstart.md](quickstart.md).

**Organization**: Complete small steps in order and pause for human review after each implementation group. Existing project infrastructure and dependencies are reused.

## Phase 1: Setup

- [ ] T001 Confirm the existing environment and capture the current verdict evaluation and timing baseline described in `specs/006-moderation-response/quickstart.md`; record available model, prompt, calls, tokens, sample sizes, errors, and timings without claiming missing historical metrics.

## Phase 2: Foundational

- [ ] T002 Define per-message moderation outcome and reset behavior in `src/agentic_discord_moderation_bot/utils/model.py` and `src/agentic_discord_moderation_bot/utils/state.py`, including [data-model.md](data-model.md) `Moderation outcome` and `Execution results` and their deletion and DM status fields; keep agent messages out of shared conversation history.

## Phase 3: User Story 1 — Remove violations and warn privately (P1)

**Goal**: For each valid flagged verdict, attempt deletion through a ReAct agent and privately warn the author, reporting actual outcomes.

**Independent test**: With fake model and Discord objects, process flagged, clean, and flagged-question messages; verify only flagged messages trigger deletion and a private DM, with no public warning, and failures remain independent.

### Tests

- [ ] T003 [P] [US1] Add focused deletion-tool tests in `tests/unit/test_moderation_tools.py` for trusted current-message targeting, flagged-verdict gating, deleted/already absent/failed results, and invocation tracking.
- [ ] T004 [P] [US1] Add graph and reader tests in `tests/integration/test_reader_graph.py` and `tests/unit/test_reader.py` for flagged/clean routing, private DM, no public warning, independent failures, per-message reset, bounded agent execution, fallback before invocation, and unknown in-flight deletion without duplicate attempts.

### Implementation

- [ ] T005 [US1] Implement the async current-message deletion tool in `src/agentic_discord_moderation_bot/utils/moderation_tools.py`; use trusted runtime message context and the [data-model.md](data-model.md) `Execution results.deletion` states, never a model-selected target.
- [ ] T006 [US1] Implement the bounded ReAct moderation agent and its isolated scratch state in `src/agentic_discord_moderation_bot/utils/moderation_agent.py`; supply the verdict and available severity, instruct it to invoke deletion for each flagged message, and expose confirmed tool outcomes rather than agent claims.
- [ ] T007 [US1] Implement the independent agent/DM wrapper and deletion fallback in `src/agentic_discord_moderation_bot/utils/moderation_agent.py`; on agent termination before tool invocation invoke it once, and report unknown without retry if an in-flight outcome cannot be confirmed. Apply [data-model.md](data-model.md) `Execution results.DM` and `Execution results.deletion`.
- [ ] T008 [US1] Wire flagged verdicts to the moderation agent and clean verdicts to the existing path in `src/agentic_discord_moderation_bot/utils/graph.py`; clear per-message outcomes and ensure flagged questions and agent scratch messages do not reach public synthesis.
- [ ] T009 [US1] Update `src/agentic_discord_moderation_bot/cogs/reader.py` to expose action and agent failures for operational handling while preserving ordinary public replies and never posting a public moderation warning.
- [ ] T010 [US1] Run the focused fake-based checks in `tests/unit/test_moderation_tools.py`, `tests/unit/test_reader.py`, and `tests/integration/test_reader_graph.py`; review the removal/DM behavior before proceeding.

## Phase 4: User Story 2 — Rate severity (P2)

**Goal**: Assess and expose offense severity without allowing a bad score to suppress an otherwise valid verdict or its actions.

**Independent test**: Supply representative structured outputs and verify valid severity, invalid or missing severity, and unparseable responses; review relative severity ordering on synthetic examples.

### Tests

- [ ] T011 [P] [US2] Extend `tests/unit/test_moderation_flag.py` and `tests/unit/test_moderation_node.py` to exercise independent verdict/severity validation, clean results, missing/non-finite/out-of-range severity, and unparseable provider responses.
- [ ] T012 [P] [US2] Extend `tests/integration/test_moderation_graph.py` to verify severity is passed to the agent and a valid flagged verdict still attempts deletion and warning when its severity is invalid.

### Implementation

- [ ] T013 [P] [US2] Extend the single existing verdict model call in `src/agentic_discord_moderation_bot/utils/moderation.py`, `src/agentic_discord_moderation_bot/utils/model.py`, and `src/agentic_discord_moderation_bot/utils/graph.py` to request and independently validate [data-model.md](data-model.md) `Verdict.label`, [data-model.md](data-model.md) `Verdict.reason`, [data-model.md](data-model.md) `Verdict.confidence`, and [data-model.md](data-model.md) `Severity result`; preserve recoverable verdicts and expose score failures.
- [ ] T014 [P] [US2] Add reviewed synthetic severity examples and relative-order pairs in `evals/moderation_006.json`, and extend or add an opt-in runner in `scripts/eval_moderation_006.py` to report severity range, pair ordering, verdict accuracy, errors, model calls, and available token usage.
- [ ] T015 [US2] Run focused checks in `tests/unit/test_moderation_flag.py`, `tests/unit/test_moderation_node.py`, and `tests/integration/test_moderation_graph.py`; review the severity contract and results before continuing.

## Phase 5: Cross-Cutting Validation

- [ ] T016 Execute the opt-in reviewed model and agent evaluation described in `specs/006-moderation-response/quickstart.md`; record verdict and severity metrics, agent tool selection, failures, latency distributions, sample sizes, model versions, and costs where available in `evals/results/`.
- [ ] T017 Run the targeted offline suite and, when credentials and server permissions are available, the controlled Discord deletion/DM smoke test described in `specs/006-moderation-response/quickstart.md`; record actual results and any blockers in `specs/006-moderation-response/quickstart.md`.

## Dependencies & Execution Order

- T001 → T002 → US1 → US2 → cross-cutting validation. US1 accepts severity as unavailable until US2 is implemented, so the removal and warning flow can be tested independently. US2's node validation can be tested separately, but its graph integration depends on US1.
- US1: T003 and T004 can be prepared in parallel after T002; T005 → T006 → T007 → T008 → T009 → T010.
- US2: T011 and T012 can be prepared in parallel after US1; T013 and T014 address different files and may be prepared in parallel after the contract is agreed, then T015 verifies the combined result.
- T016 and T017 follow both stories. Avoid running live evaluations or Discord actions as part of the offline suite.

## Implementation Strategy

Deliver US1 as the MVP, using an explicitly unavailable severity result until US2 is complete. Review the deletion tool, agent routing, and DM handling as separate steps. Then add severity in the existing verdict call and validate it independently. Finish with representative evaluations and the integration smoke test; record results rather than assuming performance or accuracy.
