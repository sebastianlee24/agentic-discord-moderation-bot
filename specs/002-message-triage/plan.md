# Implementation Plan: Message Triage Verification

**Branch**: `001-message-moderation-verdicts` (current) | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

## Summary

Add a small, offline pytest suite for triage and an opt-in model evaluation patterned after spec001. Review each step before proceeding. The current node and routing are nested in `utils/graph.py`; extract only the seams needed for isolated tests, preserving behavior.

## Technical Context

Python 3.12; pytest, Pydantic, LangGraph and the existing structured model. Synthetic JSON fixtures and local result files; no new services or dependencies. Offline tests make no model calls. The live eval is optional and incurs model costs. Scope: one triage node and its route; downstream features are excluded.

## Constitution Check

Pass before research and after design: the suite measures routing without performing moderation; reviewed synthetic cases protect privacy; existing tools keep the work small and affordable; review follows each step. The approved spec is retrospective, and current authorization gaps must remain visible. No exceptions.

## Project Structure

- `src/agentic_discord_moderation_bot/utils/{model,graph}.py`: decision and existing triage logic; a small `triage.py` extraction if needed.
- `tests/unit/test_triage.py`: focused schema, node and routing checks.
- `evals/triage_002.json`, `scripts/eval_triage.py`: planned synthetic cases and opt-in runner.
- `specs/002-message-triage/{research,data-model,quickstart}.md`: compact design references. No external interface is introduced, so no contracts directory is needed.

## Design and review steps

1. **Schema and node**: Test allowed paths and confidence bounds, latest-message input, result propagation and invalid/model failure behavior with the existing fake. Extract the nested node only as needed; no live calls. Review.
2. **Routing**: Extract or otherwise isolate the route and test `none`, both actionable paths at 0.75 and just below, and prior-result independence. Verify failures never enter an actionable path. Review.
3. **Known spec gap**: Authority and bot permissions are not supplied to triage today; the prompt also treats a named third-party question as answerable. Do not claim FR-003/005/006 are satisfied. Record focused expected cases and their failures in the eval; any production context, authorization or prompt change requires a separately reviewed implementation step. Mixed requests require authorized feasible moderation precedence, otherwise an independently answerable question may proceed.
4. **Eval runner**: Add at least 30 reviewed synthetic cases across all three categories, including ordinary chat, unavailable/unknown permissions and mixed requests. Mirror spec001's opt-in runner: record outputs, errors, confidence, model/prompt identifiers and usage; report category accuracy (errors count against total), ordinary-chat no-action rate, and unauthorized/infeasible moderation routing count. Apply the real confidence gate in scoring and identify unsupported context explicitly rather than inventing permissions. Save results before exiting nonzero on model errors. Review labels before running; compare with SC-001–005 without claiming targets pass until measured.
