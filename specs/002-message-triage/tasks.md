# Tasks: Message Triage Verification

**Input**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md)

Review each phase before continuing. This work verifies existing behavior; production fixes for authorization, permissions or prompt semantics require a separately reviewed step.

## Phase 1: Setup

- [ ] T001 Verify the existing environment and offline test baseline using `pyproject.toml` and `tests/conftest.py`.

## Phase 2: Foundation

- [ ] T002 Extract the nested triage node into `src/agentic_discord_moderation_bot/utils/triage.py` and wire it from `src/agentic_discord_moderation_bot/utils/graph.py`, preserving behavior and allowing fake model injection.

## Phase 3: US1 — Information requests (P1, MVP)

**Goal**: Verify decision validation and current-message handling. **Independent test**: offline schema and fake-node tests pass; representative classifications are assessed in the eval.

- [ ] T003 [US1] Add tests in `tests/unit/test_triage.py` for valid and invalid `Decision.path` and `Decision.confidence` as defined in [data-model.md](data-model.md), including boundaries.
- [ ] T004 [US1] Test latest-message input, prior-result independence, returned decision and model/invalid-result failures in `tests/unit/test_triage.py`; make only the minimal validation adjustment needed in `src/agentic_discord_moderation_bot/utils/triage.py`.

## Phase 4: US2 — Moderation requests (P2)

**Goal**: Make the authorization gap measurable. **Independent test**: reviewed cases distinguish authorized, unauthorized, infeasible and unknown-context requests; unsupported context is visible rather than assumed effective.

- [ ] T005 [US2] Document the current missing authority and bot-permission inputs and named-person prompt gap in `specs/002-message-triage/quickstart.md`; retain them as unresolved, without changing production authorization or prompting.
- [ ] T006 [US2] Draft cases in `evals/triage_002.json` for permitted, unauthorized, infeasible and unknown-permission requests, plus mixed requests and independently answerable questions; use `Eval case` fields and context rules in [data-model.md](data-model.md).

## Phase 5: US3 — Confidence gate (P3)

**Goal**: Verify uncertain decisions cannot proceed. **Independent test**: `none` and both actionable paths just below and at 0.75 route as specified, and failures do not enter an actionable path.

- [ ] T007 [US3] Extract the existing route into `src/agentic_discord_moderation_bot/utils/triage.py` and wire `src/agentic_discord_moderation_bot/utils/graph.py` without changing routing behavior.
- [ ] T008 [US3] Test the real route and failure handling in `tests/unit/test_triage.py`, using the `Decision.path` and `Decision.confidence` rules in [data-model.md](data-model.md).

## Phase 6: Eval runner and validation

- [ ] T009 Complete `evals/triage_002.json` with at least 30 synthetic cases spanning all paths, ordinary chat, third-party questions and US2 cases; use unique `Eval case.ID` and the expected-path rules in [data-model.md](data-model.md). Obtain human label review before a live run.
- [ ] T010 Implement `scripts/eval_triage.py` using the existing model and real node/route: validate case IDs and paths; record `Eval result` fields from [data-model.md](data-model.md), model, prompt and usage; report accuracy with errors in the denominator, ordinary-chat no-action rate, and unauthorized/infeasible moderation routes. Flag unsupported context and save the report before nonzero exit on model errors.
- [ ] T011 Add focused scorer/error-report tests in `tests/unit/test_triage_eval.py`; run offline checks and update `specs/002-message-triage/quickstart.md` with actual commands and known gaps. Run the live eval only after labels are reviewed, then compare the recorded results against spec002 success criteria.

## Dependencies and strategy

T001 → T002 → US1 → US2 → US3 → eval and validation. US2 documents cases without claiming its production acceptance criteria pass. MVP is T001–T004, reviewed and tested before continuing. US1 and US3 edit the same test and source files; no task is marked parallel. Once T002 is complete, drafting US2 fixture cases (T006) can be done independently of US1 tests (T003–T004) or US3 route tests (T007–T008), provided the phase review order is preserved. The runner follows all three stories.
