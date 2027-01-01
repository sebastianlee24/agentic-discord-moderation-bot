# Implementation Plan: Discord Analytics Reporting

`012-discord-analytics-reporting` · 2027-01-01 · [Spec](spec.md)

## Summary

Serve five [slash commands](contracts/commands.md) from Spec 011 facts. Wait for any active refresh, then post one report embed in the invoking channel.

## Technical Context

Python 3.12 on Windows, Pycord, DuckDB and pytest. Keep the existing startup and six-hour schedule. No new dependencies or dbt models.

## Constitution Check

Passed before and after design. Anyone can see their guild’s author rankings and combined bot metrics. Direct warehouse access and indefinite retention stay unchanged. The bot stores no reports, calls no models and takes no moderation actions for these commands.

## Project Structure

Review each change separately under `src/agentic_discord_moderation_bot/`.

1. **Coordinate** in `utils/AgentBot.py`. Hold one `asyncio.Lock` across both loader and dbt subprocesses. Clear readiness before loading. Set the UTC refresh time only after both succeed.
2. **Query** in `analytics/reports.py`. Bind [report filters](data-model.md) as SQL parameters. Open the scheduler’s resolved DuckDB file read-only, collect results and close it within one worker call.
3. **Render** in `utils/embeds.py`. Format report results and empty states without querying the database.
4. **Expose** both command groups in `cogs/analytics.py` and register in `bot.py`. Defer with `ephemeral=False`, acquire the same lock, check readiness and await the query via `asyncio.to_thread`. Release after the reader closes, before posting the report or retry message.

## Verification

Use [unit tests](quickstart.md) for report functions, embeds and command handlers. Mock warehouse access, refresh subprocesses and Discord interactions. See [design decisions](research.md).
