---
description: "Small, dependency-ordered tasks for spec 001 moderation verdict verification"
---

# Tasks: Message Moderation Verdicts

**Input**: Design documents in `specs/001-message-moderation-verdicts/`

**Tests**: Explicitly requested by spec 001 and the reviewed plan. Ordinary pytest runs use a fake model; live model calls are opt-in.

**Organization**: Tasks follow the two user stories. Each checkpoint is a small review point, not an instruction to implement the whole phase at once.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can be prepared in parallel with another marked task because it edits a different file and has no unmet dependency.
- **[Story]**: Maps a task to the numbered user story in `spec.md`.
- Paths are relative to the repository root.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Make the existing pytest extra and validation command explicit. No new package is required.

- [X] T001 Document `uv sync --extra dev --locked` and `uv run --extra dev pytest -q` in specs/001-message-moderation-verdicts/quickstart.md.

---

## Phase 2: Foundational (Blocking Prerequisite)

**Purpose**: Provide a network-free stand-in for the structured moderation model used in both stories.

- [X] T002 Add a minimal async fake structured model that records inputs and can return a result or raise an error in tests/conftest.py.

**Checkpoint**: Tests can exercise moderation without a provider key or API call.

---

## Phase 3: User Story 1 - Identify rule-breaking messages (Priority: P1) MVP

**Goal**: Produce a validated verdict and establish a reviewed, measurable model baseline for clear violations and clean messages.

**Independent Test**: Run schema and node tests with a fake model, then run the separate live eval on at least 20 reviewed synthetic messages; inspect verdict labels, flagged reasons, and clean/null rate.

### Slice A: verdict schema (review together)

- [X] T003 [US1] Write failing pytest cases for clean reason omitted/null/non-blank, flagged reason non-blank, invalid blank reasons, allowed verdicts, and confidence bounds in tests/unit/test_moderation_flag.py.
- [X] T004 [US1] Implement the `ModerationFlag.verdict`, `ModerationFlag.reason`, and `ModerationFlag.confidence` contract from specs/001-message-moderation-verdicts/data-model.md in src/agentic_discord_moderation_bot/utils/model.py; verify T003 passes before continuing.

### Slice B: moderation node (review together)

- [X] T005 [US1] Write failing fake-model tests for one current message, returned verdict state, and surfaced model/invalid-output failures in tests/unit/test_moderation_node.py.
- [X] T006 [US1] Extract a testable moderation node and implement `Message under assessment.content` from specs/001-message-moderation-verdicts/data-model.md in src/agentic_discord_moderation_bot/utils/moderation.py; wire it in src/agentic_discord_moderation_bot/utils/graph.py and verify T005 passes.

### Slice C: labeled evaluation and scorer (review labels before live run)

- [X] T007 [P] [US1] Draft at least 20 invented, balanced cases in evals/moderation_001.json using `Synthetic evaluation case.id`, `Synthetic evaluation case.message`, `Synthetic evaluation case.expected_verdict`, `Synthetic evaluation case.conduct_concern`, and `Synthetic evaluation case.tags` as defined in specs/001-message-moderation-verdicts/data-model.md; include the paraphrased prompt-refinement example and submit labels for human review.
- [X] T008 [P] [US1] Write deterministic tests for exact-label scoring, false-positive/false-negative counts, and clean/null rate in tests/unit/test_moderation_eval.py.
- [X] T009 [US1] Implement an opt-in Luna runner and deterministic scorer for reviewed evals/moderation_001.json in scripts/eval_moderation.py; write per-case outputs and summary metrics, and make T008 pass without live calls.

### Slice D: live baseline and prompt refinement (review results)

- [X] T010 [US1] After label review, run the unchanged moderation prompt and record a baseline with per-case failures, model/prompt identifiers, and token usage when available in evals/results/moderation_001_baseline.json.
- [X] T011 [US1] Decide whether baseline results warrant changing the clean-reason instruction in src/agentic_discord_moderation_bot/utils/moderation.py; if so, rerun into evals/results/moderation_001_refined.json and compare quality and token usage; otherwise document the no-change decision in specs/001-message-moderation-verdicts/research.md.

