# Implementation Plan: Answer Question Verification

**Branch**: `main` (current) | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

## Summary

Add a small offline pytest suite for `questions_agent` and an opt-in model evaluation patterned after spec002. Review each step before proceeding. Extract only the seam needed to exercise the agent independently, preserving behavior.

## Technical Context

Python 3.12; pytest, LangChain, LangGraph and Tavily. Synthetic JSON cases and local results; no new services or dependencies. Unit tests use fake models and search tools without network calls. The optional live eval uses model and search services and incurs cost. Scope is the answering agent, not triage or response synthesis.

## Constitution Check

Pass before research and after design: representative evaluation and deterministic checks measure behavior; synthetic cases and environment-based secrets protect privacy; existing tools and optional live calls limit complexity and cost; each step gets human review. The spec is retrospective and existing gaps remain visible. No exceptions.

## Project Structure

- `src/agentic_discord_moderation_bot/utils/graph.py`: current agent construction; extract a small factory only if needed for injection.
- `tests/unit/test_questions_agent.py`: focused offline agent checks.
- `evals/questions_003.json`, `scripts/eval_questions.py`: planned synthetic cases and opt-in runner.
- `specs/003-answer-question/{research,data-model,quickstart}.md`: compact design references. No external interface is introduced, so no contracts directory is needed.

## Design and review steps

1. **Unit suite**: Make the agent testable with a fake model and search tool. Check question handoff, an answer without search, a search call and returned tool content, and model/tool failure behavior. Test observed behavior without claiming semantic quality from fakes. Review.
2. **Known spec gap**: The agent currently returns messages to the graph, not a separate answer and search-results collection; synthesis then produces another response. Record this contract gap and distinguish tool messages observed during evaluation from results formally returned by the graph. Do not implement production contract or prompt changes without a separately reviewed step.
3. **Eval runner**: Add at least 20 reviewed answerable synthetic questions, including knowledge, current lookup and multipart cases, plus uncertainty, unavailable search and source-instruction cases. Run the agent itself, capturing answer, tool calls/results with source identifiers where available, errors, model/prompt identifiers and usage. Count words automatically; use explicit human review for accuracy, standalone clarity, evidence sufficiency, uncertainty and instruction resistance. Report denominators and failures; assess SC-001–003 and SC-005 against their targets, and report SC-004 as unmet until the separate output contract exists. Save case-level results before a nonzero exit on execution errors. Review cases and runner before the opt-in live run; review results afterward.

