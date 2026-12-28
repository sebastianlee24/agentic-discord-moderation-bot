# Validation: Contextual Moderation Severity

Run from the repository root after implementation, using the existing Python 3.12 development environment.

```powershell
.venv/Scripts/python.exe -m pytest tests/unit/test_moderation_flag.py tests/unit/test_moderation_node.py tests/unit/test_moderation_agent.py tests/unit/test_moderation_tools.py tests/unit/test_moderation_006_eval.py tests/integration/test_moderation_graph.py tests/integration/test_reader_graph.py tests/integration/test_reader_storage.py
```

Extend the existing tests where needed to cover the [Reader behavior](contracts/reader-moderation.md) and [data model](data-model.md). Check existing history reaches assessment while the preliminary check still sees just the current message. Check score zero reaches enforcement, model errors and invalid output prevent enforcement, and clean overrides produce one assessment and either a helper reply or silence. Verify both decisions survive a later helper failure and that fresh, v1, and v2 databases can open and reopen without losing old rows. Check JSON round trips for all assessment results and NULL on initially clean runs.

Run the existing model eval with the project's configured credentials and simulated Discord actions.

```powershell
$report = "evals/results/moderation_009_$([DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')).json"
.venv/Scripts/python.exe -m scripts.eval_moderation_006 --cases evals/moderation_006.json --output $report
```

Compare case IDs and existing severity and response metrics with the baseline. Check at least 10 reviewed severity pairs against the 80% ordering target and review successful rationales against the 90% grounding target in the spec.
