# Tasks: Discord Analytics Reporting

[Plan](plan.md) · [Spec](spec.md) · [Commands](contracts/commands.md) · [Decisions](research.md)

## Phase 1 — Setup

- [X] T001 Resolve the warehouse path once in `src/agentic_discord_moderation_bot/utils/AgentBot.py`. Share it with the scheduler and report reader.

## Phase 2 — Shared reporting

- [X] T002 [P] In `src/agentic_discord_moderation_bot/utils/AgentBot.py`, hold one bot lock across ingestion and dbt. Start unavailable, clear readiness before loading and publish the UTC refresh time only on success.
- [X] T003 [P] Add `src/agentic_discord_moderation_bot/analytics/__init__.py` and a read-only query helper in `src/agentic_discord_moderation_bot/analytics/reports.py`. Open, fetch and close in one call. Bind [data-model.md filters](data-model.md#filters) for `fct_messages.message_created_at`, `fct_actions.message_created_at` and `fct_failures.message_created_at`.
- [X] T004 [P] In `src/agentic_discord_moderation_bot/utils/embeds.py`, format scope, period, UTC refresh time, empty results and undefined rates per [contracts/commands.md](contracts/commands.md).
- [X] T005 Register a reporting Cog in `src/agentic_discord_moderation_bot/bot.py`. In `src/agentic_discord_moderation_bot/cogs/analytics.py`, share the period choices and default. Defer publicly, check readiness under the lock, await the reader via `asyncio.to_thread` and release before posting the embed or retry message in the channel. Allow everyone.
- [X] T006 In `tests/unit/test_reporting.py`, mock the warehouse reader, refresh subprocesses and Discord context. Verify public deferral while locked, a public retry message without a read after failure and a read using the configured path after recovery.

## Phase 3 — US1 · Review my server (P1, MVP)

**Goal** — Show activity, enforcement and author rankings for the invoking guild.

**Independent check** — With two guilds active in the same hour, one confirmed message in mine gives one active author, one moderated message and three successful actions.

- [X] T007 [US1] In `tests/unit/test_reporting.py`, mock results for two guilds. Check the guild and UTC bounds passed by the report functions, all three `/stats` embeds, an empty ranking and the private prompt without a read outside a guild.
- [X] T008 [P] [US1] In `src/agentic_discord_moderation_bot/analytics/reports.py`, bind the current guild per [data-model.md filters](data-model.md#filters) for `fct_messages.guild_id` and `fct_actions.guild_id`. Query volume, distinct authors and peak hour using [data-model.md metrics](data-model.md#metrics) for `fct_messages.author_id` and `fct_messages.message_created_at`.
- [X] T009 [P] [US1] Render the three `/stats` embeds in `src/agentic_discord_moderation_bot/utils/embeds.py` using the [command results](contracts/commands.md) and sample values from T007.
- [X] T010 [US1] In `src/agentic_discord_moderation_bot/analytics/reports.py`, calculate offenses, moderated messages and enforcement rate separately from the action breakdown. Apply [data-model.md](data-model.md#metrics) to `fct_messages.assessment_result`, `fct_messages.successful_moderation_actions`, `fct_actions.kind`, `fct_actions.status` and `fct_actions.timeout_minutes`.
- [X] T011 [US1] In `src/agentic_discord_moderation_bot/analytics/reports.py`, rank the top ten authors using [data-model.md](data-model.md#metrics) for `fct_messages.author_id`, `fct_messages.assessment_result` and `fct_messages.successful_moderation_actions`. Count moderated messages across each ranked author’s full window.
- [X] T012 [US1] In `src/agentic_discord_moderation_bot/cogs/analytics.py`, wire `/stats activity`, `/stats moderation` and `/stats authors` to the interaction’s guild. Handle missing guilds before querying. Run T007.

## Phase 4 — US2 · Review bot performance (P1)

**Goal** — Report combined bot health and flag outcomes without identifying servers or authors.

**Independent check** — A cleared flag and a confirmed flag across two guilds give 50% overrides. A failed tool and its failed action give two failures affecting one message.

- [ ] T013 [US2] In `tests/unit/test_reporting.py`, mock aggregate results for both `/analytics` commands. Check period bounds without a guild filter, failure events versus affected messages, 50% and undefined override rates, and embeds without server or author IDs.
- [ ] T014 [P] [US2] In `src/agentic_discord_moderation_bot/analytics/reports.py`, count observed messages separately from failure events, affected messages and frequent codes. Follow [data-model.md](data-model.md#metrics) for `fct_failures.layer`, `fct_failures.message_id`, `fct_failures.error_code` and `fct_failures.status`.
- [ ] T015 [P] [US2] Render both `/analytics` embeds in `src/agentic_discord_moderation_bot/utils/embeds.py` using only aggregate [command results](contracts/commands.md) and sample values from T013.
- [ ] T016 [US2] In `src/agentic_discord_moderation_bot/analytics/reports.py`, query preliminary flags, cleared and confirmed counts and the combined override rate per [data-model.md](data-model.md#metrics) for `fct_messages.verdict` and `fct_messages.assessment_result`.
- [ ] T017 [US2] Connect `/analytics health` and `/analytics moderation` to the shared response flow in `src/agentic_discord_moderation_bot/cogs/analytics.py`. Run T013.

## Phase 5 — Final verification

- [ ] T018 Run the [quickstart](quickstart.md) unit suite in `tests/unit/test_reporting.py`. Confirm all five commands post public embeds with the expected scope, period and refresh time.

## Dependencies and delivery

Setup → shared reporting → US1 and US2 independently → final verification.

**Parallel work** — T002, T003 and T004 touch separate files. After T007, pair T008 with T009. After T013, pair T014 with T015. Serialize edits to the same file across stories.

**Implementation strategy** — Review one task at a time. Validate the three server reports at T012 as the MVP, then add the two bot reports and run the full quickstart.
