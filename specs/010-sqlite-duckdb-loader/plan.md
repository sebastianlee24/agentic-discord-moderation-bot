# Implementation Plan: SQLite to DuckDB Loader

`010-sqlite-duckdb-loader` · 2026-12-28 · [Spec](spec.md)

## Summary

One command loads Reader history on demand and on a six-hour schedule. Metric calculations and reports come later.

## Technical Context

Python 3.12 on Windows. Add DuckDB with `uv add duckdb` and ignore `*.duckdb` and `*.duckdb.wal` in Git.

## Constitution Check

Passed before and after design. The bot and authorized host operators keep selected analytics fields indefinitely on the same PC. Moderation behavior stays unchanged.

## Project Structure

Review each change separately under `src/agentic_discord_moderation_bot/`.

1. **Setup** in `storage/warehouse.py`. Open `data/warehouse.duckdb` by default. Attach SQLite read-only and create the [four tables](data-model.md) if missing.
2. **Load** in the same module. In one transaction, run `INSERT OR REPLACE … SELECT` for each table. Read all available rows. Matching keys update, new keys insert, and records missing from SQLite stay in DuckDB.
3. **Schedule** in `utils/AgentBot.py`. Start one Pycord loop after Reader startup cleanup. Run the [command](contracts/loader.md) immediately and every six hours while online. Await the subprocess using the bot’s Python and resolved Reader path. Cancel the loop on shutdown.

## Verification

Use one [focused pytest file](quickstart.md) for real database loads and a simulated scheduler call. See [research](research.md) for the design choices.
