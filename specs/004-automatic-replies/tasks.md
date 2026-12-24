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

- [X] T015 [US2] Move triage wiring, `route_triage`, `create_questions_agent`, and `synthesize_response` from `src/agentic_discord_moderation_bot/graphs/reader.py` to `src/agentic_discord_moderation_bot/graphs/help.py`. Compile the child with `BasicBotState` and `checkpointer=False`, then route clean verdicts to it. Preserve node labels and order, factory and prompt text, and the state contract for [`BasicBotState.messages`, `BasicBotState.triage_result`, `BasicBotState.response`, `BasicBotState.is_question`, `BasicBotState.needs_internet`, and `BasicBotState.is_command`](data-model.md#state-during-workflow-extraction).
- [X] T016 [P] [US2] Point the `create_questions_agent` import in `scripts/eval_questions.py` at `graphs.help`.
- [X] T017 [P] [US2] Move the question factory import in `tests/unit/test_questions_agent.py` and retarget the search and agent mocks where used in `tests/unit/test_reader_eval.py`, `tests/integration/test_triage_graph.py`, `tests/integration/test_reader_graph.py`, and `tests/integration/test_moderation_graph.py` to `graphs.help`. Keep existing cases and assertions. Run the existing triage, question, and Reader checks and review the extraction.

### Phase 5 / US3: Process each human message once (P3)

**Independent check** `tests/unit/test_reader.py` and `tests/integration/test_reader_graph.py` verify bot filtering, one invocation per human message, and same-channel silence after a reply. An offline probe checks isolation across two channel IDs.

- [X] T018 [US3] Run the existing Reader checks in `tests/unit/test_reader.py` and `tests/integration/test_reader_graph.py`. Use the probe in [the validation guide](quickstart.md#workflow-extraction) to confirm that the parent's channel thread ID isolates [`BasicBotState.messages` and per-message results](data-model.md#state-during-workflow-extraction) while both children use shared state.

### Phase 6 / Cross-cutting verification

- [X] T019 Update callback filtering in `scripts/eval_reader.py` to include workflow nodes one level inside the subgraphs and exclude wrapper nodes and agent internals. Preserve [`Eval result.observed route`](data-model.md#data-model-automatic-replies-verification), the existing scoring, and historical reports.
- [X] T020 Search `src/`, `scripts/`, and `tests/` for stale `utils.graph` imports. Run the full offline suite and compare against the four known failures in `tests/unit/test_moderation_006_eval.py` and `tests/unit/test_reader_eval.py` listed in [the validation guide](quickstart.md#workflow-extraction). Review the final diff for application behavior changes and confirm test edits are limited to imports and patch targets.

### Dependencies and delivery

T011-T012 precede US1. Review US1 before extracting US2. After T015, T016 and T017 can run in parallel because the script import and test edits touch different files. US1 and US3 use sequential steps because their checks depend on the parent wiring. Complete US3 before final trace and suite verification.

The first reviewable increment is the parent move and flagged subgraph (T011-T014). The complete migration includes the help subgraph and verification (T015-T020).

## Reader state redesign on `subgraph-refactor`

**Input** [plan](plan.md#reader-state-redesign), [spec](spec.md#functional-requirements), [data model](data-model.md#reader-state-redesign), [research](research.md#reader-state-redesign), and [validation guide](quickstart.md#reader-state-redesign).

### Phase 1 / Setup

Reuse the existing environment and the recorded 129-pass, four-failure offline baseline in [quickstart.md](quickstart.md#reader-state-redesign).

### Phase 2 / Foundation

- [X] T021 Rename `BasicBotState` to `ReaderState` in `src/agentic_discord_moderation_bot/utils/state.py` and update its imports in `src/agentic_discord_moderation_bot/graphs/`, `src/agentic_discord_moderation_bot/utils/moderation.py`, `src/agentic_discord_moderation_bot/utils/triage.py`, and `scripts/eval_triage.py`. Keep the current state fields and graph behavior for this rename.

### Phase 3 / US3: Process each human message once (P3)

**Independent check** Send a violation or question followed by ordinary chat and verify both classifiers assess their current input, moderation stays private, and no stale reply is sent.

- [X] T022 [US3] Add required [`ReaderState.current_message`](data-model.md#reader-state-redesign) in `src/agentic_discord_moderation_bot/utils/state.py`, populate it in `src/agentic_discord_moderation_bot/cogs/reader.py`, and read it directly in `src/agentic_discord_moderation_bot/utils/moderation.py` and `src/agentic_discord_moderation_bot/utils/triage.py`. Remove the three unused flags from the state and `src/agentic_discord_moderation_bot/graphs/reader.py`, and replace the state dump with explicit synthesis inputs in `src/agentic_discord_moderation_bot/graphs/help.py`. Retain the existing history until T025. Migrate input fixtures in `tests/unit/test_reader.py`, `tests/unit/test_moderation_node.py`, `tests/unit/test_triage.py`, `tests/integration/test_moderation_graph.py`, and `tests/integration/test_triage_graph.py`.
- [ ] T023 [P] [US3] Update direct classifier invocations in `scripts/eval_moderation.py`, `scripts/eval_moderation_006.py`, `scripts/eval_triage.py`, and `scripts/eval_questions.py` to send `current_message`. Give the triage sequence runner its own minimal state schema and preserve its sequence checks and report fields. Adapt affected evaluator tests in `tests/unit/`.

### Phase 4 / US4: Keep useful recent context (P2)

**Independent check** Interleave channels, exceed the capacity, and verify a follow-up sees a recent delivered reply. Exercise failed delivery and verify its reply is absent on the next turn.

- [ ] T024 [P] [US4] Add the per-channel queue in `src/agentic_discord_moderation_bot/cogs/reader.py` and type its snapshot in `src/agentic_discord_moderation_bot/utils/state.py`, following [`ReaderState.recent_history` and `Channel window.entries`](data-model.md#reader-state-redesign). Serialize same-channel turns through reply delivery, snapshot history before appending the incoming message, and append public bot replies after confirmed delivery.
- [ ] T025 [US4] In `src/agentic_discord_moderation_bot/graphs/help.py`, adapt the question agent to use the prior snapshot plus current message, and keep the draft and this turn's tool exchanges in [`Help working material`](data-model.md#reader-state-redesign) for synthesis. Preserve the standalone question-agent factory. Remove the legacy `messages` channel from `src/agentic_discord_moderation_bot/utils/state.py`, stop compiling the parent with a saver in `src/agentic_discord_moderation_bot/graphs/reader.py`, and switch `src/agentic_discord_moderation_bot/cogs/reader.py` to fresh graph input. Remove `reset_state` and preserve fresh [`ReaderState.moderation_flag`, `ReaderState.triage_result`, `ReaderState.moderation_outcome`, and `ReaderState.response`](data-model.md#reader-state-redesign) across invocations.
- [ ] T026 [US4] Replace checkpoint assertions with invocation or delivery assertions in `tests/integration/test_reader_graph.py` and migrate the graph input fixtures in `tests/integration/test_moderation_graph.py`, `tests/integration/test_triage_graph.py`, and `tests/unit/test_reader.py`. Cover overlapping same-channel runs, channel isolation, oldest-first eviction, current-turn search evidence, and follow-ups after both confirmed and failed delivery.

### Phase 5 / US5: Inspect what happened on one message (P3)

**Independent check** Inspect a reply, silence, a failed moderation action, and an interrupted attempt. Verify that each trace belongs to its source message and that unfinished work has no confirmed success.

- [ ] T027 [US5] Add the typed trace in `src/agentic_discord_moderation_bot/utils/run_trace.py`, create it at the Reader boundary in `src/agentic_discord_moderation_bot/cogs/reader.py`, and pass it by reference through typed runtime context in `src/agentic_discord_moderation_bot/graphs/reader.py`. Follow [`RunTrace.run ID`, `RunTrace.originating message ID`, `RunTrace.author ID`, `RunTrace.message timestamp`, `RunTrace.channel ID`, `RunTrace.guild ID`, and `RunTrace.terminal run status`](data-model.md#reader-state-redesign). Keep partial traces available in success and failure handling while preserving exception propagation.
- [ ] T028 [US5] Capture [`RunTrace.observed verdict and triage values`](data-model.md#reader-state-redesign) at their producing steps in `src/agentic_discord_moderation_bot/utils/moderation.py` and `src/agentic_discord_moderation_bot/utils/triage.py`. In `src/agentic_discord_moderation_bot/utils/run_trace.py`, correlate tool starts, results, and errors as [`RunTrace.correlated tool attempts`](data-model.md#reader-state-redesign). Attach callbacks at the question and enforcement agent invocations in `src/agentic_discord_moderation_bot/graphs/help.py`, `src/agentic_discord_moderation_bot/graphs/moderation.py`, and `src/agentic_discord_moderation_bot/utils/moderation_agent.py` while retaining evaluator callbacks.
- [ ] T029 [US5] Capture [`RunTrace.Discord action attempts` and `RunTrace.reply preparation and delivery`](data-model.md#reader-state-redesign) in `src/agentic_discord_moderation_bot/utils/moderation_tools.py`, `src/agentic_discord_moderation_bot/utils/moderation_agent.py`, and `src/agentic_discord_moderation_bot/cogs/reader.py`. Cover deletion including fallback, timeout, private warning, and public reply. Record the returned reply ID on success and retain unknown outcomes for interrupted attempts. Keep existing moderation action guards.
- [ ] T030 [US5] Update the simulated Discord messages and reply IDs in `scripts/eval_reader.py` and its fixtures in `tests/unit/test_reader_eval.py`, and verify trace correlation, distinct reply and action outcomes, and partial traces after failure in `tests/integration/test_reader_graph.py` and `tests/unit/test_reader.py`.

### Phase 6 / Verification

- [ ] T031 Run the targeted and full offline suites in `tests/` per `specs/004-automatic-replies/quickstart.md`. Compare against the four known eval failures and check `src/`, `scripts/`, and `tests/` for stale `BasicBotState` or Reader checkpoint callers.
- [ ] T032 Run `scripts/eval_reader.py` with `evals/reader_004.json` and separate synthetic follow-up and long-history cases. Simulate Discord delivery, compare routes and outcomes per case apart from the removed reset step, and write the new report under `evals/results/` using the [validation guide](quickstart.md#reader-state-redesign).

### Dependencies and delivery

T021 precedes T022. After T022, the component eval migration (T023) and channel queue (T024) can proceed in parallel. T025 switches the history source and depends on both. Review the working state and history increment after T026. Review tracing after T027-T030, then run offline verification (T031) before the model eval (T032). T021-T023 are the first reviewable increment. T021-T026 are the MVP with fresh graph state and bounded history.
