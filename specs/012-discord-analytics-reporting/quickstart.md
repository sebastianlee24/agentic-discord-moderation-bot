# Validate reporting after implementation

Run the reporting unit tests from the repository root.

```powershell
uv run --extra dev python -m pytest -q tests/unit/test_reporting.py
```

Mock the warehouse call that executes SQL and returns rows. Simulate refresh subprocesses and Discord interactions. No database connection, dbt build or Discord login is required.

Use the [story examples](spec.md) as mock results. Check query arguments for `7d` and `all`, empty rankings and undefined rates. Verify [all five commands](contracts/commands.md) defer and reply publicly. Only the `/stats` prompt outside a server is private. Verify requests wait during refresh and resume only after success.
