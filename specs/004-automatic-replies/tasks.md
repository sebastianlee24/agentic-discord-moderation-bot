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

- [ ] T004 [P] [US1] Extend `tests/integration/test_moderation_graph.py` to assert flagged messages bypass triage, verdict failure stops downstream nodes, and subsequent clean chat clears the prior response. Check `Graph state.current moderation verdict`, `Graph state.triage decision` and `Graph state.response` against [data-model.md](data-model.md).
- [ ] T005 [P] [US2] Extend the existing cases in `tests/integration/test_triage_graph.py` to verify final responses and silence at the routing confidence boundary.
- [ ] T006 [US3] In `tests/integration/test_reader_graph.py`, exercise Reader with the compiled graph and real question agent using fake model/search results. Verify answer handoff to synthesis, one reply, and silence on a following ordinary message in the same channel. Verify `Graph state.message history` and current-message field reset as defined in [data-model.md](data-model.md).

**Checkpoint**: Run the full offline suite and review.

## 3. Eval suite

**Goal**: Measure final user-facing behavior with live models and simulated Discord delivery.

- [ ] T007 [P] Create `evals/reader_004.json` with 20 ordinary-chat and 20 reply-worthy messages, including violations, questions, search and 10 actionable-to-silent sequences within those counts. Include a moderation request to check unconfirmed action claims. Follow [data-model.md](data-model.md) for `Eval case.unique ID`, `Eval case.ordered synthetic messages`, `Eval case.expected outcome per message` and `Eval case.review guidance`.
- [ ] T008 [P] Implement `scripts/eval_reader.py` using Reader and the actual graph, capturing simulated replies and observed routes. Validate the Eval case fields in [data-model.md](data-model.md); use fresh channels per case and shared channels within sequences. Emit `Eval result.case/message ID`, `Eval result.observed route`, `Eval result.verdict`, `Eval result.replies captured by the simulated message`, `Eval result.execution error` and `Eval result.model identifier` as defined in [data-model.md](data-model.md).
- [ ] T009 Add SC-001-004 scoring and human review to `scripts/eval_reader.py`, following `Eval result.Semantic review` in [data-model.md](data-model.md). Test scoring, errors and pending reviews together in `tests/unit/test_reader_eval.py`. Report denominators and unsupported moderation outcomes. Save results even on execution failures.

**Checkpoint**: Review labels and runner and run the offline suite before paid calls.

- [ ] T010 Run the opt-in eval after review, save `evals/results/reader_004_baseline.json`, and review reply relevance, moderation explanations, silence, stale replies and unconfirmed action claims. Record SC-005 from the unit suite and report unmet or unreviewed criteria using `specs/004-automatic-replies/quickstart.md`.

## Dependencies and delivery

T001 -> unit tests (T002-T003) -> integration tests (T004-T006) -> eval suite (T007-T010). The offline suites form the MVP. T004/T005 and T007/T008 can be developed independently within their respective groups. Each story has independent coverage through moderation routing (US1), answering/silence (US2), and message isolation (US3).
