---
description: "Implementation tasks for durable Reader interaction storage"
---

# Tasks — Durable Reader Interaction Storage

**Inputs** [Spec 008](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), and [quickstart](quickstart.md).

**Format** Each checkbox is one reviewable change. Story labels map to the spec. [P] marks tasks that can run concurrently once their listed prerequisites are complete. Complete the selected task and review its diff before starting the next one. Paths are relative to the repository root.

## Phase 1 — Setup

- [X] T001 Run `uv add aiosqlite` to update `pyproject.toml` and `uv.lock` and install into the project `.venv`. Verify the import with `.venv/Scripts/python.exe -c "import aiosqlite; print(aiosqlite.__version__)"`.
- [X] T002 [P] Add `READER_DB_PATH` and its `data/reader.sqlite3` default to `.env.example`.
- [X] T003 [P] Add SQLite runtime file and journal, WAL, and shared-memory ignore patterns to `.gitignore`. Verify the default database and sidecars match and the schema SQL path is trackable.

## Phase 2 — Database Schema and Creation

Apply the field types, keys, nullability, and status constraints cited from [data-model.md](data-model.md). Define the schema in one packaged SQL file. The four schema tasks append to that file in order.

- [X] T004 Create the `messages` table and its history, author lookup, and retention indexes in `src/agentic_discord_moderation_bot/storage/schema.sql`. Use data-model.md `messages.message_id`, `messages.guild_id`, `messages.channel_id`, `messages.author_id`, `messages.created_at`, `messages.received_at`, `messages.current_text`, `messages.edited_at`, and `messages.deleted_at`.
- [ ] T005 Add the `reader_runs` table to `src/agentic_discord_moderation_bot/storage/schema.sql`. Use data-model.md `reader_runs.message_id`, `reader_runs.status`, `reader_runs.stage`, `reader_runs.started_at`, `reader_runs.ended_at`, `reader_runs.failure_code`, `reader_runs.input_text`, `reader_runs.context_json`, `reader_runs.model_id`, `reader_runs.verdict`, `reader_runs.moderation_reason`, `reader_runs.moderation_confidence`, `reader_runs.moderation_severity`, `reader_runs.moderation_agent_status`, `reader_runs.triage_path`, and `reader_runs.triage_confidence`.
- [ ] T006 Add the `tool_calls` table to `src/agentic_discord_moderation_bot/storage/schema.sql`. Use data-model.md `tool_calls.id`, `tool_calls.message_id`, `tool_calls.provider_call_id`, `tool_calls.ordinal`, `tool_calls.stage`, `tool_calls.tool_name`, `tool_calls.arguments_json`, `tool_calls.started_at`, `tool_calls.ended_at`, `tool_calls.status`, `tool_calls.result_json`, and `tool_calls.error_code`.
- [ ] T007 Add the `discord_actions` table, its run index, and schema version 1 to `src/agentic_discord_moderation_bot/storage/schema.sql`. Use data-model.md `discord_actions.id`, `discord_actions.message_id`, `discord_actions.tool_call_id`, `discord_actions.kind`, `discord_actions.status`, `discord_actions.started_at`, `discord_actions.ended_at`, `discord_actions.error_code`, `discord_actions.timeout_minutes`, `discord_actions.timeout_reason`, `discord_actions.reply_text`, and `discord_actions.delivered_reply_id`. Enforce the same-run tool reference and finish the cascade relationships.
- [ ] T008 Open and close the database in `src/agentic_discord_moderation_bot/storage/database.py`. Create parent directories, enable foreign keys, load `src/agentic_discord_moderation_bot/storage/schema.sql` as a packaged resource, and initialize an empty database atomically. Reopen version 1 as-is and reject unsupported versions before capture.
- [ ] T009 Add the shared write lock and transaction boundary in `src/agentic_discord_moderation_bot/storage/database.py`. Ensure commit or rollback settles before releasing the lock, including on cancellation. Keep the lock independent of Reader's conversation lock.
- [ ] T010 Wire startup and shutdown for the store in `src/agentic_discord_moderation_bot/bot.py` and `src/agentic_discord_moderation_bot/utils/AgentBot.py`. Resolve the configured path, open the store before connecting to Discord, make it available to Reader, and close it on exit. Report initialization failures. Leave the store optional for callers that construct a bot without the Reader storage feature.

**Checkpoint** Opening a temporary path initializes all four tables. Reopening the path retains existing rows.

## Phase 3 — Messages and Reader Run Writers (US1, P1)

**Goal** Save each accepted guild message before the graph starts and track the run lifecycle.

**Independent check** Send one eligible silent message and repeat its ID. Inspect a single receipt and a single completed run after restart.

