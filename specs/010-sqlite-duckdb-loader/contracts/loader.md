# Manual load

From the repository root, run `uv run python -m agentic_discord_moderation_bot.storage.warehouse`.

Read both paths independently from the environment or `.env`. `READER_DB_PATH` defaults to `data/reader.sqlite3` and `WAREHOUSE_DB_PATH` defaults to `data/warehouse.duckdb`.

Exit zero after committing the [four tables](../data-model.md). A failed command exits nonzero.
