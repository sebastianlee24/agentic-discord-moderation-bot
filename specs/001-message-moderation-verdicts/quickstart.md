# Quickstart: Validate Moderation Verdicts

This guide describes the validation commands for the spec 001 test suite and opt-in eval runner. The synthetic labels are a draft until reviewed.

## Prerequisites

- Python 3.12 and [uv](https://docs.astral.sh/uv/). Install the project's existing `dev` extra with:

  ```powershell
  uv sync --extra dev --locked
  ```
- For the opt-in live evaluation only: an `OPENAI_API_KEY` supplied through the environment and reviewed synthetic cases in `evals/moderation_001.json`.

## Fast local checks

```powershell
uv run --extra dev pytest -q
```

Expected: the fast test suite passes without model API calls. The unit tests cover verdict validation, node input/output, and scorer math. The integration tests run 10 flagged-then-clean sequences through a compiled graph with a fake model and distinct checkpoint threads.

## Opt-in model evaluation

```powershell
uv run --extra dev python scripts/eval_moderation.py --cases evals/moderation_001.json --output evals/results/moderation_001_repeat.json
```

This command calls the configured Luna model for every case and writes a new repeat run. The initial baseline is in `evals/results/moderation_001_baseline.json`. Expected: a per-case result file and summary with label accuracy, false positives, false negatives, clean/null rate, model and prompt identifiers, usage metadata when available, and flagged-reason review fields. The runner exits nonzero if any model call fails, while retaining the report for diagnosis. Human review determines whether flagged reasons identify the relevant conduct concern. The fixture paraphrases the example message from a Discord log.

The 20-case quality goal and 10-sequence carryover goal are defined in [spec.md](spec.md). The compiled-graph sequence checks are part of the fast suite; they verify graph state handling, while the deferred live eval measures Luna's classifications.
