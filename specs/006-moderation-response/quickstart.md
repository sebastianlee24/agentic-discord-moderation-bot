# Validation Guide

From the repository root, with the existing development environment installed:

```powershell
.venv/Scripts/python.exe -m pytest -q tests/unit/test_moderation_flag.py tests/unit/test_moderation_node.py tests/unit/test_reader.py tests/integration/test_moderation_graph.py tests/integration/test_reader_graph.py
```

After implementation, include tests for valid and invalid severity, rejection of flagged verdicts without valid severity, and wholly unparseable model output. Exercise the agent's deletion tool using fakes, its current-message-only scope, tool outcomes, bounded execution, fallback when no call is made, and unknown in-flight outcomes without duplicate attempts. Cover independent deletion/DM failures, already-deleted messages, clean and flagged-question paths, and reset between messages. Tests use fakes and must not call Discord or a live model.

The cases and relative-order pairs in `evals/moderation_006.json` were accepted by the user. Run the opt-in severity evaluation with a configured model:

```powershell
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
.venv/Scripts/python.exe -m scripts.eval_moderation_006 --cases evals/moderation_006.json --output "evals/results/moderation_006_$stamp.json"
```

The report contains verdict accuracy, severity ordering, errors, model calls attempted, and available per-case token usage. The rhetorical case in `questions_003.json` tests triage rather than the answering agent. Review whether the agent calls the correct tool for flagged cases and avoids punishment for clean cases. Compare verdict accuracy, severity ordering, agent/tool failures, model calls and token usage with the earlier baseline; report model and prompt versions. Use comparable timed runs to record p50/p95 latency. Report sample counts and failures. Live Discord testing is excluded at the user's request.

On 2026-12-23, the verdict and mocked-action agent reports were written to `evals/results/moderation_006_20261223T160657Z.json` and `evals/results/moderation_agent_006_20261223T160837Z.json`. The agent report contains agent-only timings; verdict-call and end-to-end Discord timings were not captured. The targeted offline suite passed 77 tests. The user reported a successful test-server check; no independently recorded live Discord test was run.
