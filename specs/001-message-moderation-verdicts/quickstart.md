# Quickstart: Validate Moderation Verdicts

This guide describes the validation commands after the planned implementation steps are complete. The current repository still has only `tests/test_nothing.py`.

## Prerequisites

- Python 3.12 and the project's `.venv` with development dependencies installed.
- For the opt-in live evaluation only: an `OPENAI_API_KEY` supplied through the environment and reviewed synthetic cases in `evals/moderation_001.json`.

## Fast local checks

```powershell
.venv/Scripts/python.exe -m pytest -q tests/test_moderation_flag.py tests/test_moderation_node.py
```

Expected: schema and fake-model node tests pass without network access. The schema tests prove the conditional reason rules in [data-model.md](data-model.md). The node tests prove latest-message isolation, returned state, and visible failures.

## Opt-in model evaluation

```powershell
.venv/Scripts/python.exe scripts/eval_moderation.py --cases evals/moderation_001.json
```

Expected: a per-case result file and summary with label accuracy, false positives, false negatives, clean/null rate, model and prompt identifiers, and flagged-reason review fields. Human review determines whether flagged reasons identify the relevant conduct concern. Do not use the example message from a Discord log verbatim; the fixture uses an invented paraphrase.

The 20-case quality goal and 10-sequence carryover goal are defined in [spec.md](spec.md). Run the sequence checks through the compiled graph when the later integration harness is built.