- [ ] T011 [US1] Implement the receipt writer in `src/agentic_discord_moderation_bot/storage/messages.py`. Insert the message and queued run in one transaction using data-model.md `messages.message_id`, `messages.received_at`, and `reader_runs.status`. Handle only the message-ID conflict as a duplicate and leave the original receipt intact.
- [ ] T012 [US1] Record the first Discord-ready timestamp in `src/agentic_discord_moderation_bot/utils/AgentBot.py`. Apply readiness, server, webhook, and existing Reader channel/author filters in `src/agentic_discord_moderation_bot/cogs/reader.py`. Capture eligibility stays tied to the first ready event across reconnects.
- [ ] T013 [US1] Call the receipt writer before graph execution in `src/agentic_discord_moderation_bot/cogs/reader.py`. Preserve per-channel ordering and stop processing duplicates or events whose receipt could not be written.
- [ ] T014 [US1] Implement run start, stage, and terminal updates in `src/agentic_discord_moderation_bot/storage/runs.py` using data-model.md `reader_runs.status`, `reader_runs.stage`, `reader_runs.started_at`, `reader_runs.ended_at`, and `reader_runs.failure_code`. Preserve verdict and triage fields on later failure.
- [ ] T015 [US1] Connect run start and completion/failure to graph invocation in `src/agentic_discord_moderation_bot/cogs/reader.py`. Attach the current stage to failures and distinguish a completed silent run from a graph exception.

## Phase 4 — Decisions, Tool Call Writer, and Discord Action Writer (US2, P2)

**Goal** Persist graph inputs, decisions, tool traces, and Discord outcomes as they become available.

**Independent check** Drive a flagged run with a delivered warning and a failed timeout, then a graph failure before assessment. Inspect the separate verdict, tool, action, and run states.

### Reader run evidence

- [ ] T016 [US2] Preserve source message IDs and receipt times alongside Reader history in `src/agentic_discord_moderation_bot/cogs/reader.py`. Keep prompt message order and content unchanged. Include the delivered reply ID and originating receipt for bot replies.
- [ ] T017 [US2] Add the input snapshot write to `src/agentic_discord_moderation_bot/storage/runs.py` using data-model.md `reader_runs.input_text`, `reader_runs.context_json`, and `reader_runs.model_id`. Call it at invocation in `src/agentic_discord_moderation_bot/cogs/reader.py` with the ordered history, bot identity, and routing mentions.
- [ ] T018 [US2] Add an optional invocation-scoped recorder in `src/agentic_discord_moderation_bot/storage/recorder.py` and carry it through `src/agentic_discord_moderation_bot/utils/state.py`. Instantiate it for stored Reader runs in `src/agentic_discord_moderation_bot/cogs/reader.py`. Report storage errors distinctly from model or Discord failures.
- [ ] T019 [US2] Add moderation and triage update methods in `src/agentic_discord_moderation_bot/storage/runs.py` and expose them through `src/agentic_discord_moderation_bot/storage/recorder.py`. Use data-model.md `reader_runs.verdict`, `reader_runs.moderation_reason`, `reader_runs.moderation_confidence`, `reader_runs.moderation_severity`, `reader_runs.triage_path`, and `reader_runs.triage_confidence`.
- [ ] T020 [P] [US2] Persist the validated moderation verdict before routing in `src/agentic_discord_moderation_bot/utils/moderation.py` after T019.
- [ ] T021 [P] [US2] Persist the validated triage decision before routing in `src/agentic_discord_moderation_bot/utils/triage.py` after T019.
- [ ] T022 [US2] Persist the moderation agent status when its attempt settles in `src/agentic_discord_moderation_bot/utils/moderation_agent.py` and `src/agentic_discord_moderation_bot/storage/runs.py`, using data-model.md `reader_runs.moderation_agent_status`. Pass the recorder from `src/agentic_discord_moderation_bot/graphs/moderation.py` and keep a later warning or fallback failure from erasing that status.

### Tool call writer

- [ ] T023 [US2] Implement tool start and result writes in `src/agentic_discord_moderation_bot/storage/tool_calls.py`. Allocate the start ordinal under the write lock and use data-model.md `tool_calls.ordinal`, `tool_calls.provider_call_id`, `tool_calls.arguments_json`, `tool_calls.status`, `tool_calls.result_json`, and `tool_calls.error_code`.
- [ ] T024 [US2] Add async tool middleware in `src/agentic_discord_moderation_bot/storage/tool_middleware.py`. Use allowlisted arguments and workflow-relevant results. Associate each completion with its recorded start, including explicit tool errors, exceptions, and unknown outcomes on interruption.
- [ ] T025 [P] [US2] Enable the recorder-aware middleware for the question agent in `src/agentic_discord_moderation_bot/graphs/help.py` after T024.
- [ ] T026 [P] [US2] Enable the middleware for the moderation agent in `src/agentic_discord_moderation_bot/utils/moderation_agent.py` and forward the recorder through `src/agentic_discord_moderation_bot/utils/moderation_tools.py` after T024.

### Discord action writer

