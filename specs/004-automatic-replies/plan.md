# Implementation Plan: Automatic Replies Verification

**Branch**: `main` (verification baseline) | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

## Summary

Verify the Reader cog and compiled graph with a small offline suite and an opt-in end-to-end eval. Reuse the component and routing coverage from specs 001-003. Review each step before proceeding.

## Technical Context

Python 3.12, pytest, py-cord and LangGraph. Offline tests use fake models, search and Discord messages. The live eval uses the configured model and search with synthetic messages and simulated Discord delivery. Existing dependencies and local JSON reports suffice.

## Constitution Check

Pass before research and after design. Synthetic cases, offline tests and opt-in model calls satisfy privacy, cost and verification principles. Implementation will proceed on a feature branch after plan review.

## Project Structure

- `tests/unit/test_reader.py`: Reader decisions and reply delivery.
- `tests/integration/`: extend existing graph tests and add `test_reader_graph.py` for the missing handoffs.
- `evals/reader_004.json`, `scripts/eval_reader.py`: end-to-end cases and runner.

## Design and review steps

1. **Unit suite**: Mock the graph and test bot-message filtering, human-message invocation with the correct channel, reply versus silence, and propagation of graph or delivery failures. Review.
2. **Integration suite**: Extend existing compiled-graph route and sequence tests to verify moderation priority, response clearing and failure propagation. Add a focused Reader-to-graph test using real nodes with fake models and search, covering question-to-synthesis handoff and subsequent silence in the same channel. Review.
3. **Eval suite**: Run the real graph through Reader with simulated Discord messages. Review 20 ordinary-chat messages, 20 messages warranting replies (violations and questions), and 10 actionable-to-silent sequences reused within those cases. Include flagged questions and search-backed answers, plus a moderation request checked for unconfirmed action claims. Capture routes, reply counts/text and errors; score silence, moderation priority, stale replies and reply relevance against SC-001-004. Use human review for reply quality and the unit suite for SC-005. Save a case-level baseline with model identifiers. Review cases and runner before live calls.

Severity-based moderation and confirmed action execution are outstanding spec gaps. Record unsupported outcomes and preserve observed failures for review.

## Workflow extraction

**Refactor branch** `subgraph-refactor`.

Extract the two branches as compiled subgraphs under the existing moderation gate. Spec 004 owns orchestration. Specs 001 through 003, 006, and 007 still define the behavior called by that workflow. Contextual offense review, new moderation actions, and state or logging redesign are outside this refactor.

### Technical context

Python 3.12, LangGraph 1.1.6 in the current environment, LangChain, py-cord, Tavily, and pytest. The parent restores history using the Discord channel ID as its thread ID. Each child reads the restored state through shared channels, and its updates merge into the same channel's parent state. Validation uses the existing fake models, Discord objects, and search tool.

### Constitution check

Pass before research and after design. The change adds two compiled graphs and preserves model calls, moderation policy, data retention at the parent, and external interfaces. Offline behavior checks cover the orchestration change. The implementation proceeds in small reviewable steps.

### Package layout

Under `src/agentic_discord_moderation_bot/`:

```text
graphs/
  __init__.py
  reader.py      # create_graph, reset, moderation check wiring, branch selection
  moderation.py  # flagged branch and existing enforcement adapter
  help.py        # triage, question agent, and reply synthesis
```

Keep the classifier, moderation agent and tools, triage classifier, models, and shared state in `utils/` during this split. The top-level package gives orchestration a dedicated home with a small import change for Reader, eval scripts, and test patch targets.

### Review steps

1. Move the parent builder into `graphs/reader.py`. Extract the flagged branch into `graphs/moderation.py` and register its compiled graph as one parent node. Preserve the severity-bearing verdict, existing action handling, and the structured outcome.
2. Extract the clean branch into `graphs/help.py` and register its compiled graph as one parent node. Preserve the triage threshold, silent route, moderation-command synthesis route, question search, and reply synthesis. Update affected imports and patch targets. Check existing route tracing with the nested topology.
3. Compare the results against the [offline baseline](quickstart.md#workflow-extraction). Review each extraction before proceeding. Record the Reader eval's existing flagged-route scoring mismatch separately from topology regressions.

The state findings and follow-up sequencing are in [data-model.md](data-model.md#state-during-workflow-extraction).
