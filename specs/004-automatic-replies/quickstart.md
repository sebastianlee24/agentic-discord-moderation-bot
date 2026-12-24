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

The moderation-request case checks unconfirmed action claims separately from the 40 core messages. SC-001 measures priority through reply synthesis. Severity-based moderation remains unsupported. A sequence fails if its first message never produced a reply.

Record judgments in a JSON file keyed by message ID, for example `{"violation_then_chat_01:1": "pass"}`. Use `pass`, `fail` or `pending` according to each message's guidance. Save a reviewed report without rerunning models:

```powershell
uv run --extra dev python scripts/eval_reader.py --cases evals/reader_004.json --input-report evals/results/reader_004_baseline.json --reviews reviews.json --output evals/results/reader_004_reviewed.json
```

## Workflow extraction

From the repository root, run the existing offline tests before and after each extraction.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/integration tests/unit/test_reader.py tests/unit/test_questions_agent.py tests/unit/test_moderation_agent.py tests/unit/test_moderation_tools.py
```

Planning baseline on `main` is 66 passed. Check flagged-only enforcement, independent delete and private warning attempts, timeout validation, one question reply with search when requested by the fake model, silence after a prior reply, and propagation of invalid verdicts or downstream errors. Compare the parent checkpoint and route traces for same-channel sequences. Use a temporary offline probe to interleave two channel IDs and check history isolation. The checked-in tests retain their existing cases and assertions. In particular, verify message order, tool evidence in synthesis, answer replacement by ID, and per-message output reset.

Run the full offline suite once after both extractions. The pre-refactor run had 129 passes and four failures in `test_moderation_006_eval.py` and `test_reader_eval.py`. The Reader eval still expects the old flagged synthesis route. Compare individual failures against that baseline. No model or Discord integration changes require a live run.

## Reader state redesign

From the repository root, use the existing development environment and run the targeted offline tests after implementation:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/integration tests/unit/test_reader.py tests/unit/test_moderation_node.py tests/unit/test_triage.py tests/unit/test_moderation_agent.py tests/unit/test_moderation_tools.py tests/unit/test_questions_agent.py
.\.venv\Scripts\python.exe -m pytest -q
```

Include these cases in the Reader and graph checks:

- Interleave two channels and overlap two turns in one channel. Feed at least 40 eligible entries and verify each snapshot contains at most the newest 20 prior entries in order, with independent windows and full current-message input to both classifiers.
- Answer with a search tool, then ask a same-channel follow-up. Verify the first synthesis can use its own tool evidence and the follow-up sees the delivered reply without the prior draft or tool messages. Repeat with failed delivery and verify the failed reply is absent from history.
- Inspect traces for a reply, silence, a violation with a failed action, and an interrupted attempt. Check run and source message IDs, confirmed versus unknown outcomes, and the absence of stale decisions on consecutive turns.

For model-dependent checks, use reviewed synthetic cases and configured model/search credentials. Simulate Discord delivery and save the report under a new filename:

```powershell
.\.venv\Scripts\python.exe scripts/eval_reader.py --cases evals/reader_004.json --output evals/results/reader_004_state_redesign.json
```

Compare routes, verdicts, reply counts, and errors case by case. The removed initialization step is excluded when comparing routes. The older SC-001 aggregate expects flagged synthesis, so inspect flagged cases for their actual moderation route. Put a recent-reply follow-up and long-history sequence in a separate synthetic case file using the same case format, then run the same command with that file and a distinct output path for SC-006. The pre-redesign offline run reproduced the 129 passes and four known eval failures from extraction.
