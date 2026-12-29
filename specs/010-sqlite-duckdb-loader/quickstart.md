# Validate the loader after implementation

From the repository root with Python 3.12 and uv, run the focused checks against temporary files. DuckDB may download its [SQLite extension](https://duckdb.org/docs/2.0/core_extensions/sqlite) on first use.

```powershell
uv run --extra dev python -m pytest -q tests/integration/test_warehouse.py
```

- Load one message, one run, two calls and three actions. Compare keys and values after an identical reload.
- Complete the run and add a second message whose flag was cleared. Reload and verify the first run’s updated status and the second run’s `flagged` verdict and `clean` assessment.
- Remove the first message and its related rows from SQLite. Reload and verify all seven original records remain linked.
- Check the six-hour interval and invoke the scheduled callback once with the subprocess mocked.

For a real local load, run the [manual command](contracts/loader.md) against an existing Reader database.
