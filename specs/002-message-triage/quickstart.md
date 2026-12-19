# Quickstart: Triage Verification

## Mention recognition validation

After implementing the reviewed plan, run `uv sync --extra dev --locked` and then:

```powershell
uv run --extra dev pytest -q tests/unit/test_triage.py tests/integration/test_triage_graph.py tests/integration/test_reader_graph.py
```

Expect deterministic checks for bot name and ID injection, renamed and unavailable identities, user and role IDs, missing context, successive messages and flagged-message precedence to pass without network calls. Review synthetic labels for requests addressed to the bot by name or ping and to other people before using the existing opt-in eval command below. Its runner must first be updated to pass per-case identity and mention context. Inspect case-level results and compare the mention subset with SC-006. Existing authority and permission limitations still apply.

After implementation, install dependencies with `uv sync --extra dev --locked`, then run:

```powershell
uv run --extra dev pytest -q tests/unit/test_triage.py
```

Expected: focused checks pass without network calls. Run `uv run --extra dev pytest -q` for the full suite, including the eval runner tests. Passing tests alone does not establish spec compliance.

Current triage receives message text but no requester authority or bot permissions, so it cannot verify whether moderation requests are permitted or feasible. Its prompt also labels a question addressed to a named person as a question for the bot. These remain unresolved spec gaps. The 32 cases in `evals/triage_002.json` evaluate message text alone; their labels require review before a live evaluation. The mention example was supplied by the user; other examples are synthetic.

After reviewing synthetic labels, set `OPENAI_API_KEY` in the environment and optionally run:

```powershell
uv run --extra dev python scripts/eval_triage.py --cases evals/triage_002.json --output evals/results/triage_002_baseline.json
```

Expected: a saved case-level report and summary, with failures visible. Accuracy compares raw categories; the ordinary-chat no-action rate uses an effective path that mirrors the graph's 0.75 gate, which is tested separately. Errors count against both metrics. The runner exits nonzero after saving if calls fail. This makes paid model calls. Permission-related success criteria in [spec.md](spec.md) cannot yet be evaluated.
