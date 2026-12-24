# Tasks: Automatic Replies Verification

**Input**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md)

Complete and review each suite before starting the next. Story labels refer to the existing spec; shared eval tasks cover all three stories.

## Setup

- [X] T001 Run the existing offline pytest suite in `tests/` to establish the baseline and confirm dependencies in `pyproject.toml`.

## 1. Unit tests

**Goal**: Verify Reader behavior with a mocked graph and Discord messages.

- [X] T002 [US3] In `tests/unit/test_reader.py`, verify bot messages are ignored and human messages invoke the graph once with the current text and channel ID.
- [X] T003 [US2] In `tests/unit/test_reader.py`, verify one reply for a response, silence for an empty response, and propagation of graph and reply-delivery errors.

**Checkpoint**: Run `tests/unit/test_reader.py` and review.

## 2. Integration tests

**Goal**: Verify real graph orchestration with fake model and search dependencies.

- [X] T004 [P] [US1] Extend `tests/integration/test_moderation_graph.py` to assert flagged messages bypass triage, verdict failure stops downstream nodes, and subsequent clean chat clears the prior response. Check `Graph state.current moderation verdict`, `Graph state.triage decision` and `Graph state.response` against [data-model.md](data-model.md).
- [X] T005 [P] [US2] Extend the existing cases in `tests/integration/test_triage_graph.py` to verify final responses and silence at the routing confidence boundary.
- [X] T006 [US3] In `tests/integration/test_reader_graph.py`, exercise Reader with the compiled graph and real question agent using fake model/search results. Verify answer handoff to synthesis, one reply, and silence on a following ordinary message in the same channel. Verify `Graph state.message history` and current-message field reset as defined in [data-model.md](data-model.md).

**Checkpoint**: Run the full offline suite and review.

## 3. Eval suite

**Goal**: Measure final user-facing behavior with live models and simulated Discord delivery.

- [X] T007 [P] Create `evals/reader_004.json` with 20 ordinary-chat and 20 reply-worthy messages, including violations, questions, search and 10 actionable-to-silent sequences within those counts. Include a moderation request to check unconfirmed action claims. Follow [data-model.md](data-model.md) for `Eval case.unique ID`, `Eval case.ordered synthetic messages`, `Eval case.expected outcome per message` and `Eval case.review guidance`.
- [X] T008 [P] Implement `scripts/eval_reader.py` using Reader and the actual graph, capturing simulated replies and observed routes. Validate the Eval case fields in [data-model.md](data-model.md); use fresh channels per case and shared channels within sequences. Emit `Eval result.case/message ID`, `Eval result.observed route`, `Eval result.verdict`, `Eval result.replies captured by the simulated message`, `Eval result.execution error` and `Eval result.model identifier` as defined in [data-model.md](data-model.md).
- [X] T009 Add SC-001-004 scoring and human review to `scripts/eval_reader.py`, following `Eval result.Semantic review` in [data-model.md](data-model.md). Test scoring, errors and pending reviews together in `tests/unit/test_reader_eval.py`. Report denominators and unsupported moderation outcomes. Save results even on execution failures.

**Checkpoint**: Review labels and runner and run the offline suite before paid calls.

- [X] T010 Run the opt-in eval after review, save `evals/results/reader_004_baseline.json`, and review reply relevance, moderation explanations, silence, stale replies and unconfirmed action claims. Record SC-005 from the unit suite and report unmet or unreviewed criteria using `specs/004-automatic-replies/quickstart.md`.

## Dependencies and delivery

T001 -> unit tests (T002-T003) -> integration tests (T004-T006) -> eval suite (T007-T010). The offline suites form the MVP. T004/T005 and T007/T008 can be developed independently within their respective groups. Each story has independent coverage through moderation routing (US1), answering/silence (US2), and message isolation (US3).

## Workflow extraction on `subgraph-refactor`

