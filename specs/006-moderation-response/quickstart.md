# Validation Guide

From the repository root, with the existing development environment installed:

```powershell
.venv/Scripts/python.exe -m pytest -q tests/unit/test_moderation_flag.py tests/unit/test_moderation_node.py tests/unit/test_reader.py tests/integration/test_moderation_graph.py tests/integration/test_reader_graph.py
```

After implementation, include tests for valid and invalid severity, preserving a usable flagged verdict when severity is invalid, and a wholly unparseable model output. Exercise the agent's deletion tool using fakes, its current-message-only scope, tool outcomes, bounded execution, fallback when no call is made, and unknown in-flight outcomes without duplicate attempts. Cover independent deletion/DM failures, already-deleted messages, clean and flagged-question paths, and reset between messages. Tests use fakes and must not call Discord or a live model.

For an opt-in evaluation, use reviewed synthetic examples including the existing `evals/moderation_001.json` cases and at least 20 flagged severity examples with reviewed relative-order pairs. Review whether the agent calls the correct tool for flagged cases and avoids punishment for clean cases. Compare verdict accuracy, severity ordering, agent/tool failures, model calls and token usage with the earlier baseline; report model and prompt versions. Use comparable timed runs to record p50/p95 time to verdict and, in a controlled Discord smoke test with appropriate permissions, receipt to confirmed deletion. Report sample counts and failures. The existing `scripts/eval_moderation.py` supports verdict evaluation; any severity or agent evaluation command must be added and documented during implementation.
