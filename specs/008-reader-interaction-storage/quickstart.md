# Quickstart — Verify Reader Storage

Run the small integration suite after implementation using Python 3.12 and test dependencies installed with `uv sync --extra dev`. Use a temporary SQLite file, synthetic messages, and deterministic model and Discord doubles.

```powershell
uv run pytest tests/integration/test_reader_storage.py
```

The command targets the planned storage integration module.

| Scenario | Expected result |
| --- | --- |
| Startup and retention | Create the database from the packaged schema. Records that cross the cutoff remain during operation. Reopen and confirm startup removes expired rows and linked evidence, preserves newer records, and marks unfinished attempts unknown. |
| Receipts and outcomes | A silent guild message has a receipt before the graph runs. A repeated ID leaves one receipt and one run. Drive a flagged run with mixed Discord outcomes and a run that fails before assessment. Verify the verdict and outcome rows. |
| Edits and deletions | An observed edit updates current text and preserves the assessed input. An observed deletion marks the row and keeps it available. |

Before enabling capture on the deployment host, verify the database resolves to a persistent, access-restricted directory and the schema resource is present in the installed package. Confirm Git ignores the runtime file and its journal, WAL, and shared-memory files, and tracks the SQL source.
