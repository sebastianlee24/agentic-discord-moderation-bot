# Validate analytics after implementation

From the repository root with Python 3.12 and uv, confirm dbt reports version 2.x, install the locked packages and run the checks against temporary databases.

```powershell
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
$env:WAREHOUSE_DB_PATH = (Resolve-Path data/warehouse.duckdb).Path
uv run dbt build --project-dir analytics --profiles-dir analytics
uv run dbt docs generate --project-dir analytics --profiles-dir analytics
uv run dbt docs serve --project-dir analytics --profiles-dir analytics
```

Expect passing checks and three fact tables. Trace `fct_messages` back to all four raw sources.
