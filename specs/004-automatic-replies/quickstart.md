# Quickstart: Automatic Replies Verification

After implementation, run the offline suite:

```powershell
uv sync --extra dev --locked
uv run --extra dev pytest -q
```

Expected: Reader and graph checks pass without external calls.

After reviewing the cases and setting model and Tavily credentials, run the live eval:

```powershell
uv run --extra dev python scripts/eval_reader.py --cases evals/reader_004.json --output evals/results/reader_004_baseline.json
```

Expected: saved case-level results for SC-001-004, including errors and pending human judgments. Review reply quality before accepting the baseline. SC-005 is covered offline. Live model and search calls incur cost.
