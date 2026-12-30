# Loader decisions

| Decision | Why | Alternative considered |
| --- | --- | --- |
| Read all four small tables each time and [upsert by key](https://duckdb.org/docs/2.0/sql/statements/insert#insert-or-replace-into). | Runs can finish after the first load. | A timestamp cutoff misses later updates. Rebuilding drops expired history. |
| Pair each call or action ID with its message ID. | [SQLite can reuse deleted IDs](https://www.sqlite.org/autoinc.html). | An ID alone could overwrite an older message’s event. |
| Have [Pycord](https://guide.pycord.dev/extensions/tasks) launch the manual command as a subprocess. | The bot stays responsive and its SQLite connection stays separate from [DuckDB’s SQLite library](https://duckdb.org/docs/2.0/core_extensions/sqlite#concurrency). | A worker thread shares the bot process. |
