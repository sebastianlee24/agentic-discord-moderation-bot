# Implementation Plan: Contextual Moderation Severity

**Branch** `009-moderation-severity` | **Date** 2026-12-27 | **Spec** [spec.md](spec.md)

## Summary

Move severity out of preliminary detection and into an assessment step before enforcement. The assessment can clear a flag or confirm it with a score. Store the complete typed result alongside the original flag.

## Technical Context

| Area | Plan |
| --- | --- |
| Runtime | Python 3.12, LangChain, LangGraph, py-cord |
| Storage | Reader SQLite via aiosqlite. One additive migration for a JSON output column |
| Testing | Existing pytest files and the Spec 006 moderation eval with simulated actions |
| Scope | Reader graph plus direct consumers of the moved score and Reader persistence |
| Cost | One additional bounded model call per flagged message, using the existing recent-history snapshot |

## Constitution Check

Pre-design and post-design gates pass. The spec defines when autonomous actions can occur. Existing synthetic model cases and focused offline checks cover the changed behavior. Assessment uses existing guild data under the current retention policy, with rationale paraphrased to avoid copying history into the run output. The design uses existing dependencies and keeps the extra model call on the flagged path. Review the plan before implementation and review each slice below before proceeding to the next.

## Project Structure

- Existing detection and action consumers live in `src/agentic_discord_moderation_bot/utils/`.
- The assessment node and routing live in `src/agentic_discord_moderation_bot/graphs/`.
- Run output capture and persistence live in `cogs/reader.py` and `storage/` under the same package.
- Design references are [research](research.md), [data model](data-model.md), [Reader behavior](contracts/reader-moderation.md), and [validation](quickstart.md).

## Existing feature edits

### Spec 001 — Preliminary verdict

Remove `severity` and its validator from `ModerationFlag` (the repository's verdict model). Remove severity and response directives from `moderation_check`'s prompt. Keep its current-message input, policy criteria, flag/allow output, reason, and confidence. Adjust existing flag and node tests.

### Spec 006 — Deletion and private warning

Pass validated assessment severity through `handle_violation` to the existing moderation agent as an explicit input. Keep the original flag as the warning reason and preserve independent deletion and warning attempts, tool behavior, and the existing deletion fallback for confirmed offenses.

### Spec 007 — Proportional timeout

Point the existing timeout instructions at the assessment score. Keep the lower-severity response and 1, 5, and 10 minute timeout choices. Assessment failure exits before any action, per Spec 009. Update the existing Spec 006/007 eval runner to source severity from the assessment and keep its existing dataset and simulated actions.

### Spec 008 — Reader storage

Capture the assessment through Reader's existing node-output callbacks. In the existing run finalization, write the initial verdict and generated outputs before marking the run finished. Stop reading severity from the flag. Keep the existing scalar severity as a compatibility projection from confirmed assessments.

Add nullable `reader_runs.graph_outputs_json` with a one-time schema v3 migration. Save the complete validated model under `severity_assessment`, without mapping its individual fields to SQL columns. Keep old runs readable and preserve their scalar scores. Follow the existing initialization transaction for v1 → v2 → v3 and v2 → v3, and package v3 for fresh databases. No output backfill.

## New graph work

### State

Add `SeverityAssessment` and one optional `ReaderState.severity_assessment` entry. Validate the clean, confirmed, and unsuccessful outcomes as specified in the [data model](data-model.md).

### Assessment agent

Use the existing model with LangChain `create_agent`, explicit native structured output, and an empty tool list. Supply the current message, flag reason, and existing `recent_history` as evidence. Keep the model input isolated from Discord actions and the helper's work messages.

### Assessment node

Add `assess_severity` immediately before `handle_violation`. Bound the invocation and validate the model response. Publish only the assessment as a state update. Represent expected model, timeout, and validation failures with a sanitized unsuccessful result and propagate cancellation through the current path.

### Moderation subgraph routing

Start at `assess_severity`. Route a validated confirmation to `handle_violation`, and route clean or unsuccessful assessments to the subgraph end. Only the handler creates `moderation_outcome`, which represents enforcement.

### Reader routing

Use one `route_moderation` function for both the initial decision and clean overrides. With no assessment, a flagged verdict enters moderation and a clean verdict follows the current allow path (`help`). A clean assessment takes precedence over the original flag and follows that same allow path.

Replace the Reader edge from the moderation subgraph to `END` with a conditional edge. Its callback delegates to `route_moderation` only for a clean assessment. A confirmed, failed, or missing assessment ends the Reader graph at this point. The post-moderation edge map permits only the allow-path destinations and `END`, so moderation cannot run twice. Helper triage still decides whether to reply.

## Review sequence

1. Review the assessment contract and pure agent/node without connecting them to live traffic.
2. Review the detection, enforcement, routing, and persistence diffs by section. Land the connected cutover together so callers never depend on a removed score.
3. Verify via the existing tests and eval in the [quickstart](quickstart.md).
