# Quickstart: Triage Verification

After implementation, install dependencies with `uv sync --extra dev --locked`, then run:

```powershell
uv run --extra dev pytest -q tests/unit/test_triage.py
```

Expected: focused checks pass without network calls. Known authority and permission gaps are reported separately; passing tests alone does not establish spec compliance.

Current triage receives message text but no requester authority or bot permissions, so it cannot verify whether moderation requests are permitted or feasible. Its prompt also labels a question addressed to a named person as a question for the bot. These remain unresolved spec gaps. The draft cases in `evals/triage_002.json` evaluate message text alone; their labels require review before a live evaluation.

After reviewing synthetic labels, set `OPENAI_API_KEY` in the environment and optionally run:

```powershell
uv run --extra dev python scripts/eval_triage.py --cases evals/triage_002.json --output evals/results/triage_002_baseline.json
```

Expected: a saved case-level report and summary, with failures visible. This makes paid model calls. Permission-related success criteria in [spec.md](spec.md) cannot yet be evaluated; see [data-model.md](data-model.md) for decision fields.
