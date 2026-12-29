# Tasks: SQLite to DuckDB Loader

## Phase 1 — Project setup

- [X] T001 Install DuckDB with `uv add duckdb`. Check `pyproject.toml` and `uv.lock`, then ignore `*.duckdb` and `*.duckdb.wal` in `.gitignore`.

## Phase 2 — Database setup

- [X] T002 In `src/agentic_discord_moderation_bot/storage/warehouse.py`, resolve both paths per [contracts/loader.md](contracts/loader.md), open DuckDB and attach SQLite read-only.
- [ ] T003 In `src/agentic_discord_moderation_bot/storage/warehouse.py`, create `raw` and its four tables if missing. Use [data-model.md](data-model.md) for keys on `messages.message_id`, `reader_runs.message_id`, `tool_calls.message_id`, `tool_calls.id`, `discord_actions.message_id` and `discord_actions.id`.

## Phase 3 — US1 · Analyze past activity (P1)

**Goal** — Preserve linked Reader history through manual and scheduled loads.

### Test cases

- [ ] T004 [P] [US1] In `tests/integration/test_warehouse.py`, run the [manual command](contracts/loader.md) against temporary databases. Cover the seven linked records, unchanged rerun, late update, cleared flag and source cleanup in [quickstart.md](quickstart.md).
- [ ] T005 [P] [US1] In `tests/integration/test_warehouse.py`, check the six-hour interval and invoke the callback once with the subprocess mocked.

### Data migration

- [ ] T006 [P] [US1] In `src/agentic_discord_moderation_bot/storage/warehouse.py`, upsert messages by `message_id` with `INSERT OR REPLACE … SELECT`. Follow [data-model.md](data-model.md) for `messages.guild_id`, `messages.channel_id`, `messages.author_id` and `messages.created_at`.
- [ ] T007 [US1] In `src/agentic_discord_moderation_bot/storage/warehouse.py`, apply the same upsert to tool calls and Discord actions using each table’s composite key. Preserve `discord_actions.tool_call_id` per [data-model.md](data-model.md).
- [ ] T008 [US1] In `src/agentic_discord_moderation_bot/storage/warehouse.py`, upsert Reader runs. Copy `reader_runs.verdict` directly and extract `reader_runs.assessment_result` and `reader_runs.assessment_failure_code` from `graph_outputs_json.severity_assessment` per [data-model.md](data-model.md).
- [ ] T009 [US1] In `src/agentic_discord_moderation_bot/storage/warehouse.py`, wire the [manual command](contracts/loader.md) to run all four upserts in one transaction. Read all current rows and retain earlier history.

### Scheduling

- [ ] T010 [US1] In `src/agentic_discord_moderation_bot/utils/AgentBot.py`, start one Pycord loop after startup cleanup. Await the command immediately and every six hours using the bot’s Python and resolved Reader path. Cancel the loop on shutdown.

## Phase 4 — Final verification

- [ ] T011 Run `uv run --extra dev python -m pytest -q tests/integration/test_warehouse.py`. Verify all seven original records remain linked after cleanup and reruns add no duplicates.

## Dependencies and delivery

Setup → database setup → US1 → verification. T004 and T005 share a file and run in sequence. T006 can proceed alongside them. Review how T006 handles a repeated message ID before moving to composite keys in T007. Review the manual loader after T009.
