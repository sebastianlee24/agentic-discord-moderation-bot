# Tasks: Moderation Analytics

## Phase 1 — Install dbt and connect to DuckDB

- [X] T001 Install dbt v2 with `uv add "dbt>=2,<3"`. Refresh `.venv` with `uv sync --locked --extra dev`. Check `pyproject.toml`, `uv.lock` and confirm `uv run --extra dev dbt --version` reports 2.x.
- [X] T002 Configure `analytics/dbt_project.yml` and `analytics/profiles.yml` for DuckDB. Use the absolute `WAREHOUSE_DB_PATH` from [contracts/build.md](contracts/build.md), schema `analytics`, views for staging and intermediate models, and tables for marts.
- [X] T003 Add `dbt-labs/codegen` 0.14.1 to `analytics/packages.yml`. Run `dbt deps` per [quickstart.md](quickstart.md). Track `analytics/package-lock.yml` and exclude installed packages, logs and build output in `.gitignore`.

## Phase 2 — Generate and validate staging views

- [X] T004 Run codegen’s `generate_source` against the four [raw tables](../010-sqlite-duckdb-loader/data-model.md). Save and review `analytics/models/staging/sources.yml`.
- [X] T005 Run `generate_base_model` per source. Save `stg_messages.sql`, `stg_reader_runs.sql`, `stg_tool_calls.sql` and `stg_discord_actions.sql` in `analytics/models/staging/`. Review `source()` references and convert message time from Unix milliseconds to UTC.
- [X] T006 Add dbt tests for required IDs, message relationships and allowed statuses in `analytics/models/staging/staging.yml`. Check non-null action links against both tool key columns in `analytics/tests/unmatched_action_tools.sql`. Run the [build](contracts/build.md) and review the four views.

## Phase 3 — US1 · Review server moderation (P1, MVP)

**Goal** — Count messages, offenses and punishments by server, hour and author.

**Independent check** — Filter the two-server fixture to one server and hour. Expect one confirmed message, three successful actions and a five-minute timeout.

### Data checks and integration test

- [ ] T007 [P] [US1] Define dbt key and relationship tests in `analytics/models/marts/moderation.yml`. In `analytics/tests/reconcile_moderation.sql`, return missing, extra or duplicate message and action keys compared with `raw`.
- [ ] T008 [P] [US1] In `tests/integration/test_analytics.py`, use pytest to build a temporary warehouse twice. Check the [US1 fixture](spec.md), reused tool IDs, a warning without a call, a reply without moderation and a late run update.

### Message and action facts

- [ ] T009 [P] [US1] In `analytics/models/intermediate/int_actions_by_message.sql`, use `ref()` to count successful moderation actions and public replies separately per message.
- [ ] T010 [P] [US1] Build `analytics/models/marts/fct_actions.sql` from staged actions and messages. Preserve action details per [data-model.md](data-model.md), including `fct_actions.message_id`, `fct_actions.id`, `fct_actions.tool_call_id`, `fct_actions.kind`, `fct_actions.status`, `fct_actions.timeout_minutes`, `fct_actions.guild_id`, `fct_actions.channel_id`, `fct_actions.author_id` and `fct_actions.message_created_at`.
- [ ] T011 [US1] In `analytics/models/marts/fct_messages.sql`, group calls before joining runs and T009 to messages. Apply [data-model.md](data-model.md) to `fct_messages.message_id`, `fct_messages.guild_id`, `fct_messages.channel_id`, `fct_messages.author_id`, `fct_messages.message_created_at`, `fct_messages.verdict`, `fct_messages.assessment_result`, run details and counts. Run T007–T008.

## Phase 4 — US2 · Evaluate bot behavior (P1)

**Goal** — Compare overrides across servers and trace failures within completed runs.

**Independent check** — One cleared and one confirmed flag give a 50% override rate. A failed tool and its failed action give two failures affecting one message.

### Data checks and integration test

- [ ] T012 [P] [US2] Add dbt tests for failure layers and message links in `analytics/models/marts/failures.yml`. Return duplicate failure keys, including those with null source IDs, in `analytics/tests/duplicate_failures.sql`.
- [ ] T013 [P] [US2] Extend `tests/integration/test_analytics.py` with the [US2 fixture](spec.md). Check both builds, completed runs with failed steps, missing and failed assessments, and an empty override denominator.

### Failure facts

- [ ] T014 [US2] Combine the five failure layers with `union all` in `analytics/models/intermediate/int_failure_events.sql`. Apply [data-model.md](data-model.md) to `fct_failures.layer`, `fct_failures.source_id` and `fct_failures.status`. Preserve available codes and step details.
- [ ] T015 [US2] Link failures to staged messages in `analytics/models/marts/fct_failures.sql`. Follow [data-model.md](data-model.md) for `fct_failures.message_id`, `fct_failures.guild_id`, `fct_failures.channel_id`, `fct_failures.author_id` and `fct_failures.message_created_at`. Run T012–T013.

## Phase 5 — Schedule builds after ingestion

- [ ] T016 In `tests/integration/test_warehouse.py`, mock both subprocesses. Check order, shared warehouse path, skipped builds after load failure and logging after build failure.
- [ ] T017 In `src/agentic_discord_moderation_bot/utils/AgentBot.py`, await the [dbt build](contracts/build.md) after successful startup and six-hour loads. Keep the loop running after failure. Run T016.

## Phase 6 — Verify data quality and lineage

- [ ] T018 Document each fact’s grain and outcomes in `analytics/models/marts/moderation.yml` and `analytics/models/marts/failures.yml`. Run [quickstart.md](quickstart.md), confirm all checks pass and trace `fct_messages` to all four sources.

## Dependencies and delivery

Setup → staging → US1 → US2 → scheduling → verification. Review the two US1 tables as the MVP. US2 reuses the message fact for override rates.

Parallel work within US1 pairs T007 with T008 and T009 with T010. US2 pairs T012 with T013. Run builds against the same warehouse sequentially.

[dbt data tests](https://docs.getdbt.com/docs/build/data-tests) run during each build and pass when they return no failing rows. Pytest exercises controlled inputs, repeated builds and the Pycord scheduler.
