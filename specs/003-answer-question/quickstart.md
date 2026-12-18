# Quickstart: Answer Question Verification

After implementation, install dependencies with `uv sync --extra dev --locked`, then run:

```powershell
uv run --extra dev pytest -q tests/unit/test_questions_agent.py
uv run --extra dev pytest -q
```

Expected: offline checks pass without model or search calls. The focused tests exercise the agent with fake models and tools; model and search runtime errors currently propagate. Passing tests alone does not establish answer quality or spec compliance.

Search tool messages are observable in the agent's message output, but the graph does not expose a separate answer and search-results collection. The later synthesis node generates another response.

After reviewing synthetic cases and the runner, configure model and Tavily credentials in the environment and run:

```powershell
uv run --extra dev python scripts/eval_questions.py --cases evals/questions_003.json --output evals/results/questions_003_baseline.json
```

Expected: a saved case-level report, including failures and word counts, followed by human review of semantic criteria. Live calls incur cost. The current graph does not expose the specified separate answer and search-results collection, so SC-004 cannot be claimed as passing. Review results against [spec.md](spec.md); a saved report is not itself proof of the targets.

