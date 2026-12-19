# Implementation Plan: Message Triage Verification

## Mention recognition update (2026-12-19)

**Branch**: `006-discord-mentions` | **Spec**: [spec.md](spec.md) | **Status**: Proposed for review

Extend triage with the bot's identity and current-message mention context so it can recognize requests addressed to the bot by name or ping and distinguish questions addressed to another user or role. Preserve the earlier verification plan below as history.

### Technical context and design

Python 3.12, py-cord, LangGraph and the existing structured-output model are already dependencies. `Reader` holds the bot client, whose `user` property supplies the logged-in `ClientUser`. Its `on_message` passes the current `discord.Message` in graph config as `message_ctx`; the graph currently receives message text as state, and triage uses only that text. Supply the bot user ID, username and display name in the same per-invocation config, obtained from `self.bot.user` in `on_message`, and extract the current message's raw user and role mention IDs in triage. Inject the available bot name and ID, along with mention IDs, into the triage system prompt, with the original text unchanged as the human message. Format IDs consistently as decimal strings and compare IDs exactly. Keep Discord objects out of checkpointed graph state.

If identity or message context is unavailable, represent it as unknown rather than inventing an identity or reusing a previous message's context. `ClientUser.display_name` provides the global name when set and otherwise the username. Existing graph callers and offline evals can continue without Discord config. For a request addressed to a known bot name or direct bot mention, let triage consider intent and existing confidence rules rather than forcing a route. Keep moderation before triage and preserve current handling of unmentioned messages. The model distinguishes recipients from subjects in the message, including moderation targets.

The existing triage node uses structured output, not an agent with tools. A lookup tool and name resolution are deferred until an actual use case requires them. Remove the hard-coded bot name from the prompt and its examples; inject the current identity instead. When identity is unknown, do not substitute a fixed name. No new external interface or contracts directory is needed.

### Constitution check

Pass before and after design. Moderation precedence is unchanged. Deterministic tests cover context plumbing and isolation; synthetic evaluation measures model judgment. Use synthetic IDs in evals and avoid new storage or network lookups. The solution adds no dependencies and retains the existing paid model call pattern. Review each step before implementation proceeds.

### Implementation and review steps

1. Pass the current bot user ID, username and display name from `Reader.on_message` through per-invocation config. Verify available and missing identity and preserve existing graph callers. Review.
2. Extract raw user and role mention IDs from the current `message_ctx` in triage and inject them with bot identity into the prompt. Remove hard-coded identity, handle missing context explicitly, avoid stale values, and update examples for bot names, direct pings, other recipients, and mentioned targets. Review.
3. Add focused fake-model and reader/compiled-graph checks for name and ID propagation, renamed bot identities, missing names and identity, distinct IDs, multiple and malformed mentions, successive messages, and flagged-message precedence. Review.
4. Extend the synthetic triage evaluation and its runner to supply per-case bot identity and mention context through the same triage interface. Retain existing cases and comparison behavior. Include at least 10 reviewed mention cases for SC-006, including direct and third-party pings, role pings, targets and no-action pings. Add cases addressed to the bot by username and display name, plus named third parties and a renamed bot. Review labels before any paid live run and record errors and results. Existing requester-authority and bot-permission gaps remain separate work.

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
