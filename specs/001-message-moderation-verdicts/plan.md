# Implementation Plan: Message Moderation Verdicts

**Branch**: `001-message-moderation-verdicts` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: Revised retrospective specification for spec 001. This plan covers its verification baseline and conditional reason contract. Full graph integration verification belongs to a later step of roadmap item 3.

## Summary

Establish fast unit tests for moderation verdict validation and the `moderation_check` node, then a small live-model evaluation with reviewed synthetic examples. A clean verdict may have a null reason and should usually do so; a flagged verdict needs a non-blank reason. Keep failures visible instead of converting them to clean. Refine only the moderation prompt against the evaluation baseline, with human review between small implementation steps.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: Pydantic v2, LangGraph, LangChain, langchain-openai; existing `gpt-6-luna` configuration

**Storage**: No application storage. Synthetic evaluation cases and summary results are local files.

**Testing**: pytest for deterministic unit tests; separate opt-in live evaluation against reviewed cases

**Target Platform**: Private Discord bot, developed on Windows

**Project Type**: Python application with a LangGraph workflow

**Performance Goals**: Avoid unnecessary clean-reason output; report clean/null rate and model usage where available

**Constraints**: No network or API cost in ordinary pytest runs; no new provider or evaluation service required

**Scale/Scope**: One moderation node; at least 20 reviewed single-message cases and 10 reviewed flagged-then-clean sequences, as specified

## Constitution Check

*GATE: Pass before research; rechecked after design.*

| Principle | Check |
| --- | --- |
| Autonomous moderation | Covers the existing moderation verdict without adding enforcement actions. |
| Measurable AI behavior | Combines deterministic validation and node tests with reviewed live-model cases and explicit metrics. |
| Privacy and data use | Uses synthetic messages; no Discord log is copied into the dataset. The user's example is paraphrased. No new retention or access path is introduced. |
| Simple implementation | Uses existing Pydantic and pytest. A small node extraction creates an isolated test seam without changing graph routing. |
| Practical cost | Live runs are opt-in and use the current Luna model; clean/null rate and usage are recorded. |
| Workflow | Revised spec and plan were reviewed before implementation; steps below are individually reviewable. |

Post-design check: all gates still pass. No exception is needed.

## Design and review steps

1. **Contract and schema**: Review the revised spec. Change `ModerationFlag.reason` to nullable and validate the cross-field rule: flagged requires a non-blank reason; clean permits null or non-blank text. Reject blank text for either verdict. Unit tests cover omitted/null reasons, empty and whitespace reasons, verdict labels, and confidence bounds. Review this change before node work.
2. **Node unit tests**: Extract the nested moderation node into a small callable with an injected structured model. Use a fake model to verify that only the latest message content is sent, the returned `ModerationFlag` is placed in state, and model/validation failures propagate. Avoid assertions on exact prompt wording. Review the extraction and tests.
3. **Evaluation fixture and runner**: Prepare at least 20 synthetic, human-reviewed single-message cases with clean and flagged labels, including a paraphrase of the prompt-refinement chat example, ordinary information requests, quoted offensive language, and mixed question/violation cases. Prepare 10 separate flagged-then-clean sequences. Add an explicit, opt-in runner using the current model. Record per-case outputs, prompt/model identifiers, label accuracy, false positives, false negatives, clean/null rate, and flagged-reason review notes. Do not make live calls during pytest. Review labels before the first live run.
4. **Baseline and prompt decision**: Run the reviewed cases and inspect failures. If clean reasons or label errors warrant a prompt change, change only the moderation prompt and rerun the same cases; compare quality, clean/null rate, and measured output tokens. If the baseline already meets the target, retain the prompt and record why. Add a small untouched holdout before future prompt tuning to detect overfitting.
5. **Later graph integration**: In the roadmap's graph step, invoke the compiled graph with consecutive messages and check that prior flagged verdicts do not affect later clean verdicts. Keep these 10 sequence cases tied to SC-003.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-moderation-verdicts/
  spec.md
  plan.md
  research.md
  data-model.md
  quickstart.md
  tasks.md                  # Later speckit-tasks phase
```

### Source Code (repository root)

```text
src/agentic_discord_moderation_bot/utils/
  model.py                  # Conditional reason validation
  moderation.py             # Moderation prompt and node factory
  graph.py                  # Graph wiring and routes
tests/
  conftest.py               # Shared fake model
  unit/
    test_moderation_flag.py # Schema unit tests
    test_moderation_node.py # Fake-model node tests
    test_moderation_eval.py # Deterministic scorer tests
  integration/
    test_moderation_graph.py # Planned compiled-graph tests
evals/
  moderation_001.json       # Reviewed synthetic cases (planned)
scripts/
  eval_moderation.py        # Opt-in live runner (planned)
```

**Structure Decision**: Keep moderation behavior together in `utils/moderation.py`, graph wiring in `utils/graph.py`, and group pytest tests by unit or integration behavior. The live eval runner and synthetic cases remain outside pytest.

No `contracts/` artifact is needed: the planned work changes an internal graph node and Pydantic state value, not a public API or command interface. The internal verdict rules are documented in [data-model.md](data-model.md).

## Complexity Tracking

No constitution violations.
