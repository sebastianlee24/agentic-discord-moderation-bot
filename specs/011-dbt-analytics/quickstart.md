# Validate analytics after implementation

From the repository root, install the [DuckDB driver](https://docs.getdbt.com/docs/local/connect-data-platform/duckdb-setup) once per virtual environment. dbt 2.0.20's default driver uses DuckDB 1.5.4 and cannot read the loader's DuckDB 2.0.1 files.

```powershell
uv sync --locked --extra dev
$env:ADBC_DRIVER_PATH = Join-Path (Resolve-Path .venv) 'etc/adbc/drivers'
uvx dbc install "duckdb=2.0.1"
```

In each new shell, set both [build variables](contracts/build.md). Install the locked packages and run the checks against temporary databases.

```powershell
$env:ADBC_DRIVER_PATH = (Resolve-Path .venv/etc/adbc/drivers).Path
$env:WAREHOUSE_DB_PATH = Join-Path $PWD 'data/warehouse.duckdb'
uv run dbt --version
uv run dbt deps --project-dir analytics --profiles-dir analytics
uv run --extra dev python -m pytest -q tests/integration/test_analytics.py tests/integration/test_warehouse.py
```

- Build both [story fixtures](spec.md) twice. Check the counts, then complete a pending run and verify its outcome changes once.
- Reuse a tool ID across messages. Verify each action links to the right call and a warning without a call survives.
- Check that a missing or failed assessment leaves the override rate unchanged. Verify a reply alone counts as zero moderations.
- Simulate loader success and failure. Verify dbt starts only after success and a failed build is logged.

With the bot stopped and the default warehouse populated, run the [build](contracts/build.md) and inspect lineage.

```powershell
uv run dbt debug --project-dir analytics --profiles-dir analytics
uv run dbt build --project-dir analytics --profiles-dir analytics
uv run dbt docs generate --project-dir analytics --profiles-dir analytics
uv run dbt docs serve --project-dir analytics --profiles-dir analytics
```

Expect passing checks and three fact tables. Trace `fct_messages` back to all four raw sources.