**Checkpoint**: Review T003–T004 together, then T005–T006, then the dataset/runner, then baseline/prompt comparison. SC-002, SC-004, and SC-005 are reported; a prompt change is kept only after inspecting label regressions.

---

## Phase 4: User Story 2 - Keep verdicts specific to each message (Priority: P2)

**Goal**: Show that a prior flagged message or verdict does not determine the current verdict.

**Independent Test**: Feed prior flagged context followed by an unrelated clean message to the node, then execute at least 10 reviewed flagged-then-clean sequences through the later compiled-graph integration harness.

### Slice A: node isolation

- [X] T012 [US2] Add a fake-model test with earlier messages and a prior flagged verdict; assert that only the latest message reaches moderation in tests/unit/test_moderation_node.py.

### Slice B: compiled-graph sequences (later graph-focused session)

- [X] T013 [US2] Draft and review 10 synthetic flagged-then-clean pairs with distinct thread IDs and expected later `clean` verdicts in evals/moderation_001_sequences.json.
- [X] T014 [US2] Add a parameterized compiled-graph regression test for the 10 reviewed flagged-then-clean sequences, using a fake model and a shared thread per sequence, in tests/integration/test_moderation_graph.py.
- [X] T015 [US2] Verify T012 and T014 pass; if either exposes carryover, fix only the moderation state handling in src/agentic_discord_moderation_bot/utils/graph.py and rerun the spec 001 pytest files.

**Checkpoint**: T014 belongs to the later graph integration step in roadmap item 3; T012 gives an earlier node-level isolation check. SC-003 is complete only after the 10 compiled-graph sequences pass.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Make the validation path repeatable and record what the baseline actually showed.

- [X] T016 Update commands and expected outputs for the implemented suite and eval runner in specs/001-message-moderation-verdicts/quickstart.md.
- [X] T017 Record achieved versus unmet SC-001 through SC-005 and any remaining limitations in specs/001-message-moderation-verdicts/research.md.

---

## Dependencies & Execution Order

- Setup T001 and foundation T002 precede story work.
- US1 order: T003 → T004; T005 → T006; T007 and T008 may be prepared independently after T002; T007 + T008 → T009 → reviewed labels → T010 → T011.
- US2 depends on the extracted node (T006): T012 and T013 can proceed independently; T013 → T014; T015 is conditional on an observed failure. The full-graph test is intentionally deferred to the later graph-focused session.
- At the owner's request, T010–T011 ran after T012–T017 and review of the full fast suite. The baseline met the clean/null target, so no prompt change or second run was warranted.

### Parallel Opportunities

- After T002, T007 (`evals/moderation_001.json`) and T008 (`tests/unit/test_moderation_eval.py`) can be prepared in parallel; neither changes the other's file.
- After T006, T012 (`tests/unit/test_moderation_node.py`) and T013 (`evals/moderation_001_sequences.json`) can be prepared in parallel.
- The user prefers sequential implementation with review, so [P] identifies independence, not a requirement to work concurrently.

### Parallel Example: User Story 1

```text
T007: Draft reviewed case data in evals/moderation_001.json.
T008: Specify scorer behavior in tests/unit/test_moderation_eval.py.
```

### Parallel Example: User Story 2

```text
T012: Test latest-message isolation in tests/unit/test_moderation_node.py.
T013: Draft sequence cases in evals/moderation_001_sequences.json.
```

## Implementation Strategy

1. Finish T001–T002, then implement US1 in the review groups shown at its checkpoint. The first code increment is T003–T004 only.
2. Keep all live runs outside pytest. Review labels before T010, and inspect each output rather than relying on aggregate accuracy alone.
3. Complete US2's node test, then use the later graph integration harness for its 10-sequence requirement. Run the full fast suite after any graph change.
4. Record the achieved success criteria and limitations before calling spec 001 complete.
