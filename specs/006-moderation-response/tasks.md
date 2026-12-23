---
description: "Implementation tasks for moderation response"
---

# Tasks: Moderation Response

**Input**: [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [contract](contracts/discord-moderation.md), [research.md](research.md), and [quickstart.md](quickstart.md).

**Organization**: Complete small steps in order and pause for human review after each implementation group. Existing project infrastructure and dependencies are reused.

## Phase 1: Setup

- [x] T001 Waived by the user: no baseline research or timing measurement is needed now.

## Phase 2: Foundational

- [x] T002 Define per-message moderation outcome and reset behavior in `src/agentic_discord_moderation_bot/utils/model.py` and `src/agentic_discord_moderation_bot/utils/state.py`, including [data-model.md](data-model.md) `Moderation outcome` and `Execution results` and their deletion and DM status fields; keep agent messages out of shared conversation history.

## Phase 3: User Story 1 — Remove violations and warn privately (P1)

**Goal**: For each valid flagged verdict, attempt deletion through a ReAct agent and privately warn the author, reporting actual outcomes.

**Independent test**: With fake model and Discord objects, process flagged, clean, and flagged-question messages; verify only flagged messages trigger deletion and a private DM, with no public warning, and failures remain independent.

### Tests

- [x] T003 [P] [US1] Add focused deletion-tool tests in `tests/unit/test_moderation_tools.py` for trusted current-message targeting, flagged-verdict gating, deleted/already absent/failed results, and invocation tracking.
- [x] T004 [P] [US1] Add graph and reader tests in `tests/integration/test_reader_graph.py` and `tests/unit/test_reader.py` for flagged/clean routing, private DM, no public warning, independent failures, per-message reset, bounded agent execution, fallback before invocation, and unknown in-flight deletion without duplicate attempts.

### Implementation

- [x] T005 [US1] Implement the async current-message deletion tool in `src/agentic_discord_moderation_bot/utils/moderation_tools.py`; use trusted runtime message context and the [data-model.md](data-model.md) `Execution results.deletion` states, never a model-selected target.
- [x] T006 [US1] Implement the bounded ReAct moderation agent and its isolated scratch state in `src/agentic_discord_moderation_bot/utils/moderation_agent.py`; supply the verdict and available severity, instruct it to invoke deletion for each flagged message, and expose confirmed tool outcomes rather than agent claims.
- [x] T007 [US1] Implement the independent agent/DM wrapper and deletion fallback in `src/agentic_discord_moderation_bot/utils/moderation_agent.py`; on agent termination before tool invocation invoke it once, and report unknown without retry if an in-flight outcome cannot be confirmed. Apply [data-model.md](data-model.md) `Execution results.DM` and `Execution results.deletion`.
- [x] T008 [US1] Wire flagged verdicts to the moderation agent and clean verdicts to the existing path in `src/agentic_discord_moderation_bot/utils/graph.py`; clear per-message outcomes and ensure flagged questions and agent scratch messages do not reach public synthesis.
- [x] T009 [US1] Update `src/agentic_discord_moderation_bot/cogs/reader.py` to expose action and agent failures for operational handling while preserving ordinary public replies and never posting a public moderation warning.
- [x] T010 [US1] Run the focused fake-based checks in `tests/unit/test_moderation_tools.py`, `tests/unit/test_reader.py`, and `tests/integration/test_reader_graph.py`; review the removal/DM behavior before proceeding.

## Phase 4: User Story 2 — Rate severity (P2)

**Goal**: Assess and expose offense severity, requiring a valid score and reason for flagged verdicts.

**Independent test**: Supply representative structured outputs and verify valid severity, invalid or missing severity, and unparseable responses; review relative severity ordering on synthetic examples.

### Tests

- [x] T011 [P] [US2] Extend `tests/unit/test_moderation_flag.py` and `tests/unit/test_moderation_node.py` to cover flagged severity, clean results, missing/non-finite/out-of-range severity, and unparseable provider responses.
- [x] T012 [P] [US2] Extend `tests/integration/test_moderation_graph.py` to verify severity is passed to the agent for a flagged verdict.

### Implementation

- [x] T013 [P] [US2] Request severity in the existing verdict call and require a reason and severity for flagged verdicts in `src/agentic_discord_moderation_bot/utils/model.py` and `src/agentic_discord_moderation_bot/utils/moderation.py`; pass the verdict to the agent.
- [x] T014 [P] [US2] Review the draft synthetic examples and relative-order pairs in `evals/moderation_006.json`. The user accepted the cases on 2026-12-23.
- [x] T015 [US2] Run focused checks in `tests/unit/test_moderation_flag.py`, `tests/unit/test_moderation_node.py`, and `tests/integration/test_moderation_graph.py`; review the severity contract and results before continuing.

T014 review (2026-12-23): 24 cases and 10 valid pairs; all pairs contrast a direct insult with a more serious threat, privacy violation, account theft, or coordinated harassment. The cases are repetitive and cover clear extremes; intermediate severities remain underrepresented. The user accepted the cases.

T015 (2026-12-23): 46 focused tests passed. The model requires severity for flagged verdicts, but currently permits a non-null severity for clean verdicts despite the spec expecting no score for clean messages.

## Phase 5: Cross-Cutting Validation

- [x] T016 Execute the opt-in reviewed model and agent evaluation described in `specs/006-moderation-response/quickstart.md`; record verdict and severity metrics, agent tool selection, failures, latency distributions, sample sizes, model versions, and costs where available in `evals/results/`.
- [x] T017 Run the targeted offline suite and record its results in `specs/006-moderation-response/quickstart.md`. Live Discord testing is excluded at the user's request.

T016 (2026-12-23): `gpt-6-luna` verdict evaluation: 24/24 correct, 20/20 valid flagged scores, 10/10 severity pairs ordered, zero errors; 20,728 tokens. Separate agent evaluation with mocked Discord deletion and fixed severity 0.5: 20/20 selected deletion, zero errors or timeouts; agent-only p50 1.605s, p95 2.558s, 9,374 tokens. Reports: `evals/results/moderation_006_20261223T160657Z.json` and `evals/results/moderation_agent_006_20261223T160837Z.json`. Dollar cost and verdict-call latency distributions were not captured.

T017 (2026-12-23): 77 targeted offline tests passed, with four thread-ID serialization warnings. The user reported functionality working in a test server and subsequently excluded live Discord testing. No independently recorded live smoke test was run.

## Dependencies & Execution Order

- T001 → T002 → US1 → US2 → cross-cutting validation. US2's node validation can be tested separately, but its graph integration depends on US1.
- US1: T003 and T004 can be prepared in parallel after T002; T005 → T006 → T007 → T008 → T009 → T010.
- US2: T011 and T012 can be prepared in parallel after US1; T013 and T014 address different files and may be prepared in parallel after the contract is agreed, then T015 verifies the combined result.
- T016 and T017 follow both stories. Avoid running live evaluations or Discord actions as part of the offline suite.

## Implementation Strategy

Review the deletion tool, agent routing, and DM handling as separate steps. Validate severity in the existing verdict call. Finish with representative evaluations and offline integration tests; record results rather than assuming performance or accuracy.
