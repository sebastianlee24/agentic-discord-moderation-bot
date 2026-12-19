# Implementation Plan: Automatic Replies Verification

**Branch**: `main` (current) | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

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