- [ ] T027 [US2] Implement preparation, attempt, and outcome writes in `src/agentic_discord_moderation_bot/storage/actions.py`. Use data-model.md `discord_actions.kind`, `discord_actions.status`, `discord_actions.tool_call_id`, `discord_actions.started_at`, `discord_actions.ended_at`, `discord_actions.error_code`, `discord_actions.timeout_minutes`, `discord_actions.timeout_reason`, `discord_actions.reply_text`, and `discord_actions.delivered_reply_id`.
- [ ] T028 [US2] Record reply text at synthesis in `src/agentic_discord_moderation_bot/graphs/help.py`. In `src/agentic_discord_moderation_bot/cogs/reader.py`, record the attempt immediately before sending and save the confirmed reply ID or failure afterward. Add only confirmed replies to history.
- [ ] T029 [US2] Record deletion attempts and actual results in `src/agentic_discord_moderation_bot/utils/moderation_tools.py`. Use the same helper for tool-driven deletion and fallback, including the already-absent outcome and a tool link when applicable.
- [ ] T030 [US2] Record timeout requests and outcomes in `src/agentic_discord_moderation_bot/utils/moderation_tools.py`. Preserve duration, reason, validation rejection, and the actual Discord result independently of the returned agent transcript.
- [ ] T031 [US2] Record the direct warning DM attempt and its delivered or failed outcome in `src/agentic_discord_moderation_bot/utils/moderation_agent.py`. Persist the success time and keep warning and punishment paths independently observable.
- [ ] T032 [US2] Classify unfinished runs and unresolved tool/action attempts during startup in `src/agentic_discord_moderation_bot/storage/recovery.py`. Use data-model.md `reader_runs.status`, `tool_calls.status`, and `discord_actions.status`. Invoke recovery from `src/agentic_discord_moderation_bot/bot.py` before capture and avoid replaying requests.

## Phase 5 — Message Lifecycle Writer and Startup Expiry (US3, P3)

**Goal** Update retained rows for observed edits and deletions while keeping the assessed text.

**Independent check** Edit and delete a tracked row outside the Discord client cache. Confirm the updated text, unchanged assessed input, and retained row marked deleted.

- [ ] T033 [US3] Implement the text edit writer in `src/agentic_discord_moderation_bot/storage/messages.py` using data-model.md `messages.current_text` and `messages.edited_at`. Update tracked rows only and reject older edit timestamps. Handle empty text as a valid update.
- [ ] T034 [US3] Add the raw edit listener in `src/agentic_discord_moderation_bot/cogs/reader.py`. Pass eligible guild edits to the writer when the payload contains text.
- [ ] T035 [US3] Implement a shared deletion writer for single and bulk IDs in `src/agentic_discord_moderation_bot/storage/messages.py` using data-model.md `messages.deleted_at`. Mark retained guild rows without removing them or creating new receipts.
- [ ] T036 [US3] Add raw single and bulk deletion listeners in `src/agentic_discord_moderation_bot/cogs/reader.py`. Route both through the deletion writer.
- [ ] T037 [US3] Implement the 90-day cleanup transaction in `src/agentic_discord_moderation_bot/storage/retention.py`. Apply the cutoff to data-model.md `messages.received_at`, delete expired rows with their dependents, and redact expired prior-message entries in surviving `reader_runs.context_json` as specified in data-model.md.
- [ ] T038 [US3] Invoke cleanup once per process startup before Reader capture in `src/agentic_discord_moderation_bot/bot.py`. Records that cross the cutoff during operation remain until the next startup.

## Phase 6 — Testing and Final Verification

Use one small integration module with a temporary SQLite file and deterministic doubles. Split the work into three focused scenarios in the same module.

- [ ] T039 Add the startup, restart recovery, and startup-only expiry scenario in `tests/integration/test_reader_storage.py` per `specs/008-reader-interaction-storage/quickstart.md`.
- [ ] T040 Add the receipt/deduplication and decision/outcome scenario to `tests/integration/test_reader_storage.py`. Verify a silent receipt, a failed assessment, and a flagged run with mixed action results.
- [ ] T041 Add the edit/delete scenario to `tests/integration/test_reader_storage.py`. Check current text, assessed input, and the retained deletion marker.
- [ ] T042 Run `uv run pytest tests/integration/test_reader_storage.py` and confirm startup can load the packaged `src/agentic_discord_moderation_bot/storage/schema.sql`, as described in `specs/008-reader-interaction-storage/quickstart.md`.

Before enabling capture in deployment, verify the chosen path is persistent and host-restricted.

## Dependencies and Execution Order

- **Sequence** Setup → schema and creation → US1 receipts and run lifecycle → US2 decisions and outcomes → US3 lifecycle and expiry → integration verification.
- **US1** T012 touches the bot and Reader only. Its code can follow schema setup before wiring the receipt writer. T014 can be reviewed on its own before T015 hooks it into Reader.
- **US2** After T019, the moderation and triage hooks T020 and T021 touch separate files. After T024, the two agent integrations T025 and T026 also touch separate files.
- **US3** The edit and deletion SQL can be reviewed separately from their listeners. Both writers share `src/agentic_discord_moderation_bot/storage/messages.py`, so land them separately.
- **MVP** Complete T001–T015 and review durable receipts and run status. Add US2 and US3 before enabling the feature in deployment, then run the compact final suite.

**Review totals** 42 tasks. US1 has 5, US2 has 17, and US3 has 6. Setup has 3, schema and creation have 7, and final verification has 4.
