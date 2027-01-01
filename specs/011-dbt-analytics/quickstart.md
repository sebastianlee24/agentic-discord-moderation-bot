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
uv run --extra dev python -m pytest -q tests/integration/test_warehouse.py
```

Pytest covers ingestion and scheduling. Point `WAREHOUSE_DB_PATH` at a temporary warehouse to check [both stories](spec.md) manually.

- Run the [build](contracts/build.md) twice. Check the counts, then complete a pending run and verify its outcome changes once on the next build.
- Reuse a tool ID across messages. Verify each action links to the right call, a warning without a call survives and a reply alone counts as zero moderations.
- Verify a completed run with a failed tool and failed action gives two failures for one message.
- Check that one cleared and one confirmed flag give a 50% override rate. Missing and failed assessments contribute nothing. An empty denominator gives no rate.

With the bot stopped, switch back to the populated default warehouse and inspect lineage.

```powershell
$env:WAREHOUSE_DB_PATH = Join-Path $PWD 'data/warehouse.duckdb'
uv run dbt debug --project-dir analytics --profiles-dir analytics
uv run dbt build --project-dir analytics --profiles-dir analytics
uv run dbt docs generate --project-dir analytics --profiles-dir analytics
uv run dbt docs serve --target-path analytics/target --log-path analytics/logs
```

Expect passing checks and three fact tables. In dbt Docs, trace `fct_messages` upstream to all four raw sources. The path from `raw.discord_actions` passes through `int_actions_by_message`, which groups actions before the join.
