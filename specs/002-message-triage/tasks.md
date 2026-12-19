# Tasks: Message Triage Verification

## Mention recognition update

**Input**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md) and [quickstart.md](quickstart.md). Review each implementation step before continuing. The prior verification tasks below retain their original status and are independent of this increment.

### Setup and foundation

The existing environment and graph provide the foundation. No separate setup tasks are needed for this increment.

### User Story 1 — Route answerable information requests (P1)

**Goal**: Recognize requests addressed to the bot by name or ping and questions addressed to other users or roles.

**Independent test**: Verify the bot's name and ID reach the triage prompt, then evaluate model decisions on messages addressed by name or ping.

- [ ] T012 [US1] Pass the current bot ID, username and display name from `self.bot.user` in `src/agentic_discord_moderation_bot/cogs/reader.py` through per-invocation config. Follow [data-model.md](data-model.md) Bot identity fields `user ID`, `username`, and `display name`, including unknown values. Preserve existing callers. Review this step.
- [ ] T013 [US1] Update `src/agentic_discord_moderation_bot/utils/triage.py` to consume current `message_ctx` raw user and role IDs and bot identity, inject them into the system prompt, and remove the hard-coded bot name from instructions and examples. Follow [data-model.md](data-model.md) Mention IDs fields `user IDs`, `role IDs` and `direct bot ping`, including unknown and empty distinctions. Preserve message text and existing routing. Review this step.
- [ ] T014 [US1] Add one focused test in `tests/unit/test_triage.py` verifying that the bot's supplied name and ID are injected into the triage system prompt. Review this step.
- [ ] T015 [P] [US1] Extend `evals/triage_002.json` with at least 10 tagged synthetic mention cases for SC-006 and cases addressed to bot usernames and display names, named third parties, and a renamed bot. Include bot and role pings, multiple mentions, targets and no-action pings. Request human label review before a live run.
- [ ] T016 [US1] Update `scripts/eval_triage.py` to pass each case's identity and message context through the triage interface, retain support for existing cases and reporting, record prompt identity per case when prompts differ, and report the SC-006 mention subset with errors counted as failures. Include consecutive-message cases with shared conversation state so the metric covers context isolation. Follow [data-model.md](data-model.md) Evaluation fields `message text`, `bot ID`, `username`, `display name`, and `expected triage path`.

### User Story 2 — Identify permitted moderation requests (P2)

The mention increment preserves this story's existing behavior. T015 includes a mentioned moderation target to check audience interpretation. Authority and permission checks remain an existing gap outside the approved plan. Independent test: review a bot-directed request mentioning a target in the synthetic evaluation without claiming authorization is enforced.

### User Story 3 — Ignore uncertain classifications (P3)

The existing confidence gate remains in force. Its existing checks are in `tests/integration/test_triage_graph.py`.

### Cross-cutting validation

- [ ] T017 Run the injection test in `tests/unit/test_triage.py`; update `specs/002-message-triage/quickstart.md` with actual results and remaining gaps. After label review, run the opt-in synthetic evaluation described there and record case-level results and SC-006, including errors. Review results.

### Dependencies and strategy

T012 → T013 → T014, followed by T015 → T016 → T017. T015 can be drafted in parallel with implementation. Review each step, then review evaluation cases and results. The existing T001–T011 below retain their prior status and are not prerequisites for T012–T017.

## Earlier verification tasks

**Input**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md)

Review each phase before continuing. This work verifies existing behavior; production fixes for authorization, permissions or prompt semantics require a separately reviewed step.

## Phase 1: Setup

- [X] T001 Verify the existing environment and offline test baseline using `pyproject.toml` and `tests/conftest.py`.

## Phase 2: Foundation

- [X] T002 Extract the nested triage node into `src/agentic_discord_moderation_bot/utils/triage.py` and wire it from `src/agentic_discord_moderation_bot/utils/graph.py`, preserving behavior and allowing fake model injection.

## Phase 3: US1 — Information requests (P1, MVP)

**Goal**: Verify decision validation and current-message handling. **Independent test**: offline schema and fake-node tests pass; representative classifications are assessed in the eval.

- [X] T003 [US1] Add tests in `tests/unit/test_triage.py` for valid and invalid `Decision.path` and `Decision.confidence` as defined in [data-model.md](data-model.md), including boundaries.
- [X] T004 [US1] Test latest-message input, prior-result independence, returned decision and model/invalid-result failures in `tests/unit/test_triage.py`; make only the minimal validation adjustment needed in `src/agentic_discord_moderation_bot/utils/triage.py`.

## Phase 4: US2 — Moderation requests (P2)

**Goal**: Evaluate moderation-request classification from message text. **Independent test**: reviewed cases distinguish moderation commands from questions and ordinary chat without assuming permission context.

- [X] T005 [US2] Document the current missing authority and bot-permission inputs and named-person prompt gap in `specs/002-message-triage/quickstart.md`; retain them as unresolved, without changing production authorization or prompting.
- [X] T006 [US2] Draft message-only cases in `evals/triage_002.json` for moderation commands, questions and ordinary chat.

## Phase 5: US3 — Confidence gate (P3)

**Goal**: Verify uncertain decisions cannot proceed. **Independent test**: `none` and both actionable paths just below and at 0.75 route as specified, and failures do not enter an actionable path.

- [X] T007 [US3] Retain the existing route in `src/agentic_discord_moderation_bot/utils/graph.py` without changing routing behavior.
- [X] T008 [US3] Test routing and failure handling through the compiled graph in `tests/integration/test_triage_graph.py`, using the `Decision.path` and `Decision.confidence` rules in [data-model.md](data-model.md).

## Phase 6: Eval runner and validation

- [ ] T009 Complete `evals/triage_002.json` with at least 30 synthetic cases spanning all paths, ordinary chat, third-party questions and US2 cases; use unique `Eval case.ID` and the expected-path rules in [data-model.md](data-model.md). Obtain human label review before a live run.
- [X] T010 Implement `scripts/eval_triage.py` using the existing model and node: validate case IDs and paths; record model, prompt, usage and results; report accuracy with errors in the denominator and ordinary-chat no-action rate. Mirror the graph's separately tested confidence gate; save the report before nonzero exit on model errors. Permission checks are outside the current eval.
- [ ] T011 Add focused scorer/error-report tests in `tests/unit/test_triage_eval.py`; run offline checks and update `specs/002-message-triage/quickstart.md` with actual commands and known gaps. Run the live eval only after labels are reviewed, then compare the recorded results against spec002 success criteria.

## Dependencies and strategy

T001 → T002 → US1 → US2 → US3 → eval and validation. US2 evaluates message classification without claiming permission-related acceptance criteria pass. MVP is T001–T004, reviewed and tested before continuing. US1 and US3 edit the same test and source files; no task is marked parallel. Once T002 is complete, drafting US2 fixture cases (T006) can be done independently of US1 tests (T003–T004) or US3 route tests (T007–T008), provided the phase review order is preserved. The runner follows all three stories.
