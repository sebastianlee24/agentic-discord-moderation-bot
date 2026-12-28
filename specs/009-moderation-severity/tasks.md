---
description: "Implementation tasks for contextual moderation severity"
---

# Tasks: Contextual Moderation Severity

**Input** [Plan](plan.md), [specification](spec.md), [data model](data-model.md), [Reader behavior](contracts/reader-moderation.md), [research](research.md), and [validation guide](quickstart.md)

**Format** `[ID] [P?] [Story?] Description and file paths`. Parallel tasks can be reviewed independently at the indicated points below.

## Phase 1 — Setup

Use the current Python environment, dependencies, and test layout. Project setup is already complete.

## Phase 2 — Foundations

- [X] T001 [P] Add the nullable output JSON column to the packaged v3 schema in `src/agentic_discord_moderation_bot/storage/schema.sql` and add the transactional v2 → v3 migration in `src/agentic_discord_moderation_bot/storage/database.py`. Chain the existing v1 → v2 upgrade and preserve prior rows. See [data-model.md](data-model.md#stored-run) for `reader_runs.graph_outputs_json`.
- [X] T002 [P] Define `SeverityAssessment` in `src/agentic_discord_moderation_bot/utils/model.py` and add its sole optional state entry in `src/agentic_discord_moderation_bot/utils/state.py`. Use [data-model.md](data-model.md#severityassessment) for `SeverityAssessment.result`, `SeverityAssessment.score`, `SeverityAssessment.rationale`, `SeverityAssessment.failure_code`, and `ReaderState.severity_assessment`.

## Phase 3 — User Story 1: Receive a proportionate moderation response (P1, MVP)

**Goal** Confirm and score genuine offenses, clear contextual false positives, and retain both decisions.

**Independent check** Run Reader with stubbed decisions and Discord actions. An initially clean message bypasses assessment. A confirmed low score, including zero, reaches enforcement, a clean override returns to the ordinary help path once, and a failed assessment ends without action. Inspect SQLite for the original flag and assessment.

### New assessment agent and node

- [ ] T003 [P] [US1] Build the assessment agent in `src/agentic_discord_moderation_bot/utils/severity_agent.py` using the existing model, explicit native structured output, and an empty tool list. Supply only the current message, flag reason, and existing recent history as evidence. Use the successful outcomes and rationale rules in [data-model.md](data-model.md#severityassessment) for `SeverityAssessment.result`, `SeverityAssessment.score`, and `SeverityAssessment.rationale`.
- [ ] T004 [US1] Add the `assess_severity` node function in `src/agentic_discord_moderation_bot/graphs/moderation.py`. Bound the agent invocation, validate its output, propagate cancellation, and emit only the typed assessment. Map expected timeout, model, and validation failures to the node-owned result and sanitized code in [data-model.md](data-model.md#severityassessment) for `SeverityAssessment.result` and `SeverityAssessment.failure_code`. Leave graph registration for T008.

### Existing feature edits

#### Spec 001 — Preliminary verdict

- [ ] T005 [P] [US1] Remove severity and its validation from `ModerationFlag` in `src/agentic_discord_moderation_bot/utils/model.py` and remove severity and punishment instructions from `moderation_check` in `src/agentic_discord_moderation_bot/utils/moderation.py`. Retain the current-message input and the preliminary fields in [data-model.md](data-model.md#preliminary-verdict) for `ModerationFlag.verdict`, `ModerationFlag.confidence`, and `ModerationFlag.reason`.

#### Spec 006 — Deletion and private warning

- [ ] T006 [P] [US1] Update `handle_moderation` and `run_moderation_agent` in `src/agentic_discord_moderation_bot/utils/moderation_agent.py` to accept the confirmed score explicitly and pass it to the enforcement agent. Keep the initial flag reason for the warning and preserve independent deletion and warning attempts and the deletion fallback.

#### Spec 007 — Proportional timeout

- [ ] T007 [US1] Update the timeout instructions in `src/agentic_discord_moderation_bot/utils/moderation_agent.py` to use the explicit assessment score. Preserve the existing timeout policy and 1, 5, and 10 minute choices.

### New graph wiring

- [ ] T008 [US1] Wire `START` to `assess_severity` in `src/agentic_discord_moderation_bot/graphs/moderation.py`. Route confirmed assessments to `handle_violation` and pass their validated score to enforcement. Route clean and failed assessments to the subgraph end without creating an enforcement outcome.
- [ ] T009 [P] [US1] Update `route_moderation` in `src/agentic_discord_moderation_bot/graphs/reader.py` to treat a clean assessment as an allow. Add a conditional edge on the moderation subgraph's exit. Delegate clean overrides to the same `route_moderation` function and send other results to Reader `END`. Exclude moderation from the exit edge map.

### Spec 008 — Reader output persistence

- [ ] T010 [P] [US1] Update the run writer in `src/agentic_discord_moderation_bot/storage/runs.py` to save the original verdict columns and the full JSON-mode assessment under `severity_assessment` in one write. Use [data-model.md](data-model.md#stored-run) for `reader_runs.graph_outputs_json` and `reader_runs.moderation_severity`, including the scalar projection for confirmed assessments.
- [ ] T011 [US1] Capture the `assess_severity` stage and typed output in `src/agentic_discord_moderation_bot/cogs/reader.py` and pass it to the run writer before finalizing. Retain the assessment from callbacks if a later graph node fails.

### Basic functionality checks

- [ ] T012 [US1] Update the affected fixtures and assertions for the verdict and score handoff in `tests/unit/test_moderation_flag.py`, `tests/unit/test_moderation_node.py`, and `tests/unit/test_moderation_agent.py`. Extend existing coverage in `tests/integration/test_moderation_graph.py`, `tests/integration/test_reader_graph.py`, and `tests/integration/test_reader_storage.py` for confirmation, clean override with a reply or silence, failure without enforcement, and verdict/assessment persistence after upgrade. Update any remaining callers' fixtures that supplied the old verdict score.

- [ ] T013 [US1] Adapt the existing `scripts/eval_moderation_006.py` runner and its affected assertions in `tests/unit/test_moderation_006_eval.py`. Use the production assessment for the score and rationale, preserve the original verdict in results, and gate simulated enforcement on confirmation. Keep `evals/moderation_006.json` and the existing severity comparisons and simulated actions.

## Final phase — Validation

- [ ] T014 Run the focused checks and the existing simulated-action eval in `specs/009-moderation-severity/quickstart.md`. Record the comparison by case ID in the existing eval report directory and review ordering and rationale against the spec.

## Dependencies & Execution Order

- T001 and T002 can proceed independently. Complete both before the end-to-end cutover.
- T003 follows T002. T004 follows T003. T005 can proceed alongside T003 once T002 is complete.
- T006 can proceed alongside T003–T005. T007 follows T006. T008 integrates T004–T007. T009 can be drafted against T002 in parallel with the moderation subgraph work.
- T010 follows T001 and T002 and can proceed alongside T009. T011 follows T004 and T010. T012 and T013 verify the connected changes before T014.

## Implementation Strategy

Review the assessment contract, agent, and node first. Review the edits to existing features and the graph wiring as separate diffs, then land the cutover together so enforcement, storage, and eval callers agree on where the score lives. The single P1 story is the MVP. Validate it with the existing test files and moderation eval.