**Input** [plan.md](plan.md#workflow-extraction), [spec.md](spec.md), [data-model.md](data-model.md#state-during-workflow-extraction), [research.md](research.md#workflow-extraction), and [quickstart.md](quickstart.md#workflow-extraction).

### Phase 1 / Setup

- [X] T011 Create the package marker `src/agentic_discord_moderation_bot/graphs/__init__.py` for the three graph builders.

### Phase 2 / Shared groundwork

- [X] T012 Move `src/agentic_discord_moderation_bot/utils/graph.py` to `src/agentic_discord_moderation_bot/graphs/reader.py` with its existing wiring. Retarget imports to `graphs.reader` in `src/agentic_discord_moderation_bot/cogs/reader.py`, `scripts/eval_questions.py`, `tests/unit/test_questions_agent.py`, `tests/unit/test_reader_eval.py`, `tests/integration/test_moderation_graph.py`, `tests/integration/test_triage_graph.py`, and `tests/integration/test_reader_graph.py`.

### Phase 3 / US1: Respond to a violation (P1)

**Independent check** `tests/integration/test_moderation_graph.py` and the moderation cases in `tests/integration/test_reader_graph.py` verify that a flagged message reaches enforcement, bypasses help, and retains its existing action outcomes.

- [X] T013 [US1] Move `handle_violation` and moderation-agent construction from `src/agentic_discord_moderation_bot/graphs/reader.py` to `src/agentic_discord_moderation_bot/graphs/moderation.py`. Compile the single-node branch with `BasicBotState` and `checkpointer=False`, and register it as the flagged destination in the parent. Preserve [`BasicBotState.moderation_flag` and `BasicBotState.moderation_outcome`](data-model.md#state-during-workflow-extraction).
- [X] T014 [US1] Retarget the `create_moderation_agent` and `handle_moderation` patches in `tests/integration/test_moderation_graph.py` to `graphs.moderation`. Run the existing moderation and Reader checks and review the extraction.

### Phase 4 / US2: Help when a clean message warrants it (P2)

**Independent check** `tests/integration/test_triage_graph.py` and `tests/unit/test_questions_agent.py` cover the confidence boundary, silence, answering, and search handling.

- [ ] T015 [US2] Move triage wiring, `route_triage`, `create_questions_agent`, and `synthesize_response` from `src/agentic_discord_moderation_bot/graphs/reader.py` to `src/agentic_discord_moderation_bot/graphs/help.py`. Compile the child with `BasicBotState` and `checkpointer=False`, then route clean verdicts to it. Preserve node labels and order, factory and prompt text, and the state contract for [`BasicBotState.messages`, `BasicBotState.triage_result`, `BasicBotState.response`, `BasicBotState.is_question`, `BasicBotState.needs_internet`, and `BasicBotState.is_command`](data-model.md#state-during-workflow-extraction).
- [ ] T016 [P] [US2] Point the `create_questions_agent` import in `scripts/eval_questions.py` at `graphs.help`.
- [ ] T017 [P] [US2] Move the question factory import in `tests/unit/test_questions_agent.py` and retarget the search and agent mocks where used in `tests/unit/test_reader_eval.py`, `tests/integration/test_triage_graph.py`, `tests/integration/test_reader_graph.py`, and `tests/integration/test_moderation_graph.py` to `graphs.help`. Keep existing cases and assertions. Run the existing triage, question, and Reader checks and review the extraction.

### Phase 5 / US3: Process each human message once (P3)

**Independent check** `tests/unit/test_reader.py` and `tests/integration/test_reader_graph.py` verify bot filtering, one invocation per human message, and same-channel silence after a reply. An offline probe checks isolation across two channel IDs.

- [ ] T018 [US3] Run the existing Reader checks in `tests/unit/test_reader.py` and `tests/integration/test_reader_graph.py`. Use the probe in [the validation guide](quickstart.md#workflow-extraction) to confirm that the parent's channel thread ID isolates [`BasicBotState.messages` and per-message results](data-model.md#state-during-workflow-extraction) while both children use shared state.

### Phase 6 / Cross-cutting verification

- [ ] T019 Update callback filtering in `scripts/eval_reader.py` to include workflow nodes one level inside the subgraphs and exclude wrapper nodes and agent internals. Preserve [`Eval result.observed route`](data-model.md#data-model-automatic-replies-verification), the existing scoring, and historical reports.
- [ ] T020 Search `src/`, `scripts/`, and `tests/` for stale `utils.graph` imports. Run the full offline suite and compare against the four known failures in `tests/unit/test_moderation_006_eval.py` and `tests/unit/test_reader_eval.py` listed in [the validation guide](quickstart.md#workflow-extraction). Review the final diff for application behavior changes and confirm test edits are limited to imports and patch targets.

### Dependencies and delivery

T011-T012 precede US1. Review US1 before extracting US2. After T015, T016 and T017 can run in parallel because the script import and test edits touch different files. US1 and US3 use sequential steps because their checks depend on the parent wiring. Complete US3 before final trace and suite verification.

The first reviewable increment is the parent move and flagged subgraph (T011-T014). The complete migration includes the help subgraph and verification (T015-T020).
