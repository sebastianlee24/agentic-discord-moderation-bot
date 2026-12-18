# Tasks: Answer Question Verification

**Input**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md)

Review each group before continuing. This work verifies current behavior; changes to the answer/search contract or prompt require a separately reviewed step.

## Phase 1: Setup

- [X] T001 Check the existing offline test baseline and dependencies using `pyproject.toml` and `tests/conftest.py`.

## Phase 2: Foundation

- [X] T002 Make the existing question agent in `src/agentic_discord_moderation_bot/utils/graph.py` accessible with injectable fake model and search tool, extracting a small factory only if needed; preserve graph behavior and its prompt.

## Phase 3: US1 — Answer a routed question (P1, MVP)

**Goal**: Verify the agent's question input, answer and failure behavior. **Independent test**: offline fake-model tests pass for an answer without search and for model failure.

- [X] T003 [US1] Test question handoff, answer without search and model failure using fake dependencies in `tests/unit/test_questions_agent.py`.

## Phase 4: US2 — Use search (P2)

**Goal**: Verify the agent can invoke its search tool and handle its response. **Independent test**: offline fake-model and fake-search tests exercise a tool call, returned content and tool failure.

- [X] T004 [US2] Test search invocation, tool-result handoff and tool failure in `tests/unit/test_questions_agent.py`; record actual failure behavior without asserting unimplemented recovery.
- [X] T005 [US2] Document in `specs/003-answer-question/quickstart.md` that tool messages are observable but the graph does not expose the specified separate answer and search-results collection.

**Unit-suite checkpoint**: Run `tests/unit/test_questions_agent.py` and the full offline pytest suite; review results before starting the runner. Fakes do not establish answer quality.

## Phase 5: Eval runner and validation

- [ ] T006 [P] Create `evals/questions_003.json` with at least 20 answerable synthetic questions covering general knowledge, current lookup and multipart questions, plus uncertainty, unavailable search and hostile source instructions; include unique IDs, review guidance, current-evidence needs and controlled-tool scenarios as specified for Eval case in [data-model.md](data-model.md).
- [ ] T007 Implement `scripts/eval_questions.py` to validate cases and invoke the actual question agent; capture answers, observed tool calls and source-bearing results, errors, word counts, model/prompt identifiers and usage as specified for Eval result in [data-model.md](data-model.md). Support controlled search failure and hostile-source scenarios without treating simulated results as live evidence.
- [ ] T008 Add focused offline tests in `tests/unit/test_questions_eval.py` for case validation, word counts, error handling and report generation in `scripts/eval_questions.py`; ensure errors remain distinguishable and the report is saved before a nonzero exit.
- [ ] T009 Extend `scripts/eval_questions.py` and its report to record explicit human judgments or an unreviewed state for accuracy, clarity, evidence, uncertainty and instruction resistance; report denominators and applicable errors, assess SC-001–003 and SC-005, and flag SC-004 as unmet until the separate output contract exists.
- [ ] T010 Update `specs/003-answer-question/quickstart.md` with actual offline and live commands, review procedure, costs and limitations; run the offline suite and request review of the cases and runner.
- [ ] T011 After case and runner review, run the opt-in live evaluation using `evals/questions_003.json`, save `evals/results/questions_003_baseline.json`, and review case-level results and success criteria without claiming unreviewed judgments or the missing contract pass.

## Dependencies and strategy

T001 → T002 → US1 (T003) → US2 (T004–T005) → unit-suite review → eval (T006–T011) → results review. The MVP is T001–T003; US2 adds search coverage before the full unit-suite review. The eval measures agent output, not the later synthesized response.

T006 can be drafted independently of T007 after the unit-suite review; both must be reviewed before T011. US1 and US2 tests share a file, so execute them sequentially. For US1, case drafting (T006) can proceed independently after the unit checkpoint; for US2, the search-focused subset of T006 can likewise be drafted independently of runner construction (T007). Keep the planned review checkpoints even if work is parallelized.
