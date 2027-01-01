# Reporting decisions

| Decision | Rationale | Alternative considered |
| --- | --- | --- |
| Query [Spec 011 facts](../011-dbt-analytics/data-model.md) on demand. | Small tables already support every period and scope. | A report cache adds another refresh step. |
| Share one [asyncio lock](https://docs.python.org/3.12/library/asyncio-sync.html#lock) across reads and refreshes. | [DuckDB file access](https://duckdb.org/docs/2.0/connect/concurrency) prevents a reader process from overlapping the writer. | Publishing a second file adds storage and cleanup. |
| Serve only successful builds. | A [failed build](../011-dbt-analytics/contracts/build.md) can leave mixed results. | Serving the previous report would require a saved copy. |
| Post [Pycord responses](https://docs.pycord.dev/en/stable/api/application_commands.html) in the invoking channel. | Everyone who can read the channel can see the same report, including author rankings. | Private embeds would require each reader to run the command. |
