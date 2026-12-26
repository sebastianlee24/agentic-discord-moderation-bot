# Implementation Plan — Durable Reader Interaction Storage

**Branch** `008-sqlite-db` | **Date** 2026-12-26 | **Spec** [Spec 008](spec.md) | **Status** Draft for review

## Summary

Initialize a private SQLite database at bot startup using checked-in SQL and `aiosqlite`. Store eligible server messages before graph execution. Record decisions, tool activity, and Discord outcomes as they become available. Update tracked messages from observed edit and delete events and expire records under the spec's retention policy.

## Technical Context

- **Runtime** Python 3.12, py-cord, LangGraph, and the existing Reader workflow.
- **Storage** One bot-owned SQLite connection and a lock for short write transactions. Configure `READER_DB_PATH` with a default of `data/reader.sqlite3` relative to the working directory.
- **Verification** One small pytest integration suite using a temporary SQLite file, synthetic messages, and Discord doubles. See [quickstart](quickstart.md).

## Constitution Check

Pass before and after design. The plan preserves the existing moderation and reply paths during normal operation. It adds local, host-restricted storage with a 90-day retention policy and a single new dependency. Verification targets observable route, delivery, and persistence behavior with synthetic data. Schema and implementation remain subject to owner review.

## Project Structure

- `src/agentic_discord_moderation_bot/storage/` owns SQL, transactions, and lifecycle writes. Keep `schema.sql` here as a packaged resource and the public schema reference.
- `bot.py` owns startup and shutdown. `cogs/reader.py` owns event admission, graph invocation, and reply delivery. Reader graph nodes and moderation helpers report progress through an invocation-scoped recorder.
- Document the default in `.env.example`. Ignore the default runtime database, its SQLite sidecars, and matching `.sqlite3` files and sidecars under configured in-repo paths. Keep the SQL source tracked.
- Design artifacts are [research](research.md), [data model](data-model.md), and [quickstart](quickstart.md). The database is internal to the bot in this phase.

## Implementation Sequence

1. **Initialize storage.** Open the database before connecting to Discord. Create the parent directory as needed, enable foreign keys, apply the packaged schema in a transaction for a new or empty database, and verify schema version 1. Fail startup on a storage or unsupported-version error. Close the connection on shutdown. Enable Reader capture only after the first ready event and use that startup boundary when admitting messages. Reconnects reuse the initialized store.
2. **Capture receipts and lifecycle.** After the existing channel/author filters and the guild, webhook, and startup checks, commit the message and its queued run together. Handle a repeated message ID without launching another run. Preserve Reader's per-channel processing order. Raw edit and delete listeners update retained guild rows, including bulk deletes and edits with empty text. Use Discord edit time to prevent an older edit from overwriting a newer one. Missing text leaves current text intact.
3. **Capture assessment and delivery.** At graph entry, save the input snapshot and mark the run running. Graph nodes persist validated moderation and triage outputs before routing and save the generated reply before sending. Wrap calls in both agents with async tool middleware and correlate tool starts and results by call ID. Record the actual Discord attempt and outcome around each request, including direct warnings, fallback deletion, and Reader replies. Reader records the terminal workflow status separately from agent and action statuses, so a handled delivery failure can coexist with a completed run.
4. **Handle interruption and expiry.** On startup, mark unfinished runs interrupted and unresolved attempts unknown without replay. Apply the 90-day cutoff once per process startup before capture begins. Keep each write transaction independent of network waits and settle commit or rollback before releasing the database lock, including on cancellation. A receipt write failure skips graph execution. A failure writing later evidence stops that path from starting further unrecorded actions and is reported as a storage failure. Already-started independent actions can still report their observed results.
5. **Verify and package.** Run the focused scenarios in the [quickstart](quickstart.md), including initialization from the packaged SQL. Confirm the deployment database path is persistent and accessible only to the bot and authorized host operators before enabling production capture.
