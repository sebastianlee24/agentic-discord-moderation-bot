# Validation Guide

After implementation, run only the timeout-tool unit tests in the existing test module (select their actual names when implemented):

```powershell
.venv/Scripts/python.exe -m pytest -q tests/unit/test_moderation_tools.py -k timeout
```

With the existing model credentials configured, run the extended Spec 006 evaluation against simulated Discord actions:

```powershell
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
.venv/Scripts/python.exe -m scripts.eval_moderation_006 --cases evals/moderation_006.json --output "evals/results/moderation_006_$stamp.json"
```

Review low-severity cases for deletion and warning with no timeout; higher-severity cases for all three actions, permitted durations and relevant reasons; clean cases for no action. Inspect failures, timeout ordering, and warning quality; compare verdict/severity results with earlier reports where available. The evaluation uses a model but must not call Discord.
