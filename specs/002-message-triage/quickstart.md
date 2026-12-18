# Quickstart: Triage Verification

After implementation, install dependencies with `uv sync --extra dev --locked`, then run:

```powershell
uv run --extra dev pytest -q tests/unit/test_triage.py
```

Expected: focused checks pass without network calls. Known authority and permission gaps are reported separately; passing tests alone does not establish spec compliance.

After reviewing synthetic labels, set `OPENAI_API_KEY` in the environment and optionally run:

```powershell
uv run --extra dev python scripts/eval_triage.py --cases evals/triage_002.json --output evals/results/triage_002_baseline.json
```

Expected: a saved case-level report and summary, with failures and unsupported context visible. This makes paid model calls. Compare results with the success criteria in [spec.md](spec.md); see [data-model.md](data-model.md) for the decision and case fields.
