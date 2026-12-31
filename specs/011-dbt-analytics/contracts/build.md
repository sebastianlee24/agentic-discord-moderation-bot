# Build analytics

From the repository root, set `WAREHOUSE_DB_PATH` to the absolute path of the populated [Spec 010 warehouse](../../010-sqlite-duckdb-loader/contracts/loader.md).

```powershell
uv run dbt build --project-dir analytics --profiles-dir analytics
```

On startup and every six hours, the existing Pycord loop awaits the loader. After a zero exit, run the same dbt command in the bot’s environment with the resolved warehouse path. Skip dbt on load failure.

Exit zero means the [facts](../data-model.md) passed their checks. Log a failed build and retry on the next scheduled cycle. Some models may already have refreshed. Keep moderation running.
