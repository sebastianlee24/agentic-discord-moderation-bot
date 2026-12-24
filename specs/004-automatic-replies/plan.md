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

### Migration and review steps

1. **Parent and flagged branch.** Move `utils/graph.py` to `graphs/reader.py`. Keep `create_graph`, `reset_state`, `route_moderation`, the moderation check, and the parent checkpointer there. Move `handle_violation` and its agent construction into `graphs/moderation.py`. Compile the child with `BasicBotState` and `checkpointer=False`. Replace the parent's flagged edge with the compiled moderation node and keep `handle_violation` as the child node name. Update Reader's `create_graph` import and the moderation integration test's `create_moderation_agent` and `handle_moderation` patch targets. Review with the existing moderation and Reader tests.
2. **Clean branch.** Move `create_questions_agent`, `route_triage`, `synthesize_response`, and triage wiring into `graphs/help.py`. Compile it with the same state and checkpoint settings as the moderation child. Route clean messages to it and keep the existing `triage`, `analyze_question`, and `synthesize_response` labels, edges, and threshold inside it. Keep the question factory's source intact because the eval hashes it. Move its imports in `scripts/eval_questions.py` and `tests/unit/test_questions_agent.py`. Redirect the affected integration tests and `test_reader_eval.py` to patch `TavilySearch` and `create_agent` where used in `graphs.help`. The Reader unit test continues to patch `cogs.reader.create_graph`. Review with the existing triage, question, and Reader tests.
3. **Verify the migration.** Update `scripts/eval_reader.py` trace collection for one level of nesting so existing reports still list the same workflow steps. Keep eval scoring and historical reports as they are. Check for remaining runtime imports of `utils.graph` and run the [existing offline suite](quickstart.md#workflow-extraction). Test changes are limited to imports and mock targets. Compare the four known eval failures with the baseline.

The state findings and follow-up sequencing are in [data-model.md](data-model.md#state-during-workflow-extraction).

## Reader state redesign

**Branch** `subgraph-refactor` · **Date** 2026-12-24 · **Spec** [FR-011–013](spec.md#functional-requirements)

### Summary and technical context

Rename `BasicBotState` to `ReaderState`. Each graph invocation receives the full `current_message` and a snapshot of earlier messages from the same channel. Reader owns the bounded conversation window and passes a per-run trace through runtime context. The existing compiled help and moderation subgraphs remain the two workflow branches.

Use Python 3.12, LangGraph 1.1.6, LangChain 1.2.15, and py-cord 2.7.1 as installed. History and run details are process-local. Retain up to 20 prior messages by count. Use offline pytest and a representative synthetic Reader eval with the configured model and simulated Discord delivery. See [research](research.md#reader-state-redesign) for the checkpoint and schema decisions.

### Constitution check

Pass before research and after design. Moderation policy, action guards, and triage thresholds stay as defined in their owning specs. History serves same-channel follow-ups and expires on eviction or restart. Run details remain local to one handler invocation. Tests cover changed boundaries and representative model behavior. The design uses installed libraries and introduces no database, logging sink, or external interface changes.

### Project structure and review increments

1. **State and invocation.** Update `utils/state.py`, the Reader and its graph builders, and the triage and moderation node inputs. Require `current_message`, remove the three unused flags, and use explicit synthesis inputs. Start each graph invocation with fresh state so the prior message's verdict, triage result, and reply cannot carry over. Remove the reset node after that change. Update direct callers, including `eval_moderation.py`, `eval_moderation_006.py`, `eval_triage.py`, and `eval_questions.py`. Keep the query cog and the standalone question-agent factory contract intact.
2. **Conversation history.** Keep the last 20 prior messages in Reader by channel ID and pass a snapshot as graph input. This supplies context across invocations without restoring the previous invocation's entire state. Give the help branch an adapter for the question agent. Serialize same-channel processing through reply delivery so overlapping events cannot overwrite the window or reuse an unsent reply. Different channels can still proceed independently.
3. **Run details.** Add a caller-owned `RunTrace` to Reader's runtime context. Capture the decisions, tool lifecycle, and Discord action attempts using the [data model](data-model.md#reader-state-redesign). Update Reader eval fixtures with message metadata and simulated reply IDs. Preserve existing failure propagation and review an interrupted run before proceeding.
4. **Verification.** Follow the [validation guide](quickstart.md#reader-state-redesign). Compare case-level behavior with the extraction baseline, accounting for removal of the reset step. Keep historical reports and dataset labels intact.
