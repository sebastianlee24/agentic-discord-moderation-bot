# Manual load

From the repository root, run `uv run python -m agentic_discord_moderation_bot.storage.warehouse`.

Read `READER_DB_PATH` from the environment or `.env`, defaulting to `data/reader.sqlite3`. Replace the source filename’s extension with `.duckdb` for the warehouse path.

Exit zero after committing the [four tables](../data-model.md). A failed command exits nonzero.
