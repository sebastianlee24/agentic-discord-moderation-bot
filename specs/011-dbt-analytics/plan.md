# Implementation Plan: Moderation Analytics

`011-dbt-analytics` · 2026-12-30 · [Spec](spec.md)

## Summary

Build three reusable fact tables from Spec 010 history. Leave server filters and reporting periods to future queries.

## Technical Context

Python 3.12 on Windows. Install dbt v2 with `uv add "dbt>=2,<3"`. Point its built-in DuckDB adapter at the existing warehouse. Keep the Pycord loop.

## Constitution Check

Passed before and after design. Facts inherit indefinite local retention and access by the bot and authorized host operators. No message content, model calls or changes to moderation.

## Project Structure

1. **Setup** in `analytics/`. Configure the project and profile. Add [dbt-labs/codegen](https://hub.getdbt.com/dbt-labs/codegen/latest/) v0.14.1 to `packages.yml`. Run `dbt deps` and commit `package-lock.yml`. Ignore installed packages, logs and build output.
2. **Stage** in `analytics/models/staging/`. Run `generate_source` for the four `raw` tables. Save the source YAML, then run `generate_base_model` once per source. Review the generated `source()` references, convert Unix milliseconds to UTC and commit the four views as SQL files.
3. **Prepare** intermediate views with `ref()`. Group actions by message and combine failures by layer.
4. **Build** the [fact tables](data-model.md) in `analytics/models/marts/`. Group tool calls by message before joining. Document each model’s grain and outcomes.
5. **Schedule** the [build](contracts/build.md) in `src/agentic_discord_moderation_bot/utils/AgentBot.py` after ingestion. Code generation runs only during development.

## Verification

Test keys, relationships and allowed statuses in dbt. Reconcile message and action counts with `raw`. Run the [focused checks](quickstart.md) for both stories and the schedule. See [research](research.md) for tradeoffs.
